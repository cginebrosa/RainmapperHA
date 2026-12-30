// Deliberately small, deterministic fixtures. No geocoder, worker or prediction calls.
// IGN municipalities-2026-08-10.gpkg, ST_PointOnSurface, rounded to 5 decimals.
export const places = {
  Manresa: [1.82203, 41.72313], Vic: [2.24345, 41.92069], Berga: [1.84455, 42.09747],
  Girona: [2.84803, 41.98372], Barcelona: [2.15255, 41.39273],
};
export const initial = () => ({origin: null, radius: 30, day: null, species: null, searching: false});
export const GPS_AGE = 120000;
const APPLE_EPOCH_MS = Date.UTC(2001, 0, 1);
const MAX_CLOCK_SKEW_MS = 1000;

// A stale fix can only be offered as a manually confirmed map point.
// Only a fresh GPS fix has a live expiry time.
export function locationProposal(position, now = Date.now()) {
  const {latitude, longitude, accuracy} = position?.coords || {};
  const rawTime = position?.timestamp;
  if (![latitude, longitude, rawTime].every(Number.isFinite) || rawTime <= 0 ||
      Math.abs(latitude) > 85 || Math.abs(longitude) > 180 || rawTime > now + MAX_CLOCK_SKEW_MS) return null;
  // The Mac reported a fix consistent with milliseconds since 2001, not Unix time.
  // Only accept that interpretation within the same freshness window. Never
  // replace the capture time with the time the callback arrived.
  const appleTime = rawTime + APPLE_EPOCH_MS;
  const time = now - appleTime < GPS_AGE && appleTime <= now + MAX_CLOCK_SKEW_MS ? appleTime : rawTime;
  const point = [longitude, latitude];
  const precise = Number.isFinite(accuracy) && accuracy > 0;
  const stale = now - time >= GPS_AGE;
  if (stale || !precise) {
    return {point,source:'fixed',capturedAt:time,accuracy:precise ? accuracy : null,
      warning:stale ? 'fixedWarning' : 'noAccuracy'};
  }
  return {point, accuracy, time, source: 'gps'};
}

export function calendar(timeZone, now = new Date()) {
  const parts = new Intl.DateTimeFormat('en-GB', {timeZone, year:'numeric', month:'numeric', day:'numeric'})
    .formatToParts(now);
  const number = type => Number(parts.find(p => p.type === type).value);
  return new Date(Date.UTC(number('year'), number('month') - 1, number('day')));
}

export const words = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
  .replace(/[¿?¡!;:]/g, '').replace(/[.,]+$/, '').trim().replace(/\s+/g,' ');
