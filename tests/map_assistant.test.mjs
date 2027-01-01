// node --test tests/map_assistant.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {initial, interpret, alternatives, calendar, locationProposal, GPS_AGE, ring}
  from '../rainmapper_core/viewers/prediction-map/assistant-demo.js';
import {deviceRecognizer, localVoice, record} from '../rainmapper_core/viewers/prediction-map/assistant-voice.js';
import {context,resolve,fieldQuestion,completeQuestion,ask as askQwen,forecastStream} from '../rainmapper_core/viewers/prediction-map/assistant-qwen.js';
import {locationCommand, destinations, calendarQuestion} from '../rainmapper_core/viewers/prediction-map/assistant-places.js';

test('A pending question keeps the original request and never supplies a default distance',()=>{
  const input = 'observaciones de rovellon cerca de solsona';
  const turn = args => resolve({tool:'aclarar',args},input,initial(),new Date(),true);
  const pending = {input,...turn({motivo:'radio',municipio:'Solsona'})};
  assert.match(pending.question,/kilómetros de Solsona/);
  assert.equal(completeQuestion(pending,'20'),input+' — 20 km');
  assert.equal(completeQuestion(pending,'a veinte kilómetros'),input+' — a veinte kilómetros');
  assert.ok(turn({motivo:'radio',municipio:'Vic'}).error);
  assert.ok(turn({motivo:'ambiguo',pregunta:'<b>?</b>?'}).error);
  assert.deepEqual(turn({motivo:'ambiguo',pregunta:'Quin any?'}),{question:'Quin any?'});
  assert.equal(completeQuestion({input},'2026'),input+' — 2026');
});

test('Historical nearby findings use the confirmed point only in the signed-in map',()=>{
  const text='¿Cuáles son las zonas donde hemos cogido robellones que están más cerca de mí? En un radio de 50 km desde mi ubicacion';
  const plan={tool:'zonas_hallazgos',args:{especie:'robellones',desde_punto:true,radio_km:50}};
  const state=initial(),today=new Date();
  assert.equal(resolve(plan,text,state,today,true).error,'needPoint');
  state.origin={point:[1.9,42],source:'gps'};
  assert.equal(resolve(plan,'Zonas con robellones a 50 km',state,today,true).error,'whichFilters');
  const {mapCommand}=resolve(plan,text,state,today,true);
  assert.deepEqual(mapCommand,{kind:'findings',params:{species:'robellones',point:[1.9,42],radius:50}});
  const answer=destinations(mapCommand,{consulta:'findings',especie:'Lactarius',zonas:0,puntos:[]});
  assert.match(answer.summary,/50 km.*Sin zonas con presencia/);
  assert.equal(context(text,'es',state,null,-1).point,undefined);
});

test('Map commands keep the date, radius and species and reject invalid pins', () => {
  assert.deepEqual(locationCommand('Muéstrame en el mapa Alinyà'),{kind:'site',params:{place:'alinya'}});
  for (const phrase of ['Muéstrame Sant Iscle de Vallalta', 'Muéstrame el municipio de Sant Iscle de Vallalta.'])
    assert.deepEqual(locationCommand(phrase),{kind:'site',params:{place:'sant iscle de vallalta'}});
  assert.match(destinations({kind:'site'},{consulta:'site',puntos:[
    {area:'Sant Iscle de Vallalta',tipo:'municipio',point:[2,41]}]}).summary,/Municipio.*IGN/);
  assert.deepEqual(locationCommand('Muéstrame la última de níscalos en 2026'),
    {kind:'records',params:{species:'niscalos',year:'2026'},one:true});
  assert.deepEqual(locationCommand('¿Dónde marca posibilidades el Predictor para rovellones a 30 km de Berga mañana?'),
    {kind:'forecast',params:{species:'rovellones',place:'berga',radius:'30',date:'tomorrow'}});
  assert.equal(locationCommand('Muéstrame la segunda'),null);
  assert.equal(locationCommand('¿Otra hipótesis?'),null);
  const project = point => destinations({kind:'site'},{consulta:'site',puntos:[{area:'A',point}]});
  for (const point of [null,[1,92],[Infinity,42],['2',41]]) assert.throws(()=>project(point));
  assert.deepEqual(project([2,41]).items[0].point,[2,41]);
});

