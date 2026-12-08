// Read-only checks on rebuilt HA local. Photon and its deadline use a scaled clock.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {spawn} from 'node:child_process';
const labels=JSON.parse(await fs.readFile('mushroom-data/mushroom_labels.json','utf8'));
const translations=JSON.parse(await fs.readFile('rainmapper_core/viewers/maplibre-viewer/translations.json','utf8'));
for(const language of ['en','es','ca'])assert.equal(labels['ui.sites_search_timeout'][language],translations[language].placeSearchTimeout);
for(const language of ['en','es','ca'])assert.equal(labels['ui.sites_search_loading'][language],translations[language].placeSearchLoading);
const messages=Object.values(labels['ui.sites_search_timeout']);
await fs.mkdir('tmp/jobs',{recursive:true});
const temp=await fs.mkdtemp(path.resolve('tmp/jobs/photon-browser-'));
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let chrome,ws,serial=0;const pending=new Map(),errors=[];
const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++serial;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});
async function evaluate(expression){const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true,includeCommandLineAPI:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;}
async function until(expression){const start=Date.now();while(Date.now()-start<30000){if(await evaluate(expression))return;await pause(100);}throw Error('Timeout: '+expression);}
try{
  const profile=path.join(temp,'chrome');
  chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless','--no-first-run','--disable-background-networking','--use-angle=swiftshader','--enable-unsafe-swiftshader','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore'});
  let debug;for(let i=0;i<100;i++){try{debug=(await fs.readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await pause(100);}}
  assert.ok(debug,'Chrome remote debugging started');
  const pages=await(await fetch(`http://127.0.0.1:${debug}/json/list`)).json();ws=new WebSocket(pages.find(p=>p.type==='page').webSocketDebuggerUrl);await new Promise(r=>ws.addEventListener('open',r,{once:true}));
  ws.addEventListener('message',e=>{const m=JSON.parse(e.data);if(m.id){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result);}else if(m.method==='Runtime.exceptionThrown')errors.push(m.params.exceptionDetails);});
  await send('Runtime.enable');await send('Page.enable');
  await send('Page.addScriptToEvaluateOnNewDocument',{source:`
    Object.defineProperty(navigator,'language',{get:()=> 'es-ES'});
    let lib;Object.defineProperty(window,'maplibregl',{configurable:true,get:()=>lib,set:v=>{
      lib=v;const Original=v.Map;v.Map=new Proxy(Original,{construct(T,args){const m=new T(...args);window.__map=m;return m;}});
    }});
    const nativeTimeout=window.setTimeout,nativeInterval=window.setInterval,nativeClearInterval=window.clearInterval,realFetch=window.fetch;
    window.searchProgressTimers=new Set();
    window.setInterval=(callback,delay,...args)=>{
      const id=nativeInterval(callback,delay,...args);
      if(window.photonTest&&delay===1000)searchProgressTimers.add(id);
      return id;
    };
    window.clearInterval=id=>{searchProgressTimers.delete(id);nativeClearInterval(id);};
    window.setTimeout=(callback,delay,...args)=>{
      if(window.photonTest&&[20000,60000].includes(delay)){photonTest.timers.push(delay);return nativeTimeout(callback,photonTest.mode==='progress'?delay:delay/100,...args);}
      return nativeTimeout(callback,delay,...args);
    };
    window.fetch=(url,options)=>{
      if(!String(url).startsWith('https://photon.'))return realFetch(url,options);
      const state=window.photonTest;state.calls++;
      if(state.mode==='error')return Promise.reject(new TypeError('Fixture network failure'));
      return new Promise((resolve,reject)=>{
        options.signal.addEventListener('abort',()=>{state.aborted=true;reject(new DOMException('Aborted','AbortError'));},{once:true});
        if(state.mode==='late')nativeTimeout(()=>resolve(new Response(JSON.stringify({features:[{geometry:{type:'Point',coordinates:[2.82,41.98]},properties:{name:'Late Photon fixture'}}]}))),300);
      });
    };
  `});
  for(const [name,url,prefix] of [['setales','/mushrooms/known-sites','site'],['lluvias','/protected/maplibre/index.html','place']]){
    await send('Page.navigate',{url:'http://127.0.0.1:8101'+url});
    await until(`(()=>{const form=document.getElementById('${prefix}-search-form');return !!form&&(typeof form.onsubmit==='function'||(getEventListeners(form).submit||[]).length>0);})()`);
    for(const mode of ['late','timeout','error']){
      await pause(1100); // Keep the normal one-second request spacing independent of the test clock.
      await evaluate(`(()=>{
        window.photonTest={mode:${JSON.stringify(mode)},timers:[],calls:0,aborted:false};
        if(document.getElementById('${prefix}-search-panel').hidden)document.getElementById('${prefix}-search-toggle').click();
        document.getElementById('${prefix}-search-input').value='fixture '+${JSON.stringify(mode)};
        document.getElementById('${prefix}-search-form').requestSubmit();
      })()`);
      await until(`photonTest.calls===1&&!document.querySelector('#${prefix}-search-form button').disabled`);
      const result=await evaluate(`({status:document.getElementById('${prefix}-search-status').textContent,rows:document.querySelectorAll('#${prefix}-search-results button').length,...photonTest})`);
      assert.deepEqual(result.timers,[60000],name+' must allow one minute');
      assert.equal(await evaluate('searchProgressTimers.size'),0,name+' stops the elapsed counter after '+mode);
      if(mode==='late'){
        assert.equal(result.rows,1,name+' accepts a response after 30 simulated seconds');
        assert.equal(result.aborted,false);
      }else if(mode==='timeout'){
        assert.equal(result.aborted,true);
        assert.ok(messages.includes(result.status),name+': '+result.status);
      }else{
        assert.equal(result.aborted,false);
        assert.ok(result.status&&!messages.includes(result.status),name+' keeps network errors distinct from timeout');
      }
      console.log(JSON.stringify({map:name,scenario:mode,...result}));
      await evaluate('window.photonTest=null');
    }
    await pause(1100);
    const loading=translations.es.placeSearchLoading;
    const statusExpression=`document.getElementById('${prefix}-search-status').textContent`;
    await evaluate(`(()=>{
      window.photonTest={mode:'progress',timers:[],calls:0,aborted:false};
      document.getElementById('${prefix}-search-input').value='fixture progress';
      document.getElementById('${prefix}-search-form').requestSubmit();
    })()`);
    assert.equal(await evaluate(statusExpression),loading+' (0 s)',name+' starts at zero');
    await until(`${statusExpression}===${JSON.stringify(loading+' (1 s)')}`);
    assert.equal(await evaluate('searchProgressTimers.size'),1);
    await evaluate(`(()=>{
      window.previousPhotonTest=photonTest;
      window.photonTest={mode:'progress',timers:[],calls:0,aborted:false};
      document.getElementById('${prefix}-search-input').value='fixture replacement';
      document.getElementById('${prefix}-search-form').requestSubmit();
    })()`);
    assert.equal(await evaluate(statusExpression),loading+' (0 s)',name+' restarts from zero');
    assert.equal(await evaluate('previousPhotonTest.aborted'),true,name+' cancels the previous search');
    assert.equal(await evaluate('searchProgressTimers.size'),1,name+' retains only the new timer');
    await until('photonTest.calls===1');
    await evaluate(`document.getElementById('${prefix}-search-toggle').click()`);
    await until(`!document.querySelector('#${prefix}-search-form button').disabled`);
    assert.equal(await evaluate('photonTest.aborted'),true);
    assert.equal(await evaluate('searchProgressTimers.size'),0,name+' stops on close');
    const closedStatus=await evaluate(statusExpression);
    await pause(1100);
    assert.equal(await evaluate(statusExpression),closedStatus,name+' does not overwrite status after cancellation');
    await evaluate(`(()=>{
      window.photonTest={mode:'progress',timers:[],calls:0,aborted:false};
      document.getElementById('${prefix}-search-toggle').click();
      document.getElementById('${prefix}-search-input').value='fixture late';
      document.getElementById('${prefix}-search-form').requestSubmit();
    })()`);
    await until(`!document.querySelector('#${prefix}-search-form button').disabled`);
    assert.equal(await evaluate('photonTest.calls'),0,name+' cached query makes no network request');
    assert.equal(await evaluate('searchProgressTimers.size'),0,name+' cached query leaves no counter');
    assert.equal(await evaluate(`document.querySelectorAll('#${prefix}-search-results button').length`),1);
    console.log(JSON.stringify({map:name,elapsedCounter:'0 → 1 s (real clock)',restart:'0 s',cancel:'stopped',cache:'no fetch or timer'}));
    for(const [query,lat,lon] of [
      ['42.15, 1.44',42.15,1.44],['42,15; 1,44',42.15,1.44],
      [`41°24'58.8"N 1°17'42.1"E`,41.416333333333334,1.2950277777777779],
      [`41°24′58.8″S 1°17′42.1″W`,-41.416333333333334,-1.2950277777777779],
    ]){
      await evaluate(`(()=>{
        if(document.getElementById('${prefix}-search-panel').hidden)document.getElementById('${prefix}-search-toggle').click();
        document.getElementById('${prefix}-search-input').value=${JSON.stringify(query)};
        document.getElementById('${prefix}-search-form').requestSubmit();
      })()`);
      await until(`document.getElementById('${prefix}-search-panel').hidden&&!__map.isMoving()`);
      const center=await evaluate('__map.getCenter().toArray()');
      assert.ok(Math.abs(center[0]-lon)<1e-7&&Math.abs(center[1]-lat)<1e-7,name+': '+query);
      assert.equal(await evaluate(`document.querySelectorAll('${prefix==='site'?'.sites-place-marker':'.map-place-marker'}').length`),1);
      assert.equal(await evaluate('photonTest.calls'),0,name+' coordinates never reach Photon');
      assert.equal(await evaluate('searchProgressTimers.size'),0,name+' coordinates have no waiting counter');
    }
    const center=await evaluate('__map.getCenter().toArray()');
    for(const query of ['91, 1.44',`41°60'0"N 1°0'0"E`]){
      await evaluate(`(()=>{
        if(document.getElementById('${prefix}-search-panel').hidden)document.getElementById('${prefix}-search-toggle').click();
        document.getElementById('${prefix}-search-input').value=${JSON.stringify(query)};
        document.getElementById('${prefix}-search-form').requestSubmit();
      })()`);
      assert.equal(await evaluate(statusExpression),labels['ui.sites_coordinates_invalid'].es);
      assert.deepEqual(await evaluate('__map.getCenter().toArray()'),center);
      assert.equal(await evaluate('photonTest.calls'),0);
      assert.equal(await evaluate('searchProgressTimers.size'),0);
    }
    console.log(JSON.stringify({map:name,coordinates:'4 decimal/DMS centering cases, 2 invalid inputs, zero Photon calls'}));
    await evaluate('window.photonTest=null');
  }
  assert.equal(errors.length,0,JSON.stringify(errors));
  console.log('PASS both rebuilt local maps: late response, 60-second deadline and errors (scaled clock); elapsed counter, restart, cancellation and cache (real clock); no live Photon calls');
}finally{
  ws?.close();
  if(chrome&&chrome.exitCode===null){const stopped=new Promise(r=>chrome.once('exit',r));chrome.kill('SIGTERM');await stopped;}
  await fs.rm(temp,{recursive:true,force:true});
}