const commands = [
  [/^(empieza de nuevo|reinicia|torna a comencar|reset|new search)$/, 'reset'],
  [/^(vuelve|volver|torna|atras|back)( a la (vista|vista anterior))?$/, 'back'],
  [/^(lee(me)?|le[e]?lo|llegeix|repite|repeteix|read|repeat)\b/, 'read'],
  [/^(para|parar|detente|atura|atura't|stop)$/, 'stop'],
  [/^(acepto|confirmo|aceptar|confirmar|accepto|confirm|accept)$/, 'accept'],
];

// Only normalize dictation variants for navigation. Keep the original transcript
// for review and leave other commands and decimal distances untouched.
function navigation(text) {
  const target = text.replace(/,\s*/g,' ').replace(/^por favor | por favor$/g,'')
    .replace(/^(?:muestra(?: ?me)?|mostra(?: ?me|rme|['’]m)?|ensena(?:me)?|ensenya(?:['’]m|-hi amb)?|acerca|ver|show(?: the)?) /,'');
  if (/^(?:la )?(?:primera|first)$/.test(target)) return 'first';
  if (/^(?:la )?(?:segunda|segona|second)$/.test(target)) return 'second';
  if (/^(?:las dos|ambas|(?:totes |les )?dues|both)$/.test(target) || text === 'ver zonas') return 'fit';
}

const distances = {diez:10,deu:10,ten:10,veinte:20,vint:20,twenty:20,treinta:30,trenta:30,thirty:30};
export const weekdays = ['domingo diumenge sunday','lunes dilluns monday','martes dimarts tuesday','miercoles dimecres wednesday',
  'jueves dijous thursday','viernes divendres friday','sabado dissabte saturday'];

export function interpret(input, state, today) {
  const text = words(input);
  const action = commands.find(([pattern]) => pattern.test(text));
  if (action) return {action: action[1]};
  if (/\b(no|borra|esborra|delete|cancelar)\b/.test(text)) return {error:'example'};
  const move = navigation(text);
  if (move) return {action:move};
  const names = Object.keys(places).filter(name => new RegExp('\\b' + words(name) + '\\b').test(text));
  const species = ['camagrocs', 'rovellons', 'ceps'].filter(name => new RegExp('\\b'+name.slice(0,-1)+'s?\\b').test(text));
  const radius = [...text.matchAll(/(?<![\w.,-])(-?\d+(?:[.,]\d+)?|diez|deu|ten|veinte|vint|twenty|treinta|trenta|thirty)\s*(?:km|kilometros?|quilometres?|kilometers?)\b/g)];
  const relative = text.match(/\b(pasado manana|dema passat|manana|dema|tomorrow|hoy|avui|today)\b/g) || [];
  const weekday = weekdays.map((names,i) => names.split(' ').some(n => text.split(/[\s,.]/).includes(n)) ? i : -1).filter(i => i >= 0);
  if (names.length > 1 || species.length > 1 || radius.length > 1 || relative.length + weekday.length > 1)
    return {error:'example'};
  const next = {...state};
  if (!radius.length && /\b(km|kilometros?|quilometres?|kilometers?)\b/.test(text)) return {error:'example'};
  if (radius.length) {
    const n = radius[0][1];
    next.radius = distances[n] ?? Number(n.replace(',','.'));
    if (!(next.radius >= 1 && next.radius <= 100)) return {error:'badRadius'};
  }
  if (relative.length || weekday.length) {
    const when = new Date(today);
    const delta = weekday.length ? (weekday[0] - today.getUTCDay() + 7) % 7 :
      /pasado|passat/.test(relative[0]) ? 2 : /hoy|avui|today/.test(relative[0]) ? 0 : 1;
    when.setUTCDate(when.getUTCDate() + delta);
    next.day = when.toISOString().slice(0,10);
  }
  if (species.length) next.species = species[0];
  const anySpecies = /\b(cualquier seta|qualsevol bolet|any mushroom)\b/.test(text);
  if (anySpecies) next.species = null;
  const nearby = /\b(cerca de mi|aqui|prop meu|meva ubicacio|near me|mi ubicacion)\b/.test(text);
  const search = anySpecies || species.length || radius.length || relative.length || weekday.length ||
    /\b(setas|bolets|mushrooms|buscar|busca|trobar|search|desde|des de|saliendo|sortim|from)\b/.test(text);
  if (names.length) {
    if (nearby) return {error:'example'};
    const name = names[0];
    const origin = {source:'town', name, point:places[name]};
    if (!search && !state.searching) return {propose:origin};
    next.origin = origin;
  } else if (/\b(desde|des de|sortim de|saliendo de|from|cerca de|prop de|near)\b/.test(text) && !nearby) return {error:'unknown'};
  if (!search && !nearby && !names.length) return {error:state.searching ? 'unknown' : 'example'};
  next.searching = true;
  return {next, nearby};
}

// Offsets for illustrative markers, never real sites. Keep longitudes continuous
// around the origin to avoid displaying a polygon across the antimeridian.
export function offset([lon,lat], km, angle) {
  const rad = Math.PI / 180, d = km / 6371, p = lat * rad;
  const y = Math.asin(Math.sin(p)*Math.cos(d) + Math.cos(p)*Math.sin(d)*Math.cos(angle));
  const x = Math.atan2(Math.sin(angle)*Math.sin(d)*Math.cos(p), Math.cos(d)-Math.sin(p)*Math.sin(y));
  return [lon + x / rad, y / rad];
}
export function ring(point, km) {
  const line = Array.from({length:64}, (_,i) => offset(point, km, i * Math.PI / 32));
  return [...line, line[0]];
}
export function alternatives(state) {
  if (!state.origin || !state.searching) return [];
  return [.4, .75].map((scale,i) => {
    const km = state.radius * scale;
    return {km, point:offset(state.origin.point,km,i ? 1.08 : -.95)};
  });
}
