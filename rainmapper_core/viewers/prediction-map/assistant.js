import {initial, interpret, alternatives, calendar, locationProposal, GPS_AGE, ring} from './assistant-demo.js';
import {record, localVoice, locale} from './assistant-voice.js';
import {label} from './assistant-labels.js';

const icons = {
  title:'<path d="M5 18l-2 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4v7a4 4 0 0 1-4 4z"/><path d="M8 10v2m4-5v7m4-5v3"/>',
  record:'<rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 11a7 7 0 0 0 14 0m-7 7v4"/>',
  gps:'<circle cx="12" cy="12" r="7"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/><circle cx="12" cy="12" r="2"/>',
  pick:'<path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0z"/><circle cx="12" cy="10" r="3"/>',
  send:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
  read:'<path d="M3 9h4l5-4v14l-5-4H3zm13-1a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/>',
  stop:'<rect x="5" y="5" width="14" height="14" rx="2" fill="currentColor"/>',
  fold:'<path d="m6 9 6 6 6-6"/>', close:'<path d="m6 6 12 12M6 18 18 6"/>',
  reset:'<path d="M3 11a9 9 0 1 1 2 7M3 4v7h7"/>',
};
const icon = key => '<svg aria-hidden="true" viewBox="0 0 24 24">' + icons[key] + '</svg>';
const source = 'assistant-demo-range';
const $ = (parent, name) => parent.querySelector('[data-id="' + name + '"]');

