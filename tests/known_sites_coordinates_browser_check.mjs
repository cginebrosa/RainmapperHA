// Read-only checks against rebuilt HA local. Never save or edit site data.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {spawn} from 'node:child_process';

const jobs=path.resolve('tmp/jobs');
await fs.mkdir(jobs,{recursive:true});
const temp=await fs.mkdtemp(path.join(jobs,'sites-coordinates-browser-'));
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let chrome,ws,serial=0;
const pending=new Map(),errors=[],networkPhoton=[];
const send=(method,params={})=>new Promise((resolve,reject)=>{
  const id=++serial;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));
});
async function evaluate(expression){
  const result=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
  if(result.exceptionDetails)throw Error(JSON.stringify(result.exceptionDetails));
  return result.result.value;
}
async function until(expression){
  const start=Date.now();
  while(Date.now()-start<30000){if(await evaluate(expression))return;await pause(100);}
  throw Error('Timeout: '+expression);
}
async function search(query){
  await evaluate(`(()=>{
    if(document.getElementById('site-search-panel').hidden)document.getElementById('site-search-toggle').click();
    document.getElementById('site-search-input').value=${JSON.stringify(query)};
    document.getElementById('site-search-form').requestSubmit();
  })()`);
}
try{
  const profile=path.join(temp,'chrome');
  chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
    '--headless','--no-first-run','--disable-background-networking',
    '--use-angle=swiftshader','--enable-unsafe-swiftshader','--remote-debugging-port=0',
    '--user-data-dir='+profile,'about:blank',
  ],{stdio:'ignore'});
  let debug;
  for(let i=0;i<100;i++){
    try{debug=(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}
    catch{await pause(100);}
  }
  assert.ok(debug,'Chrome remote debugging started');
  const pages=await(await fetch(`http://127.0.0.1:${debug}/json/list`)).json();
  ws=new WebSocket(pages.find(page=>page.type==='page').webSocketDebuggerUrl);
  await new Promise(resolve=>ws.addEventListener('open',resolve,{once:true}));
  ws.addEventListener('message',event=>{
    const message=JSON.parse(event.data);
    if(message.id){const p=pending.get(message.id);pending.delete(message.id);message.error?p.reject(message.error):p.resolve(message.result);}
    else if(message.method==='Runtime.exceptionThrown')errors.push(message.params.exceptionDetails);
    else if(message.method==='Network.requestWillBeSent'&&message.params.request.url.startsWith('https://photon.'))networkPhoton.push(message.params.request.url);
  });
  await send('Runtime.enable');await send('Page.enable');await send('Network.enable');
  await send('Page.addScriptToEvaluateOnNewDocument',{source:`
    Object.defineProperty(navigator,'language',{get:()=> 'es-ES'});
    let lib;Object.defineProperty(window,'maplibregl',{configurable:true,get:()=>lib,set:v=>{
      lib=v;const Original=v.Map;v.Map=new Proxy(Original,{construct(T,args){const m=new T(...args);window.__map=m;return m;}});
    }});
    window.photonCalls=0;window.allowPhotonFixture=false;const realFetch=window.fetch;
    window.fetch=(url,options)=>{
      if(String(url).startsWith('https://photon.')){
        photonCalls++;
        if(!allowPhotonFixture)return Promise.reject(Error('Photon unavailable during coordinate checks'));
        return Promise.resolve(new Response(JSON.stringify({features:[{geometry:{type:'Point',coordinates:[2.82,41.98]},properties:{name:'Girona fixture'}}]})));
      }
      return realFetch(url,options);
    };
  `});
  await send('Emulation.setDeviceMetricsOverride',{width:1400,height:950,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:'http://127.0.0.1:8101/mushrooms/known-sites'});
  await until("!!window.__map?.getSource('sites')");
  const before=await evaluate("JSON.stringify(__map.getSource('sites')._data)");
  for(const [query,lat,lon] of [
    ['42.15, 1.44',42.15,1.44],['42.15 1.44',42.15,1.44],['42,15; 1,44',42.15,1.44],
    [`41°23'21.2"N 1°15'37.8"E`,41.38922222222222,1.2605],
    [`41°23′21.2″S 1°15′37.8″W`,-41.38922222222222,-1.2605],
    [`1º15’37,8”O 41º23’21,2”N`,41.38922222222222,-1.2605],
  ]){
    await search(query);await until("document.getElementById('site-search-panel').hidden&&!__map.isMoving()");
    const center=await evaluate('({lat:__map.getCenter().lat,lon:__map.getCenter().lng})');
    assert.ok(Math.abs(center.lat-lat)<1e-7&&Math.abs(center.lon-lon)<1e-7,query);
    assert.equal(await evaluate("document.querySelectorAll('.sites-place-marker').length"),1);
    assert.equal(await evaluate('photonCalls'),0);
  }
  for(const query of ['91, 1.44',`41°60'0"N 1°0'0"E`,`41°23'21.2"N`]){
    const center=await evaluate('__map.getCenter().toArray()');await search(query);
    assert.ok(await evaluate("!document.getElementById('site-search-panel').hidden&&!!document.getElementById('site-search-status').textContent"));
    assert.deepEqual(await evaluate('__map.getCenter().toArray()'),center);
    assert.equal(await evaluate('photonCalls'),0);
  }
  await evaluate('window.allowPhotonFixture=true');await search('Girona');
  await until("!!document.querySelector('#site-search-results button')");
  await evaluate("document.querySelector('#site-search-results button').click()");
  await until("document.getElementById('site-search-panel').hidden&&!__map.isMoving()");
  assert.equal(await evaluate('photonCalls'),1);
  assert.equal(networkPhoton.length,0,'No actual Photon request, including the place fixture');
  assert.equal(await evaluate("JSON.stringify(__map.getSource('sites')._data)"),before,'Site geometries unchanged');
  assert.equal(errors.length,0,JSON.stringify(errors));
  console.log('PASS rebuilt HA local: decimal and DMS centering, one marker, local validation, zero Photon calls for coordinates, place search retained, site geometries unchanged');
}finally{
  ws?.close();
  if(chrome&&chrome.exitCode===null){
    const stopped=new Promise(resolve=>chrome.once('exit',resolve));chrome.kill('SIGTERM');await stopped;
  }
  await fs.rm(temp,{recursive:true,force:true});
}
