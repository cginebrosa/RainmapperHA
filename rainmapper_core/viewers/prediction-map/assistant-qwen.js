// Qwen chooses the tool. Coordinates, calendar arithmetic,
// catalog resolution and execution stay in Rainmapper.
import {alternatives, places, weekdays, words} from './assistant-demo.js';
import {recordPeriod} from './assistant-places.js';

export function context(text, lang, state, proposal, selected) {
  const zones = proposal ? [] : alternatives(state).map(zone => Number(zone.km.toFixed(2)));
  const phase = proposal ? 'confirm' : zones.length ? 'results' :
    state.searching ? 'origin' : state.origin ? 'ready' : 'start';
  return {text, lang, phase, species:state.species, day:state.day, radius:state.radius,
    zones, selected:zones.length ? selected + 1 : 0};
}

const species = ['camagrocs','rovellons','ceps'];

// Only the last verified filters live in the panel. A follow-up sends a fresh
// question, never cached observations, generated text or a session identifier.
export function fieldQuestion(input, scope) {
  const text = words(input);
  const period = text.match(/^y (?:en |durante )?(?:los )?(?:ultimos )?(\d+) dias?$/);
  const distance = text.match(/^y (?:a |en |en un radio de )?(\d+) (?:km|kilometros)$/);
  const variable = text.match(/^y (?:las? |los )?(heladas|lluvia|dias con lluvia)$/);
  const alternative = /^(?:y )?(?:dame |propon |tienes )?(?:otra (?:hipotesis|explicacion)|una (?:hipotesis|explicacion) alternativa)$/.test(text);
  if (!period && !distance && !variable && !alternative) return input;
  if (!scope || (distance && !scope.municipio)) return null;
  const days = period ? Number(period[1]) : scope.dias;
  const km = distance ? Number(distance[1]) : scope.radio_km;
  if ((period && (!days || days > 30)) || (distance && (!km || km > 200))) return null;
  const target = scope.especie || 'las setas de temporada';
  const area = km ? ' a '+km+' km de '+scope.municipio : '';
  const interval = days ? ' en los últimos '+days+' días' : '';
  const focus = variable ? ' de '+variable[1] : '';
  return '¿Qué condiciones'+focus+' hay para '+target+area+interval+' sin Predictor?'+
    (alternative ? ' ¿Otra hipótesis?' : '');
}

function validScope(scope, input) {
  if (!scope || typeof scope !== 'object' || Array.isArray(scope)) return false;
  if (('municipio' in scope) !== ('radio_km' in scope)) return false;
  return Object.entries(scope).every(([key,v]) => {
    if (key === 'dias' || key === 'radio_km')
      return Number.isInteger(v) && v >= 1 && v <= (key === 'dias' ? 30 : 200);
    return ['especie','municipio'].includes(key) && typeof v === 'string' &&
      v.length <= 64 && !!words(v) && words(input).includes(words(v));
  });
}
const relatives = {hoy:0, avui:0, today:0, manana:1, dema:1, tomorrow:1, 'pasado manana':2, 'dema passat':2};
function resolveDay(value, today) {
  const day = words(value);
  const index = weekdays.findIndex(row => row.split(' ').includes(day));
  const delta = index < 0 ? relatives[day] : (index - today.getUTCDay() + 7) % 7;
  if (!Number.isInteger(delta)) return null;
  const date = new Date(today);
  date.setUTCDate(date.getUTCDate() + delta);
  return date.toISOString().slice(0,10);
}

const ambiguous = {error:'unclear'};
const nearby = /\b(cerca de mi|cercanas? a mi|a mi alrededor|aqui|prop meu|meva ubicacio|near me|mi ubicacion|mi posicion|este punto|punto marcado|gps|my location)\b/;
const kmUnit = /\b(?:kilometros?|quilometres?|kilomet(?:er|re)s?)\b|km\b/;
// Keep only the pending user request. No generated prose or map data goes back to Qwen.
export function completeQuestion(pending, answer) {
  if (!pending) return answer;
  const numeric = pending.radius && /^\d+$/.test(words(answer));
  const reply = numeric ? words(answer)+' km' : answer;
  return pending.input+' — '+reply;
}

