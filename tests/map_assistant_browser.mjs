// Synthetic GPS and audio. No microphone or system location access.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';

export async function checkAssistant({send, evaluate, until, clickAt, pause, profile, assistantURL, origin, whisper, qwen, testWav, revoke}) {
  const size = (width,height) => send('Emulation.setDeviceMetricsOverride',{width,height,mobile:width<720,deviceScaleFactor:1});
  async function shot(name) {
    await pause(150);
    const {data} = await send('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(profile,name+'.png'),Buffer.from(data,'base64'));
  }
  async function go(url) {
    await send('Page.navigate',{url});
    await until("!!document.querySelector('#prediction-mode-toggle') && !!map.getLayer('station-circles')");
  }
  await size(390,844);
  await go(assistantURL.split('?')[0]);
  assert.equal(await evaluate("!!document.querySelector('#assistant-toggle')"),false);
  await go(assistantURL);
  await until("!!document.querySelector('#assistant-toggle') && !!document.querySelector('#assistant-style')?.sheet");
  await evaluate(`
    applyLanguage('es');
    window.el = id => document.querySelector('.ma-root [data-id="'+id+'"]');
    window.ask = text => {el('input').value=text; el('form').requestSubmit()};
    window.checkView = () => JSON.stringify([map.getCenter(),map.getZoom(),map.getBearing(),map.getPitch()]);
    window.originalFilters = JSON.stringify(currentDeviceSettings());
    window.gpsReads = 0;
    Object.defineProperty(navigator,'geolocation',{configurable:true,value:{getCurrentPosition(ok,fail,options){
      window.gpsReads++;window.fix=ok;window.gpsError=fail;window.gpsOptions=options;
    }}});
    window.position = (age=0) => ({coords:{longitude:1.9,latitude:42,accuracy:135},timestamp:Date.now()-age});
    window.voices = [{localService:false,lang:'es-ES'}, {localService:true,lang:'es-ES'}];
    window.spoken = [];
    Object.assign(window.speechSynthesis,{
      getVoices:()=>voices,speak:u=>{window.currentSpeech=u; spoken.push({text:u.text,local:u.voice.localService})},
      cancel:()=>{window.cancelled=true}
    });
    window.SpeechSynthesisUtterance=class {constructor(text){this.text=text;}};
    el('toggle').click();
  `);
  const click = id => evaluate("el('"+id+"').click()");
  const idle = async () => {
    if (qwen) await until("!el('input').disabled",450);
  };
  const ask = async text => {
    await evaluate('ask('+JSON.stringify(text)+')');
    await idle();
  };
  const content = id => evaluate("el('"+id+"').textContent");
  assert.equal(await evaluate('gpsReads'),0);
  assert.equal(await evaluate('el("lang").value'),'es');
  await shot('welcome');
  assert.equal(await evaluate("el('engine').hidden"),!qwen);
  if (qwen) {
    assert.match(await content('engine'),/Qwen4/);
    const url = origin + '/assistant-preview/interpret';
    const headers = {origin,'Content-Type':'application/json'};
    assert.equal((await fetch(url,{method:'POST',body:'{}'})).status,403);
    assert.equal((await fetch(url,{method:'POST',headers,body:'x'.repeat(2049)})).status,413);
    assert.equal((await fetch(url,{method:'POST',headers,body:'{}'})).status,422);
    await evaluate(`
      window.nativeFetch = window.fetch;
      window.submitted = [];
      window.fetch = async (url,opts) => {
        if (url !== '/assistant-preview/interpret') return nativeFetch(url,opts);
        submitted.push(JSON.parse(opts.body));
        if (window.stall) return new Promise(done=>{window.late=()=>done(Response.json({plan:{tool:'zoom',args:{direccion:'acercar'}}}))});
        if (window.unavailable) return new Response('',{status:503});
        return nativeFetch(url,opts);
      };
      window.stall=true;window.initialView=checkView();
      ask('Acerca el mapa');el('form').requestSubmit();
    `);
    assert.equal(await evaluate("submitted.length===1 && el('send').disabled && el('mic').disabled"),true);
    await click('cancel');
    await evaluate('late();window.stall=false');
    assert.equal(await evaluate("checkView()===initialView && el('input').value==='Acerca el mapa'"),true);
    await evaluate("window.unavailable=true");
    await ask('Camagrocs mañana');
    assert.match(await content('notice'),/Qwen no responde/);
    assert.equal(await evaluate("el('sample').hidden"),false);
    await evaluate("window.unavailable=false");
  }
  await evaluate("ask('¿Dónde buscar camagrocs mañana a menos de 30 km?')");
  if (qwen) {
    await pause(120);
    const second = await fetch(origin+'/assistant-preview/interpret',{
      method:'POST',headers:{origin,'Content-Type':'application/json'},body:'{}'});
    assert.equal(second.status,429);
  }
  await idle();
  assert.match(await content('answer'),/sales/);
  await ask('Manresa');
  assert.match(await content('position'),/Manresa/);
  assert.match(await content('summary'),/camagrocs.*30 km/);
  await ask('Mejor el domingo a 20 kilómetros');
  assert.match(await content('summary'),/camagrocs.*dom.*20 km/);
  await until("!!map.getSource('assistant-demo-range')");
  assert.equal(await evaluate('document.querySelectorAll(".ma-marker").length'),3);
  await evaluate('window.before=checkView()');
  await click('fit');
  await until("!map.isMoving()");
  await shot('mobile');
  for (const [w,h] of [[320,568],[844,390],[390,844],[1280,900]]) {
    await size(w,h);
    await pause(125);
    assert.ok(await evaluate(`(()=>{
      const p=el('panel'),box=p.getBoundingClientRect();
      return box.left>=0 && box.right<=innerWidth+1 && box.bottom<=innerHeight+1 && p.scrollWidth <= p.clientWidth+1;
    })()`),'overflow '+w);
  }
  await ask('Muéstrame la segunda');
  assert.equal(await evaluate("el('cards').children[1].getAttribute('aria-pressed')"),'true');
  await ask('Mostrame la primera.');
  assert.equal(await evaluate("el('cards').children[0].getAttribute('aria-pressed')"),'true');
  await ask('Mostrame, la segunda.');
  assert.equal(await evaluate("el('cards').children[1].getAttribute('aria-pressed')"),'true');
  if (qwen) {
    await ask('La que me quede más cerca, porfa');
    assert.match(await content('engine'),/Zona 1/);
    await ask('Enséñame la que me pilla más lejos');
    assert.match(await content('engine'),/Zona 2/);
    await ask('No me muestres la segunda');
    assert.match(await content('notice'),/claro/);
    assert.equal(await evaluate("el('cards').children[1].getAttribute('aria-pressed')"),'true');
    await ask('Compara las dos');
    assert.match(await content('answer'),/cerca/);
    assert.match(await content('engine'),/Comparar/);
  }
  await shot('desktop');
  await ask('Vuelve');
  assert.equal(await evaluate('checkView()===before'),true);
  await click('read');
  assert.equal(await evaluate("spoken[0].local && !spoken[0].text.includes('1.822') && spoken[0].text.includes('Simulación')"),true);
  await click('read');
  assert.equal(await evaluate('window.cancelled'),true);
  await evaluate('window.allVoices=voices;voices=[];window.previousCount=spoken.length');
  await click('read');
  assert.equal(await content('notice'),'');
  assert.match(await content('read'),/Detener/);
  await evaluate("voices=allVoices;speechSynthesis.dispatchEvent(new Event('voiceschanged'))");
  assert.equal(await evaluate('spoken.length-previousCount'),1);
  await evaluate("currentSpeech.onend({type:'end'}); voices=[]");
  await click('read');
  await click('read');
  await evaluate("voices=allVoices;speechSynthesis.dispatchEvent(new Event('voiceschanged'))");
  assert.equal(await evaluate('spoken.length-previousCount'),1);
  await evaluate('window.offlineVoice=voices.pop()');
  await click('read');
  assert.match(await content('notice'),/voz local/);
  await evaluate("voices.push(offlineVoice); speechSynthesis.dispatchEvent(new Event('voiceschanged'))");
  assert.equal(await content('notice'),'');
  for (const error of ['canceled','interrupted','synthesis-failed']) {
    await click('read');
    await evaluate("currentSpeech.onerror({type:'error',error:'"+error+"'})");
    if (error === 'synthesis-failed') assert.match(await content('notice'),/completar la lectura/);
    else assert.equal(await content('notice'),'');
    assert.match(await content('read'),/Escuchar/);
  }
  await click('read');
  await evaluate("currentSpeech.onend({type:'end'})");
  assert.equal(await content('notice'),'');
  await evaluate('voices.pop()');
  await click('read');
  assert.match(await content('notice'),/voz local/);
  await evaluate('voices.push(offlineVoice)');
  await click('read');
  assert.equal(await content('notice'),'');
  await click('read');
  await click('last');
  assert.match(await evaluate("el('input').value"),/domingo/);
  await evaluate("el('input').value='';el('input').blur()");
  await click('fold');
  assert.equal(await evaluate("document.querySelectorAll('.ma-marker').length"),3);
  await until("!!map.getSource('assistant-demo-range')");
  await click('toggle');
  assert.equal(await evaluate("el('cards').children.length"),2);
  await click('gps');
  assert.deepEqual(await evaluate('gpsOptions'),{maximumAge:0,enableHighAccuracy:true,timeout:10000});
  await evaluate('gpsError({code:1})');
  assert.match(await content('notice'),/denegada/);
  await click('gps');
  await evaluate('fix(position(978307200000+31000))');
  assert.match(await content('position'),/Mi ubicación/);
  assert.match(await content('accept'),/Usar como salida/);
  assert.doesNotMatch(await content('notice'),/antigua|caducada/);
  await click('cancel');
  await click('gps');
  await evaluate('fix(position(140000))');
  assert.match(await content('notice'),/posición antigua/);
  assert.match(await content('accept'),/punto fijo/);
  assert.doesNotMatch(await content('position'),/Mi ubicación/);
  if (!qwen) await ask('Confirmo');
  assert.equal(await evaluate("el('accept').hidden"),false);
  await click('cancel');
  assert.match(await content('position'),/Manresa/);
  await click('gps');
  await evaluate('fix({coords:{},timestamp:Date.now()})');
  assert.match(await content('notice'),/no disponible/);
  await click('gps');
  await evaluate("const noAccuracy=position();noAccuracy.coords.accuracy=0;fix(noAccuracy)");
  assert.match(await content('notice'),/no indica la precisión/);
  await click('read');
  await evaluate("currentSpeech.onerror({type:'error',error:'interrupted'})");
  assert.match(await content('notice'),/no indica la precisión/);
  await click('gps');
  await evaluate('fix(position())');
  assert.match(await content('notice'),/Usar este punto/);
  assert.match(await content('position'),/135 m.*aproximada/);
  await click('cancel');
  assert.match(await content('position'),/Manresa/);
  await click('gps');
  await evaluate('fix(position())');
  await click('accept');
  assert.match(await content('position'),/Mi ubicación/);
  await click('gps');
  await ask('Desde Vic');
  if (qwen) assert.deepEqual(await evaluate('Object.keys(submitted.at(-1)).sort()'),
    ['day','lang','phase','radius','selected','species','text','zones']);
  await evaluate('fix(position())');
  assert.match(await content('position'),/Vic/);
  await evaluate("map.jumpTo({center:[1.9,42],zoom:10}); document.querySelector('#prediction-mode-toggle').click()");
  await until("document.querySelector('#prediction-mode-toggle').getAttribute('aria-pressed')==='true'");
  await click('pick');
  await clickAt(1.9,42);
  await until("!el('accept').hidden");
  assert.equal(await evaluate("!!document.querySelector('.maplibregl-popup')"),false);
  await click('accept');
  assert.match(await content('position'),/Punto del mapa/);
  await click('pick');
  await clickAt(1.85,42.01);
  await until("!el('accept').hidden");
  await click('cancel');
  await evaluate("document.querySelector('#measurement-mode-toggle').click()");
  await click('toggle');
  await click('pick');
  assert.match(await content('notice'),/medición/);
  await evaluate("document.querySelector('#measurement-mode-toggle').click(); el('lang').value='ca';el('lang').dispatchEvent(new Event('change'))");
  await click('reset');
  await ask('Sortim de Vic, camagrocs demà a trenta quilòmetres');
  await ask('Millor diumenge a vint quilòmetres');
  assert.match(await content('summary'),/camagrocs.*dg.*20 km/);
  assert.match(await content('position'),/Vic/);
  assert.equal(await evaluate("JSON.stringify(currentDeviceSettings())===originalFilters"),true);
  await evaluate("el('lang').value='es';el('lang').dispatchEvent(new Event('change'))");
  await click('reset');
  await click('sample');
  await idle();
  await click('gps');
  await evaluate("fix(position(119500));el('cancel').click()");
  await pause(600);
  assert.equal(await content('notice'),'');
  await click('gps');
  await evaluate("window.delayed=fix;el('reset').click();el('sample').click();delayed(position(140000))");
  await idle();
  assert.equal(await content('notice'),'');
  await click('gps');
  await evaluate("fix(position(140000))");
  await click('accept');
  assert.match(await content('position'),/Punto fijo/);
  assert.equal(await evaluate("el('cards').children.length"),2);
  await click('gps');
  await evaluate("fix(position(978307200000+119500));el('accept').click()");
  await until("el('notice').textContent.includes('caducada')");
  await click('gps');
  await evaluate("fix(position());el('accept').click()");
  assert.equal(await content('notice'),'');
  assert.match(await content('position'),/Mi ubicación/);
  assert.match(await content('summary'),/camagrocs.*30 km/);
  await click('reset');
  if (whisper) {
    const wav = await fs.readFile(testWav);
    const denied = await fetch(origin+'/assistant-preview/transcribe',{method:'POST',body:'invalid'});
    assert.equal(denied.status,403);
    const large = await fetch(origin+'/assistant-preview/transcribe',{method:'POST',headers:{origin,'Content-Type':'application/octet-stream','X-Assistant-Language':'es'},body:new Uint8Array(384002)});
    assert.equal(large.status,413);
    await evaluate(`(async()=>{
      const ctx = new AudioContext();
      const clip = await ctx.decodeAudioData(Uint8Array.from(atob('`+wav.toString('base64')+`'),c=>c.charCodeAt(0)).buffer);
      navigator.mediaDevices.getUserMedia = async () => {
        await ctx.resume();
        const dest=ctx.createMediaStreamDestination(), src=ctx.createBufferSource();
        src.buffer=clip;src.connect(dest);src.start(ctx.currentTime+.12);
        window.tracks=dest.stream.getTracks();
        return dest.stream;
      };
    })()`);
    await click('mic');
    await until("el('mic').getAttribute('aria-pressed')==='true'");
    await click('cancel');
    assert.equal(await evaluate("tracks.every(track=>track.readyState==='ended')"),true);
    await click('mic');
    await until("el('mic').getAttribute('aria-pressed')==='true'");
    await pause(4200);
    await click('mic');
    await until("!el('input').disabled",220);
    console.log("Synthetic microphone",await evaluate("[el('input').value,el('notice').textContent]"));
    assert.match(await evaluate("el('input').value"),/camagrocs/i);
    assert.equal(await evaluate("tracks.every(track=>track.readyState==='ended')"),true);
    await click('send');
    await idle();
    assert.match(await content('answer'),/sales/);
    if (qwen) assert.match(await content('engine'),/Búsqueda/);
  } else {
    await evaluate("window.SpeechRecognition = window.webkitSpeechRecognition = class {start(){throw Error('cloud')}}");
    await click('mic');
    await until("el('notice').textContent.includes('dictado local')");
  }
  await ask('Desde Manresa');
  if (qwen) {
    await evaluate("window.stall=true;window.gpsView=checkView();ask('Acerca el mapa');el('gps').click();late()");
    assert.equal(await evaluate("!el('input').disabled && checkView()===gpsView"),true);
    await evaluate("el('cancel').click();ask('Acerca el mapa');el('close').click();window.closedView=checkView();late()");
    assert.equal(await evaluate('checkView()===closedView'),true);
  }
  await click('close');
  await click('toggle');
  assert.equal(await content('position'),'');
  assert.equal(await evaluate("el('cards').children.length"),0);
  await click('gps');
  revoke();
  await evaluate('validateStoredSession()');
  await until("!document.querySelector('#assistant-toggle')");
  await until("!!document.querySelector('#prediction-mode-toggle')");
  if (qwen) {
    const denied = await fetch(origin + '/assistant-preview/interpret', {
      method:'POST', headers:{origin, 'Content-Type':'application/json'}, body:'{}'
    });
    assert.equal(denied.status, 403);
  }
  if (whisper) {
    const denied = await fetch(origin + '/assistant-preview/transcribe', {
      method:'POST', headers:{origin, 'Content-Type':'application/octet-stream','x-assistant-language':'es'},
      body:new Uint8Array(8000)
    });
    assert.equal(denied.status, 403);
  }
  await evaluate('fix(position())');
  assert.equal(await evaluate("!!map.getSource('assistant-demo-range') || !!document.querySelector('.ma-marker')"),false);
}
