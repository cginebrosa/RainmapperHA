// Mac preview only. Qwen chooses the tool. Coordinates, calendar arithmetic,
// catalog resolution and execution stay in Rainmapper.
import {alternatives, places, weekdays, words} from './assistant-demo.js';

export function context(text, lang, state, proposal, selected) {
  const zones = proposal ? [] : alternatives(state).map(zone => Number(zone.km.toFixed(2)));
  const phase = proposal ? 'confirm' : zones.length ? 'results' :
    state.searching ? 'origin' : state.origin ? 'ready' : 'start';
  return {text, lang, phase, species:state.species, day:state.day, radius:state.radius,
    zones, selected:zones.length ? selected + 1 : 0};
}

const species = ['camagrocs','rovellons','ceps'];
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
const nearby = /\b(cerca de mi|aqui|prop meu|meva ubicacio|near me|mi ubicacion|gps|my location)\b/;
const kmUnit = /\b(?:kilometros?|quilometres?|kilomet(?:er|re)s?)\b|km\b/;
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

export function resolve(plan, input, state, today) {
  const {tool, args} = plan || {};
  if (!args || typeof args !== 'object' || Array.isArray(args)) return ambiguous;
  const text = words(input);
  const keys = Object.keys(args);
  if (tool === 'aclarar') return {error:args.motivo === 'fuera' ? 'scope' :
    args.motivo === 'ubicacion' ? 'choose' : 'unclear'};
  if (tool === 'buscar') {
    if (!keys.every(k => ['salida','destino','especie','dia','radio'].includes(k) &&
      typeof args[k] === 'string' && args[k].trim())) return ambiguous;
    return search(args,state,today,text);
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

export async function ask(data, signal) {
  const response = await fetch('/assistant-preview/interpret', {
    method:'POST', cache:'no-store', credentials:'omit', redirect:'error', signal,
    headers:{'Content-Type':'application/json'}, body:JSON.stringify(data),
  });
  if (response.status === 429) return {error:'busy'};
  if (response.status === 422) return ambiguous;
  if (!response.ok) return {error:'offline'};
  return response.json();
}