function askDistance(place) {
  return {question:'¿Hasta cuántos kilómetros de '+(place || 'tu ubicación')+' quieres buscar?',radius:true};
}
const named = (value, names) => names.find(name => words(name) === words(value));
function search(args, state, today, text) {
  const next = {...state,searching:true};
  if (args.destino) return {error:'destination'};
  if (args.dia) {
    next.day = resolveDay(args.dia,today);
    if (!next.day) return {error:'whichDay'};
  }
  if (args.radio) {
    if (!/^\d+(?:\.\d+)? km$/.test(args.radio)) return ambiguous;
    next.radius = Number(args.radio.split(' ')[0]);
    if (next.radius < 1 || next.radius > 100) return {error:'badRadius'};
  }
  if (args.especie) {
    const name = words(args.especie);
    const match = species.find(s => s === name || s.slice(0,-1) === name);
    if (match) next.species = match;
    else if (/\b(cualquier seta|qualsevol bolet|any mushroom|da igual la especie)\b/.test(text)) next.species = null;
    else if (!['setas','bolets','mushrooms'].includes(name)) return {error:'whichSpecies'};
  }
  if (nearby.test(text)) {
    if (args.salida && !nearby.test(words(args.salida))) return ambiguous;
    next.origin = null;
    return {next, nearby:true};
  }
  if (args.salida) {
    const name = named(args.salida, Object.keys(places));
    if (!name) return {error:'unknown'};
    const origin = {source:'town', name, point:places[name]};
    if (text === words(name) && (!state.searching || state.origin)) return {propose:origin};
    next.origin = origin;
  }
  // An incomplete tool call must never silently drop an explicit constraint.
  if ((!args.radio && kmUnit.test(text)) ||
      (!args.salida && Object.keys(places).some(n => new RegExp('\\b'+words(n)+'\\b').test(text))) ||
      (!args.especie && species.some(s => new RegExp('\\b'+s.slice(0,-1)+'s?\\b').test(text))) ||
      (!args.dia && [...Object.keys(relatives),...weekdays.flatMap(w => w.split(' '))]
        .some(day => new RegExp('\\b'+day+'\\b').test(text)))) return ambiguous;
  if (!Object.keys(args).length && state.searching) return ambiguous;
  return {next};
}

// A field search uses the installed catalog and the signed-in Predictor.
// Never pass it through the demo's sample species, origins or distances.
function forecastSearch(args, today, text) {
  const {especie,dia,radio,salida,destino,todas} = args;
  if (destino || nearby.test(text) || (!radio && kmUnit.test(text)))
    return {error:'forecastArea'};
  if (salida && !radio && text.includes(words(salida))) return askDistance(salida);
  if (!!radio !== !!salida) return {error:'forecastArea'};
  if (todas ? especie : !especie || !text.includes(words(especie))) return {error:'forecastSpecies'};
  const date = dia && resolveDay(dia,today);
  if (!date || !text.includes(words(dia))) return {error:'whichDay'};
  const params = {date};
  if (!todas) params.species = especie;
  if (radio) {
    const radius = Number(radio.split(' ')[0]);
    if (!/^\d+ km$/.test(radio) || radius < 1 || radius > 200 || !text.includes(words(salida)))
      return {error:'forecastArea'};
    Object.assign(params,{place:salida,radius});
  }
  return {mapCommand:{kind:'forecast',params}};
}