test('Qwen separates the species and period before a map read', () => {
  const turn = (input,args) => resolve({tool:'mostrar_registros',args},input,initial(),today);
  const filters = {especie:'rovellons',mes:'noviembre'};
  const expected = {kind:'records',params:{species:'rovellons',month:'11'},one:false};
  for (const text of ['Muéstrame Observaciones de Rovellons del mes de noviembre.',
                      'Muéstrame observaciones de rovellons durante el mes de noviembre',
                      'Mostra’m les observacions de rovellons del novembre',
                      'Show me observations of rovellons in November']) {
    assert.equal(locationCommand(text),null);
    assert.deepEqual(turn(text,filters).mapCommand,expected);
    for (const bad of [{especie:'rovellons'},{...filters,mes:'marzo'},{...filters,anio:2025},
                       {...filters,especie:'ceps'},{...filters,lat:42}])
      assert.equal(turn(text,bad).error,'whichFilters');
  }
  const dated = 'Noviembre de 2026, quiero ver los rovellons a 30 km de Berga';
  const scoped = turn(dated,{...filters,anio:2026,municipio:'Berga',radio_km:30}).mapCommand;
  assert.deepEqual(scoped.params,{species:'rovellons',month:'11',year:'2026',place:'Berga',radius:30});
  assert.equal(turn(dated,filters).error,'whichFilters');
  assert.equal(turn('rovellons en octubre y noviembre',filters).error,'whichFilters');
  const data = {consulta:'records',especie:'Lactarius deliciosus',registros:0,puntos:[]};
  assert.match(destinations(expected,data).summary,/noviembre · todos los años/);
  assert.match(destinations(scoped,data).summary,/noviembre · 2026/);
});

