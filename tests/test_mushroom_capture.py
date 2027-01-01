"""Field capture through the real request handler, with isolated storage."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from test_web_server_auth import load_web_server_module
from rainmapper_core import mushroom_capture as capture


class CaptureTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)
        env = patch.dict(os.environ, RAINMAPPER_MUSHROOM_DATA_DIR=str(root / 'data'),
                         RAINMAPPER_MUSHROOM_OBSERVATION_PHOTOS_DIR=str(root / 'data/media/observation-photos'))
        env.start()
        self.addCleanup(env.stop)
        self.web = web = load_web_server_module()
        web.USERS_JSON_PATH = root / 'users.json'
        web.DEVICES_PATH = root / 'devices.json'
        self.store = web.default_store()
        self.assertEqual(root / 'data', self.store.data_dir)
        self.store.ensure_seeded()
        self.create('field', 'Mar', True, True)
        self.data = dict(id='a'*32, species='lactarius_deliciosus', level='normal',
                         day='2025-11-22', lat=42, lon=1.6, source='device_gps',
                         accuracy=5.2, dateSource='device', photo=False)
        image = io.BytesIO()
        Image.new('RGB', (40, 40)).save(image, 'JPEG', exif=b'Exif\x00\x00private')
        self.image = image.getvalue()

    def create(self, username, name, record, photo):
        self.web.create_user(username,name,'','pass','free','true','2',
                             can_record_observations=str(record), can_attach_observation_photos=str(photo))
        status, user = self.web.login_user(username, 'pass', username+'-test-device', 'unit')
        self.assertEqual(status, 200, user)
        self.user = user

    def request(self, action='save', image=b'', auth=True, **fields):
        body = json.dumps(dict(self.data, photo=bool(image)) | fields).encode() + b'\n' + image if action == 'save' else b''
        handler = object.__new__(self.web.RainmapperHandler)
        handler.path = capture.PREFIX + action
        handler.headers = {'Content-Length':str(len(body)), 'X-Rainmapper-Photo':str(int(bool(image)))}
        if auth:
            handler.headers.update({'Authorization':'Bearer '+self.user['session_token'],
                                    'X-Rainmapper-Device':self.user['device_id']})
        handler.rfile = io.BytesIO(body)
        handler.server = object()
        results = []
        handler.send_json = lambda status, value: results.append((status,value))
        handler.send_bytes = lambda status, data, *args: results.append((status,json.loads(data)))
        handler.do_POST()
        return results[0]

    def rows(self):
        return self.store.load('observations')['observations']

    def test_recreated_account_cannot_inherit_observations(self):
        from rainmapper_core import mushroom_map_observations as overlay
        self.assertEqual(self.request()[0],201)
        first = overlay.account_owner(self.user)
        self.assertTrue(overlay.response('species',{},owner=first)['species'])
        self.web.delete_user('field')
        self.create('field','Mar',True,True)
        self.assertNotEqual(first,overlay.account_owner(self.user))
        self.assertFalse(overlay.response('species',{},owner=overlay.account_owner(self.user))['species'])
        self.assertEqual(self.request()[0],409)

    def test_auth_permissions_and_validation(self):
        self.assertEqual(self.request(auth=False)[0],401)
        self.assertFalse(self.web.user_auth_payload(dict(username='test',role='admin'))[capture.RECORD])
        self.assertFalse(self.user['can_use_observations_map'])
        status, catalog = self.request('catalog')
        self.assertEqual(status,200)
        self.assertTrue(catalog['photos'])
        self.assertNotIn('pending', dict(catalog['levels']))
        for fields in [dict(observer='other'),dict(level='pending'),dict(species='unknown'),
                       dict(lat=91),dict(lon=float('nan')),dict(day='2024-02-31'),dict(photo=True),
                       dict(validation_status='valid'),dict(image=b'not an image')]:
            self.assertEqual(self.request(**fields)[0],400,fields)
        self.assertEqual(self.request(image=b'x'*(capture.MAX_BYTES+1))[0],413)
        self.web.update_user('field','Mar','','free','true','2','','','',can_record_observations='false')
        self.assertEqual(self.request('catalog')[0],403)
        self.assertEqual(self.request()[0],403)
        self.assertEqual(self.rows(),[])

    def test_site_and_precision_without_accepting_gis(self):
        path = self.store.data_dir / "mushroom_known_sites.json"
        site = {"area_id":"place", "micro_area_id":"patch", "name":"Patch",
                "geometry":{"type":"Polygon","coordinates":[[[1,41],[2,41],[2,43],[1,43],[1,41]]]},
                "ecology":{"host_ids":["host_pinus_pinea"]}}
        path.write_text(json.dumps({"areas":[{"area_id":"place","name":"Place"}],"micro_areas":[site]}))
        for i, (source, accuracy) in enumerate([("photo_exif",12.59),("device_gps",5.2),("manual_decimal",None)]):
            status, receipt = self.request(id=str(i)*32, source=source, accuracy=accuracy)
            self.assertEqual(status,201)
            self.assertNotIn("micro_area_id",receipt)
            row = self.rows()[-1]
            self.assertEqual(row["micro_area_id"],"patch")
            self.assertEqual(row["location"]["precision_m"],accuracy)
            self.assertEqual(row["site_context"],{})
            self.assertEqual((row["validation_status"],row["calibration_use"]),("draft","review"))
            if accuracy:
                self.assertEqual(row["location"]["precision_origin"],"declared")
                self.assertEqual(self.web.mushroom_profiles_ui.mushroom_gbif_ui.precision_help(row, str),
                                 "ui.uncertainty_"+source)
        path.write_text("invalid")
        self.assertEqual(self.request()[0],201)
        self.assertIsNone(self.rows()[-1]["micro_area_id"])

    def test_altitude_follows_selected_point(self):
        for bad in [None,True,"150",9001,-501,float("nan")]:
            self.assertEqual(self.request(altitude=bad)[0],400)
        self.assertEqual(self.request(source='manual_decimal',altitude=42)[0],400)
        with patch("rainmapper_core.mushroom_gis_lab.sample_dem") as dem:
            self.assertEqual(self.request(altitude=0)[0],201)
            self.assertEqual(self.request(id='b'*32,source='photo_exif',altitude=-12)[0],201)
            dem.assert_not_called()
            dem.return_value = dict(status='ok',elevation_m=174.94)
            self.assertEqual(self.request(id='c'*32,source='manual_decimal')[0],201)
            dem.assert_called_once_with(1.6,42,None)
            dem.side_effect = OSError
            self.assertEqual(self.request(id='d'*32)[0],201)
        gps, photo, terrain, missing = self.rows()
        self.assertEqual(gps['altitude']['meters'],0)
        self.assertEqual(gps['metadata']['altitude_source'],'device_gps')
        self.assertEqual((photo['altitude']['meters'],photo['altitude']['source']),(-12,'photo_exif'))
        self.assertEqual((terrain['altitude']['meters'],terrain['altitude']['source']),(175,'dem'))
        self.assertNotIn('altitude',missing)

    def test_receipt_identity_replay_and_media(self):
        params = dict(image=self.image, source='photo_exif',dateSource='photo_exif',accuracy=None,altitude=862)
        status, receipt = self.request(**params)
        self.assertEqual(status,201,receipt)
        self.assertEqual(self.request(**params),(200,receipt))
        self.assertEqual(self.request(level='absent',**params)[0],409)
        row, = self.rows()
        self.assertEqual(row['observer']['name'],'Mar')
        self.assertEqual(row['metadata']['created_by'],'field')
        self.assertEqual((row['validation_status'],row['calibration_use']),('draft','review'))
        self.assertIsNone(row['micro_area_id'])
        self.assertEqual(self.web.eligible_model_species_ids([row]), [])
        table = self.web.mushroom_profiles_ui.render_observation_table([row],self.store.load('catalogs')['catalogs'],{},site_names={})
        self.assertIn(self.web.mushroom_profiles_ui.ui_label('ui.pending_validation'),table)
        from rainmapper_core import mushroom_map_observations as overlay
        detail = overlay.response('detail', {'id':receipt['observation']})['observation']
        self.assertTrue(detail['pending_validation'])
        self.assertTrue(detail['has_photo'])
        self.assertIsNone(detail['uncertainty']['meters'])
        path, = self.root.rglob('*.jpg')
        self.assertNotIn(b'private',path.read_bytes())
        self.assertEqual(path.name,row['media'][0]['stored_filename'])
        modal = self.web.mushroom_profiles_ui.render_observation_photo_modal(row,row['media'][0],0)
        self.assertIn(self.web.mushroom_profiles_ui.ui_label('ui.capture_copy'),modal)
        self.assertIn(self.web.mushroom_profiles_ui.ui_label('ui.capture_missing_exif'),modal)
        self.assertIn(self.web.mushroom_profiles_ui.ui_label('ui.capture_coords'),modal)
        self.assertNotIn(self.web.mushroom_profiles_ui.ui_label('ui.photo_original'),modal)
        self.create('other','',True,False)
        self.assertEqual(self.request(image=self.image)[0],403)
        self.assertEqual(self.request(level='absent')[0],201)
        self.assertEqual(self.rows()[1]['observer']['name'],'other')
        self.assertEqual(len(self.rows()),2)

    def test_failed_write_rollback(self):
        with patch.object(type(self.store),'replace',side_effect=OSError('full')):
            self.assertEqual(self.request(image=self.image)[0],503)
        self.assertEqual(self.rows(),[])
        self.assertFalse(list(self.root.rglob('*.jpg')))