export function resolve(plan, input, state, today, field = false) {
  const {tool, args} = plan || {};
  if (!args || typeof args !== 'object' || Array.isArray(args)) return ambiguous;
  const text = words(input);
  const keys = Object.keys(args);
  if (tool === 'paginar' && field && keys.length === 1 && ['anterior','siguiente'].includes(args.direccion))
    return {pageStep:args.direccion === 'siguiente' ? 1 : -1};
  if (tool === 'zonas_hallazgos' && field) {
    const {mes,anio,desde_punto=false,...scope} = args;
    const period = recordPeriod(input,mes,anio);
    if (!period || !scope.especie || typeof desde_punto !== 'boolean' || 'dias' in scope ||
        (desde_punto && scope.municipio) || desde_punto !== nearby.test(text) ||
        !validScope(desde_punto ? {especie:scope.especie} : scope,input) ||
        (desde_punto && Object.keys(scope).some(k=>!['especie','radio_km'].includes(k))) ||
        (scope.radio_km !== undefined && (!Number.isInteger(scope.radio_km) || scope.radio_km < 1 || scope.radio_km > 200)))
      return {error:'whichFilters'};
    if (desde_punto && !state.origin) return {error:'needPoint'};
    const params = {species:scope.especie};
    if (period.year) params.year = Number(period.year);
    if (period.month) params.month = Number(period.month);
    if (scope.municipio) params.place = scope.municipio;
    if (scope.radio_km) params.radius = scope.radio_km;
    if (desde_punto) params.point = state.origin.point;
    return {mapCommand:{kind:'findings',params}};
  }
  if (tool === 'mostrar_registros') {
    const {mes,anio,...scope} = args;
    const period = recordPeriod(input,mes,anio);
    if (!period || !scope.especie || 'dias' in scope || !validScope(scope,input))
      return {error:'whichFilters'};
    const params = {species:scope.especie,...period};
    if (scope.municipio) Object.assign(params,{place:scope.municipio,radius:scope.radio_km});
    return {mapCommand:{kind:'records',params,one:false}};
  }
  if (tool === 'lectura') {
    let recordScope;
    if ('registro' in args || 'historial' in args) {
      const one = 'registro' in args;
      const filters = one ? args.registro : args.historial;
      if (!filters || typeof filters !== 'object' || 'consulta' in args || (one && 'historial' in args)) return ambiguous;
      const {anio,...scope} = filters;
      if (!scope.especie || 'dias' in scope || !validScope(scope,input) ||
          (anio !== undefined && (!Number.isInteger(anio) || anio < 1900 || anio > 2100))) return ambiguous;
      const params = {species:scope.especie};
      if (anio) params.year = anio;
      if (scope.municipio) Object.assign(params,{place:scope.municipio,radius:scope.radio_km});
      recordScope = {kind:'records',params,one};
    }
    if (keys.some(key => !['texto','analisis','consulta','registro','historial'].includes(key)) ||
        ('consulta' in args && !validScope(args.consulta,input)) ||
        ('analisis' in args && (typeof args.analisis !== 'string' || args.analisis.length > 620)) ||
        typeof args.texto !== 'string' || !args.texto.trim() ||
        args.texto.length > 1100 || (!field && state.origin) || state.searching) return ambiguous;
    return {evidence:args.texto,...(args.analisis ? {analysis:args.analisis} : {}),
      ...(args.consulta ? {scope:args.consulta} : {}),...(recordScope ? {recordScope} : {})};
  }
  if (tool === 'aclarar' && field) {
    if (args.motivo === 'radio' && !kmUnit.test(text) &&
        (keys.length === 1 || (keys.length === 2 && typeof args.municipio === 'string' &&
         args.municipio.length <= 64 && words(args.municipio) && text.includes(words(args.municipio)))))
      return askDistance(args.municipio);
    if (args.motivo === 'centro' && keys.length === 1)
      return {question:'¿Desde qué municipio quieres medir la distancia?'};
    if (args.motivo === 'ambiguo' && keys.length === 2 && typeof args.pregunta === 'string' &&
        args.pregunta.length <= 180 && args.pregunta.endsWith('?') && !/[<>\x00-\x1f]|https?:\/\//i.test(args.pregunta))
      return {question:args.pregunta};
  }
  if (tool === 'aclarar') return {error:args.motivo === 'filtros' ? 'whichFilters' : args.motivo === 'fuera' ? 'scope' :
    args.motivo === 'ubicacion' ? 'choose' : 'unclear'};
  if (tool === 'buscar') {
    if (!keys.every(k => k === 'todas' ? field && args[k] === true : ['salida','destino','especie','dia','radio'].includes(k) &&
      typeof args[k] === 'string' && args[k].trim())) return ambiguous;
    return field ? forecastSearch(args,today,text) : search(args,state,today,text);
  }
  if (kmUnit.test(text) || nearby.test(text)) return ambiguous;
  if (['enfocar','comparar'].includes(tool) && !alternatives(state).length) return {error:'empty'};
  if (tool === 'enfocar' && keys.length === 1) {
    if (args.zona === '1') return {action:'first'};
    if (args.zona === '2') return {action:'second'};
    if (args.zona === 'ambas') return {action:'fit'};
  }
  if (tool === 'zoom' && keys.length === 1) {
    if (args.direccion === 'acercar') return {action:'zoomIn'};
    if (args.direccion === 'alejar') return {action:'zoomOut'};
  }
  if (tool === 'voz' && keys.length === 1) {
    if (args.modo === 'leer') return {action:'read'};
    if (args.modo === 'parar') return {action:'stop'};
  }
  if (keys.length) return ambiguous;
  switch (tool) {
    case 'volver': return {action:'back'};
    case 'comparar': return {action:'compare'};
    case 'explicar': return {action:'explain'};
    case 'reiniciar': return {action:'reset'};
    default: return ambiguous;
  }
}

function request(path, options) {
  const config = globalThis.RAINMAPPER_CONFIG?.predictionMap;
  if (config?.assistantLive) path = config.apiBase+'/assistant/'+path.split('/').pop();
  return config?.assistantField === true
    ? authFetch(path, options) : fetch(path, options);
}

export async function suggestSpecies(species, signal) {
  const response = await request('/assistant-preview/suggest-species', {
    method:'POST', cache:'no-store', credentials:'omit', redirect:'error', signal,
    headers:{'Content-Type':'application/json'}, body:JSON.stringify({species})
  });
  if ([401,403].includes(response.status)) throw Error('mapAccess');
  if (response.status === 429) throw Error('busy');
  if (response.status === 503 && (await response.json()).error === 'offline') throw Error('offline');
  if (!response.ok) return null;
  const {suggestion} = await response.json();
  const valid = value => typeof value === 'string' && value.trim() && value.length <= 100;
  if (!valid(suggestion?.scientific) || !Array.isArray(suggestion.names) ||
      !suggestion.names.length || suggestion.names.length > 2 || !suggestion.names.every(valid)) return null;
  return suggestion;
}

export function warmup(signal) {
  // Best effort only. Opening the panel never sends a turn or waits for Qwen.
  return request('/assistant-preview/warmup', {method:'POST', cache:'no-store', credentials:'omit', signal,
    redirect:'error', headers:{'Content-Type':'application/json'}})
    .then(r=>r.ok ? r.json() : {error:[401,403].includes(r.status) ? 'mapAccess' : 'offline'})
    .catch(()=>({error:'offline'}));
}

// The first line is the authorized map read. An optional second line is text only.
export async function forecastStream(response) {
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  async function line(limit, first, buffer = '') {
    while (true) {
      const {value,done} = await reader.read();
      if (done) {
        if (first) throw Error('mapMissing');
        return JSON.parse(buffer);
      }
      buffer += value;
      if (buffer.length > limit) throw Error('mapMissing');
      const end = buffer.indexOf('\n');
      if (first && end >= 0) return [JSON.parse(buffer.slice(0,end)),buffer.slice(end+1)];
    }
  }
  try {
    const [{result},tail] = await line(12288,true);
    if (result?.consulta !== 'forecast') throw Error('mapMissing');
    const analysis = line(4096,false,tail).then(({analysis,error}) => {
      if (error === 'mapAccess') return null;
      return typeof analysis === 'string' && analysis.length <= 620 ? analysis : '';
    }).catch(()=>'').finally(()=>reader.cancel().catch(()=>{}));
    return {...result,analysis};
  } catch (error) {
    reader.cancel().catch(()=>{});
    throw error;
  }
}

export async function ask(data, signal, progress, point) {
  // A confirmed origin stays with the authenticated map endpoint. HA strips it before inference.
  if (point && nearby.test(words(data.text)) && kmUnit.test(words(data.text))) data = {...data,point};
  const response = await request('/assistant-preview/interpret', {
    method:'POST', cache:'no-store', credentials:'omit', redirect:'error', signal,
    headers:{'Content-Type':'application/json'}, body:JSON.stringify(data),
  });
  if ([401,403].includes(response.status)) return {error:'mapAccess'};
  if (response.status === 504) return {error:'queryTimeout'};
  if ([400,503].includes(response.status)) {
    const {error:reason,species} = await response.json().catch(()=>null) || {};
    if (response.status === 503) return {error:reason === 'source_unavailable' ? 'sourceUnavailable' : 'offline'};
    if (reason === 'unknown_species') {
      const result = {error:'unknownSpecies'};
      if (typeof species === 'string' && species.trim() && species.length <= 64 && data.text) {
        const start = data.text.toLowerCase().indexOf(species.toLowerCase());
        const end = start + species.length;
        if (start >= 0 && !/[\p{L}\p{N}_]/u.test((data.text[start-1] || '')+(data.text[end] || '')))
          result.species = data.text.slice(start,end);
      }
      return result;
    }
    if (reason === 'need_point') return {error:'needPoint'};
    if (reason === 'no_records') return {error:'noRecords'};
    if (reason === 'unknown_place') return {error:'unknownPlace'};
    return {error:'whichFilters'};
  }
  if (response.status === 429) return {error:'busy'};
  if (response.status === 422) return ambiguous;
  if (!response.ok) return {error:'sourceUnavailable'};
  if (response.headers.get('Content-Type') === 'application/x-ndjson') {
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = '', evidence;
    try {
      while (true) {
        const {value,done} = await reader.read();
        if (done) break;
        buffer += value;
        if (buffer.length > 4096) throw Error('Oversize turn');
        const end = buffer.indexOf('\n');
        if (end < 0 || evidence) continue;
        evidence = JSON.parse(buffer.slice(0,end)).evidence;
        if (typeof evidence !== 'string' || !evidence.trim() || evidence.length > 1100) return ambiguous;
        buffer = buffer.slice(end+1);
        progress(evidence);
      }
      const reply = JSON.parse(buffer);
      if (reply.error) return reply;
      return reply.plan?.tool === 'lectura' && reply.plan.args?.texto === evidence ? reply : ambiguous;
    } finally { reader.cancel().catch(()=>{}); }
  }
  return response.json();
}
