"""Run an isolated loopback HTTP check inside a freshly built Rainmapper HA image."""
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = [
    "web_server.py", "mushroom_prediction_map_ui.py", "mushroom_profiles_ui.py",
    "mushroom_gbif_ui.py", "mushroom-data/mushroom_labels.json",
    "rainmapper_core/mushroom_map_known_sites.py", "rainmapper_core/mushroom_read_geometry.py",
    "rainmapper_core/mushroom_capture.py", "rainmapper_core/mushroom_map_observations.py",
    "rainmapper_core/viewers/leaflet-viewer/index.html",
    "rainmapper_core/viewers/maplibre-viewer/index.html",
    "rainmapper_core/viewers/maplibre-viewer/app.js",
    *["rainmapper_core/viewers/prediction-map/" + name for name in (
        "capture.js", "capture.css", "capture-worker.js", "capture-queue.js", "capture-photo.js",
        "capture-offline.html", "prediction-bootstrap.js", "observations-mode.js")],
]


def run():
    digests = [hashlib.sha256((ROOT / ("" if "/" in name else "rainmapper-app/app") / name).read_bytes()).hexdigest()
               for name in FILES]
    subprocess.run(["docker","run","--rm","--pull","never","--network","none","--read-only",
                    "--tmpfs","/tmp:rw,noexec,nosuid,size=32m","-i","--entrypoint","python",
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
    print(len(FILES),'matching files',os.environ['RAINMAPPER_APP_VERSION'])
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
    assert 'Registrar observaciones propias' in web.render_user_card('tester',web.read_users()['tester'],[])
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
        print('Micro-area, GPS accuracy, manual GIS review and editor OK')
        assert row['observer']['name']=='Mar' and row['metadata']['created_by']=='tester'
        assert web.eligible_model_species_ids([row])==[]
        media = row['media'][0]
        assert media['exif_preserved']
        with Image.open(web.observation_media_file_path(media['path'])) as stored:
            assert stored.info['exif'] == exif.tobytes()
            assert float(stored.getexif().get_ifd(34853)[6])==532
        modal = web.mushroom_profiles_ui.render_observation_photo_modal(row,media,0)
        assert 'GPS GPSAltitude' in modal and 'Camera' in modal and 'Copia del mapa' in modal
        print('Saved JPEG EXIF, GPS, altitude and viewer OK')
        result = overlay.response('detail',dict(id=receipt['observation']))
        assert result['observation']['pending_validation'] and result['observation']['has_photo']
        preview = overlay.photo(dict(id=receipt['observation'],revision=result['revision']))
        assert preview[:2]==b'\xff\xd8' and b'Exif' not in preview
        assert not store.validate_current()[0]
        web.update_user('tester','Mar','','free','true','1','','','',can_record_observations='false')
        request(capture.PREFIX+'save',body,403)
        server.shutdown()
        print('HTTP, media, author, pending status, validation, replay, revocation OK')


if __name__ == '__main__':
    if sys.argv[0] == '-':
        verify()
    else:
        run()
