"""Run an isolated loopback HTTP check inside a freshly built Rainmapper HA image."""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "web_server.py", "mushroom_prediction_map_ui.py", "mushroom_profiles_ui.py",
    "known-sites.js", "mushroom_known_sites_ui.py",
    "observation-map-workspace.js", "observation-map-workspace.css",
    "rainmapper_core/mushroom_read_field.py", "mushroom_observation_gis_ui.py", "observation-gis.js",
    "mushroom_gbif_ui.py", "mushroom-data/mushroom_labels.json",
    "rainmapper_core/mushroom_map_known_sites.py", "rainmapper_core/mushroom_read_geometry.py",
    "rainmapper_core/mushroom_map_read.py", "rainmapper_core/mushroom_map_assistant.py",
    "rainmapper_core/mushroom_capture.py", "rainmapper_core/mushroom_map_observations.py",
    "rainmapper_core/viewers/leaflet-viewer/index.html",
    "rainmapper_core/viewers/maplibre-viewer/index.html",
    "rainmapper_core/viewers/maplibre-viewer/app.js",
    *["rainmapper_core/viewers/prediction-map/" + name for name in (
        "capture.js", "capture-labels.js", "capture.css", "capture-worker.js", "capture-queue.js", "capture-photo.js",
        "capture-offline.html", "prediction-bootstrap.js", "observations-mode.js")],
]


def run():
    digests = [hashlib.sha256((ROOT / ("" if "/" in name else "rainmapper-app/app") / name).read_bytes()).hexdigest()
               for name in FILES]
    for lang in ('es', 'ca', 'en'):
        subprocess.run(["docker","run","--rm","--pull","never","--network","none","--read-only",
                        "--tmpfs","/tmp:rw,noexec,nosuid,size=32m","-i","-e","RAINMAPPER_MUSHROOM_UI_LANGUAGE="+lang,
                        "--entrypoint","python",
                        "rainmapperha:map-capture-check","-B","-",*digests],
                       input=Path(__file__).read_bytes(),check=True)


