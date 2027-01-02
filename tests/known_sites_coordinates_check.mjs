import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

// Exercise the actual browser parser without a map, network or duplicate parser.
for(const [file,nextFunction] of [
  ['../rainmapper-app/app/known-sites.js','showPlace'],
  ['../rainmapper-app/app/observation-map-workspace.js','attachSearch'],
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

// Microarea assignment uses full geometry, independent of visible map tiles.
const context=vm.createContext({window:{},document:{getElementById:()=>({textContent:'{}'}),addEventListener(){}}});
vm.runInContext(fs.readFileSync(new URL('../rainmapper-app/app/observation-map-workspace.js',import.meta.url),'utf8'),context);
const contains=context.window.rainmapperObservationMapWorkspace.containsPoint;
const outer=[[0,0],[4,0],[4,4],[0,4],[0,0]],hole=[[1,1],[3,1],[3,3],[1,3],[1,1]];
const polygon={type:'Polygon',coordinates:[outer,hole]};
for(const [lng,lat,expected] of [[.5,.5,true],[2,2,false],[0,2,true],[1,2,true],[5,2,false]])assert.equal(contains(polygon,{lat,lng}),expected);
assert.equal(contains({type:'MultiPolygon',coordinates:[polygon.coordinates,[[[5,5],[6,5],[6,6],[5,6],[5,5]]]]},{lat:5.5,lng:5.5}),true);
assert.equal(contains({type:'LineString',coordinates:outer},{lat:2,lng:2}),false);
console.log('PASS observation microarea geometry: polygon holes, boundaries, multipolygons and unsupported geometry');

const view=context.window.rainmapperObservationMapWorkspace.initialView;
const sites=[{kind:'micro_area',id:'chosen',geometry:polygon}];
assert.deepEqual(JSON.parse(JSON.stringify(view({location_missing:true,known_sites:sites,assigned_micro_area_id:'chosen'},{}).bounds)),[[0,0],[4,4]]);
assert.equal(view({location_missing:true,known_sites:sites},{}).maxZoom,9);
assert.deepEqual(JSON.parse(JSON.stringify(view({location_missing:true,known_sites:[]},{}).center)),[1.7,41.8]);
assert.deepEqual(JSON.parse(JSON.stringify(view({location_missing:false},{lat:0,lon:0}).center)),[0,0]);
console.log('PASS empty observation camera: selected microarea, all sites, empty catalog fallback and valid zero coordinates');
