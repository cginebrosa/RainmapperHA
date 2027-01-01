// Synthetic GPS and audio. No microphone or system location access.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';

export async function checkAssistant({send, evaluate, until, clickAt, pause, profile, assistantURL, origin, whisper, qwen, fieldKey, waitWarm, testWav, locationWav, revoke}) {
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
    await until("!el('input').disabled",450);
  };
  const ask = async text => {
    await evaluate('ask('+JSON.stringify(text)+')');
    await idle();
  };
  const content = id => evaluate("el('"+id+"').textContent");
  const testHeaders = fieldKey ? {'x-field-test':fieldKey} : {};
  assert.equal(await evaluate('gpsReads'),0);
  assert.equal(await evaluate('el("lang").value'),'es');
  await shot('welcome');
  await evaluate(`{
    const input=el('input');
    input.value='¿Dónde puedo ir a buscar camagrocs mañana a menos de 30 kilómetros de Berga?';
    input.dispatchEvent(new Event('input'));
    input.focus();
    const start=input.value.indexOf('camagrocs');
    input.setSelectionRange(start,start+9);
    input.setRangeText('níscalos');
    input.dispatchEvent(new Event('input'));
    el('panel').style.setProperty('--ma-inset','300px');
  }`);
  await shot('editor');
  assert.equal(await evaluate(`(()=>{
    const input=el('input'),panel=el('panel');
    return input.tagName==='TEXTAREA' && input.value.includes('buscar níscalos mañana')
      && input.clientWidth>panel.clientWidth-40 && input.scrollWidth<=input.clientWidth+1
      && input.scrollHeight<=input.clientHeight+1 && panel.scrollWidth<=panel.clientWidth+1
      && input.getBoundingClientRect().top>=0 && el('send').getBoundingClientRect().bottom<=innerHeight-300;
  })()`),true);
  if (fieldKey) assert.ok(await evaluate("el('panel').querySelector('header').offsetHeight<=55"));
  // Exercise the iOS sizing rule in Chromium, without emulating Safari's focus zoom.
  const layout = await evaluate(`(()=>{
    const style=document.createElement('style');
    const rules=document.getElementById('assistant-style').sheet.cssRules;
    style.textContent=[...rules].find(rule=>rule.conditionText?.includes('touch-callout')).cssRules[0].cssText;
    document.head.append(style);
    const input=el('input'),panel=el('panel');
    input.value+=' ¿Hay opciones más cerca del punto de salida en los bosques de esa zona?';
    input.dispatchEvent(new Event('input'));
    const rect=input.getBoundingClientRect();
    const metrics=[panel.scrollWidth-panel.clientWidth, Math.round(rect.width-panel.clientWidth),
      input.scrollHeight-input.clientHeight, Math.round(el('send').getBoundingClientRect().top-rect.bottom)];
    style.remove();
    return metrics;
  })()`);
  assert.ok(layout[0]<=1 && layout[1]>=-40 && layout[1]<=0 && layout[2]<=1 && layout[3]>=4,JSON.stringify(layout));
  await evaluate("el('panel').style.removeProperty('--ma-inset');el('input').blur();el('reset').click()");
  assert.equal(await evaluate("el('engine').hidden"),!qwen);
  async function mockMic(file) {
    const wav = await fs.readFile(file);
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
  }
  async function checkRoute(selector, expected) {
    await until("!!document.querySelector('"+selector+"')");
    const url = new URL(await evaluate("document.querySelector('"+selector+"').href"));
    assert.equal(url.origin + url.pathname,'https://www.google.com/maps/dir/');
    assert.equal(url.searchParams.get('destination'),expected);
    assert.equal(url.searchParams.has('origin'),false);
    assert.equal(await evaluate("el('toggle').hidden"),false);
    await click('toggle');
    await click('reset');
  }
  await until("!!document.querySelector('#observations-mode-toggle')");
  await ask('Muéstrame la última observación de níscalos');
  await checkRoute('.om-google-maps','42,1.9');
  await ask('Muéstrame las zonas favorables del Predictor para rovellones a 30 km de Berga');
  assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),2);
  // A full panel should scroll without shrinking the question into the reply.
  const bubble = await evaluate(`(()=>{
    const body=el('body'), question=el('last'), original=question.textContent;
    question.textContent='¿Cuáles son las zonas donde hemos cogido robellones que están más cerca de mí? En un radio de 100 kilómetros desde mi ubicación.';
    const range=document.createRange();
    range.selectNodeContents(question);
    const box=question.getBoundingClientRect();
    const metrics={
      lines:range.getClientRects().length,
      overflow:range.getBoundingClientRect().bottom-box.bottom,
      gap:body.querySelector('.ma-reply').getBoundingClientRect().top-box.bottom,
      scroll:body.scrollHeight-body.clientHeight
    };
    question.textContent=original;
    return metrics;
  })()`);
  assert.ok(bubble.lines>=3 && bubble.overflow<=0 && bubble.gap>0 && bubble.scroll>0,JSON.stringify(bubble));
  await ask('Muéstrame la segunda');
  assert.match(await evaluate("document.querySelector('.ma-destination').textContent"),/Zona B.*aproximado/);
  await checkRoute('.ma-destination a','42.01,1.95');
  await ask('Muéstrame en el mapa Alinyà');
  await checkRoute('.ma-destination a','42,1.9');
  await ask('Muéstrame Sant Iscle de Vallalta');
  assert.match(await evaluate("document.querySelector('.ma-destination').textContent"),/Sant Iscle de Vallalta.*Municipio.*IGN/);
  await checkRoute('.ma-destination a','41,2');
  await ask('Muéstrame las zonas compatibles para camagrocs');
  await checkRoute('.ma-destination a','42,1.9');
  await ask('Muéstrame zona desconocida');
  assert.equal(await evaluate("!!document.querySelector('.ma-saved,.ma-destination')"),false);
  await click('reset');
  if (whisper && locationWav) {
    await mockMic(locationWav);
    await click('mic');
    await until("el('mic').getAttribute('aria-pressed')==='true'");
    await pause(3500);
    await click('mic');
    await idle();
    console.log("Synthetic location",await evaluate("el('input').value"));
    await click('send');
    await idle();
    await checkRoute('.om-google-maps','42,1.9');
  }
  if (qwen) {
    assert.match(await content('engine'),/Qwen4/);
    const url = origin + '/assistant-preview/interpret';
    const headers = {origin,'Content-Type':'application/json'};
    await waitWarm();
    if (fieldKey) assert.equal((await fetch(url,{method:'POST',headers,body:'{}'})).status,403);
    Object.assign(headers,testHeaders);
    assert.equal((await fetch(origin+'/assistant-preview/warmup',{method:'POST'})).status,403);
    assert.equal((await fetch(origin+'/assistant-preview/warmup',{method:'POST',headers,body:'{}'})).status,403);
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
        const headers = new Headers(opts.headers);
        for (const [k,v] of Object.entries(${JSON.stringify(testHeaders)})) headers.set(k,v);
        opts.headers = headers;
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
    if (fieldKey) {
      for (const date of ['del mes de noviembre','durante el mes de noviembre']) {
        const n = await evaluate('submitted.length');
        await ask('Muéstrame Observaciones de Rovellons '+date+'.');
        assert.equal(await content('answer'),'¿De qué año?');
        assert.match(await content('summary'),/rovellons · noviembre/i);
        assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),0);
        if (date.startsWith('durante')) {
          await ask('2026');
          assert.match(await content('summary'),/noviembre · 2026 · 0 de 0/);
        } else {
          await evaluate("el('destinations').lastElementChild.click()");
          await idle();
          assert.match(await content('summary'),/noviembre · todos los años · 2 de 2/);
          assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),2);
        }
        assert.equal(await evaluate('submitted.length'),n+1);
        await click('reset');
      }
      if (process.argv.includes('--month-check')) {
        await ask('¿En qué meses se suelen coger los rovellons, según las observaciones que tenemos?');
        assert.match(await content('summary'),/69 presencias y 11 ausencias.*septiembre 27\/4/);
        assert.ok(await content('insight'));
        assert.ok(await evaluate("el('summary').nextElementSibling === el('analysis')"));
        assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),0);
        await click('reset');
        await ask('¿Qué especies tienen predicción favorable para mañana?');
        await until("el('insight').textContent === 'Interpretación de prueba.'",50);
        assert.equal(await content('answer'),'Predictor');
        assert.match(await content('summary'),/El Predictor se abstiene de recomendar zonas/);
        assert.ok(await evaluate("!el('analysis').hidden && el('summary').nextElementSibling === el('analysis')"));
        assert.ok(await evaluate("el('summary').getBoundingClientRect().bottom <= el('analysis').getBoundingClientRect().top"));
        assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),0);
        await ask('¿Dónde puedo ir a buscar níscalos hoy?');
        assert.equal(await content('insight'),'');
        assert.equal(await content('answer'),'Predictor');
        assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),2);
        await ask('¿Dónde puedo ir a buscar niscalos mañana?');
        assert.equal(await content('answer'),'Predictor');
        assert.match(await content('summary'),/niscalos.*fuera de temporada/i);
        assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),0);
        await click('reset');
        await evaluate(`
          window.reads = [];
          window.readYears = [];
          const previousFetch = window.fetch;
          window.fetch = async (url, opts) => {
            if (url === '/assistant-preview/suggest-species') {
              const {species} = JSON.parse(opts.body);
              if (species.toLowerCase() === 'rovellón')
                return Response.json({suggestion:{names:['Rovelló','Níscalo'],scientific:'Lactarius deliciosus'}});
              if (species.toLowerCase() !== 'marsot') throw Error('Unexpected name');
              return Response.json({suggestion:{names:['Marçot','Marzuelo'],scientific:'Hygrophorus marzuolus'}});
            }
            if (String(url).includes('/read/map-records?')) {
              const params = new URL(url, location.href).searchParams;
              reads.push(params.get('species'));
              readYears.push(params.get('year'));
              if (params.get('species').toLowerCase() === 'rovellons') {
                const page = Number(params.get('page') || 1);
                return Response.json({consulta:'records',especie:'Rovellons',revision:'fixture',registros:12,pagina:page,
                  puntos:Array.from({length:page===3?2:5},(_,i)=>({id:String((page-1)*5+i),
                    fecha:'2026-09-'+(30-(page-1)*5-i),point:[1.9+i/100,42]}))});
              }
              if (['marsot','rovellón'].includes(params.get('species').toLowerCase()))
                return Response.json({error:'unknown_species'},{status:400});
              return Response.json({consulta:'records',especie:params.get('species'),revision:'fixture',registros:2,
                puntos:[{id:'one',fecha:'2026-04-30',point:[1.9,42]},{id:'two',fecha:'2026-04-25',point:[2,42]}]});
            }
            return previousFetch(url,opts);
          };
        `);
        await ask('Muéstrame observaciones de rovellons de 2026');
        assert.match(await content('summary'),/5 de 12/);
        await ask('muestrame las 5 siguientes');
        assert.equal(await evaluate('submitted.at(-1).recordPage'),1);
        assert.equal(await content('notice'),'');
        assert.match(await content('summary'),/6–10 de 12/);
        const calls = await evaluate('submitted.length');
        await evaluate("el('destinations').firstElementChild.lastElementChild.click()");
        await idle();
        assert.match(await content('summary'),/11–12 de 12/);
        assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),2);
        await evaluate("el('destinations').firstElementChild.firstElementChild.click()");
        await idle();
        assert.match(await content('summary'),/6–10 de 12/);
        assert.equal(await evaluate('submitted.length'),calls);
        assert.deepEqual(await evaluate('readYears'),Array(4).fill('2026'));
        await evaluate('reads.length=readYears.length=0');
        await click('reset');
        const thisYear = await evaluate("new Intl.DateTimeFormat('es',{year:'numeric',timeZone:'Europe/Madrid'}).format(new Date())");
        for (const phrase of ['Muéstrame Rovellón este año.', 'Muéstrame Observaciones de Rovellón Este Año.',
                              'Observaciones de Rovello este año.']) {
          await ask(phrase);
          assert.equal(await content('last'),phrase);
          assert.equal(await evaluate('reads.length'),1,await content('notice'));
          if (phrase.includes('Rovellón')) {
            assert.equal(await content('answer'),'¿Te referías a Rovelló?');
            await evaluate("el('destinations').firstElementChild.click()");
            await idle();
            assert.equal(await evaluate('reads[1]'),'Lactarius deliciosus');
          }
          assert.ok((await evaluate('readYears')).every(year=>year===thisYear));
          assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),2);
          await evaluate('reads.length=readYears.length=0');
          await click('reset');
        }
        for (const yes of [false,true]) {
          await ask('Observaciones de Marsot.');
          assert.equal(await content('answer'),'¿Te referías a Marçot?');
          assert.equal(await evaluate('reads.length'),1);
          assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),0);
          if (!yes) {
            await evaluate("el('destinations').lastElementChild.click()");
            assert.equal(await evaluate("el('input').value"),'Observaciones de Marsot.');
            assert.equal(await evaluate('reads.length'),1);
            await evaluate('reads.length = 0');
          } else {
            await evaluate("el('destinations').firstElementChild.click()");
            await idle();
            assert.equal(await evaluate('reads[1]'),'Hygrophorus marzuolus');
            assert.equal(await evaluate("document.querySelectorAll('.ma-saved').length"),2);
          }
          await click('reset');
        }
        return;
      }
      // Dated local snapshot. Compare only the rendered fields, never log the private record.
      for (const [kind,text,expected] of [
        ['last','¿Cuándo fue la última salida por rovellones?',[/Lactarius deliciosus/,/2026-11-29/,/No acredita una salida/]],
        ['habitat','¿Dónde se han dado condiciones para camagrocs en 30 km de Berga sin Predictor?',
          [/Berga · 30 km/,/14 de 41/,/incompleto en 10/,/Pinar montano/,/14\/15 días/,/no confirma fructificación/]],
        ['week','¿Y en los últimos 7 días?',[/Berga · 30 km/,/Cantharellus lutescens/,/6\/7 días/]],
        ['alternative','¿Otra hipótesis?',[/Berga · 30 km/,/6\/7 días/]],
        ['frost','¿Y las heladas?',[/Berga · 30 km/,/Cantharellus lutescens/,/6\/7 días/]],
        ['dates','¿Cuándo fueron las salidas a 30 km de Berga en 2026?',[/92 observaciones/,/2026-11-29/,/Hay fechas anteriores/]],
        ['season','¿Dónde se han dado condiciones de fructificación para las setas que están de temporada en un radio de 30 km de Berga?',
          [/Berga · 30 km/,/30 de 41/,/incompleto en 10/,/no confirma fructificación/]]
      ]) {
        const start = performance.now();
        await evaluate('ask('+JSON.stringify(text)+')');
        await until("el('answer').textContent.includes('Copia local del Mac')",450);
        await evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))");
        console.log({kind,visibleMs:Math.round(performance.now()-start)});
        await idle();
        await evaluate("new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))");
        const analysis = !!await content('insight');
        console.log({kind,completeMs:Math.round(performance.now()-start),analysis});
        assert.ok(analysis,kind+' missing interpretation');
        if (kind === 'season' || kind === 'habitat' || kind === 'week') {
          const idea = await content('insight');
          assert.ok(idea.includes((kind === 'week' ? '6/7' : '14/15')+' días medidos por estación'),kind+' coverage');
          assert.ok(/¿.+\?|Mediría|Compararía|Observaría|Revisaría|Comprobaría|Registraría|Verificaría/i.test(idea),
            kind+' field research');
        }
        if (kind === 'alternative') assert.match(await content('insight'),/Hipótesis alternativa .*Para comprobarla/);
        if (kind === 'frost') assert.ok((await content('insight')).startsWith('Días con mínima bajo cero (6/7'),
          'Follow-up must keep both filters and compare frost days');
        assert.match(await content('answer'),/Copia local del Mac/);
        const summary = await content('summary');
        for (const pattern of expected) assert.ok(pattern.test(summary),kind+' '+pattern);
        assert.equal(await evaluate("el('cards').children.length===0 && checkView()===initialView"),true);
      }
      await click('reset');
      assert.equal(await content('insight'),'');
      assert.equal((await content('summary')).includes('2026-11-29'),false);
      const count = await evaluate('submitted.length');
      await ask('¿Y las heladas?');
      assert.equal(await evaluate('submitted.length'),count);
      assert.match(await content('notice'),/claro/);
      await click('reset');
    }
  }
  await evaluate("ask('¿Dónde buscar camagrocs mañana a menos de 30 km?')");
  if (qwen) {
    await pause(120);
    const second = await fetch(origin+'/assistant-preview/interpret',{
      method:'POST',headers:{origin,'Content-Type':'application/json',...testHeaders},body:'{}'});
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
    const denied = await fetch(origin+'/assistant-preview/transcribe',{method:'POST',body:'invalid'});
    assert.equal(denied.status,403);
    const large = await fetch(origin+'/assistant-preview/transcribe',{method:'POST',headers:{origin,'Content-Type':'application/octet-stream','X-Assistant-Language':'es'},body:new Uint8Array(384002)});
    assert.equal(large.status,413);
    await mockMic(testWav);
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
    // One mic tap per question. No cloud, no manual submit and no repeated listening.
    await evaluate(`
      window.SpeechRecognition = window.webkitSpeechRecognition = class {
        static async available(){return 'available'}
        get processLocally(){return true}
        set processLocally(v){}
        start(){window.rec=this}
        abort(){}
        stop(){}
      };
      window.speakCount=spoken.length;
      window.receiveVoice = () => rec.onresult({results:[[{transcript:'Muéstrame Sant Iscle de Vallalta'}]]});
    `);
    assert.equal(await evaluate("el('auto').checked"),false);
    await click('mic');
    await until("el('mic').getAttribute('aria-pressed')==='true'");
    await evaluate("receiveVoice()");
    await idle();
    assert.equal(await evaluate("el('input').value.includes('Sant Iscle') && spoken.length===speakCount"),true);
    await click('auto');
    await click('mic');
    await until("el('mic').getAttribute('aria-pressed')==='true'");
    await evaluate("receiveVoice()");
    await idle();
    assert.equal(await evaluate("el('input').value==='' && spoken.length===speakCount+1 && spoken.at(-1).text.includes('Sant Iscle')"),true);
    if (!qwen) {
      await click('mic');
      await until("el('mic').getAttribute('aria-pressed')==='true'");
      await evaluate("rec.onresult({results:[[{transcript:'xyzxyz'}]]})");
      await idle();
      assert.equal(await evaluate("spoken.length===speakCount+2 && !!el('notice').textContent && spoken.at(-1).text===el('notice').textContent"),true);
    }
    await click('auto');
    await click('reset');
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
    assert.equal((await fetch(origin+'/assistant-preview/warmup',{
      method:'POST',headers:{origin,'Content-Type':'application/json'}})).status,403);
    const denied = await fetch(origin + '/assistant-preview/interpret', {
      method:'POST', headers:{origin, 'Content-Type':'application/json',...testHeaders}, body:'{}'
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
  // Use a simulated HA link, independent of the model and the user's network.
  await evaluate(`(async()=>{
    const {createAssistant}=await import('./assistant.js');
    const qwen=await import('./assistant-qwen.js');
    window.linkState={online:false};
    window.liveAssistant=createAssistant({map,live:true,field:true,beforeOpen(){},
      timezone:()=> 'Europe/Madrid',
      destinations:async(kind,params)=>{
        window.lastRead=params;
        if (params.species==='rovellon') throw new Error('unknownSpecies');
        return {consulta:kind,puntos:[],registros:0,especie:params.species};
      },
      qwen:{...qwen,warmup:async()=>linkState,fieldQuestion:text=>text,context:text=>({text}),
        ask:async({text})=>{
          window.askedText=text;
          if (text.includes('solsona')) return {plan:text.endsWith('20 km') ?
            {tool:'mostrar_registros',args:{especie:'rovellon',municipio:'Solsona',radio_km:20}} :
            {tool:'aclarar',args:{motivo:'radio',municipio:'Solsona'}}};
          return text.includes('Llanegas') ? {error:'unknownSpecies',species:'Llanegas'} : {plan:{}};
        },
        suggestSpecies:async name=>name==='rovellon' ?
          {scientific:'Lactarius deliciosus',names:['Rovelló','Níscalo']} :
          ({scientific:'Hygrophorus latitabundus',names:['Llanega negra']}),
        resolve:(plan,...args)=>plan.tool ? qwen.resolve(plan,...args) : {evidence:'Lectura verificada'}}});
  })()`);
  assert.match(await content('toggle'),/Sin conexión/);
  await click('toggle');
  assert.match(await content('notice'),/Mac.*Qwen/);
  await evaluate("el('input').value='Mi consulta'; window.linkState={online:true}; document.dispatchEvent(new Event('visibilitychange'))");
  assert.equal(await content('notice'),'');
  assert.equal(await evaluate("el('input').value"),'Mi consulta');
  const nearTown = 'observaciones de rovellon cerca de solsona';
  await ask(nearTown);
  assert.match(await content('answer'),/kilómetros de Solsona/);
  await ask('201');
  assert.match(await content('notice'),/200 km/);
  assert.equal(await evaluate('window.lastRead === undefined'),true);
  await ask('20');
  assert.equal(await evaluate('window.askedText'),nearTown+' — 20 km');
  assert.deepEqual(await evaluate('window.lastRead'),{species:'rovellon',place:'Solsona',radius:20});
  assert.match(await content('answer'),/Rovelló/);
  await evaluate("el('destinations').firstElementChild.click()");
  await idle();
  assert.deepEqual(await evaluate('window.lastRead'),{species:'Lactarius deliciosus',place:'Solsona',radius:20});
  assert.match(await content('summary'),/20 km de Solsona/);
  await ask(nearTown);
  await click('reset');
  await ask('¿Última observación de Llanegas en 2026?');
  assert.match(await content('answer'),/Llanega negra/);
  assert.equal(await content('notice'),'');
  await evaluate("el('destinations').firstElementChild.click()");
  await idle();
  assert.equal(await evaluate("window.askedText"),'¿Última observación de Hygrophorus latitabundus en 2026?');
  assert.match(await content('summary'),/Lectura verificada/);
  await click('fold');
  assert.equal((await content('toggle')).trim(),'Asistente');
  await evaluate("window.linkState={error:'mapAccess'}; document.dispatchEvent(new Event('visibilitychange'))");
  assert.match(await content('toggle'),/Sin acceso/);
  await evaluate("liveAssistant.destroy()");
}
