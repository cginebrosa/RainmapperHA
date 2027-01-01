"""Observation map read contract: bounded, independent of historical dates."""
import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from rainmapper_core import mushroom_map_observations as overlay
from rainmapper_core.lunar_phase import lunar_phase


class ObservationOverlayTests(unittest.TestCase):
    def test_detail_includes_stable_species_id_for_prediction(self):
        detail=overlay.response('detail',{'id':'o0'})['observation']
        self.assertEqual(detail['species_id'],'sp')

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        for target in (mock.patch.object(overlay.mushroom_paths,'mushroom_data_dir',return_value=self.root),
                       mock.patch.object(overlay.mushroom_known_sites,'persistent_path',return_value=self.root/'sites.json'),
                       mock.patch.object(overlay,'_cache',None)):
            target.start();self.addCleanup(target.stop)
        self.rows=[dict(observation_id=f'o{i}',species_id='sp',observed_at=day,location={'lat':42,'lon':1.9},
                        micro_area_id='m',observer={'name':'<b>Observer</b>'},flush_abundance='abundant',
                        site_context={'observed_host_ids':['pine'],'observed_forest_type_ids':['forest']},
                        source={'notes':'PRIVATE NOTE'},media=['PRIVATE MEDIA']) for i,day in enumerate(('2020-01-01','2030-01-01','2030-01-01'))]
        self.write('mushroom_observations.json',{'observations':self.rows})
        self.write('mushroom_profiles.json',{'species_profiles':[{'species_id':'sp','scientific_name':'Species name'}]})
        self.write('mushroom_reference_catalogs.json',{'catalogs':{'host_taxa':[{'id':'pine','scientific_name':'Pinus','common_names':{'es':['Pino'],'ca':['Pi'],'en':[]}}],
          'forest_types':[{'id':'forest','label':{'es':'Bosque','en':'Forest','ca':'Bosc'}}],
          'observation_flush_abundance':[{'id':'abundant','label':{'es':'Abundante'},'prediction_favorable':1}]}})
        self.write('sites.json',{'areas':[{'area_id':'a','name':'Area'}],'micro_areas':[{'micro_area_id':'m','area_id':'a','name':'Micro'}]})

    def write(self,name,data):
        (self.root/name).write_text(json.dumps(data))

    def test_owner_precedes_pagination_and_never_uses_observer_name(self):
        for i, row in enumerate(self.rows):
            row.update(observation_id=f'obs_map_{i}', metadata=dict(created_by='a' if i!=1 else 'b',capture_digest='x'))
        self.rows.append(dict(self.rows[0],observation_id='obs_20201010_0001'))
        self.write('mushroom_observations.json',{'observations':self.rows})
        owner = ('a','')
        item, = overlay.response('species',{},owner=owner)['species']
        self.assertEqual((item['count'],item['mapped_count'],item['favorable_count']),(2,2,2))
        with mock.patch.object(overlay, 'PAGE_SIZE', 1):
            for i, expected in enumerate(('obs_map_0','obs_map_2')):
                page = overlay.response('points',{'species_id':'sp','offset':str(i)},owner=owner)
                self.assertEqual(page['points'][0][0],expected)
                self.assertEqual(page['next_offset'],None if i else 1)
        self.assertFalse(overlay.response('species',{},owner=('a','recreated'))['species'])
        for oid in ('obs_map_1','obs_20201010_0001'):
            with self.assertRaises(overlay.ObservationError) as err:
                overlay.response('detail',{'id':oid},owner=owner,include_sites=True)
            self.assertEqual(err.exception.status,404)

    def test_counts_points_and_details_preserve_duplicates_and_dates(self):
        index=overlay.response('species',{})
        self.assertEqual(index['species'],[{'id':'sp','name':'Species name','count':3,'mapped_count':3,'favorable_count':3}])
        points=overlay.response('points',{'species_id':'sp','reference_date':'2025-01-01'})
        self.assertEqual(len(points['points']),3)
        self.assertEqual([r[3] for r in points['points']],['2020-01-01','2030-01-01','2030-01-01'])
        self.assertEqual([r[4] for r in points['points']],['abundant']*3)
        detail=overlay.response('detail',{'id':'o0','lang':'ca'},include_sites=True)['observation']
        self.assertEqual((detail['area'],detail['microarea'],detail['forest']),('Area','Micro',['Bosc']))
        self.assertEqual(detail['hosts'],['Pi'])
        for lang,host,forest in (('es','Pino','Bosque'),('ca','Pi','Bosc'),('en','Pinus','Forest')):
            localized=overlay.response('detail',{'id':'o0','lang':lang})['observation']
            self.assertEqual(localized['hosts'],[host])
            self.assertEqual(localized['forest'],[forest])
        self.assertNotIn('PRIVATE',overlay.encode(detail).decode())
        self.assertEqual(detail['coordinates'],[1.9,42])
        self.assertEqual(detail['uncertainty'],{'meters':0,'origin':'legacy_default_zero'})

    def test_detail_uncertainty_preserves_declared_assigned_and_edited_values(self):
        for value, origin, expected in [(5,'declared',(5,'declared')),
                (500,'assumed_unknown_500m',(500,'assumed_unknown_500m')),
                (80,'manual',(80,'manual')), (None,None,(0,'legacy_default_zero')),
                (0,'declared',(0,'declared')), (-1,'manual',(None,'unknown')),
                (True,'declared',(None,'unknown'))]:
            with self.subTest(value=value,origin=origin):
                self.rows[0]['location'].update(precision_m=value,precision_origin=origin)
                self.rows[0]['external_source']={'uncertainty_assumed':True,'private':'PRIVATE'}
                self.write('mushroom_observations.json',{'observations':self.rows})
                detail=overlay.response('detail',{'id':'o0'})['observation']
                self.assertEqual(detail['uncertainty'],dict(zip(('meters','origin'),expected)))
                self.assertNotIn('PRIVATE',overlay.encode(detail).decode())

    def test_detail_altitude_uses_saved_meters_including_zero(self):
        for meters in (0, -12.5, 754.8, None, True, '500', float('nan')):
            self.rows[0]['altitude'] = {'meters': meters, 'source': 'manual'}
            self.write('mushroom_observations.json', {'observations':self.rows})
            detail = overlay.response('detail', {'id':'o0'})['observation']
            expected = meters if type(meters) in (float,int) and meters == meters else None
            self.assertEqual(detail['altitude_m'], expected)

    def test_invalid_coordinates_and_missing_fields(self):
        self.rows[0]['location']={'lat':True,'lon':1.9}
        self.rows[1]['location']={'lat':42,'lon':181}
        self.rows[2].pop('micro_area_id');self.rows[2]['site_context']={}
        self.write('mushroom_observations.json',{'observations':self.rows})
        self.assertEqual(overlay.response('species',{})['species'][0]['mapped_count'],1)
        row=overlay.response('detail',{'id':'o2'},include_sites=True)['observation']
        self.assertEqual(row['microarea'],'');self.assertEqual(row['hosts'],[])

    def test_photo_is_bounded_raster_by_observation_id_without_exposing_path(self):
        from PIL import Image
        path=self.root/'media/observation-photos/2025/example.jpg'
        path.parent.mkdir(parents=True)
        Image.new('RGB',(1200,800),'green').save(path)
        self.rows[0]['media']=[{'kind':'photo','path':'media/observation-photos/2025/example.jpg'}]
        self.write('mushroom_observations.json',{'observations':self.rows})
        detail=overlay.response('detail',{'id':'o0'})
        self.assertTrue(detail['observation']['has_photo'])
        self.assertNotIn('example.jpg',overlay.encode(detail).decode())
        params={'id':'o0','revision':detail['revision']}
        for size,edge in [('thumb',192),('large',960)]:
            image=Image.open(io.BytesIO(overlay.photo({**params,'size':size})))
            self.assertEqual(image.format,'JPEG');self.assertEqual(image.width,edge)
            self.assertFalse(image.getexif())
        with self.assertRaisesRegex(overlay.ObservationError,'changed'):
            overlay.photo({**params,'revision':'old'})
        with self.assertRaisesRegex(overlay.ObservationError,'not_found'):
            overlay.photo({**params,'id':'o1'})
        with mock.patch.object(overlay,'MAX_PHOTO_BYTES',1):
            with self.assertRaisesRegex(overlay.ObservationError,'photo_limit'):
                overlay.photo(params)
        path.unlink()
        self.assertFalse(overlay.response('detail',{'id':'o0'})['observation']['has_photo'])

    def test_photo_rejects_paths_outside_photo_storage_including_symlinks(self):
        for value in ('../secret.jpg','media/observation-photos/../../secret.jpg','https://example.com/x.jpg'):
            self.assertIsNone(overlay._photo_path(value))
        root=self.root/'media/observation-photos';root.mkdir(parents=True)
        (root/'escape.jpg').symlink_to(self.root/'mushroom_observations.json')
        self.assertIsNone(overlay._photo_path('media/observation-photos/escape.jpg'))

    def test_moon_uses_observation_date_only_and_is_detail_only(self):
        for action, params in (('species', {}), ('points', {'species_id':'sp'})):
            with mock.patch.object(overlay, 'lunar_phase', side_effect=AssertionError('detail only')):
                overlay.response(action, params)
        detail = overlay.response('detail', {'id':'o0', 'reference_date':'2025-09-21'})['observation']
        self.assertEqual(detail['moon'], lunar_phase('2020-01-01'))
        self.assertLess(len(overlay.encode(detail['moon'])), 300)
        self.rows[0]['observed_at'] = 'invalid'
        self.write('mushroom_observations.json', {'observations':self.rows})
        detail = overlay.response('detail', {'id':'o0'})['observation']
        self.assertIsNone(detail['moon'])
        self.assertEqual(detail['species'], 'Species name')

    def test_pagination_and_revision_reject_mixed_snapshots(self):
        with mock.patch.object(overlay,'PAGE_SIZE',2):
            first=overlay.response('points',{'species_id':'sp'})
            self.assertEqual(first['next_offset'],2)
            last=overlay.response('points',{'species_id':'sp','offset':'2','revision':first['revision']})
            self.assertEqual(len(last['points']),1);self.assertIsNone(last['next_offset'])
            self.rows.append({**self.rows[0],'observation_id':'new'})
            self.write('mushroom_observations.json',{'observations':self.rows})
            with self.assertRaisesRegex(overlay.ObservationError,'observations_changed'):
                overlay.response('points',{'species_id':'sp','revision':first['revision']})
        for offset in ('-1','999','x'):
            with self.assertRaisesRegex(overlay.ObservationError,'invalid_offset'):
                overlay.response('points',{'species_id':'sp','offset':offset})

    def test_source_and_response_limits(self):
        with mock.patch.object(overlay,'MAX_FILE_BYTES',5),self.assertRaisesRegex(overlay.ObservationError,'source_limit'):
            overlay.snapshot()
        with mock.patch.object(overlay,'MAX_RECORDS',2),self.assertRaisesRegex(overlay.ObservationError,'source_limit'):
            overlay.snapshot()
        with mock.patch.object(overlay,'MAX_RESPONSE_BYTES',10),self.assertRaisesRegex(overlay.ObservationError,'response_limit'):
            overlay.encode({'value':'long enough'})

    def test_favorable_table_uses_only_numeric_one_and_caches_catalog(self):
        catalog={'catalogs':{'observation_flush_abundance':[
            {'id':key,'prediction_favorable':value} for key,value in
            [('one',1),('float',1.0),('zero',0),('two',2),('string','1'),('boolean',True),('null',None)]]}}
        catalog['catalogs']['observation_flush_abundance'].append({'id':'missing'})
        self.write('mushroom_reference_catalogs.json',catalog)
        keys=['one','float','zero','two','string','boolean','null','missing','unknown','']
        rows=[{**self.rows[0],'observation_id':f'f{i}','flush_abundance':key} for i,key in enumerate(keys)]
        rows[0]['location']={}  # Counts include the favorable observation without a marker.
        self.write('mushroom_observations.json',{'observations':rows})
        initial=overlay.response('species',{})
        self.assertEqual(initial['abundance_favorable'],{k:int(k in ('one','float')) for k in keys[:-2]})
        self.assertEqual(initial['species'][0]['favorable_count'],2)
        self.assertEqual(initial['species'][0]['count'],10)
        self.assertEqual(initial['species'][0]['mapped_count'],9)
        with mock.patch.object(overlay,'_read',side_effect=AssertionError('Catalog must remain cached')):
            self.assertEqual(overlay.response('species',{}),initial)
            points=overlay.response('points',{'species_id':'sp'})
            overlay.response('detail',{'id':'f1'})
        self.assertNotIn('abundance_favorable',points)
        self.assertEqual([r[4] for r in points['points']],keys[1:])
        catalog['catalogs']['observation_flush_abundance'][0]['prediction_favorable']=0
        self.write('mushroom_reference_catalogs.json',catalog)
        with self.assertRaisesRegex(overlay.ObservationError,'observations_changed'):
            overlay.response('points',{'species_id':'sp','revision':initial['revision']})
        self.assertEqual(overlay.response('species',{})['species'][0]['favorable_count'],1)

    def test_abundance_table_is_bounded_before_building(self):
        with mock.patch.object(overlay,'MAX_ABUNDANCES',0),self.assertRaisesRegex(overlay.ObservationError,'source_limit'):
            overlay.response('species',{})

    def test_accepted_gis_is_displayed_with_manual_values_and_provenance(self):
        self.rows[0]['site_context']={'observed_host_ids':['manual','pine'], 'gis_recovery': {
            'version':1,'location':self.rows[0]['location'],
            'values':{'host_ids':['pine','gis_only'],'forest_type_ids':['forest']},
            'sources':{'host_ids':['mfe25'],'forest_type_ids':['mvc50']}}}
        self.write('mushroom_observations.json',{'observations':self.rows})
        row=overlay.response('detail',{'id':'o0','lang':'ca'},include_sites=True)['observation']
        self.assertEqual(row['hosts'],['manual','Pi','gis_only'])
        self.assertEqual(row['forest'],['Bosc'])
        self.assertEqual(row['gis'],{'hosts':[2],'forest':[0]})
        # Moving coordinates invalidates the stored GIS evidence, not field notes.
        self.rows[0]['location']={'lat':43,'lon':1.9}
        self.write('mushroom_observations.json',{'observations':self.rows})
        row=overlay.response('detail',{'id':'o0'})['observation']
        self.assertEqual(row['hosts'],['manual','Pino'])
        self.assertEqual(row['forest'],[])
        self.assertEqual(row['gis'],{'hosts':[],'forest':[]})

    def test_unaccepted_or_invalid_gis_is_not_inferred(self):
        self.rows[0]['site_context']={'gis_recovery': {'version':1,'location':self.rows[0]['location'],
            'values':{'host_ids':'invalid'},'forest':{'items':[{'host_id':'not_accepted'}]}}}
        self.write('mushroom_observations.json',{'observations':self.rows})
        row=overlay.response('detail',{'id':'o0'})['observation']
        self.assertEqual(row['hosts'],[]);self.assertEqual(row['forest'],[])

    def test_duplicate_identifiers_rejected_without_silent_record_loss(self):
        self.rows.append(self.rows[0]);self.write('mushroom_observations.json',{'observations':self.rows})
        with self.assertRaisesRegex(overlay.ObservationError,'invalid_source'):
            overlay.snapshot()