const today = calendar('Europe/Madrid', new Date('2026-12-27T23:15:00Z'));
test('Paging keeps position data out of model commands and rejects a different snapshot', () => {
  const command = {kind:'records',params:{species:'rovellons',page:2},revision:'v1'};
  const data = {consulta:'records',especie:'Sp',pagina:2,registros:6,revision:'v1',
    puntos:[{id:'p',fecha:'2026-09-10',point:[2,42]}]};
  assert.deepEqual(destinations(command,data).pages,{page:2,more:false});
  assert.throws(()=>destinations(command,{...data,revision:'v2'}),/recordsChanged/);
  assert.throws(()=>destinations(command,{...data,pagina:1}),/recordsChanged/);
  const turn = args => resolve({tool:'paginar',args},'las siguientes',initial(),today,true);
  assert.deepEqual(turn({direccion:'siguiente'}),{pageStep:1});
  assert.deepEqual(turn({direccion:'anterior'}),{pageStep:-1});
  assert.ok(turn({direccion:'siguiente',page:3}).error);
});
test('Calendar grounds relative years before routing or validating Qwen filters', () => {
  const date = calendar('Europe/Madrid',new Date('2026-12-31T23:05:00Z'));
  for (const phrase of ['Muéstrame Rovellón este año.', 'Muéstrame Rovellón Este Año.',
                        'Mostra Rovellón enguany.', 'Show Rovellón this year.']) {
    const text=calendarQuestion(phrase,date);
    assert.match(text,/Rovellón 2027\./);
    assert.equal(locationCommand(text),null);
    const plan = anio=>resolve({tool:'mostrar_registros',args:{especie:'Rovellón',anio}},text,initial(),date,true);
    assert.equal(plan(2027).mapCommand.params.year,'2027');
    assert.equal(plan(2025).error,'whichFilters');
  }
  assert.equal(calendarQuestion('Este año y este año',today),'2026 y 2026');
  assert.equal(calendarQuestion('Oeste año. Este año pasado en 2025',today),'Oeste año. 2026 pasado en 2025');
  assert.equal(locationCommand('Muéstrame rovellons en noviembre'),null);
});
test('Private search consults the Predictor for a catalog species across New Year', () => {
  const date = new Date('2026-12-31T00:00:00Z');
  const field = (args,input) => resolve({tool:'buscar',args},input,initial(),date,true);
  const question = '¿Dónde puedo ir a buscar niscalos mañana?';
  const args = {especie:'niscalos',dia:'mañana'};
  const command = field(args,question).mapCommand;
  assert.deepEqual(command,{kind:'forecast',params:{species:'niscalos',date:'2027-01-01'}});
  const off = destinations(command,{consulta:'forecast',fecha:'2027-01-01',estado:'fuera_temporada',puntos:[]});
  assert.match(off.summary,/niscalos.*2027-01-01.*fuera de temporada/);
  assert.deepEqual(off.items,[]);
  const abstain = destinations(command,{consulta:'forecast',fecha:'2027-01-01',estado:'abstencion',puntos:[]});
  assert.match(abstain.summary,/se abstiene/);
  assert.deepEqual(abstain.items,[]);
  assert.equal(field({especie:'niscalos'},question).error,'whichDay');
  assert.equal(field({dia:'mañana'},question).error,'forecastSpecies');
  const all = {dia:'mañana',todas:true};
  const general = '¿Qué especies tienen predicción favorable para mañana?';
  assert.deepEqual(field(all,general).mapCommand,{kind:'forecast',params:{date:'2027-01-01'}});
  assert.equal(field({...args,todas:true},question).error,'forecastSpecies');
  assert.ok(field({...all,todas:'true'},general).error);
  assert.equal(field({...args,radio:'30 km'},question+' a 30 km').error,'forecastArea');
  assert.equal(field(args,question+' a 30 km de Berga').error,'forecastArea');
  assert.deepEqual(field({...args,radio:'30 km',salida:'Berga'},question+' a 30 km de Berga').mapCommand.params,
    {...command.params,radius:30,place:'Berga'});
});
const ask = (text, state=initial()) => interpret(text,state,today);
test('A field follow-up carries only validated filters into a new question', () => {
  const input = '¿Dónde hay condiciones para camagrocs en 30 km de Berga sin Predictor?';
  const query = {especie:'camagrocs',municipio:'Berga',radio_km:30};
  const receive = consulta => resolve({tool:'lectura',args:{texto:'Lectura',consulta}},input,initial(),today);
  const {scope} = receive(query);
  assert.deepEqual(scope,query);
  const week = '¿Qué condiciones hay para camagrocs a 30 km de Berga en los últimos 7 días sin Predictor?';
  assert.equal(fieldQuestion('¿Y en los últimos 7 días?',scope),week);
  assert.equal(fieldQuestion('¿Otra hipótesis?',{...scope,dias:7}),week+' ¿Otra hipótesis?');
  assert.equal(fieldQuestion('¿Otra hipótesis?',null),null);
  assert.equal(fieldQuestion('¿Y las heladas?',{...scope,dias:7}),week.replace('condiciones','condiciones de heladas'));
  assert.equal(fieldQuestion('¿Y a 20 km?',{...scope,dias:7}),week.replace('30 km','20 km'));
  assert.equal(fieldQuestion('¿Y la lluvia?',{}),'¿Qué condiciones de lluvia hay para las setas de temporada sin Predictor?');
  assert.equal(fieldQuestion('¿Y en los últimos 7 días?',null),null);
  assert.equal(fieldQuestion('¿Y a 20 km?',{}),null);
  assert.equal(fieldQuestion('¿Y a 300 km?',scope),null);
  assert.equal(fieldQuestion('¿Y las heladas en Vic?',scope),'¿Y las heladas en Vic?');
  for (const bad of [{...query,dias:55},{...query,municipio:'Vic'},{...query,datos:'private'},
    {especie:'ceps'}, {municipio:'Berga'}, {radio_km:1}, {radio_km:false,municipio:'Berga'}])
    assert.equal(receive(bad).error,'unclear');
});
test('Read errors do not mark a connected Mac offline', async t => {
  let response;
  t.mock.method(globalThis, 'fetch', async () => response);
  for (const [status,reason,expected] of [
    [400,'unknown_species','unknownSpecies'],[400,'no_records','noRecords'],
    [400,'unknown_place','unknownPlace'],[400,'invalid_parameters','whichFilters'],
    [400,'need_point','needPoint'],[504,'timeout','queryTimeout'],[503,'source_unavailable','sourceUnavailable'],
    [400,'offline','whichFilters'],[403,'forbidden','mapAccess'],[429,'busy','busy'],[503,'offline','offline']
  ]) {
    response = Response.json({error:reason},{status});
    assert.deepEqual(await askQwen({}), {error:expected});
  }
});
test('Only suggest a name from the question and send a confirmed origin for the nearby query',async t=>{
  let body;
  t.mock.method(globalThis,'fetch',async (_,options)=>{
    body=JSON.parse(options.body);
    return Response.json({error:'unknown_species',species:'llanegas'},{status:400});
  });
  const point=[2,41];
  assert.deepEqual(await askQwen({text:'¿Última de Llanegas?'},null,null,point),
    {error:'unknownSpecies',species:'Llanegas'});
  assert.equal(body.point,undefined);
  assert.deepEqual(await askQwen({text:'Observaciones a 100 km desde mi ubicación'},null,null,point),
    {error:'unknownSpecies'});
  assert.deepEqual(body.point,point);
});
test('Show the reading before prose and reject inconsistent streamed results', async t => {
  const evidence = 'Última observación', events = [];
  const plan = texto => ({plan:{tool:'lectura',args:{texto,analisis:'Interpretación'}}});
  let final;
  t.mock.method(globalThis, 'fetch', async () => new Response(new ReadableStream({
    start(controller) {
      const bytes = new TextEncoder().encode(JSON.stringify({evidence})+'\n'+JSON.stringify(final)+'\n');
      controller.enqueue(bytes.slice(0,14));
      controller.enqueue(bytes.slice(14));
      controller.close();
    }
  }),{headers:{'Content-Type':'application/x-ndjson'}}));
  const send = () => askQwen({}, undefined, text => events.push(text));
  final = plan(evidence);
  assert.deepEqual(await send(),final);
  assert.deepEqual(events,[evidence]);
  final = plan('Otro resultado');
  assert.equal((await send()).error,'unclear');
  final = {error:'offline'};
  assert.deepEqual(await send(),final);
});
test('Authenticated forecast is usable before optional prose, including truncated and coalesced streams', async () => {
  const first = JSON.stringify({result:{consulta:'forecast',puntos:[]}})+'\n';
  const last = JSON.stringify({analysis:'Mañana',puntos:[1]});
  const bytes = new TextEncoder();
  let sender;
  const pending = forecastStream(new Response(new ReadableStream({start(s){sender=s;}})));
  sender.enqueue(bytes.encode(first.slice(0,7)));
  sender.enqueue(bytes.encode(first.slice(7)));
  const data = await pending;
  assert.deepEqual(data.puntos,[]);
  sender.enqueue(bytes.encode(last));
  sender.close();
  assert.equal(await data.analysis,'Mañana');
  for (const [tail,expected] of [[last,'Mañana'],['{',''],['{"error":"offline"}',''],['{"error":"mapAccess"}',null]]) {
    const row = await forecastStream(new Response(first+tail));
    assert.equal(await row.analysis,expected);
    assert.deepEqual(row.puntos,[]);
  }
});
test('Read-only answer is bounded and separate from simulated map actions', () => {
  const read = (args, state=initial()) => resolve({tool:'lectura',args},'Berga a 30 km',state,today);
  assert.deepEqual(read({texto:'Resultado'}),{evidence:'Resultado'});
  for (const args of [{texto:1},{texto:' '},{texto:'x'.repeat(1101)},{texto:'x',action:'reset'}])
    assert.equal(read(args).error,'unclear');
  assert.equal(read({texto:'x'},{...initial(),searching:true}).error,'unclear');
});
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
