// Browser checks on rebuilt HA local; all mutations are blocked. GIS/Photon fixtures plus one real GIS read.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {spawn} from 'node:child_process';
await fs.mkdir('tmp/jobs',{recursive:true});
const temp=await fs.mkdtemp(path.resolve('tmp/jobs/observation-browser-'));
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
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await send('Page.addScriptToEvaluateOnNewDocument',{source:`
    const nativeFetch=window.fetch,nativeTimeout=window.setTimeout;
    window.setTimeout=(callback,delay,...args)=>nativeTimeout(callback,delay===60000&&fixture.photonMode==='timeout'?600:delay,...args);
    window.fixture={calls:[],pending:[],active:0,maxActive:0,photon:0,posts:0};
    window.fetch=(url,options={})=>{
      if(fixture.geometryMode&&String(url).includes('/known-site-detail'))return Promise.resolve(new Response(JSON.stringify({editor_html:'<form><input name="name" value="Existing site"><input name="notes" value="Keep these notes"><input name="micro_area_id" value="fixture_created"><input name="geometry_json" value=""></form>'})));
      if(fixture.geometryMode&&String(url).endsWith('/mushrooms/known-sites')&&options.method==='POST'){
        fixture.siteWrites.push(Object.fromEntries(options.body));return Promise.resolve(new Response(JSON.stringify({ok:true,redirect:'?kind=micro_area&id=fixture_created'})));
      }
      if(fixture.geometryMode&&String(url).includes('/known-sites-map'))return Promise.resolve(new Response(JSON.stringify({known_sites:[...fixture.sites,{kind:'micro_area',id:'fixture_created',name:'New fixture',geometry:fixture.geometry}]})));
      if(options.method&&options.method.toUpperCase()!=='GET'){fixture.posts++;return Promise.reject(Error('Browser check blocks mutations'));}
      if(String(url).includes('photon.')){
        fixture.photon++;
        if(['timeout','hold'].includes(fixture.photonMode))return new Promise((resolve,reject)=>options.signal.addEventListener('abort',()=>{fixture.aborted=true;reject(new DOMException('Aborted','AbortError'));},{once:true}));
        return Promise.resolve(new Response(JSON.stringify({features:[{geometry:{type:'Point',coordinates:[2.01,42.01]},properties:{name:'Search fixture'}}]})));
      }
      if(!String(url).includes('/observation-gis-preview')||fixture.realGIS)return nativeFetch(url,options);
      fixture.calls.push(String(url));fixture.active++;fixture.maxActive=Math.max(fixture.maxActive,fixture.active);
      return new Promise((resolve,reject)=>{
        let done=false;const finish=()=>{if(done)return false;done=true;fixture.active--;return true;};
        options.signal?.addEventListener('abort',()=>{if(finish())reject(new DOMException('Aborted','AbortError'));},{once:true});
        fixture.pending.push((ok=true)=>{if(!finish())return;const u=new URL(url),lat=Number(u.searchParams.get('location_lat')),lon=Number(u.searchParams.get('location_lon'));
          resolve(new Response(JSON.stringify({ok,report:{version:1,location:{lat,lon},values:{host_ids:[fixture.host]},sources:{host_ids:['mfe25']},altitude_m:925,altitude_source:'dem_5m',gaps:[],recovered_at:'2026-12-09'}}),{status:ok?200:503}));
        });
      });
    };
    document.addEventListener('submit',e=>{if(!e.target.matches('.observation-coordinate-form,.observation-site-assignment,.observation-search-panel')){fixture.posts++;e.preventDefault();}},true);
  `});
  await send('Page.navigate',{url:'http://127.0.0.1:8101/mushrooms/profiles?section=observations'});
  await until("!!document.getElementById('observation-map-draft')");
  const editHash=await evaluate(`document.querySelector('a[href^="#edit-observation-"]').getAttribute('href')`);
  await evaluate(`location.hash=${JSON.stringify(editHash)}`);
  await until(`!!document.querySelector(${JSON.stringify(editHash+' .observation-form')})`);
  await evaluate(`(()=>{
    window.draft=document.querySelector(${JSON.stringify(editHash+' .observation-form')});
    window.modal=document.getElementById('observation-map-draft');
    const options=[...draft.elements.micro_area_id.options].filter(o=>o.value);fixture.ids=options.slice(0,2).map(o=>o.value);fixture.host=draft.querySelector('[name=observed_host_ids]').value;
    const polygon=(x,y,size)=>({type:'Polygon',coordinates:[[[x,y],[x+size,y],[x+size,y+size],[x,y+size],[x,y]]]});
    document.getElementById('observation-known-sites-data').textContent=JSON.stringify([
      {kind:'micro_area',id:fixture.ids[0],name:'Microarea fixture A',geometry:polygon(2,42,.02)},
      {kind:'micro_area',id:fixture.ids[1],name:'Microarea fixture B',geometry:polygon(2.009,42.009,.003)}]);
    draft.elements.location_lat.value='41.8';draft.elements.location_lon.value='1.8';
    draft.querySelector('[name=observed_host_ids]').checked=true;
    fixture.original=Object.fromEntries(new FormData(draft));
    draft.querySelector('[data-observation-draft-map]').click();
  })()`);
  await until("!!modal.querySelector('[data-coordinate-form]').rainmapperSelectCoordinate");
  const geometry=await evaluate(`(()=>{const card=modal.querySelector('.observation-map-workspace').getBoundingClientRect(),map=modal.querySelector('.observation-site-map').getBoundingClientRect();return {width:card.width,height:card.height,mapHeight:map.height,windowWidth:innerWidth,windowHeight:innerHeight};})()`);
  assert.ok(geometry.width>1368&&geometry.height>960&&geometry.mapHeight>700,JSON.stringify(geometry));
  await evaluate(`(()=>{window.coordinate=modal.querySelector('[data-coordinate-form]');modal.querySelector('[data-coordinate-start]').click();coordinate.rainmapperSelectCoordinate({lat:42.001,lng:2.001});})()`);
  await until('fixture.pending.length===1');
  assert.equal(await evaluate('draft.elements.location_lat.value'),'41.8','point selection has not changed the draft yet');
  await evaluate('fixture.pending.shift()()');
  await until("!modal.querySelector('[data-coordinate-confirm]').disabled");
  await evaluate("modal.querySelector('[data-coordinate-confirm]').click()");
  assert.equal(await evaluate('location.hash'),'#observation-map-draft','confirmation must keep map open');
  const applied=await evaluate(`({lat:draft.elements.location_lat.value,lon:draft.elements.location_lon.value,alt:draft.elements.altitude_m.value,micro:draft.elements.micro_area_id.value,expected:fixture.ids[0],report:JSON.parse(draft.elements.gis_recovery_json.value),manual:draft.querySelector('[name=observed_host_ids]').checked,posts:fixture.posts})`);
  assert.equal(applied.lat,'42.0010000');assert.equal(applied.lon,'2.0010000');assert.equal(applied.alt,'925');assert.equal(applied.micro,applied.expected);assert.equal(applied.report.location.lat,42.001);assert.equal(applied.manual,true);assert.equal(applied.posts,0);
  // Repeated clicks serialize GIS queries and cannot apply an older response.
  await evaluate(`modal.querySelector('[data-coordinate-start]').click();coordinate.rainmapperSelectCoordinate({lat:42.002,lng:2.002})`);
  await until('fixture.pending.length===1');
  await evaluate('coordinate.rainmapperSelectCoordinate({lat:42.01,lng:2.01});fixture.pending.shift()()');
  await until('fixture.pending.length===1');
  assert.equal(await evaluate("modal.querySelector('[data-coordinate-confirm]').disabled"),true);
  await evaluate('fixture.pending.shift()()');
  await until("!!modal.querySelector('.observation-point-preview select')");
  assert.equal(await evaluate("modal.querySelector('[data-coordinate-confirm]').disabled"),true,'overlap requires an explicit microarea');
  await evaluate(`const select=modal.querySelector('.observation-point-preview select');select.value=fixture.ids[1];select.dispatchEvent(new Event('change'));modal.querySelector('[data-coordinate-confirm]').click()`);
  assert.equal(await evaluate('draft.elements.micro_area_id.value'),await evaluate('fixture.ids[1]'));
  assert.equal(await evaluate('JSON.parse(draft.elements.gis_recovery_json.value).location.lat'),42.01);
  assert.equal(await evaluate('fixture.maxActive'),1);
  // Missing containment clears a previously assigned microarea; cancelled GIS changes nothing.
  await evaluate(`modal.querySelector('[data-coordinate-start]').click();coordinate.rainmapperSelectCoordinate({lat:42.03,lng:2.03})`);
  await until('fixture.pending.length===1');await evaluate('fixture.pending.shift()()');
  await until("!modal.querySelector('[data-coordinate-confirm]').disabled");await evaluate("modal.querySelector('[data-coordinate-confirm]').click()");
  assert.equal(await evaluate('draft.elements.micro_area_id.value'),'');
  await evaluate(`modal.querySelector('[data-coordinate-start]').click();coordinate.rainmapperSelectCoordinate({lat:42.004,lng:2.004})`);
  await until('fixture.pending.length===1');await evaluate('fixture.pending.shift()(false)');
  await until("modal.querySelector('.observation-point-preview').textContent.includes(rainmapperObservationMapWorkspace.t('point_failed'))");
  assert.equal(await evaluate("modal.querySelector('[data-coordinate-confirm]').disabled"),true);
  await evaluate("modal.querySelector('[data-coordinate-cancel]').click()");
  assert.equal(await evaluate('draft.elements.location_lat.value'),'42.0300000');
  // Search navigation is independent from assigning a point.
  for(const query of ['42.001, 2.001',`41°24'58.8"N 1°17'42.1"E`]){
    await evaluate(`modal.querySelector('[data-observation-search-toggle]').click();modal.querySelector('.observation-search-panel input').value=${JSON.stringify(query)};modal.querySelector('.observation-search-panel').requestSubmit()`);
    await until("modal.querySelector('.observation-search-panel').hidden");
    assert.equal(await evaluate('fixture.photon'),0);assert.equal(await evaluate('draft.elements.location_lat.value'),'42.0300000');
  }
  await evaluate(`modal.querySelector('[data-observation-search-toggle]').click();modal.querySelector('.observation-search-panel input').value='Dosrius';modal.querySelector('.observation-search-panel').requestSubmit()`);
  await until("modal.querySelector('.observation-search-results button')!==null");assert.equal(await evaluate('fixture.photon'),1);
  await evaluate("modal.querySelector('.observation-search-results button').click()");
  // A slow name search reports elapsed seconds, cancels cleanly and identifies timeout.
  await evaluate(`fixture.photonMode='hold';modal.querySelector('[data-observation-search-toggle]').click();modal.querySelector('.observation-search-panel input').value='slow fixture';modal.querySelector('.observation-search-panel').requestSubmit()`);
  await until("modal.querySelector('.observation-search-status').textContent.includes('(1 s)')");
  await evaluate("modal.querySelector('[data-observation-search-toggle]').click()");
  assert.equal(await evaluate('fixture.aborted'),true);
  await evaluate(`fixture.photonMode='timeout';modal.querySelector('[data-observation-search-toggle]').click();modal.querySelector('.observation-search-panel input').value='timeout fixture';modal.querySelector('.observation-search-panel').requestSubmit()`);
  await until("modal.querySelector('.observation-search-status').textContent===rainmapperObservationMapWorkspace.t('sites_search_timeout')");
  await evaluate("modal.querySelector('[data-observation-search-toggle]').click()");
  await pause(900);
  const evidence=path.resolve('local/evidence/observation-map-20261209');await fs.mkdir(evidence,{recursive:true});
  await fs.writeFile(path.join(evidence,'desktop.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});await pause(400);
  const mobile=await evaluate(`(()=>{const r=modal.querySelector('.observation-site-map').getBoundingClientRect();return {height:r.height,width:r.width,card:modal.querySelector('.observation-map-workspace').getBoundingClientRect().width};})()`);
  assert.ok(mobile.card<=390&&mobile.height>450,JSON.stringify(mobile));
  assert.equal(await evaluate('visualViewport.scale'),1,'mobile viewport must not shrink behind a wide table');
  await fs.writeFile(path.join(evidence,'mobile.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate("modal.querySelector('[data-modal-history-close]').click()");assert.equal(await evaluate('location.hash'),editHash);
  assert.equal(await evaluate('draft.elements.location_lat.value'),'42.0300000');
  // Start truly empty, including selected-microarea and cancellation cases.
  await evaluate(`location.hash='#new-observation';window.newDraft=document.querySelector('#new-observation .observation-form');newDraft.elements.location_lat.value='';newDraft.elements.location_lon.value='';newDraft.elements.micro_area_id.value=fixture.ids[1];newDraft.querySelector('[data-observation-draft-map]').click()`);
  await until("!!modal.querySelector('[data-coordinate-form]').rainmapperSelectCoordinate");
  const empty=await evaluate(`({center:rainmapperObservationMaps.get('observation-map-draft').getCenter().toArray(),markers:modal.querySelectorAll('.observation-default-marker').length,lat:newDraft.elements.location_lat.value,lon:newDraft.elements.location_lon.value,editing:modal.querySelector('.observation-map-workspace').classList.contains('is-coordinate-editing'),pending:fixture.pending.length})`);
  assert.ok(Math.abs(empty.center[0]-2.0105)<1e-6&&Math.abs(empty.center[1]-42.0105)<1e-6,JSON.stringify(empty));assert.equal(empty.markers,0);assert.equal(empty.lat,'');assert.equal(empty.lon,'');assert.equal(empty.editing,true);assert.equal(empty.pending,0);
  await evaluate(`modal.querySelector('[data-observation-search-toggle]').click();modal.querySelector('.observation-search-panel input').value='42.005, 2.005';modal.querySelector('.observation-search-panel').requestSubmit()`);
  await until("modal.querySelector('.observation-search-panel').hidden&&!rainmapperObservationMaps.get('observation-map-draft').isMoving()");
  assert.equal(await evaluate('newDraft.elements.location_lat.value'),'','search navigates without assigning a location');
  assert.equal(await evaluate("modal.querySelector('[data-coordinate-confirm]').disabled"),true);
  await evaluate("modal.querySelector('[data-coordinate-cancel]').click();modal.querySelector('[data-modal-history-close]').click()");
  assert.equal(await evaluate('location.hash'),'#new-observation');assert.equal(await evaluate('newDraft.elements.location_lon.value'),'');
  // An incomplete pair is not interpreted as zero; an explicit 0,0 remains valid.
  for(const [lat,lon,missing] of [['42','','true'],['0','0','false']]){
    await evaluate(`newDraft.elements.location_lat.value=${JSON.stringify(lat)};newDraft.elements.location_lon.value=${JSON.stringify(lon)};newDraft.querySelector('[data-observation-draft-map]').click()`);
    await until("!!modal.querySelector('[data-coordinate-form]').rainmapperSelectCoordinate");
    assert.equal(await evaluate("JSON.parse(modal.querySelector('.observation-site-map-data').textContent).location_missing"),missing==='true');
    assert.equal(await evaluate("modal.querySelectorAll('.observation-default-marker').length"),missing==='true'?0:1);
    await evaluate("modal.querySelector('[data-modal-history-close]').click()");
    assert.equal(await evaluate('newDraft.elements.location_lat.value'),lat);assert.equal(await evaluate('newDraft.elements.location_lon.value'),lon);
  }
  await evaluate(`newDraft.elements.location_lat.value='';newDraft.elements.location_lon.value='';newDraft.elements.micro_area_id.value='';newDraft.querySelector('[data-observation-draft-map]').click()`);
  await until("!!modal.querySelector('[data-coordinate-form]').rainmapperSelectCoordinate");
  assert.equal(await evaluate('modal.rainmapperDraftForm===newDraft'),true);
  assert.equal(await evaluate("modal.querySelectorAll('.observation-default-marker').length"),0);
  await fs.writeFile(path.join(evidence,'new-empty.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  // Use an actual pointer click in the empty observation map, without pressing Change location.
  const point=await evaluate(`(()=>{const map=rainmapperObservationMaps.get('observation-map-draft'),p=map.project([2.005,42.005]),r=map.getCanvas().getBoundingClientRect();map.once('click',event=>window.clickedPoint={lat:event.lngLat.lat,lon:event.lngLat.lng});return {x:r.left+p.x,y:r.top+p.y};})()`);
  await send('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...point});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...point});
  await until('fixture.pending.length===1');await evaluate('fixture.pending.shift()()');await until("!modal.querySelector('[data-coordinate-confirm]').disabled");await evaluate("modal.querySelector('[data-coordinate-confirm]').click()");
  assert.equal(await evaluate('newDraft.elements.micro_area_id.value'),await evaluate('fixture.ids[0]'));
  assert.equal(await evaluate('newDraft.elements.location_lat.value'),await evaluate('clickedPoint.lat.toFixed(7)'));
  assert.equal(await evaluate('newDraft.elements.location_lon.value'),await evaluate('clickedPoint.lon.toFixed(7)'));
  assert.equal(await evaluate("modal.querySelectorAll('.observation-default-marker').length"),1);
  assert.equal(await evaluate('location.hash'),'#observation-map-draft');assert.equal(await evaluate('fixture.posts'),0);
  // Assigning a microarea alone also stays in the map.
  await evaluate(`const assignment=modal.querySelector('.observation-site-assignment');assignment.elements.micro_area_id.value=fixture.ids[1];assignment.requestSubmit()`);
  assert.equal(await evaluate('newDraft.elements.micro_area_id.value'),await evaluate('fixture.ids[1]'));
  assert.equal(await evaluate('location.hash'),'#observation-map-draft');
  // Catalog geometry saves reuse the full editor form, preserve fields and keep the observation draft.
  await evaluate(`fixture.geometryMode=true;fixture.siteWrites=[];fixture.sites=JSON.parse(document.getElementById('observation-known-sites-data').textContent);fixture.geometry={type:'Polygon',coordinates:[[[2,42],[2.02,42],[2.02,42.02],[2,42.02],[2,42]]]};`);
  for(const mode of ['micro_area','edit_micro_area']){
    await evaluate(`(()=>{const form=modal.querySelector('.observation-site-assignment');form.elements.new_site_kind.value=${JSON.stringify(mode)};form.elements.edit_site_id.value='fixture_created';form.elements.new_site_area_id.value='parent';form.elements.new_site_geometry_json.value=JSON.stringify(fixture.geometry);form.elements.new_site_name.disabled=false;form.elements.new_site_name.value='New fixture';form.requestSubmit();})()`);
    await until(`fixture.siteWrites.length===${mode==='micro_area'?1:2}&&modal.querySelector('[data-site-proposal]').textContent===rainmapperObservationMapWorkspace.t('site_saved')`);
    assert.equal(await evaluate('location.hash'),'#observation-map-draft');assert.equal(await evaluate('newDraft.elements.micro_area_id.value'),'fixture_created');
  }
  const writes=await evaluate('fixture.siteWrites');assert.equal(writes[0].known_site_action,'create_micro_area');assert.equal(writes[1].known_site_action,'save_micro_area');assert.equal(writes[1].notes,'Keep these notes');assert.equal(writes[1].name,'Existing site');assert.equal(await evaluate('fixture.posts'),0);
  // Duplicate uses the shared workspace and actual local GIS/DEM, without saving it.
  const sourceId=editHash.slice('#edit-observation-'.length);
  await send('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:'http://127.0.0.1:8101/mushrooms/profiles?section=observations&duplicate_from='+encodeURIComponent(sourceId)+'#duplicate-observation'});
  await until("!!document.querySelector('#duplicate-observation .observation-form')");
  await evaluate(`window.draft=document.querySelector('#duplicate-observation .observation-form');window.modal=document.getElementById('observation-map-draft');fixture.realGIS=true;draft.querySelector('[data-observation-draft-map]').click()`);
  await until("!!modal.querySelector('[data-coordinate-form]').rainmapperSelectCoordinate");
  await evaluate(`modal.querySelector('[data-coordinate-start]').click();modal.querySelector('[data-coordinate-form]').rainmapperSelectCoordinate({lat:42.212489,lng:2.036129})`);
  await until("modal.querySelector('.observation-point-preview dl')!==null");
  await fs.writeFile(path.join(evidence,'real-point-preview.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate(`const select=modal.querySelector('.observation-point-preview select');if(select){select.selectedIndex=1;select.dispatchEvent(new Event('change'));}`);
  await until("!modal.querySelector('[data-coordinate-confirm]').disabled");await evaluate("modal.querySelector('[data-coordinate-confirm]').click()");
  const real=await evaluate(`({report:JSON.parse(draft.elements.gis_recovery_json.value),micro:draft.elements.micro_area_id.value,posts:fixture.posts,hash:location.hash})`);
  assert.equal(real.report.location.lat,42.212489);assert.ok(Number.isFinite(real.report.altitude_m));assert.equal(real.posts,0);assert.equal(real.hash,'#observation-map-draft');
  assert.equal(errors.length,0,JSON.stringify(errors));
  const summary={desktop:geometry,mobile,scenarios:['saved editor draft, coordinates + microarea + GIS/DEM atomically','no save or navigation on apply','manual evidence retained','serialized requests, stale responses ignored','overlap choice and no microarea','GIS failure/cancel','decimal and DMS offline; place search','close returns to form','empty new observation: selected microarea camera, no fictitious marker or coordinate, cancel, search, partial pair, explicit 0,0, actual pointer selection and GIS/DEM','same workspace for new observation and duplicate','Photon elapsed seconds, cancellation and timeout','manual microarea assignment stays open','create/edit microarea keeps full catalog fields and observation draft'],realGIS:{location:real.report.location,altitude_m:real.report.altitude_m,micro:real.micro,gaps:real.report.gaps},mutations:0};
  await fs.writeFile(path.join(evidence,'browser.json'),JSON.stringify(summary,null,2)+'\n');console.log(JSON.stringify(summary));
}finally{
  ws?.close();
  if(chrome&&chrome.exitCode===null){const stopped=new Promise(r=>chrome.once('exit',r));chrome.kill('SIGTERM');await stopped;}
  await fs.rm(temp,{recursive:true,force:true});
}