def verify():
    from http.client import HTTPConnection
    from http.server import ThreadingHTTPServer
    from threading import Thread
    import io
    import json
    import os
    import secrets
    from PIL import Image, TiffImagePlugin
    os.environ['RAINMAPPER_MUSHROOM_DATA_DIR'] = '/tmp/field'
    import web_server as web
    from rainmapper_core import mushroom_capture as capture
    from rainmapper_core import mushroom_map_observations as overlay
    for name,digest in zip(FILES,sys.argv[1:],strict=True):
        assert hashlib.sha256((Path('/app') / name).read_bytes()).hexdigest() == digest, name
    assert 'export RAINMAPPER_ADMIN_INGRESS_ONLY=true' in Path('/run.sh').read_text()
    lang = os.environ['RAINMAPPER_MUSHROOM_UI_LANGUAGE']
    print(lang, len(FILES),'matching files',os.environ['RAINMAPPER_APP_VERSION'])
    web.USERS_JSON_PATH,web.DEVICES_PATH = Path('/tmp/users.json'),Path('/tmp/devices.json')
    store = web.default_store()
    store.ensure_seeded()
    assert store.load('observations')['observations'] == []
    sites = {"areas":[{"area_id":"area","name":"Area"}],
             "micro_areas":[{"area_id":"area","name":"Micro","micro_area_id":"test_patch",
                "geometry":{"type":"Polygon","coordinates":[[[1,42],[2,42],[2,43],[1,43],[1,42]]]}}]}
    (store.data_dir / "mushroom_known_sites.json").write_text(json.dumps(sites))
    password = secrets.token_urlsafe()
    web.create_user('tester','Mar','',''+password,'free','true','1',
                    can_record_observations='true', can_attach_observation_photos='true')
    label = web.mushroom_profiles_ui.ui_label
    assert label('ui.permission_can_record_observations_label') in web.render_user_card('tester',web.read_users()['tester'],[])
    labels = json.loads(Path('/app/mushroom-data/mushroom_labels.json').read_text())
    for key in ('can_use_known_sites_map','can_use_observations_map','can_record_observations','can_attach_observation_photos'):
        expected = labels['ui.permission_'+key+'_label'][lang]
        assert expected in web.render_create_user_modal(), (key,lang)
        assert expected in web.render_user_card('tester',web.read_users()['tester'],[]), (key,lang)
    headers = {}
    with ThreadingHTTPServer(('127.0.0.1',0),web.RainmapperHandler) as server:
        server.rainmapper_listener_role = 'web'
        Thread(target=server.serve_forever,daemon=True).start()

        def request(path,body=b'',want=200):
            conn = HTTPConnection(*server.server_address,timeout=10)
            try:
                conn.request('GET' if body is None else 'POST',path,body,headers)
                res = conn.getresponse()
                raw = res.read()
                assert res.status == want,(path,res.status,raw[:200])
                return raw if body is None else json.loads(raw)
            finally:
                conn.close()

        for file in FILES:
            if '/prediction-map/' in file:
                assert request('/protected/maplibre/'+Path(file).name,None) == Path(file).read_bytes()
        request(capture.PREFIX+'catalog',want=401)
        login = request('/auth/login',json.dumps(dict(username='tester',password=password)).encode())
        headers.update({'Authorization':'Bearer '+login['session_token'],'X-Rainmapper-Device':login['device_id']})
        assert request('/auth/session')['user'][capture.RECORD]
        catalog = request(capture.PREFIX+'catalog')
        print('Catalog',len(catalog['species']),len(catalog['levels']),len(json.dumps(catalog,ensure_ascii=False,separators=(',',':')).encode()))
        picture = io.BytesIO()
        exif = Image.Exif()
        exif[271] = 'Camera'
        exif[306] = '2026:11:15 10:11:12'
        exif[34853] = {1:'N',2:tuple(TiffImagePlugin.IFDRational(i) for i in [42,12,0]),
                       3:'E',4:tuple(TiffImagePlugin.IFDRational(i) for i in [1,30,0]),
                       5:bytes([0]),6:TiffImagePlugin.IFDRational(532),31:TiffImagePlugin.IFDRational(1259,100)}
        Image.new('RGB',(800,600)).save(picture,'JPEG',exif=exif)
        data = dict(id='b'*32,species='lactarius_deliciosus',level='normal',day='2026-11-15',
                    lat=42.2,lon=1.5,altitude=532,source='photo_exif',dateSource='photo_exif',accuracy=12.59,photo=True)
        body = json.dumps(data).encode()+b'\n'+picture.getvalue()
        headers.update({'X-Rainmapper-Photo':'1','Content-Type':'application/octet-stream'})
        receipt = request(capture.PREFIX+'save',body,201)
        assert request(capture.PREFIX+'save',body) == receipt
        row, = store.load('observations')['observations']
        assert row['altitude']['meters']==532 and row['altitude']['source']=='photo_exif'
        assert row['location']['precision_m']==12.59 and row['micro_area_id']=='test_patch'
        assert row['site_context']=={} and row['source_quality']==0.75
        editor = json.loads(request('/api/mushrooms/observation-editor?obs_id='+receipt['observation'],None))['html']
        assert 'value="12.59"' in editor and 'value="test_patch" selected' in editor
        assert web.mushroom_profiles_ui.ui_label('ui.uncertainty_photo_exif') in editor
        assert web.mushroom_profiles_ui.ui_label('ui.observation_source_quality_help') in editor
        assert labels['ui.obs_gis_recover'][lang] in editor
        assert labels['ui.capture_copy'][lang] == label('ui.capture_copy')
        print('Micro-area, GPS accuracy, manual GIS review and editor OK')
        assert row['observer']['name']=='Mar' and row['metadata']['created_by']=='tester'
        assert web.eligible_model_species_ids([row])==[]
        media = row['media'][0]
        assert media['exif_preserved']
        with Image.open(web.observation_media_file_path(media['path'])) as stored:
            assert stored.info['exif'] == exif.tobytes()
            assert float(stored.getexif().get_ifd(34853)[6])==532
        modal = web.mushroom_profiles_ui.render_observation_photo_modal(row,media,0)
        assert 'GPS GPSAltitude' in modal and 'Camera' in modal and label('ui.capture_copy') in modal
        print('Saved JPEG EXIF, GPS, altitude and viewer OK')
        result = overlay.response('detail',dict(id=receipt['observation']))
        assert result['observation']['pending_validation'] and result['observation']['has_photo']
        preview = overlay.photo(dict(id=receipt['observation'],revision=result['revision']))
        assert preview[:2]==b'\xff\xd8' and b'Exif' not in preview
        assert not store.validate_current()[0]
        os.environ['RAINMAPPER_ADMIN_INGRESS_ONLY'] = 'true'
        request('/users',None,404)
        request('/api/mushrooms/known-sites-map',None,404)
        request('/api/mushrooms/observation-editor?obs_id='+receipt['observation'],None,404)
        headers['X-Remote-User-Id'] = 'pretend'
        request('/users',None,404)
        trusted_ip = web.HOME_ASSISTANT_INGRESS_PROXY_IP
        web.HOME_ASSISTANT_INGRESS_PROXY_IP = '127.0.0.1'
        users_page = request('/users',None).decode()
        for key in ('title','create','save','security','search','devices','confirm_save'):
            assert labels['ui.users_'+key][lang].format(username='tester') in users_page, (key,lang)
        assert '{user_label(' not in users_page and 'missing label: ui.users_' not in users_page
        print('Ingress and localized user administration OK')
        request('/api/mushrooms/known-sites-map',None)
        web.HOME_ASSISTANT_INGRESS_PROXY_IP = trusted_ip
        del headers['X-Remote-User-Id']
        prefix = capture.PREFIX.removesuffix('capture/')
        obs = prefix + 'observations/'
        def get(path):
            return json.loads(request(path,None))
        def grant(**flags):
            web.update_user('other','Mar','','free','true','1','','','',**flags)
        original = headers.copy()
        capabilities = get(prefix+'capabilities')
        assert capabilities[capture.RECORD] and not capabilities[overlay.PERMISSION]
        assert not capabilities['can_use_known_sites_map']
        detail = obs+'detail?id='+receipt['observation']
        photo = obs+'photo?id='+receipt['observation']+'&revision='+result['revision']
        points = obs+'points?species_id='+data['species']
        assert get(obs+'species')['species'][0]['count']==1
        assert get(points)['points'][0][0]==receipt['observation']
        assert request(photo,None)==preview
        for lang in ('es','ca','en'):
            own = get(detail+'&lang='+lang)['observation']
            assert own['coordinates']==[1.5,42.2] and own['pending_validation']
            assert not {'area','microarea','micro_area_id','owner','habitat'}.intersection(own)
        request(prefix+'known-sites',None,403)
        web.create_user('other','Mar','',password,'free','true','1',can_record_observations='true')
        headers.clear()
        login = request('/auth/login',json.dumps(dict(username='other',password=password)).encode())
        headers.update({'Authorization':'Bearer '+login['session_token'],'X-Rainmapper-Device':login['device_id']})
        assert get(obs+'species?username=tester')['species']==[]
        for path in (points,detail,photo):
            request(path+'&owner=tester',None,404)
        grant(can_use_observations_map='true')
        assert get(points)['points'][0][0]==receipt['observation']
        assert 'area' not in get(detail+'&include_sites=true')['observation']
        assert request(photo,None)==preview
        request(prefix+'known-sites',None,403)
        grant(can_use_known_sites_map='true')
        assert get(detail)['observation']['microarea']=='Micro'
        assert get(prefix+'known-sites')['features']
        grant(can_use_observations_map='false',can_record_observations='false')
        assert get(prefix+'known-sites')['features']
        request(obs+'species',None,403)
        grant(can_use_known_sites_map='false')
        request(prefix+'known-sites',None,403)
        print('Own observations, same display name, counts, coordinates, photos, site isolation and revocation OK')
        headers.clear()
        headers.update(original)
        web.update_user('tester','Mar','','free','true','1','','','',can_record_observations='false')
        request(capture.PREFIX+'save',body,403)
        from urllib.parse import urlencode
        from unittest.mock import patch
        headers.clear()
        headers.update({'Content-Type':'application/x-www-form-urlencoded','X-Rainmapper-Async':'1'})
        target = '/mushrooms/profiles?section=observations'
        request(target,b'profile_action=assign_observation_site',404)
        web.HOME_ASSISTANT_INGRESS_PROXY_IP = '127.0.0.1'
        headers['X-Remote-User-Id'] = 'test'
        geometry = sites['micro_areas'][0]['geometry']
        fields = dict(profile_action='assign_observation_site',observation_id=receipt['observation'],
                      new_site_kind='micro_area',new_site_area_id='area',new_site_name='Barranc',
                      new_site_geometry_json=json.dumps(geometry))
        def assign(want=200,**changes):
            return request(target,urlencode(fields | changes).encode(),want)
        with patch.object(web,'refresh_micro_area_dem_altitude') as dem, \
                patch.object(web,'refresh_micro_area_soilgrids_context') as soil:
            assert not assign(422,new_site_kind='',new_site_name='',micro_area_id='')['ok']
            area = assign(new_site_kind='area',new_site_name='Second')
            assert area['area_id']=='second' and area['observation_id']==receipt['observation']
            assert assign(new_site_kind='edit_area',new_site_area_id='second',new_site_name='')['area_id']=='second'
            assert not assign(422,new_site_name=' ')['ok']
            assert not assign(422,new_site_geometry_json='{')['ok']
            saved = assign()
            assert saved['ok'] and saved['observation_id']==receipt['observation']
            assert saved['micro_area_id']=='area_barranc'
            assert assign()==saved
            other = json.dumps(dict(type='Polygon',coordinates=[[[1,42],[2,42],[2,44],[1,44],[1,42]]]))
            assert assign(422,new_site_geometry_json=other)['site_conflict']
            dem.assert_called_once()
            soil.assert_called_once()
            with patch.object(type(store),'replace',side_effect=OSError('write failed')):
                assert not assign(422,new_site_name='Rollback')['ok']
            assert len(web.mushroom_known_sites.load_payload()['micro_areas'])==2
            assert store.load('observations')['observations'][0]['micro_area_id']=='area_barranc'
            edited = assign(new_site_kind='edit_micro_area',edit_site_id='area_barranc',
                            new_site_name='',new_site_geometry_json=other)
            assert edited['micro_area_id']=='area_barranc'
            assert web.mushroom_known_sites.load_payload()['micro_areas'][-1]['geometry']==json.loads(other)
            assert assign(new_site_kind='',new_site_name='',micro_area_id='test_patch')['micro_area_id']=='test_patch'
            assert assign(422,new_site_geometry_json=other)['site_conflict']
            assert store.load('observations')['observations'][0]['micro_area_id']=='test_patch'
        for key in ('site_hide','site_confirmed','site_processing','site_unknown','site_conflict'):
            assert labels['ui.observation_map_'+key][os.environ['RAINMAPPER_MUSHROOM_UI_LANGUAGE']] in web.mushroom_profiles_ui.observation_map_workspace_assets()
        print('Site assignment, replay, conflict, rollback and progress labels OK')
        server.shutdown()
        print('HTTP, media, author, pending status, validation, replay, revocation OK')


if __name__ == '__main__':
    if sys.argv[0] == '-':
        verify()
    else:
        run()
