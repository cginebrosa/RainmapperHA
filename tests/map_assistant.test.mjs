// node --test tests/map_assistant.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {initial, interpret, alternatives, calendar, locationProposal, GPS_AGE, ring}
  from '../rainmapper_core/viewers/prediction-map/assistant-demo.js';
import {deviceRecognizer, localVoice, record} from '../rainmapper_core/viewers/prediction-map/assistant-voice.js';
import {context,resolve} from '../rainmapper_core/viewers/prediction-map/assistant-qwen.js';

const today = calendar('Europe/Madrid', new Date('2026-12-27T23:15:00Z'));
const ask = (text, state=initial()) => interpret(text,state,today);
test('Tool context never carries a device point or location metadata', () => {
  const state = {...initial(), searching:true, origin:{source:'gps', point:[1.12345,42.34567], time:1234, accuracy:34}};
  const data = context('La más cercana','es',state,null,0);
  assert.deepEqual(data,{text:'La más cercana',lang:'es',phase:'results',species:null,day:null,
    radius:30,zones:[12,22.5],selected:1});
  assert.equal(context('Manresa','es',{...state,origin:null},null,-1).phase,'origin');
  assert.deepEqual(context('Vic','es',state,{source:'place'},0).zones,[]);
});
test('Qwen tools apply deltas, preserve filters and navigate by current reference only', () => {
  const search = (args,text,state=initial()) => resolve({tool:'buscar',args},text,state,today);
  const first = search({especie:'camagrocs',dia:'demà'},'Vull camagrocs demà').next;
  assert.equal(first.day,'2026-12-29');
  assert.equal(search({salida:'Manresa'},'Manresa').propose.name,'Manresa');
  const second = search({salida:'Manresa'},'Manresa',first).next;
  const third = search({dia:'domingo',radio:'15 km'},'el domingo a quince kilómetros',second).next;
  assert.deepEqual(third,{...second,radius:15,day:'2027-01-03'});
  assert.equal(third.species,'camagrocs');
  assert.equal(third.origin.name,'Manresa');
  const zoom = {tool:'enfocar',args:{zona:'2'}};
  assert.equal(resolve(zoom,'La más lejana',third,today).action,'second');
  assert.equal(resolve(zoom,'La más lejana',first,today).error,'empty');
  assert.equal(resolve({tool:'comparar',args:{}},'¿Qué diferencia hay?',third,today).action,'compare');
  assert.equal(search({destino:'Vic'},'en Vic',third).error,'destination');
  assert.equal(search({radio:'120 km'},'a 120 km',third).error,'badRadius');
  assert.equal(search({salida:'X'},'desde X',third).error,'unknown');
  assert.equal(search({especie:'bolet desconocido'},'bolet desconocido',third).error,'whichSpecies');
  assert.equal(search({dia:'finde'},'el finde',third).error,'whichDay');
  assert.ok(search({dia:'domingo'},'domingo a 5 km',third).error);
  assert.equal(search({salida:'aquí'},'aquí',third).next.origin,null);
  for (const plan of [null, {tool:'fetch',args:{}},{tool:'zoom',args:{direccion:'arriba'}},
    {tool:'enfocar',args:{zona:'3'}},{tool:'buscar',args:{lat:1}}])
    assert.ok(resolve(plan,'la segunda',third,today).error);
});
test('The map calendar, a one-word town and a correction across New Year', () => {
  assert.equal(today.toISOString().slice(0,10),'2026-12-28');
  assert.equal(ask('Manresa.').propose.name,'Manresa');
  const first = ask('¿Dónde irías mañana a buscar camagrocs a menos de treinta kilómetros?').next;
  assert.equal(first.day,'2026-12-29');
  assert.deepEqual(alternatives(first),[]);
  const second = ask('Manresa',first).next;
  const third = ask('Mejor el domingo, a 20 kilómetros.',second).next;
  assert.equal(third.origin.name,'Manresa');
  assert.equal(third.species,'camagrocs');
  assert.equal(third.day,'2027-01-03');
  assert.equal(third.radius,20);
  assert.equal(second.radius,30);
  assert.equal(ask('Cualquier seta',third).next.species,null);
  assert.equal(ask('Millor rovellons',third).next.species,'rovellons');
});
test('Catalan queries and navigation commands', () => {
  const first = ask('On puc trobar camagrocs demà a trenta quilòmetres?').next;
  const second = ask('Sortim de Vic.',first).next;
  const third = ask('Millor de Berga, diumenge a vint quilòmetres.',second).next;
  assert.deepEqual([third.origin.name,third.radius,third.day,third.species],['Berga',20,'2027-01-03','camagrocs']);
  assert.equal(ask('Demà passat').next.day,'2026-12-30');
  for (const [command,action] of [['Ensenya’m la segona.','second'],['Muéstrame la segunda','second'],
    ['Enséñame la primera','first'],['Torna','back'],['Ver ambas','fit'],['Llegeix el resum','read'],
    ['Para','stop'],['Empieza de nuevo','reset']]) assert.equal(ask(command).action,action,command);
});
test('Dictated navigation accepts Mostrame only with a clear target', () => {
  for (const [command,action] of [
    ['Mostrame la segunda.', 'second'], ['Mostráme, la primera.', 'first'],
    ['Mostra me la segunda', 'second'], ['Muestra me la primera', 'first'],
    ['Muéstrame la segunda, por favor.', 'second'], ['La segunda.', 'second'],
    ['Mostrame las dos', 'fit'], ['Muéstrame ambas', 'fit'],
    ['Ensenya-hi amb la segona.', 'second'], ["Mostra'm la segona", 'second'],
    ['Mostra totes dues', 'fit'], ['Show the second', 'second'], ['Show both', 'fit'],
  ]) assert.deepEqual(ask(command),{action},command);
  for (const text of ['Mostrame', 'No, mostrame la primera', 'Mostrame la primera o la segunda',
    'Mostrame la tercera', 'Mostrame reinicia', 'Mostrame acepto', 'Ensenya la primera o la segona'])
    assert.ok(ask(text).error,text);
  assert.equal(ask('Mostrame camagrocs a 15,5 km desde Vic').next.radius,15.5);
});
test('Invalid, unknown or ambiguous input never changes the previous selection', () => {
  const previous = Object.freeze(ask('Camagrocs desde Barcelona a 15,5 km').next);
  assert.equal(previous.radius,15.5);
  for (const text of ['Desde Narnia a 20 km','Desde Vic o Girona','Cerca de Mijas mañana','Ceps y camagrocs',
    'No busques ceps','Borra mis observaciones','Hoy o mañana','A 10 o 20 km desde Vic y Berga',
    'A 20 km o 40 km','0 km','-4 km','Más de 101 km','Mil km','<script>alert(1)</script>']) {
    assert.ok(ask(text,previous).error,text);
  }
  assert.ok(ask('Cerca de mí').nearby);
});
test('Only valid recent positions qualify as current GPS fixes', () => {
  const now=1000000, coords={latitude:42,longitude:1.9,accuracy:130};
  const position = (changes={},age=0) => locationProposal({coords:{...coords,...changes},timestamp:now-age},now);
  assert.deepEqual(position(),{point:[1.9,42],accuracy:130,time:now,source:'gps'});
  for (const value of [position({latitude:NaN}),position({latitude:90}),position({longitude:181}),
    position({},now),position({},-5000),locationProposal({coords})]) assert.equal(value,null);
  for (const accuracy of [0,-1,undefined,NaN]) {
    const fix = position({accuracy});
    assert.equal(fix.source,'fixed');
    assert.equal(fix.warning,'noAccuracy');
    assert.equal(fix.accuracy,null);
    assert.equal(fix.time,undefined);
  }
  for (const age of [GPS_AGE,GPS_AGE+1]) {
    const fix = position({},age);
    assert.equal(fix.source,'fixed');
    assert.equal(fix.warning,'fixedWarning');
    assert.equal(fix.capturedAt,now-age);
    assert.equal(fix.time,undefined);
  }
});
test('A 2001-based timestamp preserves the acquisition time and the existing GPS deadline', () => {
  const coords={latitude:42,longitude:1.9,accuracy:35};
  const captured=Date.parse('2026-12-28T23:07:29+01:00');
  // The actual date shown by the Mac, with synthetic coordinates.
  const timestamp=Date.parse('1995-12-28T23:07:29+01:00');
  const fix=age=>locationProposal({coords,timestamp},captured+age);
  assert.deepEqual(fix(31000),{point:[1.9,42],accuracy:35,time:captured,source:'gps'});
  assert.equal(fix(GPS_AGE-1).time,captured);
  for (const age of [GPS_AGE,GPS_AGE+1,3600000,-5000]) {
    assert.notEqual(fix(age)?.source,'gps');
  }
  assert.equal(locationProposal({coords:{...coords,accuracy:0},timestamp},captured+3000).warning,'noAccuracy');
  assert.equal(locationProposal({coords,timestamp:captured},captured+31000).time,captured);
  assert.equal(locationProposal({coords,timestamp:captured-86400000},captured).source,'fixed');
  // Leap days make calendar-year arithmetic inappropriate.
  const leap=Date.UTC(2028,1,29,12);
  assert.equal(locationProposal({coords,timestamp:leap-978307200000},leap+5000).time,leap);
});
test('Illustrative distances and closed rings across the antimeridian', () => {
  const point=[179.99,41];
  const zones=alternatives({searching:true,origin:{point},radius:20});
  assert.deepEqual(zones.map(z=>z.km),[8,15]);
  const circle=ring(point,20);
  assert.deepEqual(circle[0],circle.at(-1));
  assert.equal(circle.length,65);
  assert.ok(circle.every(([lon,lat])=>Math.abs(lon-point[0])<1 && Math.abs(lat-point[1])<1));
});
test('Reject online-only speech services and handle a cancelled microphone request',async t=>{
  t.after(()=>delete globalThis.window);
  globalThis.window = {isSecureContext:true,SpeechRecognition:class {},
    speechSynthesis:{getVoices:()=>[{lang:'es-ES',localService:false},{lang:'ca-ES',localService:true}]}};
  assert.equal(localVoice('es'),undefined);
  assert.equal(localVoice('ca').lang,'ca-ES');
  assert.equal(await deviceRecognizer('es'),null);
  const events=[];
  let resolvePermission;
  window.SpeechRecognition = class {
    get processLocally(){return false;}
    static available(opts) {
      assert.deepEqual(opts,{langs:['ca-ES'],processLocally:true});
      return new Promise(resolve=>{resolvePermission=resolve});
    }
    start(){events.push('listening');}
  };
  const log = msg => events.push(msg);
  const mic = record({lang:'ca',mac:false,done:log,failed:log,progress:log});
  await Promise.resolve();
  mic.cancel();
  resolvePermission('available');
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(events,[]);
});
