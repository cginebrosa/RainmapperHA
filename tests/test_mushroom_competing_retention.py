import json
import sqlite3
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from rainmapper_core.mushroom_competing_history import UnitCache
from rainmapper_core.mushroom_competing_panels import Panels
from rainmapper_core.mushroom_competing_retention import Retention
from rainmapper_core import mushroom_competing_fits as fits
from rainmapper_core.mushroom_ml_model_catalog import ModelArtifactRef
from tests.test_mushroom_competing_history import REF


class RetentionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.panels = Panels(self.root / 'comparison.sqlite')
        self.addCleanup(self.panels.close)

    def unit(self, key, fit=None):
        with UnitCache(self.root / 'units.sqlite') as units:
            units.put(key, {'rows': [], 'missing': []})
            if fit is not None:
                cache = fits.Fits(units.db, 'test')
                cache.write(fit, {'kind': 'mushroom_ml_runtime_model', 'data': fit}, {})
                self.panels.save_fit(key, ModelArtifactRef.from_mapping(REF), fit)

    def generation(self, revision, keys):
        # Supported legacy JSON envelope; retention only consumes the unit index.
        with self.panels.db:
            self.panels.db.execute('INSERT INTO generations VALUES (?,?)',
                (revision, json.dumps({'unit_index': {'units': keys}}).encode()))

    def keys(self, table, column='key'):
        with sqlite3.connect(self.root / 'units.sqlite') as db:
            return {r[0] for r in db.execute(f'SELECT {column} FROM {table}')}

    def test_migration_prunes_dependencies_preserves_shared_models_and_aliases(self):
        for key, fit in [('old', 'old-fit'), ('a', 'shared'), ('b', 'shared')]:
            self.unit(key, fit)
            self.generation(key, [key])
        with UnitCache(self.root / 'units.sqlite') as db:
            db.alias('old-alias', 'old'); db.alias('current-alias', 'b')
        retention = Retention(self.panels, self.root / 'units.sqlite', 'new')
        with patch('pickle.loads', side_effect=AssertionError('retention must not decode models')):
            stats = retention.prune()
        self.assertEqual(stats['removed']['historical_fits'], 1)
        self.assertEqual(self.keys('historical_fits'), {'shared'})
        self.assertEqual(self.keys('units'), {'b'})
        self.assertEqual(self.keys('unit_aliases'), {'current-alias'})
        self.assertIsNone(self.panels.generation('old'))
        self.assertEqual(self.panels.fit('b')['fit_key'], 'shared')

    def test_interruption_resumes_current_units_and_keeps_last_completed_history(self):
        for key in ('a', 'b'):
            self.unit(key, key); self.generation(key, [key])
        retention = Retention(self.panels, self.root / 'units.sqlite', 'c')
        retention.prune()
        self.unit('c', 'c'); retention.record('c')
        self.unit('negative'); retention.record('negative')
        self.unit('unfinished', 'unfinished')  # Died before publishing this unit.
        resumed = Retention(self.panels, self.root / 'units.sqlite', 'c')
        resumed.prune()
        self.assertEqual(self.keys('historical_fits'), {'b', 'c'})
        self.assertEqual(self.keys('units'), {'b', 'c', 'negative'})
        self.generation('c', ['c'])
        resumed.complete(); resumed.prune()
        self.assertEqual(self.keys('historical_fits'), {'b', 'c'})
        self.assertIn('negative', self.keys('units'))
        next_job = Retention(self.panels, self.root / 'units.sqlite', 'd')
        next_job.prune()
        self.assertEqual(self.keys('historical_fits'), {'c'})

    def test_a_different_job_discards_abandoned_units_but_not_completed_histories(self):
        self.unit('active', 'active'); self.generation('active', ['active'])
        failed = Retention(self.panels, self.root / 'units.sqlite', 'failed')
        self.unit('partial', 'partial'); failed.record('partial')
        Retention(self.panels, self.root / 'units.sqlite', 'replacement').prune()
        self.assertEqual(self.keys('historical_fits'), {'active'})

    def test_incomplete_first_generation_is_not_promoted_by_reopening(self):
        Retention(self.panels, self.root / 'units.sqlite', 'first').prune()
        self.unit('first', 'first'); self.generation('first', ['first'])
        Retention(self.panels, self.root / 'units.sqlite', 'next').prune()
        self.assertIsNone(self.panels.generation('first'))
        self.assertEqual(self.keys('historical_fits'), set())

    def test_freed_pages_are_reused_without_vacuum_or_false_capacity_error(self):
        # A retired large snapshot leaves reusable pages in the same file.
        raw = json.dumps({'padding': 'x' * 48000}).encode()
        with self.panels.db:
            self.panels.db.execute('INSERT INTO generations VALUES (?,?)', ('old', raw))
        before = (self.root / 'comparison.sqlite').stat().st_size
        with self.panels.db:
            self.panels.db.execute("DELETE FROM generations WHERE revision='old'")
        self.panels.max_bytes = before
        self.panels.save_fit('new', ModelArtifactRef.from_mapping(REF), 'new-fit')
        self.assertEqual(self.panels.fit('new')['fit_key'], 'new-fit')
        self.assertEqual((self.root / 'comparison.sqlite').stat().st_size, before)

    def test_requested_older_history_is_protected_during_replay(self):
        for key in ('a', 'b', 'c'):
            self.unit(key, key); self.generation(key, [key])
        retention = Retention(self.panels, self.root / 'units.sqlite', 'a')
        retention.prune()
        self.assertEqual(self.keys('historical_fits'), {'a', 'c'})
        retention.complete(); retention.prune()
        self.assertEqual(self.keys('historical_fits'), {'a', 'c'})

    def test_corrupt_retained_metadata_aborts_before_deletion(self):
        for key in ('old', 'a', 'b'):
            self.unit(key, key); self.generation(key, [key])
        retention = Retention(self.panels, self.root / 'units.sqlite', 'new')
        with self.panels.db:
            self.panels.db.execute("UPDATE panel_fits SET sha='broken' WHERE unit='b'")
        with self.assertRaisesRegex(ValueError, 'comparison_fit_integrity'):
            retention.prune()
        self.assertIsNotNone(self.panels.generation('old'))
        self.assertEqual(self.keys('historical_fits'), {'old', 'a', 'b'})

    def test_failed_delete_rolls_back_both_databases(self):
        for key in ('old', 'a', 'b'):
            self.unit(key, key); self.generation(key, [key])
        with sqlite3.connect(self.root / 'units.sqlite') as db:
            db.execute("CREATE TRIGGER refuse_delete BEFORE DELETE ON units BEGIN SELECT RAISE(ABORT,'test failure'); END")
        retention = Retention(self.panels, self.root / 'units.sqlite', 'new')
        with self.assertRaisesRegex(sqlite3.IntegrityError, 'test failure'):
            retention.prune()
        self.assertIsNotNone(self.panels.generation('old'))
        self.assertEqual(self.panels.fit('old')['fit_key'], 'old')
        self.assertEqual(self.keys('historical_fits'), {'old', 'a', 'b'})

    def test_configuration_and_rejection_diagnostics_remain_bounded(self):
        with patch.dict('os.environ', {'RAINMAPPER_HISTORY_FIT_CACHE_MIB': '128'}):
            self.assertEqual(fits.cache_budget(), 128 * 1024 * 1024)
        with patch.dict('os.environ', {'RAINMAPPER_HISTORY_FIT_CACHE_MIB': '64'}):
            self.assertEqual(fits.cache_budget(), 64 * 1024 * 1024)
        for invalid in ('0', '-1', '256', 'unlimited', ''):
            with patch.dict('os.environ', {'RAINMAPPER_HISTORY_FIT_CACHE_MIB': invalid}):
                with self.assertRaisesRegex(ValueError, 'invalid_history_fit_cache_mib'):
                    fits.cache_budget()
        with UnitCache(self.root / 'units.sqlite') as units:
            cache = fits.Fits(units.db, 'test')
            cache.max_bytes = 1
            cache.write('too-large', {'kind': 'mushroom_ml_runtime_model'}, {})
            self.assertEqual(cache.last_rejection['reason'], 'total_payload_limit')
            self.assertEqual(cache.last_rejection['limit_bytes'], 1)
            self.assertIn('packet_bytes', str(fits.budget_error(cache)))
            self.assertFalse(cache.contains('too-large'))
            cache.max_bytes = fits.MAX_BYTES
            with patch.object(fits, 'MAX_MODEL_BYTES', 1):
                cache.write('raw-too-large', {'kind': 'mushroom_ml_runtime_model'}, {})
            self.assertEqual(cache.last_rejection['reason'], 'model_raw_limit')
