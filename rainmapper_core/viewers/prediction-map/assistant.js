import {initial, interpret, alternatives, calendar, locationProposal, GPS_AGE, ring, words} from './assistant-demo.js';
import {record, localVoice, locale} from './assistant-voice.js';
import {label} from './assistant-labels.js';
import {locationCommand, habitatCommand, destinations, areaCard, monthName, calendarQuestion} from './assistant-places.js';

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
  root.classList.toggle('ma-field',!!bridge.field);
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
          <div data-id="analysis" hidden><strong>Interpretación de Qwen</strong><p data-id="insight"></p></div>
          <strong data-id="answer"></strong><p data-id="summary"></p>
        </div>
        <button data-id="sample" data-label="sample"></button>
        <div data-id="cards" class="ma-row"></div>
        <div data-id="destinations"></div>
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
        <div data-id="notice" role="status"></div>
        <div class="ma-row" data-id="confirmation">
          <button data-id="accept" class="ma-primary" data-label="accept"></button>
          <button data-id="cancel" data-label="cancel"></button>
        </div>
        <form data-id="form">
          <button type="button" data-id="mic"></button>
          <textarea data-id="input" rows="2" enterkeyhint="send" autocomplete="off" spellcheck="false" maxlength="320" required></textarea>
          <div class="ma-voice">
            <button type="button" data-id="read"></button>
            <label><input data-id="auto" type="checkbox"><span data-label="auto"></span></label>
          </div>
          <button type="submit" class="ma-primary" data-id="send"></button>
        </form>
        <div class="ma-meta">
          <small data-id="engine" hidden></small>
          <small data-id="voice"></small>
        </div>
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
  let language = bridge.field ? 'es' : bridge.language(), manualLanguage = false;
  if (bridge.field) lang.disabled = true;
  let evidence = '', insight = '', fieldScope = null;
  let mapped = null, closeDestination = null, recordScope = null;
  let forecastController = null;
  let awaitingYear = null;
  let awaitingSpecies = null;
  let followup = null;
  const fieldLabels = {
    demo:bridge.live ? 'Home Assistant' : 'Copia del Mac',
    offline:bridge.live ? 'Asistente sin conexión. Comprueba el enlace del Mac y que Qwen esté en marcha.' : '',
    write:'Escribe o dicta tu pregunta…',
    review:'Revisa y envía.',
    intro:'Elige un punto para buscar zonas con hallazgos cercanos.',
    sample:'Muéstrame la última observación de níscalos',
    example:'Prueba «Muéstrame las zonas favorables del Predictor para rovellones».',
    hint:'Pregunta por observaciones, condiciones o zonas del Predictor.',
    forecastSpecies:'¿Qué especie quieres buscar? También puedes pedir «setas» para consultar todas.',
    forecastArea:'¿Desde qué municipio y en qué radio de 1 a 200 km quieres buscar?',
    fieldRadius:'Elige una distancia entre 1 y 200 km.',
    tooLong:'La consulta completa supera los 320 caracteres. Acorta la respuesta o inicia una nueva consulta.',
  };
  const t = key => (bridge.field && fieldLabels[key]) || label(language,key);
  const eventScope = new AbortController();
  const auto = el('auto');
  try { auto.checked = localStorage.getItem('rainmapper.handsFree') === '1'; } catch {}
  auto.onchange = () => {
    try { localStorage.setItem('rainmapper.handsFree',auto.checked ? '1' : '0'); } catch {}
    if (!auto.checked) stopSpeech();
  };
  const handsFree = () => dictated && auto.checked;
  const listen = (target, type, fn) => target?.addEventListener(type, fn, {signal:eventScope.signal});

  function sizeEditor() {
    if (!input.clientWidth) return;
    const scroll = input.scrollTop;
    input.style.height = 'auto';
    const border = input.offsetHeight - input.clientHeight;
    input.style.height = (input.scrollHeight + border)+'px';
    input.style.setProperty('--editor-height',input.offsetHeight+'px');
    input.scrollTop = scroll;
  }
  function setDraft(value) {
    input.value = value;
    input.scrollTop = 0;
    sizeEditor();
  }
  listen(input,'input',sizeEditor);
  listen(input,'input',()=>{dictated=false;});
  listen(input,'keydown',event => {
    if (event.key !== 'Enter' || event.shiftKey || event.isComposing) return;
    event.preventDefault();
    el('form').requestSubmit();
  });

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
  function speak(waitForList = true, message = '') {
    stopSpeech();
    playbackNotice = '';
    status(notice);
    if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) return playbackError('readError');
    // WebKit can return an empty list while loading the system voices.
    if (waitForList && !window.speechSynthesis.getVoices().length) {
      waitingForVoice = setTimeout(() => speak(false,message), 1200);
      queuedMessage = message;
      updateVoice();
      return;
    }
    const voice = localVoice(language);
    if (!voice) return playbackError('noVoice');
    const origin = proposal || state.origin;
    const history = recordScope?.one === false;
    const text = message || [!bridge.live && t('demo'),!history && insight,el('answer').textContent,el('summary').textContent,
      history && insight,mapped?.analysis,
      ...(mapped?.items || []).map(item=>item.label),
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
  let queuedMessage = '';
  listen(window.speechSynthesis,'voiceschanged',() => {
    if (!localVoice(language)) return;
    if (waitingForVoice !== null) speak(false,queuedMessage);
    else if (playbackNotice === 'noVoice') playbackError('');
  });
  let linkNotice = '', linkTimer, linkCheck;
  function showLink(key) {
    linkNotice = key;
    root.classList.toggle('ma-disconnected',!!key);
    const suffix = key === 'mapAccess' ? ' · Sin acceso' : key ? ' · Sin conexión' : '';
    toggle.querySelector('span').textContent = t('title') + suffix;
    renderNotice();
  }
  function renderNotice() {
    el('notice').textContent = [notice || linkNotice,playbackNotice].filter(Boolean).map(t).join(' ');
  }
  // HA reports the existing Mac connection. The preview's warmup actually runs
  // the model, so only call that one on explicit open.
  async function checkLink() {
    clearTimeout(linkTimer);
    if (document.hidden || linkCheck || eventScope.signal.aborted) return;
    const controller = new AbortController();
    linkCheck = controller;
    const timeout = setTimeout(()=>controller.abort(),5000);
    const info = await bridge.qwen.warmup(controller.signal);
    clearTimeout(timeout);
    linkCheck = null;
    if (document.hidden || eventScope.signal.aborted) return;
    if (info?.online === true) showLink('');
    else showLink(info?.error === 'mapAccess' ? 'mapAccess' : 'offline');
    linkTimer = setTimeout(checkLink,30000);
  }
  function status(key = '') {
    if (bridge.live && key === 'offline') {
      showLink('offline');
      key = '';
    }
    notice = key;
    panel.classList.toggle('ma-selecting',picking);
    renderNotice();
    el('accept').hidden = !proposal;
    el('accept').textContent = t(proposal?.source === 'fixed' ? 'acceptFixed' : 'accept');
    el('accept').disabled = !!voicePhase || !!pendingTurn;
    el('confirmation').hidden = !(proposal || picking || locating || voicePhase || pendingTurn);
    updateVoice();
  }
  function clarify(key) {
    status(key);
    if (handsFree() && !folded && !panel.hidden) speak(true,t(key));
  }
  function cancel() {
    revision++;
    forecastController?.abort();
    forecastController = null;
    closeDestination?.();
    closeDestination = mapped = recordScope = null;
    awaitingYear = null;
    awaitingSpecies = null;
    followup = null;
    fieldScope = null;
    if (evidence) {
      insight = evidence = last = '';
      render();
    }
    if (el('destinations').childElementCount) render();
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
    const pendingYear = awaitingYear;
    const pendingSpecies = awaitingSpecies;
    const pendingQuestion = followup;
    const previousScope = fieldScope, previousRecords = recordScope, previousMap = mapped;
    cancel();
    awaitingYear = pendingYear;
    awaitingSpecies = pendingSpecies;
    followup = pendingQuestion;
    recordScope = previousRecords;
    mapped = previousMap;
    fieldScope = previousScope;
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
        setDraft(text);
        dictated = true;
        status(auto.checked ? '' : 'review');
        if (auto.checked) el('form').requestSubmit();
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
    if (!proposal && (state.searching || mapped?.searchRadius)) sizes.push([mapped?.searchRadius || state.radius, '#036a72']);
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
    panel.classList.toggle('ma-welcome',!proposal && !state.searching && !mapped &&
      !evidence && !awaitingSpecies && !awaitingYear && !followup && !resultNote);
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
    if (mapped?.kind === 'forecast' || recordScope?.one === false) el('summary').after(el('analysis'));
    else el('answer').before(el('analysis'));
    el('analysis').hidden = !(mapped?.analysis || insight);
    el('insight').textContent = mapped?.analysis || insight;
    if (evidence) {
      el('answer').textContent = bridge.live ? 'Rainmapper · Home Assistant' : 'Rainmapper · Copia local del Mac';
      el('summary').textContent = evidence;
      el('sample').hidden = true;
    }
    el('position').hidden = !origin;
    el('remove').hidden = !state.origin || !!proposal;
    el('navigation').hidden = !zones.length && !previous;
    el('fit').hidden = !zones.length;
    el('back').hidden = !previous;
    el('cards').replaceChildren();
    const list = el('destinations');
    list.replaceChildren();
    if (followup) {
      el('answer').textContent = followup.question;
      el('summary').textContent = followup.radius ? 'Indica de 1 a 200 km en línea recta.' : '';
      el('sample').hidden = true;
      const cancelButton = document.createElement('button');
      cancelButton.type = 'button';
      cancelButton.textContent = 'Nueva consulta';
      cancelButton.onclick = () => { cancel(); last = ''; render(); input.focus(); };
      list.append(cancelButton);
    } else if (awaitingSpecies) {
      const {names,scientific} = awaitingSpecies.suggestion;
      el('answer').textContent = '¿Te referías a '+names[0]+'?';
      el('summary').textContent = [...new Set([...names.slice(1),scientific])].filter(name=>name!==names[0]).join(' · ');
      el('sample').hidden = true;
      const confirm = awaitingSpecies.command.kind === 'forecast' ? 'Sí, consultar el Predictor' : 'Sí, consultar';
      for (const [yes,label] of [[true,confirm],[false,'No, corregir el nombre']]) {
        const card = document.createElement('button');
        card.type = 'button';
        card.textContent = label;
        card.onclick = () => confirmSpecies(yes);
        list.append(card);
      }
    } else if (awaitingYear) {
      const {species,month,place,radius} = awaitingYear.params;
      el('answer').textContent = '¿De qué año?';
      el('summary').textContent = [species,monthName(month),place && (radius+' km de '+place)]
        .filter(Boolean).join(' · ')+'. Puedes escribir o dictar el año.';
      el('sample').hidden = true;
      const current = calendar(bridge.timezone()).getUTCFullYear();
      for (const year of [String(current),String(current-1),null]) {
        const card = document.createElement('button');
        card.type = 'button';
        card.textContent = year || 'Todos los años';
        card.onclick = () => selectYear(year);
        list.append(card);
      }
    } else if (mapped) {
      el('answer').textContent = mapped.kind === 'records' ? 'Observaciones' :
        mapped.kind === 'forecast' ? 'Predictor' : mapped.kind === 'findings' ? 'Hallazgos por zona' : 'Referencias del mapa';
      el('summary').textContent = mapped.summary;
      el('sample').hidden = true;
      if (mapped.pages) {
        const nav = document.createElement('div');
        nav.className = 'ma-row';
        for (const [step,key] of [[-1,'previousPage'],[1,'nextPage']]) {
          const button = document.createElement('button');
          button.type = 'button';
          button.textContent = t(key);
          button.disabled = step < 0 ? mapped.pages.page === 1 : !mapped.pages.more;
          button.onclick = () => changePage(mapped,recordScope,step);
          nav.append(button);
        }
        list.append(nav);
      }
      mapped.items.forEach((item,index) => {
        const card = document.createElement('button');
        card.textContent = (index+1)+' · '+item.label;
        card.onclick = () => showDestination(index);
        list.append(card);
        const marker = document.createElement('button');
        marker.className = 'ma-marker ma-saved';
        marker.title = marker.ariaLabel = card.textContent;
        marker.textContent = String(index+1);
        marker.onclick = e => { e.stopPropagation(); showDestination(index); };
        markers.push(bridge.marker(marker).setLngLat(item.point).addTo(map));
      });
    } else if (fieldScope || recordScope) {
      const card = document.createElement('button');
      card.textContent = fieldScope ? 'Ver hábitats en el mapa' :
        recordScope.one ? 'Ver última observación en el mapa' : 'Ver últimas observaciones en el mapa';
      card.onclick = () => locateResults(fieldScope ? habitatCommand(fieldScope) : recordScope);
      list.append(card);
    }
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
    last = '';
    setDraft('');
    dictated = false;
    commit(initial());
  }
  function showDestination(index) {
    if (pendingTurn || take) return;
    const item = mapped?.items[index];
    if (!item) return status('empty');
    closeDestination?.();
    rememberView();
    fold(true);
    map.jumpTo({center:item.point,zoom:Math.max(map.getZoom(),14)});
    closeDestination = mapped.kind === 'records' ? bridge.showRecord(item,mapped.revision) :
      bridge.areaPopup(item.point,areaCard(item,mapped.kind));
  }
  function selectYear(year) {
    if (!awaitingYear || pendingTurn || take) return;
    setDraft(last);
    const params = {...awaitingYear.params};
    if (year) params.year = year;
    return locateResults({...awaitingYear,params});
  }
  function showRecords(command,automatic,allowSuggestion) {
    if (!command.params.month || command.params.year) return locateResults(command,allowSuggestion);
    cancel();
    state = {...initial(),origin:state.origin};
    last = input.value.trim();
    setDraft('');
    input.blur();
    dictated = false;
    awaitingYear = command;
    render();
    el('body').scrollTop = 0;
    if (automatic) speak();
  }
  function offerSpecies(command,suggestion,automatic) {
    awaitingSpecies = {command,suggestion};
    input.blur();
    setDraft('');
    dictated = false;
    pendingTurn = null;
    status();
    render();
    el('body').scrollTop = 0;
    if (automatic) speak();
  }
  function confirmSpecies(yes) {
    if (!awaitingSpecies || pendingTurn || take) return;
    const {command,suggestion:{scientific}} = awaitingSpecies;
    setDraft(last);
    if (!yes) {
      cancel();
      input.focus();
      const start = last.toLowerCase().indexOf(command.params.species.toLowerCase());
      if (start >= 0) input.setSelectionRange(start,start+command.params.species.length);
      return;
    }
    if (command.kind === 'question') {
      const corrected = command.text.replace(command.params.species,()=>scientific);
      if (corrected.length > 320 || corrected === command.text) return clarify('unknownSpecies');
      setDraft(corrected);
      return interpretQuestion(corrected,corrected,true,false);
    }
    const params = {...command.params,species:scientific};
    return locateResults({...command,params},false);
  }
  function changePage(previous,scope,step) {
    if (!previous?.pages || !scope) return status('whichFilters');
    const page = previous.pages.page + step;
    if (page < 1 || (step > 0 && !previous.pages.more)) {
      mapped = previous;
      recordScope = scope;
      render();
      return status('pageEnd');
    }
    return locateResults({kind:'records',one:false,params:{...scope.params,page},revision:previous.revision},false);
  }
  async function locateResults(command,allowSuggestion = true) {
    if (pendingTurn || take || !command) return;
    const scope = fieldScope;
    const origin = state.origin;
    if (command.params.point && (!origin || origin.point !== command.params.point ||
        (origin.time && Date.now()-origin.time >= GPS_AGE))) return status('needPoint');
    cancel();
    state = {...initial(),origin};
    last = input.value.trim();
    const own = revision, controller = new AbortController();
    pendingTurn = controller;
    render();
    status('mapLoading');
    let timeout = setTimeout(()=>controller.abort(),15000);
    try {
      let data;
      try {
        data = await bridge.destinations(command.kind,command.params,controller.signal);
      } catch (error) {
        // A failed place lookup is not proof the user was asking for a place.
        // Retry only an explicit catalogue miss, never access or network errors.
        if (error.message === 'unknownPlace' && command.kind === 'site' && bridge.field && bridge.qwen &&
            own === revision && !controller.signal.aborted) {
          clearTimeout(timeout);
          pendingTurn = null;
          return interpretQuestion(last,calendarQuestion(last,calendar(bridge.timezone())),true);
        }
        if (error.message !== 'unknownSpecies' || !bridge.field || !allowSuggestion ||
            !['records','forecast','findings','conditions'].includes(command.kind) || own !== revision || controller.signal.aborted) throw error;
        clearTimeout(timeout);
        timeout = setTimeout(()=>controller.abort(),28000);
        status('thinking');
        const suggestion = await bridge.qwen.suggestSpecies(command.params.species,controller.signal);
        if (own !== revision || controller.signal.aborted) return;
        if (!suggestion) throw error;
        return offerSpecies(command,suggestion,handsFree());
      }
      if (own !== revision || controller.signal.aborted) return;
      const result = destinations(command,data);
      if (command.params.point) result.searchRadius = command.params.radius;
      mapped = result;
      const automatic = handsFree();
      if (command.kind === 'forecast' && data.analysis instanceof Promise) {
        forecastController = controller;
        const expiry = setTimeout(()=>controller.abort(),30000);
        data.analysis.then(note => {
          clearTimeout(expiry);
          if (forecastController === controller) forecastController = null;
          if (own !== revision || mapped !== result) return;
          if (note === null) {
            reset();
            return status('mapAccess');
          }
          if (note && !controller.signal.aborted) {
            result.analysis = note;
            // Append prose without rebuilding the active map, cards or first reading.
            el('insight').textContent = note;
            el('analysis').hidden = false;
          }
          if (automatic && auto.checked && !folded && !speech && !panel.hidden) speak();
        });
      }
      if (command.kind === 'conditions') fieldScope = scope;
      if (command.kind === 'records') {
        const {page,...params} = command.params;
        recordScope = {kind:'records',params,one:true};
      }
      input.blur();
      setDraft('');
      dictated = false;
      pendingTurn = null;
      status();
      render();
      el('body').scrollTop = 0;
      if (automatic && !forecastController) speak();
      if (!result.items.length) return;
      if (result.items.length === 1) {
        if (!automatic) return showDestination(0);
        rememberView();
        return map.jumpTo({center:result.items[0].point,zoom:Math.max(map.getZoom(),14)});
      }
      rememberView();
      const xs = result.items.map(item=>item.point[0]), ys = result.items.map(item=>item.point[1]);
      map.fitBounds([Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)],
        {padding:padding(),maxZoom:14,duration:0});
      render();
    } catch (error) {
      if (own === revision) {
        cancel();
        render();
        clarify(['mapAccess','offline','busy','unknownSpecies','unknownPlace','noRecords','whichFilters','recordsChanged'].includes(error.message) ? error.message : 'mapMissing');
      }
    } finally {
      clearTimeout(timeout);
      if (pendingTurn === controller) {pendingTurn = null; status('mapMissing');}
    }
  }
  async function submit(e) {
    e.preventDefault();
    const draft = input.value.trim().replace(/[\r\n]+/g,' ');
    if (!draft || take || pendingTurn) return;
    const entered = bridge.field ? calendarQuestion(draft,calendar(bridge.timezone())) : draft;
    if (followup) {
      const text = bridge.qwen.completeQuestion(followup,entered);
      if (text.length > 320) return status('tooLong');
      if (followup.radius && /^\d+\s*(?:km)?$/.test(words(entered)) &&
          !(parseInt(entered,10) >= 1 && parseInt(entered,10) <= 200)) return status('fieldRadius');
      setDraft(text);
      return interpretQuestion(text,text,false);
    }
    if (awaitingSpecies) {
      const answer = words(entered);
      if (['si','confirmo','yes'].includes(answer)) return confirmSpecies(true);
      if (answer === 'no') return confirmSpecies(false);
    }
    if (awaitingYear) {
      const answer = words(entered);
      if (['todos','todos los anos','tots','tots els anys','all','all years'].includes(answer)) return selectYear(null);
      if (/^\d+$/.test(answer)) {
        if (answer.length === 4 && Number(answer) >= 1900 && Number(answer) <= 2100) return selectYear(answer);
        return status('whichFilters');
      }
    }
    const fieldReady = language === 'es' && !state.searching && (bridge.field || !state.origin) && !proposal;
    if (fieldReady) {
      const phrase = words(entered);
      if (mapped) {
        const ordinal = phrase.match(/^(?:(?:muestrame|ensename|senala|llevame a|ruta a) )?(?:la )?(primera|segunda|tercera|cuarta|quinta)$/);
        if (ordinal) {
          setDraft('');
          return showDestination(['primera','segunda','tercera','cuarta','quinta'].indexOf(ordinal[1]));
        }
      }
      if (/^(?:muestrame|ensename|senalame|ver) (?:las zonas|las alternativas|en el mapa|los habitats)(?: en el mapa)?$/.test(phrase) && fieldScope)
        return locateResults(habitatCommand(fieldScope));
      const command = locationCommand(entered);
      if (command?.repeatLast) return recordScope ? locateResults(recordScope) : status('whichSpecies');
      // Free-form observation questions, including the latest, belong to Qwen.
      if (command && !(bridge.field && command.kind === 'records') &&
          !(bridge.field && mapped?.pages && command.kind === 'site')) return locateResults(command);
    }
    return interpretQuestion(draft,entered,fieldReady);
  }
  async function interpretQuestion(draft,entered,fieldReady,allowSuggestion=true) {
    const text = bridge.qwen && fieldReady
      ? bridge.qwen.fieldQuestion(entered, fieldScope) : entered;
    if (!text) return status('unclear');
    const automatic = handsFree();
    let turn;
    if (bridge.qwen) {
      const offered = proposal, previous = mapped, scope = recordScope;
      cancel();
      proposal = offered;
      watchOrigin();
      toolLabel = '';
      const controller = new AbortController();
      pendingTurn = controller;
      const own = revision;
      status('thinking');
      let timeout = setTimeout(() => controller.abort(),32000);
      try {
        const data = bridge.qwen.context(text,language,bridge.field ? initial() : state,proposal,selected);
        if (bridge.field && previous?.pages) data.recordPage = previous.pages.page;
        const reply = await bridge.qwen.ask(data,controller.signal, partial => {
          if (revision !== own || data.phase !== 'start' || controller.signal.aborted) return;
          evidence = partial;
          render();
          el('body').scrollTop = 0;
        },bridge.field && state.origin && (!state.origin.time || Date.now()-state.origin.time < GPS_AGE)
          ? state.origin.point : undefined);
        if (revision !== own) return;
        if (bridge.live && (reply.plan || reply.species) && linkNotice) showLink('');
        if (bridge.field && allowSuggestion && reply.error === 'unknownSpecies' && reply.species) {
          clearTimeout(timeout);
          timeout = setTimeout(()=>controller.abort(),28000);
          const suggestion = await bridge.qwen.suggestSpecies(reply.species,controller.signal);
          if (revision !== own) return;
          if (suggestion) {
            last = draft;
            return offerSpecies({kind:'question',text,params:{species:reply.species}},suggestion,automatic);
          }
        }
        turn = reply.error ? {error:reply.error} :
          bridge.qwen.resolve(reply.plan,text,state,calendar(bridge.timezone()),bridge.field);
        if (proposal && ['first','second','compare','fit'].includes(turn.action)) turn = {error:'empty'};
      } catch (error) {
        if (revision !== own) return;
        turn = {error:controller.signal.aborted ? 'queryTimeout' :
          ['busy','mapAccess','offline'].includes(error.message) ? error.message : 'sourceUnavailable'};
      } finally {
        clearTimeout(timeout);
        if (pendingTurn === controller) pendingTurn = null;
      }
      if (turn.error) {
        if (evidence) cancel();
        clarify(turn.error);
        return;
      }
      resultNote = '';
      if (turn.question) {
        followup = {input:text,question:turn.question,radius:turn.radius};
        last = draft;
        input.blur();
        setDraft('');
        dictated = false;
        status();
        render();
        el('body').scrollTop = 0;
        if (automatic) speak();
        return;
      }
      if (turn.pageStep) return changePage(previous,scope,turn.pageStep);
      if (turn.mapCommand) return turn.mapCommand.kind === 'records'
        ? showRecords(turn.mapCommand,automatic,allowSuggestion) : locateResults(turn.mapCommand,allowSuggestion);
    } else turn = interpret(text,state,calendar(bridge.timezone()));
    if (turn.action === 'accept' && proposal) {
      if (proposal.source === 'fixed') return status(proposal.warning);
      setDraft('');
      dictated = false;
      accept();
      return;
    }
    cancel();
    render();
    if (turn.error) return clarify(turn.error);
    input.blur();
    setDraft('');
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
    last = draft;
    if (turn.evidence) {
      evidence = turn.evidence;
      fieldScope = turn.scope || null;
      recordScope = turn.recordScope || null;
      insight = turn.analysis || '';
      render();
      el('body').scrollTop = 0;
      if (automatic) speak();
      return;
    }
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
    if (keepMarkers && mapped && !pendingTurn && !take) stopSpeech();
    else cancel();
    folded = keepMarkers && (!!state.origin || !!mapped);
    panel.hidden = true;
    toggle.hidden = false;
    toggle.setAttribute('aria-expanded','false');
    render();
  }
  function open() {
    closeDestination?.();
    closeDestination = null;
    bridge.beforeOpen();
    if (bridge.live) checkLink();
    else bridge.qwen?.warmup();
    window.speechSynthesis?.getVoices?.();
    folded = false;
    panel.hidden = false;
    sizeEditor();
    toggle.hidden = true;
    toggle.setAttribute('aria-expanded','true');
    render();
    el('fold').focus({preventScroll:true});
  }
  function refreshLanguage() {
    const next = bridge.field ? 'es' : manualLanguage ? lang.value : bridge.language();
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
  el('sample').onclick = () => { setDraft(t('sample')); dictated = false; el('form').requestSubmit(); };
  el('last').onclick = () => {
    if (followup) cancel();
    setDraft(last);
    dictated = false;
    input.focus();
  };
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
    else if (bridge.live) checkLink();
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
  listen(window,'resize',sizeEditor);
  listen(window.visualViewport,'scroll',viewport);
  viewport();
  map.on('click',picked);
  map.on('style.load',drawRange);
  map.on('idle',drawRange);
  refreshLanguage();
  if (bridge.live) checkLink();
  return {fold, refreshLanguage, get picking() {return picking;}, destroy() {
    clearTimeout(linkTimer);
    linkCheck?.abort();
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
