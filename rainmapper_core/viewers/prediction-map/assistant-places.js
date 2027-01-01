// Explicit map commands use the signed-in viewer. Neither a model nor a chat
// transcript can supply a coordinate, an observation ID or an external URL.
import {words} from './assistant-demo.js';

function monthNames(locale) {
  const fmt = new Intl.DateTimeFormat(locale,{month:'long'});
  return Array.from({length:12},(_,i)=>words(fmt.format(new Date(2000,i,1))));
}
const months = monthNames('es');
export const monthName = n => months[Number(n)-1];
const monthIds = new Map([['setiembre','9']]);
const currentYearNames = [];
for (const locale of ['es','ca','en']) {
  monthNames(locale).forEach((name,i)=>monthIds.set(name,String(i+1)));
  currentYearNames.push(new Intl.RelativeTimeFormat(locale,{numeric:'auto'}).format(0,'year'));
}
const yearPattern = new RegExp(String.raw`(?<![\p{L}\d])(` + currentYearNames.join('|') +
  String.raw`)(?![\p{L}\d])`, 'giu');

// Anchor relative calendar terms before asking for a tool. Preserve the draft
// and validate the proposed number against the same anchored question.
export function calendarQuestion(input,today) {
  return input.normalize('NFC').replace(/\s+/gu,' ').replace(yearPattern,String(today.getUTCFullYear()));
}

// Verify the model's interpretation independently of word order or language.
export function recordPeriod(input, mes, anio) {
  const tokens = words(input).split(/[^\p{L}\d]+/u);
  const dates = tokens.filter(token=>monthIds.has(token));
  const years = tokens.filter(token=>/^\d{4}$/.test(token));
  const month = typeof mes === 'string' && monthIds.get(words(mes));
  if (dates.length !== Number(mes !== undefined) ||
      (dates.length && month !== monthIds.get(dates[0])) ||
      years.length !== Number(anio !== undefined) ||
      (years.length && (!Number.isInteger(anio) || anio < 1900 || anio > 2100 || String(anio) !== years[0])))
    return null;
  return {...(month ? {month} : {}),...(anio ? {year:String(anio)} : {})};
}

export function locationCommand(input) {
  let text = words(input).replace(/,? por favor$/, '');
  const show = /^(?:muestra(?:me)?|ensena(?:me)?|senala(?:me)?|situa(?:me)?|marca(?:me)?|ver|lleva(?:me)? a) (?:en el mapa )?/;
  const explicit = show.test(text) || text.endsWith(' en el mapa');
  text = text.replace(show,'').replace(/ en el mapa$/, '');
  if (!explicit && !/^(?:predictor|donde .*predictor)\b/.test(text)) return null;
  if (text === 'la ultima' || text === 'la ultima observacion') return {repeatLast:true};
  const params = {};
  const obs = text.replace(/^la ultima de /,'la ultima observacion de ')
    .match(/^(?:la |las )?(ultima |ultimas )?(?:observacion(?:es)?|registros?) de (.+)$/);
  if (obs) text = obs[2];
  const trailingDay = text.match(/ (hoy|manana)$/);
  if (trailingDay) text = text.slice(0,trailingDay.index);
  const near = text.match(/ (?:a|en|en un radio de) (\d+) (?:km|kilometros) de (.+)$/);
  if (near) {
    params.place = near[2];
    params.radius = near[1];
    text = text.slice(0,near.index);
  }
  if (obs) {
    const year = text.match(/ (?:en|del?) (\d{4})$/);
    if (trailingDay) return null;
    params.species = year ? text.slice(0,year.index) : text;
    if (year) params.year = year[1];
    if (!recordPeriod(input,undefined,params.year ? Number(params.year) : undefined)) return null;
    return {kind:'records',params,one:obs[1] === 'ultima '};
  }
  const day = text.match(/ (hoy|manana)$/);
  if (day) text = text.slice(0,day.index);
  if (day && trailingDay) return null;
  const pred = text.match(/^(?:(?:las )?zonas (?:favorables )?(?:del|segun el) predictor|(?:el )?predictor|donde recomienda el predictor|donde (?:hay posibilidades segun el predictor|marca posibilidades el predictor|el predictor marca posibilidades))(?: (?:para|de)(?: buscar)? (.+))?$/);
  if (pred) {
    params.date = (day || trailingDay)?.[1] === 'manana' ? 'tomorrow' : 'today';
    if (pred[1]) params.species = pred[1];
    return {kind:'forecast',params};
  }
  if (day || trailingDay) return null;
  const habitat = text.match(/^(?:las )?(?:zonas con habitat compatible|zonas compatibles|alternativas de habitat) para (.+)$/);
  if (habitat) return {kind:'conditions',params:{...params,days:15,species:habitat[1]}};
  if (near || !explicit || /\b(?:primera|segunda|tercera|cuarta|quinta|ambas|dos|ultima|aqui|ubicacion|ruta|observaciones|predictor)\b/.test(text)) return null;
  if (!recordPeriod(input)) return null;
  return {kind:'site',params:{place:text.replace(/^(?:la |el )?(?:zona|area|microarea|municipio)\b *(?:de )?/,'')}};
}

export function habitatCommand(scope) {
  const params = {days:scope.dias || 15};
  if (scope.especie) params.species = scope.especie;
  if (scope.municipio) Object.assign(params,{place:scope.municipio,radius:scope.radio_km});
  return {kind:'conditions',params};
}