export function createAssistant(bridge) {
  const {map} = bridge, host = map.getContainer().parentElement;
  const root = document.createElement('div');
  root.className = 'ma-root';
  // Static template only. All user, transcript and place data use textContent.
  root.innerHTML = `
    <button id="assistant-toggle" data-id="toggle" aria-controls="assistant-panel" aria-expanded="false">
      ${icon("title")}<span data-label="title"></span>
    </button>
    <section id="assistant-panel" data-id="panel" hidden>
      <header>
        <strong data-label="title"></strong><small data-label="demo"></small>
        <select data-id="lang"><option value="es">ES</option><option value="ca">CA</option><option value="en">EN</option></select>
        <button data-id="reset"></button><button data-id="fold"></button><button data-id="close"></button>
      </header>
      <div class="ma-body" data-id="body">
        <button data-id="last" class="ma-question" dir="auto" hidden></button>
        <div class="ma-reply" aria-live="polite" aria-atomic="true">
          <strong data-id="answer"></strong><p data-id="summary"></p>
        </div>
        <button data-id="sample" data-label="sample"></button>
        <div data-id="cards" class="ma-row"></div>
        <div data-id="navigation" class="ma-row">
          <button data-id="fit" data-label="view"></button><button data-id="back" data-label="back"></button>
        </div>
        <div data-id="position" class="ma-position"></div>
        <div data-id="origins" class="ma-row">
          <button data-id="gps">${icon("gps")}<span data-label="gps"></span></button>
          <button data-id="pick">${icon("pick")}<span data-label="pick"></span></button>
          <button data-id="remove"></button>
        </div>
        <small data-label="intro"></small>
      </div>
      <footer>
        <small data-id="engine" hidden></small>
        <div data-id="notice" role="status"></div>
        <div class="ma-row" data-id="confirmation">
          <button data-id="accept" class="ma-primary" data-label="accept"></button>
          <button data-id="cancel" data-label="cancel"></button>
        </div>
        <form data-id="form">
          <button type="button" data-id="mic"></button>
          <input data-id="input" type="text" autocomplete="off" spellcheck="false" maxlength="320" required>
          <button type="submit" class="ma-primary" data-id="send"></button>
        </form>
        <div class="ma-voice">
          <button data-id="read"></button>
          <label><input data-id="auto" type="checkbox"><span data-label="auto"></span></label>
        </div>
        <small data-id="voice"></small>
      </footer>
    </section>`;
  host.append(root);
  const el = key => $(root,key);
  const panel = el('panel'), toggle = el('toggle'), input = el('input'), lang = el('lang');
  let state = initial(), previous = null, proposal = null, selected = -1;
  let picking = false, locating = false, folded = false, revision = 0, gpsTimer, expiry, last = '', notice = '';
  let markers = [], take = null, speech = null, voicePhase = '', dictated = false;
  let playbackNotice = '', waitingForVoice = null;
  let pendingTurn = null, resultNote = '', toolLabel = '';
  let language = bridge.language(), manualLanguage = false;
  const t = key => label(language,key);
  const eventScope = new AbortController();
  const listen = (target, type, fn) => target?.addEventListener(type, fn, {signal:eventScope.signal});

  function tool(name, key, glyph = key, caption = false) {
    const button = el(name);
    button.title = button.ariaLabel = t(key);
    button.innerHTML = icon(glyph);
    if (caption) button.append(t(key));
  }
  function stopSpeech() {
    if (waitingForVoice !== null) {
      clearTimeout(waitingForVoice);
      waitingForVoice = null;
      updateVoice();
    }
    if (speech) {
      speech = null;
      window.speechSynthesis?.cancel();
      updateVoice();
    }
  }
  function updateVoice() {
    const recording = voicePhase === 'listening';
    tool('mic',recording ? 'finish' : 'record',recording ? 'stop' : 'record');
    el('mic').disabled = !!pendingTurn || (!!voicePhase && !recording);
    el('mic').setAttribute('aria-pressed',String(recording));
    input.disabled = el('send').disabled = !!voicePhase || !!pendingTurn;
    el('sample').disabled = el('last').disabled = !!pendingTurn;
    el('engine').hidden = !bridge.qwen;
    el('engine').textContent = [t('engine'),toolLabel && t(toolLabel)].filter(Boolean).join(' · ');
    const reading = speech || waitingForVoice !== null;
    tool('read',reading ? 'stop' : 'read',reading ? 'stop' : 'read',true);
    el('read').disabled = !!voicePhase;
    el('voice').textContent = t(bridge.localVoice ? 'mac' : 'device');
  }
  function speak(waitForList = true) {
    stopSpeech();
    playbackNotice = '';
    status(notice);
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) return playbackError('readError');
    // WebKit can return an empty list while loading the system voices.
    if (waitForList && !window.speechSynthesis.getVoices().length) {
      waitingForVoice = setTimeout(() => speak(false), 1200);
      updateVoice();
      return;
    }
    const voice = localVoice(language);
    if (!voice) return playbackError('noVoice');
    const origin = proposal || state.origin;
    const text = [t('demo'),el('answer').textContent,el('summary').textContent,
      origin?.name || (origin && t(origin.source)),proposal?.warning && t(proposal.warning),
      origin?.accuracy > 100 && t('approx'),
      ...Array.from(el('cards').children, card => card.textContent)].filter(Boolean).join('. ');
    const utterance = new SpeechSynthesisUtterance(text);
    speech = utterance;
    utterance.lang = voice.lang;
    utterance.voice = voice;
    utterance.onend = utterance.onerror = e => {
      if (speech !== utterance) return;
      speech = null;
      if (e.type === 'error' && !['canceled','interrupted'].includes(e.error)) {
        return playbackError('readError');
      }
      updateVoice();
    };
    updateVoice();
    try { window.speechSynthesis.speak(utterance); }
    catch { stopSpeech(); playbackError('readError'); }
  }
  function playbackError(key) {
    playbackNotice = key;
    status(notice);
  }
  listen(window.speechSynthesis,'voiceschanged',() => {
    if (!localVoice(language)) return;
    if (waitingForVoice !== null) speak(false);
    else if (playbackNotice === 'noVoice') playbackError('');
  });
  function status(key = '') {
    notice = key;
    panel.classList.toggle('ma-selecting',picking);
    el('notice').textContent = [key,playbackNotice].filter(Boolean).map(t).join(' ');
    el('accept').hidden = !proposal;
    el('accept').textContent = t(proposal?.source === 'fixed' ? 'acceptFixed' : 'accept');
    el('accept').disabled = !!voicePhase || !!pendingTurn;
    el('confirmation').hidden = !(proposal || picking || locating || voicePhase || pendingTurn);
    updateVoice();
  }
  function cancel() {
    revision++;
    pendingTurn?.abort();
    pendingTurn = null;
    playbackNotice = '';
    clearTimeout(gpsTimer);
    picking = locating = false;
    proposal = null;
    watchOrigin();
    map.getContainer().classList.remove('ma-picking');
    if (take) take.cancel();
    take = null;
    voicePhase = '';
    stopSpeech();
    status();
  }
  function mic() {
    if (take) return take.finish();
    const pending = proposal;
    cancel();
    proposal = pending;
    watchOrigin();
    render();
    const own = revision;
    voicePhase = 'starting';
    status(voicePhase);
    take = record({
      lang:language, mac:bridge.localVoice,
      progress(phase) {
        if (own !== revision) return;
        voicePhase = phase;
        status(phase);
      },
      done(text) {
        if (own !== revision) return;
        take = null;
        voicePhase = '';
        input.value = text;
        dictated = true;
        status('review');
      },
      failed(key) {
        if (own !== revision) return;
        take = null;
        voicePhase = '';
        status(key);
      },
    });
  }

  function clearMap() {
    markers.forEach(m => m.remove());
    markers = [];
    if (map.getLayer(source)) map.removeLayer(source);
    if (map.getSource(source)) map.removeSource(source);
  }
  function drawRange() {
    const origin = proposal || state.origin;
    if ((panel.hidden && !folded) || !origin || map.getSource(source) || !map.isStyleLoaded()) return;
    const sizes = [];
    if (!proposal && state.searching) sizes.push([state.radius, '#036a72']);
    if (origin.accuracy) sizes.push([origin.accuracy / 1000, '#ac5d09']);
    if (!sizes.length) return;
    const features = sizes.map(([km,color]) => ({type:'Feature', properties:{color},
      geometry:{type:'LineString',coordinates:ring(origin.point,km)}}));
    map.addSource(source,{type:'geojson',data:{type:'FeatureCollection',features}});
    map.addLayer({id:source,type:'line',source,paint:{'line-color':['get','color'],'line-width':2,'line-dasharray':[3,2]}});
  }
  function addMarker(point, index, name) {
    const node = document.createElement(index < 0 ? 'span' : 'button');
    node.className = 'ma-marker' + (index < 0 ? ' ma-origin' : '');
    node.title = node.ariaLabel = name;
    if (index >= 0) {
      node.textContent = String(index+1);
      node.setAttribute('aria-pressed',String(index === selected));
      node.onclick = e => { e.stopPropagation(); if (folded) open(); focus(index); };
    }
    for (const type of ['mousedown','touchstart','dblclick']) node.addEventListener(type,e => e.stopPropagation());
    markers.push(bridge.marker(node).setLngLat(point).addTo(map));
  }
  function rememberView() {
    if (!previous) previous = {center:map.getCenter(), zoom:map.getZoom(), pitch:map.getPitch(), bearing:map.getBearing()};
  }
  function padding() {
    const box = panel.getBoundingClientRect(), canvas = map.getCanvas().getBoundingClientRect();
    const mobile = matchMedia('(max-width:720px)').matches;
    return {top:28, left:28, right:mobile ? 48 : Math.min(box.width+80,canvas.width-100),
      bottom:mobile ? Math.min(canvas.height*.65,canvas.bottom-box.top+22) : 64};
  }
  function focus(index) {
    const zones = alternatives(state);
    if (!zones.length || (index >= 0 && !zones[index])) return status('empty');
    cancel();
    resultNote = toolLabel = '';
    selected = index;
    rememberView();
    render();
    const pad = padding();
    if (index < 0) {
      const bounds = ring(state.origin.point,state.radius);
      map.fitBounds([bounds[48][0],bounds[32][1],bounds[16][0],bounds[0][1]],{padding:pad,duration:0});
    } else {
      map.easeTo({center:zones[index].point, zoom:Math.max(map.getZoom(),12), duration:0,
        offset:[(pad.left-pad.right)/2,(pad.top-pad.bottom)/2]});
    }
  }
  function back() {
    if (pendingTurn) cancel();
    if (!previous) return status('empty');
    resultNote = toolLabel = '';
    map.jumpTo(previous);
    previous = null;
    selected = -1;
    render();
  }
  function watchOrigin() {
    clearTimeout(expiry);
    const times = [state.origin?.time,proposal?.time].filter(Number.isFinite);
    if (!times.length) return;
    expiry = setTimeout(() => {
      const expired = origin => origin?.time && Date.now() >= origin.time + GPS_AGE;
      const removeCurrent = expired(state.origin), removePending = expired(proposal);
      if (!removeCurrent && !removePending) return watchOrigin();
      if (pendingTurn) cancel();
      if (removeCurrent) state.origin = null;
      if (removeCurrent) resultNote = toolLabel = '';
      if (removePending) proposal = null;
      selected = -1;
      stopSpeech();
      render();
      if (!proposal && !voicePhase && !picking && !locating) status('expired');
      watchOrigin();
    }, Math.max(0,Math.min(...times) + GPS_AGE - Date.now()));
  }
  function commit(next) {
    resultNote = '';
    toolLabel = '';
    state = next;
    selected = -1;
    watchOrigin();
    render();
  }
  function propose(origin) {
    cancel();
    proposal = origin;
    watchOrigin();
    render();
    status(origin.warning || 'confirm');
  }
  function accept() {
    if (!proposal) return;
    const origin = proposal;
    cancel();
    if (origin.time && Date.now() - origin.time >= GPS_AGE) {
      render();
      return status('expired');
    }
    commit({...state,origin});
  }
  function locate() {
    cancel();
    render();
    if (!window.isSecureContext) return status('secure');
    if (!navigator.geolocation) return status('missing');
    locating = true;
    status('locating');
    const own = revision;
    function fail(key) {
      if (revision !== own) return;
      cancel();
      status(key);
    }
    gpsTimer = setTimeout(() => fail('timeout'),12000);
    try {
      navigator.geolocation.getCurrentPosition(position => {
        if (revision !== own) return;
        const origin = locationProposal(position);
        if (!origin) return fail('missing');
        propose(origin);
      }, e => fail(({1:'denied',3:'timeout'})[e.code] || 'missing'),
      {enableHighAccuracy:true,maximumAge:0,timeout:10000});
    } catch { fail('missing'); }
  }
  function pick() {
    cancel();
    render();
    if (bridge.measuring()) return status('measuring');
    bridge.beforePick();
    picking = true;
    map.getContainer().classList.add('ma-picking');
    status('picking');
  }
  function picked(event) {
    if (!picking || bridge.measuring()) return;
    const {lng,lat} = event.lngLat.wrap();
    // Complete after every listener has seen the picking flag.
    const own = revision;
    queueMicrotask(() => {
      if (own !== revision) return;
      if (Math.abs(lat) > 85) { cancel(); status('missing'); return; }
      propose({point:[lng,lat],source:'place'});
    });
  }

  function render() {
    clearMap();
    el('last').hidden = !last;
    el('last').textContent = last;
    const origin = proposal || state.origin;
    const zones = proposal ? [] : alternatives(state);
    const originName = origin?.name || (origin && t(origin.source));
    const filters = [state.species || t('all'),
      state.day && new Date(state.day).toLocaleDateString(locale(language),{timeZone:'UTC',weekday:'short',day:'numeric',month:'short'}),
      state.radius+' km'].filter(Boolean).join(' · ');
    el('answer').textContent = proposal ? t('confirm') : resultNote ? t(resultNote) : zones.length ? t('zones') :
      state.searching ? t('prompt') : t('welcome');
    el('summary').textContent = state.searching ? filters + (origin ? '' : '. '+t('promptHelp')) : t('hint');
    el('sample').hidden = state.searching || !!proposal;
    el('position').hidden = !origin;
    el('remove').hidden = !state.origin || !!proposal;
    el('navigation').hidden = !zones.length && !previous;
    el('fit').hidden = !zones.length;
    el('back').hidden = !previous;
    el('cards').replaceChildren();
    if (origin && (!panel.hidden || folded)) {
      const details = [originName];
      if (origin.name) details.push(t('town'));
      details.push(origin.point.slice().reverse().map(v => v.toFixed(5)).join(', '));
      if (origin.time || origin.capturedAt) {
        details.push(origin.time ? new Date(origin.time).toLocaleTimeString(locale(language)) :
          new Date(origin.capturedAt).toLocaleString(locale(language)));
        if (origin.accuracy) details.push(t('precision')+' ±'+Math.ceil(origin.accuracy)+' m');
        if (origin.accuracy > 100) details.push(t('approx'));
        if (zones.some(z => state.radius-z.km <= origin.accuracy/1000)) details.push(t('edge'));
      }
      el('position').textContent = details.join(' · ');
      addMarker(origin.point,-1,originName);
      drawRange();
      zones.forEach(({point,km},index) => {
        const card = document.createElement('button');
        card.textContent = t('zone')+' '+(index+1)+' · '+km.toLocaleString(locale(language),{maximumFractionDigits:2})+' km';
        card.setAttribute('aria-pressed',String(selected === index));
        card.onclick = () => focus(index);
        el('cards').append(card);
        addMarker(point,index,card.textContent);
      });
    } else el('position').textContent = '';
    status(notice);
  }
  function reset() {
    cancel();
    clearTimeout(expiry);
    if (previous) map.jumpTo(previous);
    previous = null;
    input.value = last = '';
    dictated = false;
    commit(initial());
  }
  async function submit(e) {
    e.preventDefault();
    const text = input.value.trim();
    if (!text || take || pendingTurn) return;
    const automatic = dictated && el('auto').checked;
    let turn;
    if (bridge.qwen) {
      const offered = proposal;
      cancel();
      proposal = offered;
      watchOrigin();
      toolLabel = '';
      const controller = new AbortController();
      pendingTurn = controller;
      const own = revision;
      status('thinking');
      const timeout = setTimeout(() => controller.abort(),32000);
      try {
        const data = bridge.qwen.context(text,language,state,proposal,selected);
        const reply = await bridge.qwen.ask(data,controller.signal);
        if (revision !== own) return;
        turn = reply.error ? {error:reply.error} :
          bridge.qwen.resolve(reply.plan,text,state,calendar(bridge.timezone()));
        if (proposal && ['first','second','compare','fit'].includes(turn.action)) turn = {error:'empty'};
      } catch {
        if (revision !== own) return;
        turn = {error:'offline'};
      } finally {
        clearTimeout(timeout);
        if (pendingTurn === controller) pendingTurn = null;
      }
      if (turn.error) {
        status(turn.error);
        input.select();
        return;
      }
      resultNote = '';
    } else turn = interpret(text,state,calendar(bridge.timezone()));
    if (turn.action === 'accept' && proposal) {
      if (proposal.source === 'fixed') return status(proposal.warning);
      input.value = '';
      dictated = false;
      accept();
      return;
    }
    cancel();
    render();
    if (turn.error) { input.select(); return status(turn.error); }
    input.blur();
    input.value = '';
    dictated = false;
    if (turn.action) {
      const zoom = delta => {
        rememberView();
        map.zoomTo(map.getZoom()+delta,{duration:0});
        render();
      };
      const actions = {reset,back,fit:()=>focus(-1),first:()=>focus(0),second:()=>focus(1),
        zoomIn:()=>zoom(1),zoomOut:()=>zoom(-1),
        compare:()=>{resultNote='comparison';render();},
        explain:()=>{resultNote='explanation';render();},
        read:speak,stop:stopSpeech,accept:()=>status('empty')};
      actions[turn.action]();
      if (bridge.qwen && !notice && turn.action !== 'reset') { toolLabel = turn.action; updateVoice(); }
      if (automatic && ['compare','explain'].includes(turn.action)) speak();
      return;
    }
    last = text;
    if (turn.propose) propose(turn.propose);
    else {
      const next = turn.next;
      if (next.origin?.time && Date.now()-next.origin.time >= GPS_AGE) {
        next.origin = null;
        status('expired');
      }
      if (turn.nearby) next.origin = null;
      commit(next);
    }
    if (bridge.qwen) { toolLabel = 'search'; updateVoice(); }
    el('body').scrollTop = 0;
    if (automatic) speak();
  }
  function fold(keepMarkers = false) {
    if (panel.hidden && !folded) return;
    cancel();
    folded = keepMarkers && !!state.origin;
    panel.hidden = true;
    toggle.hidden = false;
    toggle.setAttribute('aria-expanded','false');
    render();
  }
  function open() {
    bridge.beforeOpen();
    window.speechSynthesis?.getVoices?.();
    folded = false;
    panel.hidden = false;
    toggle.hidden = true;
    toggle.setAttribute('aria-expanded','true');
    render();
    el('fold').focus({preventScroll:true});
  }
  function refreshLanguage() {
    const next = manualLanguage ? lang.value : bridge.language();
    if (language === next && root.lang === next) return;
    if (language !== next) { cancel(); language = next; }
    root.lang = lang.value = language;
    root.querySelectorAll('[data-label]').forEach(node => { node.textContent = t(node.dataset.label); });
    panel.ariaLabel = t('title');
    lang.ariaLabel = t('language');
    input.ariaLabel = input.placeholder = t('write');
    el('last').title = t('edit');
    for (const key of ['close','fold','reset','send']) tool(key,key);
    tool('remove','remove','close');
    render();
  }

  toggle.onclick = open;
  el('form').onsubmit = submit;
  el('sample').onclick = () => { input.value = t('sample'); dictated = false; el('form').requestSubmit(); };
  el('last').onclick = () => { input.value = last; dictated = false; input.focus(); };
  el('close').onclick = () => { fold(); reset(); toggle.focus({preventScroll:true}); };
  el('fold').onclick = () => { fold(true); toggle.focus({preventScroll:true}); };
  el('reset').onclick = reset;
  el('mic').onclick = mic;
  el('read').onclick = () => speech || waitingForVoice !== null ? stopSpeech() : speak();
  el('cancel').onclick = () => {
    const pending = (take || pendingTurn) && proposal;
    cancel();
    if (pending) { proposal = pending; watchOrigin(); status(pending.warning || 'confirm'); }
    render();
  };
  el('pick').onclick = pick;
  el('gps').onclick = locate;
  el('accept').onclick = accept;
  el('remove').onclick = () => { cancel(); commit({...state,origin:null}); };
  el('fit').onclick = () => focus(-1);
  el('back').onclick = back;
  lang.onchange = () => { manualLanguage = true; refreshLanguage(); };
  panel.onkeydown = e => {
    if (e.key !== 'Escape') return;
    e.stopPropagation();
    if (proposal || picking || locating || take || pendingTurn) el('cancel').click();
    else el('fold').click();
  };
  listen(document,'visibilitychange',() => {
    if (document.hidden) { cancel(); render(); }
  });
  listen(document,'keydown',e => {
    if (e.key === 'Escape' && picking && !panel.contains(e.target)) el('cancel').click();
  });
  // Keep the composer above software keyboards without resizing the shared map.
  function viewport() {
    const view = window.visualViewport;
    const inset = view && view.scale === 1 ? Math.max(0,innerHeight - view.height - view.offsetTop) : 0;
    root.style.setProperty('--ma-inset', inset+'px');
  }
  listen(window.visualViewport,'resize',viewport);
  listen(window.visualViewport,'scroll',viewport);
  viewport();
  map.on('click',picked);
  map.on('style.load',drawRange);
  map.on('idle',drawRange);
  refreshLanguage();
  return {fold, refreshLanguage, get picking() {return picking;}, destroy() {
    cancel();
    clearTimeout(expiry);
    clearMap();
    eventScope.abort();
    map.off('click',picked);
    map.off('style.load',drawRange);
    map.off('idle',drawRange);
    root.remove();
  }};
}
