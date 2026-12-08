import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

// Exercise the actual browser parser without a map, network or duplicate parser.
for(const [file,nextFunction] of [
  ['../rainmapper-app/app/known-sites.js','showPlace'],
  ['../rainmapper_core/viewers/maplibre-viewer/app.js','renderPlaceSearch'],
]){
const source=fs.readFileSync(new URL(file,import.meta.url),'utf8');
const start=source.indexOf('function coordinateQuery(query){');
const end=source.indexOf('function '+nextFunction+'(',start);
assert.ok(start>=0&&end>start);
const context=vm.createContext({});
vm.runInContext(source.slice(start,end),context);
const parse=query=>context.coordinateQuery(query);

const valid=[
  [`41°24'58.8"N 1°17'42.1"E`,[41.416333333333334,1.2950277777777779]],
  ['42.15, 1.44',[42.15,1.44]],
  ['42.15 1.44',[42.15,1.44]],
  ['42.15; 1.44',[42.15,1.44]],
  ['42,15; 1,44',[42.15,1.44]],
  ['  -42.15, +1.44  ',[-42.15,1.44]],
  ['.5, -.25',[0.5,-0.25]],
  ['0, 0',[0,0]],
  ['90, -180',[90,-180]],
  [`41°23'21.2"N 1°15'37.8"E`,[41.38922222222222,1.2605]],
  [`41°23′21.2″N 1°15′37.8″E`,[41.38922222222222,1.2605]],
  [`41º 23’ 21,2” n; 1º 15’ 37,8” e`,[41.38922222222222,1.2605]],
  [`41°23'21.2"S, 1°15'37.8"W`,[-41.38922222222222,-1.2605]],
  [`1°15'37.8"O 41°23'21.2"N`,[41.38922222222222,-1.2605]],
  [`90°0'0"N 180°0'0"W`,[90,-180]],
  [`0°0'0"N0°0'0"E`,[0,0]],
];
for(const [query,expected] of valid){
  const actual=parse(query);
  assert.ok(Array.isArray(actual),query);
  for(let axis=0;axis<2;axis++)assert.ok(Math.abs(actual[axis]-expected[axis])<1e-10,query);
}
const invalid=[
  '91, 1.44','42.15 -181','42,15; 181','42.15, 1.44, 3',
  `41°60'0"N 1°0'0"E`,`41°0'60"N 1°0'0"E`,
  `90°0'0.1"N 1°0'0"E`,`41°0'0"N 180°0'0.1"E`,
  `41°0'0"N 1°0'0"S`,`41°0'0"E 1°0'0"W`,
  `41°23'21.2"N`,`41°23'21.2"N 1°15'37.8"`,
  `-41°23'21.2"N 1°15'37.8"E`,`41°23'21.2"N 1°15'37.8"Q`,
  `41°23'21.2"N 1°15'37.8"E trailing text`,
];
for(const query of invalid)assert.equal(parse(query),false,query+' must fail locally');
for(const query of ['Girona',"Coll de l'Àliga",'Carrer 41',"L'Hospitalet de l'Infant"]){
  assert.equal(parse(query),null,query+' remains a place search');
}
console.log(`PASS ${file}: ${valid.length} valid decimal/DMS inputs, ${invalid.length} invalid inputs, 4 place names`);
}
