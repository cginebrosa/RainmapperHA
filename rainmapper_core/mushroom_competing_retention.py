"""Bounded retention of private worker history, never published HA artefacts.

Keep at most two histories: the last completed one and the one being prepared.
When idle, retain the two most recently completed histories.
An interrupted preparation keeps its completed units when the same job resumes.
SQLite reuses freed pages; no VACUUM, model decoding or scientific recomputation.
"""
from __future__ import annotations

from pathlib import Path

from rainmapper_core.mushroom_competing_history import MAX_UNITS


class Retention:
    def __init__(self, panels, units_path, revision):
        self.panels, self.revision = panels, revision
        db = panels.db
        migrate = db.execute("SELECT 1 FROM sqlite_master WHERE name='retention_completed'").fetchone() is None
        db.execute('CREATE TABLE IF NOT EXISTS retention_completed '
                   '(sequence INTEGER PRIMARY KEY AUTOINCREMENT, revision TEXT UNIQUE NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS retention_units '
                   '(revision TEXT, unit TEXT, PRIMARY KEY(revision,unit))')
        # Older stores have no completion journal. Retain the two newest saved
        # histories conservatively on migration; subsequent completions are explicit.
        if migrate:
            newest = db.execute('SELECT revision FROM generations ORDER BY rowid DESC LIMIT 2').fetchall()
            db.executemany('INSERT INTO retention_completed(revision) VALUES (?)', reversed(newest))
        db.commit()
        self.units_path = Path(units_path).resolve()
        self.recorded = {r[0] for r in db.execute(
            'SELECT unit FROM retention_units WHERE revision=? LIMIT ?', (revision, MAX_UNITS + 1))}
        if len(self.recorded) > MAX_UNITS:
            raise ValueError('history_retention_unit_limit')

    def record(self, unit):
        if not unit or unit in self.recorded:
            return
        db = self.panels.db
        if len(self.recorded) >= MAX_UNITS:
            raise ValueError('history_retention_unit_limit')
        with db:
            db.execute('INSERT OR IGNORE INTO retention_units VALUES (?,?)', (self.revision, unit))
        self.recorded.add(unit)

    def complete(self):
        # Called only after comparison and output validation, never after fitting alone.
        with self.panels.db:
            self.panels.db.execute('DELETE FROM retention_completed WHERE revision=?', (self.revision,))
            self.panels.db.execute('INSERT INTO retention_completed(revision) VALUES (?)', (self.revision,))

    def prune(self):
        db = self.panels.db
        completed = [r[0] for r in db.execute(
            'SELECT revision FROM retention_completed ORDER BY sequence DESC LIMIT 2')]
        keep = ({self.revision, *completed} if completed and self.revision == completed[0]
                else {self.revision, *completed[:1]})
        units = set()
        # Validate all retained metadata before the first deletion. Never unpickle fits.
        for revision in keep:
            saved = self.panels.generation(revision)
            if saved is not None:
                index = saved['unit_index']
                keys = index['units'] if isinstance(index, dict) else [r[3] for r in index]
                if len(keys) > MAX_UNITS or any(not isinstance(k, str) or not k for k in keys):
                    raise ValueError('history_retention_unit_index')
                units.update(keys)
                del saved
            rows = db.execute('SELECT unit FROM retention_units WHERE revision=? LIMIT ?',
                              (revision, MAX_UNITS + 1)).fetchall()
            if len(rows) > MAX_UNITS:
                raise ValueError('history_retention_unit_limit')
            units.update(r[0] for r in rows)
        fits = set()
        for key in units:
            if db.execute('SELECT 1 FROM panel_fits WHERE unit=?', (key,)).fetchone():
                fits.add(self.panels.fit(key)['fit_key'])
        db.execute('CREATE TEMP TABLE IF NOT EXISTS keep_revisions (key TEXT PRIMARY KEY)')
        db.execute('CREATE TEMP TABLE IF NOT EXISTS keep_units (key TEXT PRIMARY KEY)')
        db.execute('CREATE TEMP TABLE IF NOT EXISTS keep_fits (key TEXT PRIMARY KEY)')
        for table, keys in (('keep_revisions', keep), ('keep_units', units), ('keep_fits', fits)):
            db.execute('DELETE FROM ' + table)
            db.executemany('INSERT INTO ' + table + ' VALUES (?)', ((k,) for k in keys))
        db.commit()
        attached = self.units_path.exists()
        if attached:
            db.execute('ATTACH DATABASE ? AS history_cache', (str(self.units_path),))
        removed = {}
        fit_bytes_before = fit_bytes_after = 0
        try:
            # Both rollback-journal databases commit together. Drop referencing
            # rows and their models in one transaction, including unit aliases.
            with db:
                for table, column, keep_table in (
                    ('generations', 'revision', 'keep_revisions'),
                    ('retention_completed', 'revision', 'keep_revisions'),
                    ('retention_units', 'revision', 'keep_revisions'),
                    ('panels', 'unit', 'keep_units'), ('panel_fits', 'unit', 'keep_units')):
                    removed[table] = db.execute(
                        f'DELETE FROM {table} WHERE {column} NOT IN (SELECT key FROM {keep_table})').rowcount
                if attached:
                    tables = {r[0] for r in db.execute("SELECT name FROM history_cache.sqlite_master WHERE type='table'")}
                    if 'historical_fits' in tables:
                        fit_bytes_before = db.execute('SELECT coalesce(sum(length(payload)),0) '
                                                      'FROM history_cache.historical_fits').fetchone()[0]
                    for table, column, keep_table in (
                        ('unit_aliases', 'original', 'keep_units'),
                        ('units', 'key', 'keep_units'), ('historical_fits', 'key', 'keep_fits')):
                        if table in tables:
                            removed[table] = db.execute(
                                f'DELETE FROM history_cache.{table} WHERE {column} NOT IN '
                                f'(SELECT key FROM {keep_table})').rowcount
                    if 'historical_fits' in tables:
                        fit_bytes_after = db.execute('SELECT coalesce(sum(length(payload)),0) '
                                                     'FROM history_cache.historical_fits').fetchone()[0]
        finally:
            if attached:
                db.execute('DETACH DATABASE history_cache')
        self.panels.memo.clear()
        return {'retained_histories': len(keep), 'retained_units': len(units),
                'retained_fits': len(fits), 'retained_fit_bytes': fit_bytes_after,
                'released_fit_bytes': fit_bytes_before - fit_bytes_after, 'removed': removed}
