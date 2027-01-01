import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {execFileSync} from 'node:child_process';

function photoWithLocation() {
  return execFileSync('.venv/bin/python',['-c',`
from PIL import Image, TiffImagePlugin
from sys import stdout
info = Image.Exif()
info[34853] = {1:'N',2:tuple(TiffImagePlugin.IFDRational(i) for i in [42,15,0]),
               3:'W',4:tuple(TiffImagePlugin.IFDRational(i) for i in [1,30,0])}
info[306] = '2024:09:10 12:00:00'
Image.new('RGB',(16,12)).save(stdout.buffer,'JPEG',exif=info)
`]).toString('base64');
}

export async function checkCapture({send,evaluate,until,origin,captures,profile,disconnect}) {
  const url = origin + '/protected/maplibre/index.html';
  const click = selector => evaluate(`document.querySelector('${selector}').click()`);
  const field = name => click('#field-' + name);
  const offline = value => send('Network.emulateNetworkConditions', {offline:value,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await send('Browser.grantPermissions',{origin,permissions:['geolocation']});
  await send('Emulation.setGeolocationOverride',{latitude:42,longitude:1.55,accuracy:7});
  await send('Page.navigate',{url});
  await until("!!document.querySelector('#capture-launch')");
  await click('#capture-launch');
  await until("document.querySelector('#field-point').textContent.includes('±7') && document.querySelectorAll('#field-levels button').length===7");
  const choose = async () => {
    await evaluate("var inputField=document.querySelector('#field-species');inputField.value='niscalo';inputField.dispatchEvent(new Event('input'))");
    await click('#field-options button');
    await click('#field-levels button[data-level="3"]');
  };
  await choose();
  assert.ok(await evaluate("document.querySelector('dialog[open]').scrollWidth<=390"));
  await fs.writeFile(profile+'/capture.png',Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate(`new Promise(resolve => document.createElement('canvas').toBlob(blob=>{
    const transfer = new DataTransfer();
    transfer.items.add(new File([blob],'test.jpg',{type:'image/jpeg'}));
    const file = document.querySelector('#field-file');
    file.files=transfer.files; file.dispatchEvent(new Event('change')); resolve();
  },'image/jpeg'))`);
  await until("document.querySelector('#field-meta').textContent.includes('sin GPS')");
  assert.equal(await evaluate("document.querySelector('#field-save').textContent"),'Guardar borrador');
  await field('map');
  await click('#field-picker button:last-child');
  await field('save');
  await until("document.querySelector('#field-notice').textContent.includes('conserva')");
  await field('pending'); await field('sync');
  await until("document.querySelector('#field-rows').textContent.includes('Todo enviado')");
  assert.equal(captures.length,2);
  assert.deepEqual(captures[0].raw,captures[1].raw);
  assert.equal(captures[0].data.source,'manual_decimal');
  assert.equal(captures[0].data.photo,true);
  await field('back'); await field('another');
  assert.equal(await evaluate("document.querySelector('#field-species').value"),'');
  assert.ok(await evaluate("!document.querySelector('#field-levels [aria-pressed=true]') && document.querySelector('#field-preview').hidden"));
  await until("!!navigator.serviceWorker.controller");
  disconnect(true);
  await offline(true);
  await choose(); await field('save');
  await until("document.querySelector('#field-result').textContent.includes('Pendiente de envío')");
  await send("Page.reload");
  await until("document.querySelector('.field-offline #field-pending')?.textContent.includes('1')");
  disconnect(false);
  await offline(false);
  await until("document.querySelector('#field-pending').hidden");
  assert.equal(captures.length,3);
  assert.notEqual(captures[2].data.id,captures[0].data.id);
  for (const key of ['day','lat','lon']) assert.equal(captures[2].data[key],captures[0].data[key]);
  assert.equal(captures[2].data.photo,false);

  await send('Emulation.setGeolocationOverride',{});
  await send('Page.navigate',{url});
  await until("!document.querySelector('.field-offline') && !!document.querySelector('#capture-launch')");
  await click('#capture-launch');
  await until("document.querySelector('#field-point').textContent.includes('Sin GPS')");
  await choose();
  await field('save');
  await until("document.querySelector('#field-result').textContent.includes('Borrador')");
  await field('pending');
  await until("!!document.querySelector('#field-rows button')");
  await click('#field-rows button');
  await evaluate(`(()=>{
    const transfer = new DataTransfer();
    transfer.items.add(new File([Uint8Array.from(atob('${photoWithLocation()}'),x=>x.charCodeAt(0))],'field.jpg',{type:'image/jpeg'}));
    const input = document.querySelector('#field-file');
    input.files=transfer.files; input.dispatchEvent(new Event('change'));
  })()`);
  await until("!document.querySelector('#field-exif').hidden");
  await field('exif');
  assert.equal(await evaluate("document.querySelector('#field-day').value"),'2024-09-10');
  await evaluate("navigator.storage.estimate=async()=>({quota:50,usage:49});void 0");
  await field('save');
  await until("document.querySelector('#field-notice').textContent.includes('espacio')");
  assert.equal(captures.length,3);
  await evaluate("delete navigator.storage.estimate");
  await field('save');
  await until("document.querySelector('#field-result').textContent.includes('Recibida')");
  assert.equal(captures.length,4);
  const {data,raw} = captures[3];
  assert.deepEqual([data.lat,data.lon,data.day,data.dateSource,data.source],[42.25,-1.5,'2024-09-10','photo_exif','photo_exif']);
  assert.ok(!raw.includes('Exif'));
  await until("document.querySelector('#field-pending').hidden");
  await evaluate("localStorage.removeItem('rainmapperMaplibreAuth');dispatchEvent(new Event('storage'))");
  assert.ok(await evaluate("!document.querySelector('#capture-launch')"));
}