const forecastReasons = {
  fuera_temporada:'El Predictor marca la especie fuera de temporada. No recomienda zonas para esa fecha.',
  sin_cobertura:'Faltan datos para evaluar las zonas.',
  sin_candidatos:'No hay zonas candidatas para esta búsqueda.',
  abstencion:'El Predictor se abstiene de recomendar zonas.',
  sin_publicacion:'No hay una predicción publicada.',
  caducado:'La predicción publicada ya no está vigente.',
  fecha_sin_cobertura:'La fecha queda fuera del periodo de predicción.',
  especie_sin_modelo:'El Predictor no tiene un modelo para esta especie.'
};

export function destinations(command, data) {
  const {kind,one} = command;
  const rows = kind === 'conditions' ? data.ejemplos : data.puntos;
  if (data.consulta !== kind || !Array.isArray(rows) || rows.length > 5) throw Error('mapMissing');
  let forecastScope;
  if (kind === 'forecast') {
    const {species,place,radius} = command.params;
    forecastScope = [species,data.fecha,place && (radius+' km de '+place)].filter(Boolean).join(' · ');
    if (!['completo','parcial'].includes(data.estado)) {
      const reason = forecastReasons[data.estado] || 'Sin recomendación disponible.';
      return {kind,items:[],summary:forecastScope+'. '+reason};
    }
  }
  const items = [];
  for (const row of one ? rows.slice(0,1) : rows) {
    if (row.point === null) continue;
    if (!Array.isArray(row.point) || row.point.length !== 2 ||
        !row.point.every((v,i)=>Number.isFinite(v) && Math.abs(v) <= (i ? 85 : 180))) throw Error('mapMissing');
    const parts = [row.area, row.especie?.replaceAll('_',' ')];
    if (kind === 'findings') parts.push(Number.isFinite(row.distancia_km) && row.distancia_km+' km',row.fecha);
    if (kind === 'records') {
      if (!data.revision || !row.id || !row.fecha) throw Error('mapMissing');
      parts.unshift(row.fecha);
    }
    const label = parts.filter(Boolean).join(' · ');
    if (!label || label.length > 400) throw Error('mapMissing');
    items.push({...row,label});
  }
  const count = items.length;
  if (!count && rows.length) throw Error('mapMissing');
  const {month,year} = command.params || {};
  const page = command.params?.page || 1;
  const offset = (page-1)*5;
  if (kind === 'records' && ((data.pagina ?? 1) !== page ||
      (command.revision && command.revision !== data.revision))) throw Error('recordsChanged');
  const range = offset ? (offset+1)+'–'+(offset+count) : count;
  const period = month ? monthName(month)+' · '+(year || 'todos los años')+' · ' :
    year ? year+' · ' : '';
  const summary = kind === 'findings' ?
    [data.especie,period.replace(/ · $/,''),command.params.radius && command.params.radius+' km en línea recta desde '+(command.params.place || 'el punto elegido'),
     data.zonas ? count+' de '+data.zonas+' zonas con presencia' : 'Sin zonas con presencia registrada',
     data.sin_zona && data.sin_zona+' registros sin zona asignada'].filter(Boolean).join(' · ') :
    kind === 'records' ?
    data.especie+' · '+period+(command.params?.place ? command.params.radius+' km de '+command.params.place+' · ' : '')+
    range+' de '+data.registros+' registros con posición. Pueden incluir ausencias.' :
    kind === 'forecast' ? forecastScope+' · '+count+' de '+data.favorables+' resultados favorables.'+
      (data.estado === 'parcial' ? ' Cobertura parcial.' : '') :
    kind === 'conditions' ? count+' de '+data.con_coincidencias+' microáreas compatibles. Sin predicción de presencia.' :
    items[0]?.tipo === 'municipio' ? 'Municipio · referencia aproximada del IGN' :
    items[0]?.tipo === 'micro_area' ? 'Microárea guardada' : 'Área guardada';
  const result = {items,summary,revision:data.revision,kind};
  if (kind === 'records' && !one && count && (offset || data.registros > 5))
    result.pages = {page,more:offset+count < data.registros};
  return result;
}

export function areaCard(item, kind) {
  const body = document.createElement('section');
  body.className = 'ma-destination';
  const title = document.createElement('strong'), note = document.createElement('p'), route = document.createElement('a');
  title.textContent = item.label;
  note.textContent = kind === 'findings' ? 'Punto de observación histórica. Comprueba el acceso por carretera.' :
    item.tipo === 'municipio' ?
    'Municipio · IGN. Punto aproximado calculado con los límites municipales. Puede quedar fuera del casco urbano.' :
    (kind === 'forecast' ? 'Zona favorable del Predictor. ' :
    kind === 'conditions' ? 'Hábitat compatible. ' : item.tipo === 'micro_area' ? 'Microárea. ' : 'Área. ')+
    'Punto de referencia aproximado. Comprueba el acceso por carretera.';
  route.textContent = 'Cómo llegar con Google Maps';
  route.href = 'https://www.google.com/maps/dir/?'+new URLSearchParams({api:'1',destination:item.point[1]+','+item.point[0]});
  route.target = '_blank';
  route.rel = 'noopener noreferrer';
  body.append(title,note,route);
  return body;
}
