// Real shared viewer + MapLibre, synthetic station/background/API, isolated Chrome.
// Usage: node tests/prediction_map_browser_check.mjs /path/maplibre.js /path/maplibre.css
// Add --preview to keep a loopback-only manual preview with local PublicData.
import assert from "node:assert/strict";
import { spawn, execFile, execFileSync } from "node:child_process";
import { createServer } from "node:http";
import { randomUUID } from "node:crypto";
import { startPreviewReader } from "./prediction_map_preview_reader.mjs";
import {calendar} from "../rainmapper_core/viewers/prediction-map/assistant-demo.js";
import fs from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const chromePath = process.env.RAINMAPPER_TEST_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const [library, libraryCSS] = process.argv.slice(2);
const preview = process.argv.includes("--preview");
const capture = process.argv.includes("--capture");
const captures = [];
let loseReply = true, disconnected = false;
const assistant = process.argv.includes("--assistant");
const whisper = process.argv.includes("--whisper");
const qwen = process.argv.includes("--qwen");
const fieldCopy = process.argv.includes("--field-copy");
if (fieldCopy && (preview || !qwen)) throw Error("--field-copy requires automated --assistant --qwen");
const fieldKey = fieldCopy ? randomUUID() : null;
const interpreter = fieldCopy ? "assistant.evaluation.map_field_turn" : "assistant.map.interpret";
const interpreterPython = path.join(root, fieldCopy ? "mcp/.venv/bin/python" : ".venv/bin/python");
if (qwen && !assistant) throw Error("--qwen requires --assistant");
if (whisper && !assistant) throw Error("--whisper requires --assistant");
const argument = (name) => { const i = process.argv.indexOf(name); return i < 0 ? undefined : process.argv[i + 1]; };
if (whisper && !preview && !argument("--test-wav")) throw Error("Provide --test-wav with a synthetic question about camagrocs.");
const municipalDataset = argument("--municipalities");
const terrainIndex = argument("--terrain-index");
const landCover = argument("--land-cover"), geology = argument("--geology");
const geographyUnavailable = { location: { status: "unavailable" }, terrain: { status: "unavailable" } };
if (argument("--profiles")) geographyUnavailable.ecology = {status:"unavailable", species:[]};
let geographyLookup = async () => ({ location: { status: "not_connected" }, terrain: { status: "not_connected" } });
if (preview && (municipalDataset || terrainIndex || landCover || geology || argument("--forest-index") || argument("--openlandmap-ph"))) {
  const python = argument("--geography-python") || argument("--municipalities-python");
  const edition = argument("--municipalities-edition");
  if (!python || (municipalDataset && !edition)) throw Error("Geography preview requires a GDAL Python interpreter and municipality edition when used.");
  const readerArgs = [path.join(root, "scripts/prediction-map-local-geography.py")];
  if (landCover) readerArgs.push("--land-cover", landCover);
  if (geology) readerArgs.push("--geology", geology);
  for (const flag of ["--land-cover-parts", "--geology-parts", "--forest-index", "--forest-catalogs",
                      "--profiles", "--ecology-catalogs", "--gis-mappings", "--openlandmap-ph", "--ecology-ph-source"]) {
    if (argument(flag)) readerArgs.push(flag, argument(flag));
  }
  if (municipalDataset) readerArgs.push("--municipalities", municipalDataset, "--municipalities-edition", edition);
  if (terrainIndex) {
    readerArgs.push("--terrain-index", terrainIndex);
    for (const key of ["--soil-root", "--dem-root", "--regional-root"]) {
      if (!argument(key)) throw Error(`Missing ${key}`);
      readerArgs.push(key, argument(key));
    }
  }
  geographyLookup = startPreviewReader(python, readerArgs, root, geographyUnavailable);
}
let modelLookup = null;
if (preview && argument("--models-root")) {
  const args=[path.join(root,"scripts/prediction-map-local-model.py")];
  for (const [flag,value] of [["--models-root",argument("--models-root")],
      ["--registry-path",argument("--model-registry")],["--profiles-path",argument("--profiles")],
      ["--data-root",argument("--weather-data")],["--stations-file",argument("--weather-stations")]]) {
    if (!value) throw Error(`Missing model input ${flag}`);
    args.push(flag,value);
  }
  modelLookup = startPreviewReader(argument("--model-python") || path.join(root,".venv/bin/python"),args,root,
    {data_mode:"prediction",species:[],model_status:"unavailable",provenance:{scientifically_validated:false}},90000);
}
const weatherData = argument("--weather-data");
let weatherLookup = async () => ({ weather: { status: "not_connected" } });
if (preview && weatherData) {
  if (!argument("--weather-stations")) throw Error("Missing --weather-stations");
  weatherLookup = startPreviewReader(argument("--weather-python") || path.join(root,".venv/bin/python"),
    [path.join(root,"scripts/prediction-map-local-weather.py"),"--data-root",weatherData,"--stations-file",argument("--weather-stations")],
    root, { weather: { status: "unavailable" } });
}
if (!library || !libraryCSS) throw Error("Provide the locally downloaded MapLibre 4.7.1 JS and CSS paths.");
await fs.access(chromePath);
const profile = await fs.mkdtemp(path.join(os.tmpdir(), "prediction-map-browser-"));
// Preview preferences are isolated from real HA users/devices and scientific data.
const previewSettingsPath = preview ? path.join(os.tmpdir(), "rainmapper-prediction-map-preview-settings.json") : null;
let deviceSettings = capture ? {language:'es'} : {};
if (previewSettingsPath) {
  try {
    if ((await fs.stat(previewSettingsPath)).size > 65536) throw Error("Preview settings too large");
    deviceSettings = JSON.parse(await fs.readFile(previewSettingsPath,"utf8"));
  } catch (error) { if (error.code !== "ENOENT") throw error; }
}
let settingsSaves = 0;
const labels = Object.fromEntries(Object.entries(JSON.parse(await fs.readFile(path.join(root, "mushroom-data/mushroom_labels.json"))))
  .filter(([k]) => k.startsWith("ui.prediction_map_")).map(([k, v]) => [k.replace("ui.prediction_map_", ""), v]));
const example = JSON.parse(execFileSync(process.env.PYTHON_BIN || path.join(root, ".venv/bin/python"), ["-c", `import json
from rainmapper_core.mushroom_prediction_map import demo_result
print(json.dumps(demo_result(dict(contract='prediction_map_point_v1',request_id='browser_test',point=dict(lat=42,lon=1.9),start_date='2026-09-12',horizon_days=7,history_days=30,species_ids=[]))))`], { cwd: root }));
const base = path.join(root, "rainmapper_core/viewers/maplibre-viewer");
const extension = path.join(root, "rainmapper_core/viewers/prediction-map");
const assistantFiles = ["assistant.js","assistant.css","assistant-demo.js","assistant-labels.js","assistant-voice.js","assistant-places.js"];
if (assistant) assistantFiles.push("assistant-qwen.js");
let interpreting = false, warming = null, warmedAt = 0;
function warmMap() {
  if (!qwen || !assistantAllowed || warming || interpreting || transcribing) return;
  if (Date.now() - warmedAt < 30000) return;
  const start = performance.now();
  const child = execFile(interpreterPython, ["-B", "-m", interpreter, "--warmup"],
    {cwd:root, timeout:30000, maxBuffer:4096}, (err, output) => {
      if (!err && output.includes('"ready": true')) {
        warmedAt = Date.now();
        if (!preview) console.log({preloadMs:Math.round(performance.now()-start)});
      }
      if (warming === child) warming = null;
    });
  warming = child;
  child.stdin.end();
}
function stopWarmup() {
  if (warming) warming.kill();
}
process.on('exit', stopWarmup);
function interpretTurn(body, signal, progress) {
  return new Promise(resolve => {
    // One short-lived reader. Neither prompts nor output go in argv or logs.
    const child = execFile(interpreterPython, ["-B", "-m", interpreter],
      {cwd:root, signal, timeout:30000, maxBuffer:4096}, (error, stdout) => {
        if (!error) {
          try { return resolve(JSON.parse(stdout.trim().split('\n').at(-1))); } catch {}
        }
        resolve({error:"offline"});
      });
    if (fieldCopy) {
      let buffer = '';
      child.stdout.setEncoding('utf8');
      child.stdout.on('data', chunk => {
        buffer += chunk;
        if (buffer.includes('\n')) {
          try {
            const first = JSON.parse(buffer.split('\n')[0]);
            if (typeof first.evidence === 'string' && first.evidence.length <= 1100) progress(first);
          } catch {}
          buffer = '';
        }
      });
    }
    child.stdin.on("error", () => {});
    child.stdin.end(body);
  });
}
const voicePath = path.join(root, "local/runtime/map-assistant");
const speechPython = path.join(voicePath,"venv/bin/python");
const speechModel = path.join(voicePath,"ggml-small.bin");
if (whisper) await Promise.all([fs.access(speechPython), fs.access(speechModel)]);
let transcribe, transcribing = false, idleWhisper;
function unloadWhisper() {
  clearTimeout(idleWhisper);
  transcribe?.close();
  transcribe = null;
}
let sitesAllowed = false, predictionAllowed = !capture, historyAllowed = false, observationsAllowed = assistant && !preview;
let assistantAllowed = assistant;
let observationsMobileEnabled=capture || assistant && !preview, observationCalls=0;
let sitesCalls=0, sitesDelay=0, sitesFailure=false;
const historyCalls=[];let historyFailure=false, historyWorkerError=null;
let role = "admin", calls = 0, delay = 0, failure = false, richTerrain = true, lastExecution = null;
let compactMobileFixture = false;
let lastCalendar = null, lastStartDate = null;
let busyWorker = false;
let unavailableWorker = false;
const executionRequests = [];
let ecologyFixture = null;
let modelFixture = null;
let applicabilityDetailChanged = false, applicabilityDetailFailure = false;
let observationMoon = {category:'waning',illuminated_fraction:.0815,waxing:false};
let observationFavorableFlags = {normal:1,scarce:1,absent:0};
const asyncQueries = new Map();
// Manual preview measures actual reader/transport time; no artificial delay.
const station = { type: "Feature", geometry: { type: "Point", coordinates: [1.9, 42] },
  properties: { Name: "TEST STATION", Station: "TEST STATION", Code: "TEST", Source: "Meteocat",
    rain_mm: 20, Total: 20, Rain: 20, Name_Original: "TEST STATION", temp_max_c: 20, temp_min_c: 10 } };
const server = createServer(async (req, res) => {
  try {
    if (disconnected) return req.socket.destroy();
    if ((preview || assistant) && req.headers.host !== `127.0.0.1:${server.address().port}`) {
      res.writeHead(403); res.end(); return;
    }
    const url = new URL(req.url, "http://localhost");
    const name = url.pathname.split("/").at(-1);
    const send = (data, type = "application/json", status = 200) => { res.writeHead(status, { "Content-Type": type, "Cache-Control": "no-store" }); res.end(typeof data === "string" || Buffer.isBuffer(data) ? data : JSON.stringify(data)); };
    if (capture && /^capture(-worker|-photo|-queue|-offline|-labels)?\.(js|css|html)$/.test(name)) {
      return send(await fs.readFile(path.join(extension,name)),name.endsWith('.html')?'text/html':name.endsWith('.css')?'text/css':'application/javascript');
    }
    if (capture && url.pathname.includes('/capture/')) {
      assert.equal(req.headers.authorization,'Bearer isolated-test-token');
      if (name === 'catalog') return send({photos:true,species:[['lv','Lactarius vinosus','Vinader'],
        ['ld','Lactarius deliciosus','Rovelló','Níscalo'],['ln','Lepista nuda']],
        levels:['Excepcional','Muy abundante','Abundante','Normal','Escasa','Muy escasa','Ausencia'].map((v,i)=>[String(i),{es:v,ca:i===1?"Molt abundant":v,en:i===1?"Very abundant":v}])});
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      const raw = Buffer.concat(chunks);
      const data = JSON.parse(raw.subarray(0, raw.indexOf(10)).toString());
      captures.push({data,raw});
      if (loseReply) { loseReply=false; return send({},'application/json',503); }
      return send({id:data.id,observation:'obs_map_test',photo:data.photo});
    }
    const queryPath = url.pathname.match(/\/queries\/(browser_async_\d+)(\/cancel)?$/);
    if (qwen && url.pathname === '/assistant-preview/warmup') {
      if (req.method !== 'POST' || req.headers.origin !== origin || !assistantAllowed ||
          req.headers['content-type'] !== 'application/json' || req.headers['content-length'] !== '0')
        return send({},'application/json',403);
      warmMap();
      return send({},'application/json',202);
    }
    if (qwen && url.pathname === '/assistant-preview/interpret') {
      if (fieldCopy && req.headers['x-field-test'] !== fieldKey) return send({},'application/json',403);
      if (req.method !== 'POST' || req.headers.origin !== origin || !assistantAllowed ||
          req.headers['content-type'] !== 'application/json') return send({},'application/json',403);
      const size = Number(req.headers['content-length']);
      if (!Number.isInteger(size) || size < 2 || size > 2048) return send({},'application/json',413);
      const chunks = [];
      for await (const chunk of req) chunks.push(chunk);
      if (interpreting || transcribing) return send({},'application/json',429);
      stopWarmup();
      const controller = new AbortController();
      res.once('close', () => controller.abort());
      interpreting = true;
      try {
        const result = await interpretTurn(Buffer.concat(chunks), controller.signal, event => {
          if (res.destroyed || res.headersSent || !assistantAllowed) return;
          res.writeHead(200,{'Content-Type':'application/x-ndjson','Cache-Control':'no-store'});
          res.write(JSON.stringify(event)+'\n');
        });
        if (res.destroyed) return;
        if (res.headersSent) return res.end(JSON.stringify(assistantAllowed ? result : {error:'offline'})+'\n');
        if (!assistantAllowed) return send({},'application/json',403);
        if (result.error === 'busy') return send({},'application/json',429);
        return send(result,'application/json',result.plan ? 200 : result.error === 'invalid' ? 422 : 503);
      } finally { interpreting = false; }
    }
    if (whisper && url.pathname === '/assistant-preview/transcribe') {
      const lang = req.headers['x-assistant-language'];
      if (req.method !== 'POST' || req.headers.origin !== origin || !assistantAllowed || !['es','ca','en'].includes(lang) ||
          req.headers['content-type'] !== 'application/octet-stream') return send({},'application/json',403);
      const size = Number(req.headers['content-length']);
      if (!Number.isInteger(size) || size < 8000 || size > 384000 || size % 2) return send({},'application/json',413);
      if (transcribing || interpreting) return send({},'application/json',429);
      transcribing = true;
      clearTimeout(idleWhisper);
      try {
        const chunks = [];
        for await (const chunk of req) chunks.push(chunk);
        transcribe ??= startPreviewReader(speechPython, ['assistant/map/transcribe.py', speechModel],root,{error:'offline'},14000);
        const result = await transcribe({lang,pcm:Buffer.concat(chunks).toString('base64')});
        if (result.error === 'offline') unloadWhisper();
        if (!assistantAllowed) return send({},'application/json',403);
        return send(result,'application/json',result.error ? 503 : 200);
      } finally {
        transcribing = false;
        if (transcribe) idleWhisper = setTimeout(unloadWhisper, 60000);
      }
    }
    if (queryPath) {
      const job = asyncQueries.get(queryPath[1]);
      if (!job) return send({error:"not_found"},"application/json",404);
      if (queryPath[2]) { job.cancelled=true; return send({state:"cancelled"}); }
      assert.equal(url.searchParams.get("wait"), "1");
      if (job.ready > performance.now()) await pause(Math.min(8000, job.ready - performance.now()));
      if (job.cancelled) return send({error:"cancelled"},"application/json",409);
      if (performance.now() < job.ready) return send({state:"queued"},"application/json",202);
      return send(job.response);
    }
    if (name === "maplibre.js") return send(await fs.readFile(library), "application/javascript");
    if (name === "maplibre.css") return send(await fs.readFile(libraryCSS), "text/css");
    if (url.pathname.startsWith("/auth/")) {
      if (name === "device-settings") {
        if (req.method === "POST") {
          const chunks=[]; let size=0;
          for await (const chunk of req) { size+=chunk.length; if (size>32768) return send({},"application/json",413); chunks.push(chunk); }
          const values=JSON.parse(Buffer.concat(chunks)).settings;
          const previous=deviceSettings.prediction_execution;
          const previousCalendar=deviceSettings.prediction_timezone;
          deviceSettings={...values};
          if (!["local","worker"].includes(deviceSettings.prediction_execution)) {
            delete deviceSettings.prediction_execution;
            if (previous) deviceSettings.prediction_execution=previous;
          }
          if (!deviceSettings.prediction_timezone && previousCalendar) deviceSettings.prediction_timezone=previousCalendar;
          if (previewSettingsPath) await fs.writeFile(previewSettingsPath,JSON.stringify(deviceSettings),{mode:0o600});
          settingsSaves++;
        }
        return send({ ok: true, settings: deviceSettings });
      }
      return send({ ok: true, user: { username: preview ? "preview" : "test", role, can_record_observations:capture, can_attach_observation_photos:capture, can_use_map_assistant:assistantAllowed, can_use_heatmap: true, can_use_layer_metrics: true, can_use_estimated_field: true, can_use_prediction_map: predictionAllowed, can_use_historical_map:historyAllowed, can_use_known_sites_map:sitesAllowed, can_use_observations_map:observationsAllowed } });
    }
    if (name === "capabilities") return send({ can_record_observations:capture, can_use_map_assistant:assistantAllowed, can_use_prediction_map: predictionAllowed, can_use_historical_map:historyAllowed, can_use_known_sites_map:sitesAllowed, can_use_observations_map:observationsAllowed, admin_only: false, data_mode:preview ? "simulation" : "prediction", executors:{local:true,worker:!preview} }, "application/json", (assistantAllowed || predictionAllowed || historyAllowed || observationsAllowed || sitesAllowed || capture) ? 200 : 403);
    if (assistant && !preview && url.pathname.includes('/read/map-')) {
      if (!assistantAllowed || !observationsAllowed) return send({},'application/json',403);
      const point = [1.9,42];
      if (name==='map-records' && url.searchParams.get('species')?.toLowerCase()==='rovellons' &&
          url.searchParams.get('month')==='11' && url.searchParams.get('year')==='2026')
        return send({consulta:'records',especie:'Lactarius deliciosus',revision:'observations-test',registros:0,puntos:[]});
      if (name==='map-records' && url.searchParams.get('species')?.toLowerCase()==='rovellons' &&
          url.searchParams.get('month')==='11' && !url.searchParams.has('year'))
        return send({consulta:'records',especie:'Lactarius deliciosus',revision:'observations-test',registros:2,
          puntos:[{id:'obs-1',point,area:'Test area',fecha:'2026-11-29'},
                  {id:'obs-2',point:[1.95,42.01],area:'Test area',fecha:'2024-11-23'}]});
      if (name==='map-records' && url.searchParams.get('species')==='niscalos')
        return send({consulta:'records',especie:'Lactarius deliciosus',revision:'observations-test',registros:1,
          puntos:[{id:'obs-a',point,area:'Test area',fecha:'2020-01-01'}]});
      if (name==='map-site' && url.searchParams.get('place')==='alinya')
        return send({consulta:'site',puntos:[{tipo:'area',area:'Alinyà',point}]});
      if (name==='map-site' && url.searchParams.get('place')==='sant iscle de vallalta')
        return send({consulta:'site',puntos:[{tipo:'municipio',area:'Sant Iscle de Vallalta',point:[2,41]}]});
      if (name==='map-forecast' && !url.searchParams.has('species') && req.headers['x-assistant-explain']==='1') {
        const tomorrow = calendar('Europe/Madrid');
        tomorrow.setUTCDate(tomorrow.getUTCDate()+1);
        const fecha = tomorrow.toISOString().slice(0,10);
        if (url.searchParams.get('date') !== fecha) return send({},'application/json',400);
        const result = {consulta:'forecast',fecha,estado:'abstencion',favorables:0,puntos:[]};
        return send(JSON.stringify({result})+'\n'+JSON.stringify({analysis:'Interpretación de prueba.'}),
          'application/x-ndjson');
      }
      if (name==='map-forecast' && ['niscalos','níscalos'].includes(url.searchParams.get('species'))) {
        const day = url.searchParams.get('date');
        const now = calendar('Europe/Madrid');
        const today = now.toISOString().slice(0,10);
        now.setUTCDate(now.getUTCDate()+1);
        if (day === now.toISOString().slice(0,10))
          return send({consulta:'forecast',fecha:day,estado:'fuera_temporada',favorables:0,puntos:[]});
        if (day !== today) return send({},'application/json',400);
      }
      if (name==='map-forecast') return send({consulta:'forecast',fecha:'2026-12-31',estado:'completo',
        favorables:2,puntos:[{area:'Zona A',point},{area:'Zona B',point:[1.95,42.01]}]});
      if (name==='map-conditions') return send({consulta:'conditions',con_coincidencias:1,
        ejemplos:[{area:'Zona C',point}]});
      return send({},'application/json',400);
    }
    if(name==='known-sites') {
      sitesCalls++;
      const features=[{type:'Feature',id:'area:a',properties:{kind:'area',name:'Test area',label_point:[1.9,42.02]},
        geometry:{type:'Polygon',coordinates:[[[1.88,41.98],[1.96,41.98],[1.96,42.04],[1.88,42.04],[1.88,41.98]]]}},
        {type:'Feature',id:'micro_area:m',properties:{kind:'micro_area',name:'<b>Test microarea</b>',label_point:[1.925,42]},
        geometry:{type:'Polygon',coordinates:[[[1.91,41.99],[1.94,41.99],[1.94,42.01],[1.91,42.01],[1.91,41.99]]]}}];
      return setTimeout(()=>send({type:'FeatureCollection',features},'application/json',!sitesAllowed?403:sitesFailure?503:200),sitesDelay);
    }
    if(url.pathname.includes('/observations/')) {
      observationCalls++;
      if(!observationsAllowed&&!capture)return send({error:'forbidden'},'application/json',403);
      const revision='observations-test';
      if(name==='species')return send({revision,abundance_favorable:observationFavorableFlags,species:[{id:'obs-sp',name:'Observed species',count:4,mapped_count:4,favorable_count:['normal','absent','unknown','scarce'].filter(key=>observationFavorableFlags[key]===1).length}]});
      if(name==='points')return send({revision,points:[['obs-a',1.9,42,'2020-01-01','normal'],['obs-b',1.9,42,'2030-01-01','absent'],['obs-c',1.9,42,'2030-01-01','unknown'],['obs-d',1.94,42,'2021-02-03','scarce']],next_offset:null});
      if(name==='photo')return send(Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAKAAAAB4CAIAAAD6wG44AAACRElEQVR4nO3dsU1DMRRGYSdKg0TnGRiLliEyAEMwER0FJQUT0CHR0lJQRc++v4/P6SOR+3GtQF5eTm+f7824nat/ABubwPAEhicwPIHhCQxPYHgCwxMYnsDwBIYnMDyB4QkM79KIfT0/3fbAfn1prE5Lvx98M+Q+8OsBT0NlYK8BXI66LnY0cKzrQtKJwAu55ksHAS/tGisdAQyjjWIuBgbThjCXAW9CW85c86/KDXVb0bOevcF70hau8tQNVnf+HOYBq1syjRlHtLSFx/XwDVa3dj5jgdUtn9JAYHUTZuUlO/BGAbu+IRMbAqxuztw8ouEdD+z6Rk3PDYZ3MLDrmzZDNxjekcCub+Ak3WB4AsMTGJ7A8ASGJzA8geEJDO9M+hwOpn7cJN1geAcDu8RpM3SD4R0P7BJHTc8NhjcE2CXOmduoDdY4ZGIe0fAGArvECbMau8Eal09p+BGtce185t2jw0vySn71573IcpVLpjH1VbTG8+dQcyO0bY/rPv0d1Zq/g/dc5V7xrL1X5Yx2vFflJid2rz6rIoCRzL2aNg6YId0zXKOBV5TuYa5rAOdL91TXxYCjsHs86trAf/Obz+DA//Zwf/d6fdxhO/cFvu2BH98/DZeX7MATGJ7A8ASGJzA8geEJDE9geALDExiewPAEhicwPIHhCQxPYHgCwxMYnsDwBIYnMDyB4QkMT2B4AsMTGJ7A8ASGJzC8S8OF/JDgzbnB8ASGJzA8geEJDE9geALDExiewPAEhicwPIHhCdzY/QJklcm7NER4tQAAAABJRU5ErkJggg==','base64'),'image/png');
      if(name==='detail')return send({revision,observation:{id:url.searchParams.get('id'),species:'Observed species',species_id:'lactarius_deliciosus',date:url.searchParams.get('id')==='obs-a'?'2020-01-01':'2030-01-01',...(sitesAllowed?{area:'Test area',microarea:'Test microarea'}:{}),abundance:'Abundante',hosts:['Pinus','Quercus'],forest:['Pinar'],gis:{hosts:[1],forest:[0]},has_photo:url.searchParams.get('id')==='obs-b',moon:observationMoon,coordinates:[1.9,42],altitude_m:734,uncertainty:{meters:500,origin:'assumed_unknown_500m'},observer:'<script>Not HTML</script>'}});
    }
    if (name === "demo" || name === "queries") {
      calls++;
      const chunks = []; let size = 0;
      for await (const chunk of req) {
        size += chunk.length;
        if (size > 32768) return send({ error: "request_too_large" }, "application/json", 413);
        chunks.push(chunk);
      }
      const query = JSON.parse(Buffer.concat(chunks));
      lastExecution = query.execution || "local";
      executionRequests.push(query);
      lastCalendar = query.calendar_timezone;
      lastStartDate = query.start_date;
      if (busyWorker && lastExecution === "worker") return send({error:"worker_busy"},"application/json",503);
      if (unavailableWorker && lastExecution === "worker") return send({error:"executor_unavailable"},"application/json",503);
      if (!["local","worker"].includes(lastExecution)) return send({error:"invalid_execution"},"application/json",400);
      if (preview && lastExecution === "worker") return send({error:"executor_unavailable"},"application/json",503);
      if(query.contract==='prediction_map_weather_history_v1') {
        historyCalls.push(query);
        if(historyWorkerError && query.execution==='worker')return send({error:historyWorkerError},'application/json',503);
        if(historyFailure)return send({error:'query_failed'},'application/json',409);
        const columns=['Latitud','Longitud','Codi Estació','Estació','Total','Source','history_source','history_code','history_count','history_loaded','Data_Pluja_01','Pluja_Diaria_01'];
        const row=[42,1.9,'TEST','Historical station',7,'Meteocat','meteocat','TEST',30,query.station?1:0,'11/09/2026',7];
        const response={...query,columns,rows:[row],generation:'history-fixture',total_stations:1,next_offset:null,
          execution:{mode:query.execution,compute_ms:12,rows_read:30},generated_at:'2026-09-22T00:00:00Z'};
        const id=`browser_async_${calls}`;asyncQueries.set(id,{response});
        return send({query_id:id,state:'queued'},'application/json',202);
      }
      const started = performance.now();
      const response = { ...example, request_id: query.request_id, point: query.point };
      if (query.competing_selection) Object.assign(response,{competing_selection:true,k_value:query.k_value});
      if (preview) {
        const start = new Date(`${query.start_date}T00:00:00Z`);
        if (!Number.isFinite(start.getTime())) return send({ error: "invalid_date" }, "application/json", 400);
        response.dates = Array.from({ length: 7 }, (_, i) => new Date(start.getTime() + i * 86400000).toISOString().slice(0, 10));
        Object.assign(response, await geographyLookup({...query.point, start_date:query.start_date, horizon_days:query.horizon_days, species_ids:query.species_ids, model_inputs:!!modelLookup}));
        if (modelLookup) {
          Object.assign(response, {data_mode:'prediction', species:[], provenance:{engine:'existing_python_predictor',scientifically_validated:false}});
          if (response.ecology?.status === 'available' && !response.ecology.abstention_reason &&
              response.ecology.species.some(row => row.status === 'compatible' && row.daily_season_phases?.some(p => ['main','secondary'].includes(p)) && (!query.species_ids?.length || query.species_ids.includes(row.species_id)))) {
            Object.assign(response, await modelLookup({request:query,geography:response}));
          }
        }
        delete response.model_soil_water;
        const end = new Date(start.getTime()-86400000).toISOString().slice(0,10);
        Object.assign(response, await weatherLookup({ ...query.point, altitude_m: response.terrain?.elevation?.value_m,
          end_day: end, days: query.history_days, calendar_timezone: query.calendar_timezone }));
      } else {
        const weatherDates = Array.from({length:60},(_,i)=>new Date(Date.UTC(2026,6,14+i)).toISOString().slice(0,10));
        const values = value => weatherDates.map((_,i)=>i===57 ? null : value);
        response.weather = { status:"partial", data_mode:"observed_idw", dates:weatherDates,
          radius_km:15, sources:["meteocat"], nearby_stations:2,
          water_balance:{data_mode:"estimated_water_balance",profile_depth_cm:30,capacity_mm:60,
            method_id:"regulated_pm_single_layer_v1",history_start:"2025-09-13",history_days:365,
            et0_methods:weatherDates.map(()=>"pm_station_wind"),wind_stations:{WM:{name:"Estació prova",distance_km:4,altitude_m:1600}},
            smi_low_pct:weatherDates.map((_,i)=>i===57?null:i===0?0:i===1?95:35+i/2),
            smi_high_pct:weatherDates.map((_,i)=>i===57?null:i===0?5:i===1?100:45+i/2),
            balance_mm:weatherDates.map((_,i)=>i===57?null:i%2?4:-3),
            smi_legacy_pct:weatherDates.map((_,i)=>i===57?null:20+i/2),
            smi_pct:weatherDates.map((_,i)=>i===57?null:i===0?0:i===1?100:40+i/2),
            smi_reasons:weatherDates.map((_,i)=>i===57?"inputs_incomplete":null)},
          series:{rain_mm:values(2),temp_min_c:values(10),temp_max_c:values(20),humidity_min_pct:values(40),humidity_max_pct:values(80)},
          ...(richTerrain ? {wind:{station_name:"Viento <b>literal</b>",distance_km:2,avg_kmh:values(0),gust_kmh:values(12)}} : {}) };
        response.location = calls === 1 ? { status: "available", name: "Municipio de prueba <b>literal</b>" } : { status: "ambiguous" };
        if (compactMobileFixture) response.location = {status:"available",name:"La Quar"};
        response.land_context = {
          trees: richTerrain ? {status:"available",items:[
            {label:"Encinas <b>literal</b>",scientific_name:"Quercus ilex",labels:{es:"Encinas <b>literal</b>",en:"Holm oak",ca:"Alzina"}},
            {label:"Robles",scientific_name:"Quercus",labels:{es:"Robles",ca:"Roures"}},
            {label:"Pinos"}]} : {status:"not_connected"},
          vegetation: richTerrain ? {status:"available",code:"221",label:"Bosc <b>literal</b>",source_id:"icgc_cobertes_2024",edition:"2024"} : {status:"resource_limit"},
          geology: richTerrain ? {status:"available",code:"test",label:"Geologia de prueba",source_id:"geology_50000",edition:"2024-12"} : {status:"not_covered"}
        };
        response.terrain = richTerrain ? { status: "partial", data_mode: "geographic_sources",
          elevation: { status: "available", value_m: 765.3, resolution_m: 5, source_id: "dem_5m" },
          ph_openlandmap: {status:"available",source_id:"openlandmap_soildb_ph",estimate:6.7,lower:5.6,upper:7.9,
            depth_cm:[0,30],interval_probability:0.68,lookup:{method:"nearest",distance_m:84}},
          ph: { status: "partial", resolution_m: 250, source_id: "soilgrids_2_phh2o", depths: [
            { depth_cm: [0, 5], median: 6.3, lower: 4.3, upper: 8, status: "available" },
            { depth_cm: [5, 15], median: null, lower: null, upper: null, status: "no_data" },
            { depth_cm: [15, 30], median: 6.4, lower: null, upper: 8, status: "partial" }] } }
          : { status: "no_data", data_mode: "geographic_sources", elevation: { status: "not_covered" }, ph: { status: "no_data" } };
      }
      if (!preview && ecologyFixture) response.ecology = {...ecologyFixture, dates:response.dates};
      if (!preview && modelFixture) Object.assign(response,modelFixture);
      if (!preview && query.applicability_page) {
        if (applicabilityDetailFailure) return send({error:'query_failed'},'application/json',409);
        const {day,offset} = query.applicability_page;
        const species = response.species.find(r => r.species_id === query.species_ids[0]);
        const info = species.applicability_details[species.applicability[day]];
        response.applicability_page = {species_id:species.species_id,day,offset,outside:info.outside,total:info.total,
          rows:Array.from({length:Math.min(32,info.outside-offset)}, (_,i) => [`temp_min_c__lag_${String(offset+i).padStart(3,'0')}`,23.94,-7.18,22.44])};
        if (applicabilityDetailChanged) response.provenance = {...response.provenance,weather_generation:'changed'};
      }
      if (compactMobileFixture) {
        response.terrain.ph_openlandmap.lookup={method:'cell'};
        response.land_context.trees.items[0].labels={es:'Encina',ca:'Alzina',en:'Holm oak'};
        response.ecology.mapped_context={soil_tendencies:[
          {id:'calcareous',label:{es:'Calizo',ca:'Calcari',en:'Calcareous'}},
          {id:'sandy',label:{es:'Arenoso',ca:'Sorrenc',en:'Sandy'}}]};
      }
      if (!preview && query.start_date==='2020-01-01' && query.observation_id==='obs-a') {
        response.dates=Array.from({length:7},(_,i)=>new Date(Date.parse(query.start_date+'T00:00:00Z')+i*86400000).toISOString().slice(0,10));
        response.data_mode='prediction';
        response.ecology={status:'available',abstention_reason:null,dates:response.dates,species:[{
          species_id:'lactarius_deliciosus',name:'Observed species',scientific_name:'Lactarius deliciosus',
          status:'compatible',daily_statuses:Array(7).fill('compatible'),daily_season_phases:Array(7).fill('main'),reasons:[]}]};
        response.species=[{species_id:'lactarius_deliciosus',label_key:'lactarius_deliciosus',status:'available',
          probabilities:[.37,.38,.39,.4,.41,.42,.43],models:Array(7).fill(0),model_labels:['LR-V3'],
          training_observation_usage:['used','not_used','legacy','unavailable','used','used','used']}];
        if (!query.species_ids.length) {
          response.ecology.species.push({...response.ecology.species[0],species_id:'amanita_caesarea',name:'Other species',scientific_name:'Amanita caesarea'});
          response.species.push({species_id:'amanita_caesarea',label_key:'amanita_caesarea',status:'available',
            probabilities:Array(7).fill(.8),models:Array(7).fill(0),model_labels:['RF-V4'],training_observation_usage:Array(7).fill('not_used')});
        }
      }
      response.execution = {mode:lastExecution,compute_ms:performance.now()-started};
      response.calendar_timezone = query.calendar_timezone;
      if (!preview && lastExecution === "worker" && !failure) {
        const id = `browser_async_${calls}`;
        asyncQueries.set(id,{response,ready:performance.now()+delay});
        return send({query_id:id,state:"queued"},"application/json",202);
      }
      return setTimeout(() => send(response, "application/json", failure ? 503 : 200), delay);
    }
    if (name === "config.js") return send(`window.RAINMAPPER_CONFIG=${JSON.stringify({ authRequired: true, authBase: "/auth", dataBase: "data/", predictionMap: { apiBase: "/api/mushrooms/prediction-map", contract: "prediction_map_point_v1", historyContract:"prediction_map_weather_history_v1", observationsMobileEnabled, labels, assistantDemo:assistant, assistantLocalVoice:whisper, assistantLocalQwen:qwen, assistantField:fieldCopy && process.argv.includes("--month-check") } })}`, "application/javascript");
    if (name === "index.html") {
      const page = (await fs.readFile(path.join(base, name), "utf8"))
        .replace("https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css", "/maplibre.css")
        .replace("https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js", "/maplibre.js");
      const setup = `<script>
        localStorage.setItem('rainmapperMaplibreAuth',JSON.stringify({username:'test',role:'${role}',sessionToken:'isolated-test-token',deviceId:'isolated-test-device'}));
        ${preview ? "" : `const NativeMap=maplibregl.Map;
        const blank={version:8,sources:{},layers:[{id:'blank',type:'background',paint:{'background-color':'#d9e6ec'}}]};
        maplibregl.Map=class extends NativeMap {constructor(options){super({...options,style:blank,center:[1.9,42],zoom:9});}setStyle(){return super.setStyle(blank);}};`}
      </script>`;
      let composed = page.replace('<script src="config.js', setup + '<script src="config.js');
      composed = composed.replace("</body>", '<script src="prediction-bootstrap.js"></script></body>');
      return send(composed, "text/html");
    }
    if (url.pathname.includes("/data/")) {
      if (preview && /^(01|07|14|21|30|60|90)d\.geojson$/.test(name)) {
        return send(await fs.readFile(path.join(root, "docker-data/PublicData", name)));
      }
      return send(name.endsWith(".geojson") ? { type: "FeatureCollection", features: [station] } : {});
    }
    if (["app.js", "style.css", "translations.json"].includes(name)) return send(await fs.readFile(path.join(base, name)), name.endsWith(".css") ? "text/css" : name.endsWith(".json") ? "application/json" : "application/javascript");
    if (assistant && assistantFiles.includes(name)) return send(await fs.readFile(path.join(extension,name)),name.endsWith('.css')?'text/css':'application/javascript');
    if (["prediction-bootstrap.js", "prediction-mode.js", "prediction-mode.css", "prediction-weather.js", "historical-mode.js", "historical-mode.css", "observations-mode.js", "observations-mode.css", "known-sites-mode.js", "known-sites-mode.css", "measurement-mode.js", "measurement-mode.css", "measurement-terrain.js"].includes(name)) return send(await fs.readFile(path.join(extension, name)), name.endsWith(".css") ? "text/css" : "application/javascript");
    return send({}, "application/json", 404);
  } catch (error) { res.writeHead(500); res.end(String(error)); }
});
await new Promise(resolve => server.listen(preview ? Number(argument("--port") || 0) : 0, "127.0.0.1", resolve));
const origin = `http://127.0.0.1:${server.address().port}`;
const assistantURL = origin + '/protected/maplibre/index.html?assistant=demo';
if (preview) {
  warmMap();
  if (assistant) console.log(JSON.stringify({assistantURL,simulation:true,whisper,qwen}));
  console.log(JSON.stringify({ preview: origin + "/protected/prediction-map/index.html", weather: "docker-data/PublicData (read-only)", observed_weather: weatherData || "not_connected", prediction: modelLookup ? "existing_python_predictor" : "simulated", municipalities: municipalDataset || "not_connected", terrain: terrainIndex || "not_connected", demo_delay_ms: delay }));
  const stop = () => { server.closeAllConnections(); server.close(() => process.exit(0)); };
  process.on("SIGINT", stop); process.on("SIGTERM", stop);
  await new Promise(() => {});
}
const chrome = spawn(chromePath, ["--headless", "--no-first-run", "--disable-background-networking", "--disable-component-update",
  "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank"], { stdio: "ignore" });
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
let ws, serial = 0; const waiting = new Map(); const errors = [];
const watchdog = setTimeout(() => { console.error("Browser timeout", errors); chrome.kill("SIGTERM"); server.close(); process.exit(2); }, qwen ? 210000 : 90000);
function send(method, params = {}) { const id = ++serial; return new Promise((resolve, reject) => { waiting.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); }); }
async function evaluate(expression) {
  const answer = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true, userGesture: assistant });
  if (answer.exceptionDetails) throw Error(JSON.stringify(answer.exceptionDetails));
  return answer.result.value;
}
async function until(expression, tries = 80) {
  for (let i = 0; i < tries; i++) { if (await evaluate(expression)) return; await pause(75); }
  throw Error(`Condition failed: ${expression}; ${JSON.stringify(errors)}`);
}
async function clickAt(lon, lat) {
  const point = await evaluate(`(()=>{const p=map.project([${lon},${lat}]);const r=map.getCanvas().getBoundingClientRect();return {x:r.left+p.x,y:r.top+p.y}})()`);
  for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await send("Input.dispatchMouseEvent", { type, ...point, button: type === "mouseMoved" ? "none" : "left", clickCount: type === "mouseMoved" ? 0 : 1 });
}
async function clickMeasurementPoint(index) {
  const point = await evaluate(`(()=>{const r=document.querySelectorAll('.mm-point')[${index}].getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);
  for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await send('Input.dispatchMouseEvent', {type, ...point, button:type==='mouseMoved'?'none':'left', clickCount:type==='mouseMoved'?0:1});
}
async function checkFixedHeader() {
  const state = await evaluate(`(()=>{
    const header=document.querySelector('.pm-result-header'), body=document.querySelector('.pm-result-body'),
      date=header.querySelector('select'), popup=document.querySelector('.pm-result');
    body.scrollTop=0;
    const before=header.getBoundingClientRect();
    body.scrollTop=body.scrollHeight;
    const after=header.getBoundingClientRect(), d=date.getBoundingClientRect(), r=popup.getBoundingClientRect();
    const result={fixed:before.top===after.top && before.bottom===after.bottom,
      dateVisible:d.top>=r.top && d.bottom<=r.bottom,
      scrolled:body.scrollTop>0, fits:body.scrollHeight<=body.clientHeight, bodyHeight:body.clientHeight, outerScroll:popup.scrollTop};
    body.scrollTop=0;
    return result;
  })()`);
  assert.ok(state.fixed && state.dateVisible && (state.scrolled || state.fits), JSON.stringify(state));
  assert.ok(state.bodyHeight >= 80, JSON.stringify(state));
  assert.equal(state.outerScroll, 0);
}
try {
  let port;
  for (let i = 0; i < 80; i++) { try { port = (await fs.readFile(path.join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0]; break; } catch { await pause(75); } }
  if (!port) throw Error("Chrome did not start");
  const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws = new WebSocket(pages.find(p => p.type === "page").webSocketDebuggerUrl);
  await new Promise(resolve => ws.addEventListener("open", resolve, { once: true }));
  ws.addEventListener("message", event => { const message = JSON.parse(event.data); if (message.id) { const task = waiting.get(message.id); waiting.delete(message.id); message.error ? task.reject(message.error) : task.resolve(message.result); } else if (message.method === "Runtime.exceptionThrown") errors.push(message.params.exceptionDetails); });
  await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable");
  await send("Network.setBlockedURLs", { urls: ["https://*"] });
  if (capture) {
    const {checkCapture} = await import('./map_capture_browser.mjs');
    await checkCapture({send,evaluate,until,origin,captures,profile,disconnect:value=>{disconnected=value;}});
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({ok:true,capture:true,profile}));
  } else if (assistant) {
    const {checkAssistant} = await import('./map_assistant_browser.mjs');
    await checkAssistant({send, evaluate, until, clickAt, pause, profile, assistantURL, origin, whisper, qwen, fieldKey,
      waitWarm:async () => {
        for (let i=0; i<330 && !warmedAt; i++) await pause(100);
        assert.ok(warmedAt, 'Initial Qwen preload failed');
      }, testWav:argument("--test-wav"), locationWav:argument("--test-location-wav"),
      revoke: () => { assistantAllowed = false; }});
    assert.equal(calls + historyCalls.length + sitesCalls, 0);
    assert.equal(observationCalls, whisper && argument("--test-location-wav") ? 2 : 1);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ok:true, assistant:true, whisper, qwen, profile, jobs:calls}));
  } else {
  await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: origin + "/protected/prediction-map/index.html" });
  await until("!!document.getElementById('prediction-mode-toggle') && !!map.getLayer('station-circles')");
  // Measuring is a basic map tool, with physical DEM independent of the camera.
  await until("!!document.getElementById('measurement-mode-toggle')");
  assert.equal(await evaluate("document.getElementById('north-toggle').nextElementSibling.id"), 'measurement-mode-toggle');
  assert.equal(await evaluate("document.getElementById('measurement-mode-toggle').nextElementSibling.id"), 'info-toggle');
  const beforeMeasurement = calls;
  await evaluate(`(async()=>{window.measurementTestFetch=window.fetch;window.measurementTileCalls=0;window.measurementFailure=false;window.measurementDelay=false;
    const dem=document.createElement('canvas');dem.width=dem.height=256;const ctx=dem.getContext('2d');
    ctx.fillStyle='rgb(128,100,0)';ctx.fillRect(0,0,256,256);
    window.measurementDemUrl=dem.toDataURL('image/png');
    window.measurementBlob=await new Promise(resolve=>dem.toBlob(resolve));
    window.fetch=(url,options)=>String(url).startsWith('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/')?
      (window.measurementTileCalls++,window.measurementDelay?new Promise(resolve=>{window.finishMeasurement=()=>resolve(new Response(window.measurementBlob))}):Promise.resolve(new Response(window.measurementBlob,{status:window.measurementFailure?503:200}))):window.measurementTestFetch(url,options);
    map.jumpTo({center:[1.9,42],zoom:13,pitch:0});applyLanguage('es');
    document.getElementById('prediction-mode-toggle').click();})()`);
  await until("document.getElementById('prediction-mode-toggle').getAttribute('aria-pressed')==='true'");
  await evaluate("document.getElementById('measurement-mode-toggle').click()");
  assert.ok(await evaluate("(()=>{const s=getComputedStyle(document.querySelector('.mm-reset'));return s.color!==s.backgroundColor})()"));
  assert.equal(await evaluate("document.querySelector('.mm-reset').ariaLabel"),'Nueva medición');
  await clickAt(1.9,42);
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),1);
  assert.equal(await evaluate("document.querySelector('.mm-point').textContent"),'A');
  const anchorBefore = await evaluate("document.querySelector('.mm-point').style.transform");
  const pointer = await evaluate("(()=>{const p=map.project([1.906,42.003]),r=map.getCanvas().getBoundingClientRect();return {x:p.x+r.left,y:p.y+r.top}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...pointer,button:'none'});
  await until("map.getSource('map-measurement')._data.features.length===1");
  assert.equal(await evaluate("document.querySelector('.mm-point').style.transform"),anchorBefore,'Point A stays anchored during preview');
  assert.equal(await evaluate('window.measurementTileCalls'),0,'Moving the preview does not fetch DEM');
  const previewShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'measurement-preview.png'),Buffer.from(previewShot.data,'base64'));
  await clickAt(1.906,42.003);
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),2);
  assert.equal(calls,beforeMeasurement,'Measurement must not request predictions, even over a station');
  assert.equal(await evaluate("document.querySelector('[data-measure=change]').textContent"),'0 m');
  const measured = await evaluate("document.querySelector('.mm-values').textContent");
  const pickedPoints = await evaluate("(()=>{const c=map.getSource('map-measurement')._data.features[0].geometry.coordinates;return [c[0],c.at(-1)]})()");
  const tileCalls = await evaluate('window.measurementTileCalls');
  await evaluate(`window.measurementMapErrors=[];map.on('error',e=>window.measurementMapErrors.push(String(e.error)));
    map.addSource(TERRAIN_SOURCE_ID,{type:'raster-dem',tiles:[window.measurementDemUrl],tileSize:256,encoding:'terrarium',maxzoom:15});undefined`);
  await until('map.isStyleLoaded()');
  await evaluate('terrainExaggeration=1;setTerrainEnabled(true);map.jumpTo({pitch:50,bearing:25});undefined');
  // MapLibre 4.7.1's queryTerrainElevation is relative to the camera target;
  // the synthetic plane is therefore zero there. Verify its loaded absolute DEM.
  try { await until("map.isStyleLoaded() && map.transform.elevation>90"); }
  catch(error) { console.error('Measurement terrain fixture',await evaluate("({terrain:map.getTerrain(),elevation:map.transform.elevation,enabled:terrainEnabled,loaded:map.isStyleLoaded(),errors:window.measurementMapErrors})"));throw error; }
  assert.equal(await evaluate("document.querySelector('.mm-values').textContent"),measured);
  await evaluate("terrainExaggeration=3;applyTerrain();undefined");
  await until('map.isStyleLoaded()');
  assert.equal(await evaluate("document.querySelector('.mm-values').textContent"),measured,'Visual exaggeration must not change physical distances');
  assert.equal(await evaluate('window.measurementTileCalls'),tileCalls);
  await evaluate("document.querySelector('.mm-reset').click()");
  await clickAt(1.9,42);await clickAt(1.906,42.003);
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  const picked3D = await evaluate("(()=>{const c=map.getSource('map-measurement')._data.features[0].geometry.coordinates;return [c[0],c.at(-1)]})()");
  for(let i=0;i<2;i++) {
    const delta=await evaluate(`new maplibregl.LngLat(...${JSON.stringify(pickedPoints[i])}).distanceTo(new maplibregl.LngLat(...${JSON.stringify(picked3D[i])}))`);
    assert.ok(delta<25,'Ground picking in 3D stays within two screen pixels at zoom 13');
  }
  // Mouse coordinates have pixel precision. Replay the exact picked coordinates
  // to check numerical invariance independently from that selection tolerance.
  await evaluate(`document.querySelector('.mm-reset').click();${JSON.stringify(pickedPoints)}.forEach(p=>map.fire('click',{lngLat:{lng:p[0],lat:p[1]},point:map.project(p),originalEvent:{target:map.getCanvas()}}));undefined`);
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(await evaluate("document.querySelector('.mm-values').textContent"),measured);
  // A real pointer drag moves B on the tilted terrain and recalculates after release.
  const dragFrom=await evaluate("(()=>{const r=document.querySelectorAll('.mm-point')[1].getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...dragFrom,button:'none'});
  await send('Input.dispatchMouseEvent',{type:'mousePressed',...dragFrom,button:'left',clickCount:1});
  for(let i=1;i<=5;i++)await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:dragFrom.x+10*i,y:dragFrom.y+5*i,button:'left',buttons:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:dragFrom.x+50,y:dragFrom.y+25,button:'left',clickCount:1});
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈') && document.querySelector('.mm-values').textContent!=="+JSON.stringify(measured));
  // A third point extends both horizontal and terrain totals; moving the pointer
  // only previews the next leg, leaving all confirmed totals and vertices intact.
  const twoPointLength=await evaluate("document.querySelector('[data-measure=horizontal]').textContent");
  await clickAt(1.91,41.998);
  await until("document.querySelectorAll('.mm-point').length===3 && document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(await evaluate("Array.from(document.querySelectorAll('.mm-point'),e=>e.textContent).join('')"),'ABC');
  assert.notEqual(await evaluate("document.querySelector('[data-measure=horizontal]').textContent"),twoPointLength);
  const pathConfirmed=await evaluate("({values:document.querySelector('.mm-values').textContent,coordinates:map.getSource('map-measurement')._data.features[0].geometry.coordinates,tiles:window.measurementTileCalls})");
  const nextPointer=await evaluate("(()=>{const p=map.project([1.905,41.996]),r=map.getCanvas().getBoundingClientRect();return {x:p.x+r.left,y:p.y+r.top}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...nextPointer,button:'none'});
  await until("map.getSource('map-measurement')._data.features.length===2 && !document.querySelector('.mm-preview').hidden");
  assert.equal(await evaluate("document.querySelector('.mm-values').textContent"),pathConfirmed.values);
  assert.equal(await evaluate('window.measurementTileCalls'),pathConfirmed.tiles);
  assert.deepEqual(await evaluate("map.getSource('map-measurement')._data.features[0].geometry.coordinates"),pathConfirmed.coordinates);
  assert.deepEqual(await evaluate("map.getSource('map-measurement')._data.features[1].geometry.coordinates[0]"),pathConfirmed.coordinates.at(-1));
  // Clicking the last marker finishes without adding a point. A second click
  // resumes, and undo removes just the last leg and restores the previous totals.
  await pause(325);
  await clickMeasurementPoint(2);
  await until("document.querySelector('.mm-status').textContent.includes('Recorrido terminado')");
  // With predictions off, clicking free map space leaves a finished path intact.
  await evaluate("document.getElementById('prediction-mode-toggle').click()");
  await clickAt(1.905,41.996);
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),3);
  assert.equal(await evaluate("map.getSource('map-measurement')._data.features.length"),1);
  assert.ok(await evaluate("document.querySelector('.mm-preview').hidden"));
  await evaluate("document.getElementById('prediction-mode-toggle').click()");
  await until("document.getElementById('prediction-mode-toggle').getAttribute('aria-pressed')==='true'");
  await clickMeasurementPoint(2);
  await clickAt(1.905,41.996);
  await until("document.querySelectorAll('.mm-point').length===4 && document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  await evaluate("document.querySelector('.mm-undo').click()");
  await until("document.querySelectorAll('.mm-point').length===3 && document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(await evaluate("document.querySelector('.mm-values').textContent"),pathConfirmed.values);
  // Moving the intermediate vertex changes the full route, preserving A and C.
  const middle=await evaluate("(()=>{const r=document.querySelectorAll('.mm-point')[1].getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...middle,button:'none'});
  await send('Input.dispatchMouseEvent',{type:'mousePressed',...middle,button:'left',clickCount:1});
  for(let i=1;i<=5;i++)await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:middle.x-8*i,y:middle.y-5*i,button:'left',buttons:1});
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:middle.x-40,y:middle.y-25,button:'left',clickCount:1});
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈') && document.querySelector('.mm-values').textContent!=="+JSON.stringify(pathConfirmed.values));
  assert.deepEqual(await evaluate("(()=>{const c=map.getSource('map-measurement')._data.features[0].geometry.coordinates;return [c[0],c.at(-1)]})()"),[pathConfirmed.coordinates[0],pathConfirmed.coordinates.at(-1)]);
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),3);
  assert.equal(calls,beforeMeasurement,'Editing a path does not request predictions');
  await pause(325);
  await clickMeasurementPoint(2);
  await until("document.querySelector('.mm-status').textContent.includes('Recorrido terminado')");
  const terrainShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'measurement-3d.png'),Buffer.from(terrainShot.data,'base64'));
  await evaluate("setTerrainEnabled(false);map.jumpTo({pitch:0,bearing:0});map.setStyle({version:8,sources:{},layers:[]});undefined");
  await until("map.isStyleLoaded() && !!map.getLayer('map-measurement-line')");
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),3);
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  assert.ok(await evaluate("(()=>{const r=document.querySelector('.mm-panel').getBoundingClientRect(),b=document.getElementById('measurement-mode-toggle').getBoundingClientRect();return r.left>=0&&r.right<b.left&&r.bottom<=innerHeight})()"));
  const measureMobile=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'measurement-mobile.png'),Buffer.from(measureMobile.data,'base64'));
  // Compact results leave room to use the map; full instructions are opt-in.
  const measurementMobileLayouts=[];
  for (const [width,height] of [[320,568],[360,640],[390,844]]) {
    await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:true});
    for (const language of ['es','ca','en']) {
      await evaluate(`applyLanguage('${language}');undefined`);
      const layout=await evaluate(`(()=>{
        const panel=document.querySelector('.mm-panel'), r=panel.getBoundingClientRect(),
          undo=document.querySelector('.mm-undo').getBoundingClientRect(), reset=document.querySelector('.mm-reset').getBoundingClientRect(),
          toolbar=document.getElementById('measurement-mode-toggle').getBoundingClientRect();
        return {height:r.height,width:r.width,fits:r.left>=0&&r.right<toolbar.left&&r.bottom<=innerHeight,
          singleRow:undo.top===reset.top,overflow:panel.scrollWidth>panel.clientWidth,
          helpClosed:!document.querySelector('.mm-help').open};
      })()`);
      assert.ok(layout.fits && layout.singleRow && !layout.overflow && layout.helpClosed && layout.height<=270,JSON.stringify({width,height,language,...layout}));
      measurementMobileLayouts.push({width,height,language,...layout});
      if(language==='ca'){
        const screenshot=await send('Page.captureScreenshot',{format:'png'});
        await fs.writeFile(path.join(profile,`measurement-compact-${width}.png`),Buffer.from(screenshot.data,'base64'));
      }
    }
    const valuesBeforeHelp=await evaluate("document.querySelector('.mm-values').textContent");
    await evaluate("document.querySelector('.mm-help summary').click()");
    assert.ok(await evaluate("document.querySelector('.mm-help').open && document.querySelector('.mm-note').getBoundingClientRect().height>0"));
    assert.ok(await evaluate("document.querySelector('.mm-panel').getBoundingClientRect().bottom<=innerHeight"));
    assert.equal(await evaluate("document.querySelector('.mm-values').textContent"),valuesBeforeHelp);
    assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),3);
    await evaluate("document.querySelector('.mm-help summary').click()");
  }
  console.log(JSON.stringify({measurement_mobile:measurementMobileLayouts}));
  await evaluate("applyLanguage('es');undefined");
  await evaluate("document.querySelector('.mm-reset').click()");
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),0);
  await evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))");
  assert.equal(await evaluate("!!map.getSource('map-measurement')"),false);
  assert.equal(await evaluate('map.doubleClickZoom.isEnabled()'),true);
  // Missing DEM remains explicitly unavailable; a late response cannot restore a closed tool.
  await evaluate("window.measurementFailure=true;document.getElementById('measurement-mode-toggle').click();map.fire('click',{lngLat:{lng:2.1,lat:42},originalEvent:{target:map.getCanvas()}});map.fire('click',{lngLat:{lng:2.105,lat:42.003},originalEvent:{target:map.getCanvas()}});undefined");
  await until("document.querySelector('.mm-status').textContent.includes('Elevación no disponible')");
  assert.equal(await evaluate("document.querySelector('[data-measure=terrain]').textContent"),'—');
  assert.notEqual(await evaluate("document.querySelector('[data-measure=horizontal]').textContent"),'—');
  await evaluate("document.querySelector('.mm-reset').click();window.measurementFailure=false;window.measurementDelay=true;map.fire('click',{lngLat:{lng:2.3,lat:42},originalEvent:{target:map.getCanvas()}});map.fire('click',{lngLat:{lng:2.301,lat:42.001},originalEvent:{target:map.getCanvas()}});undefined");
  await until("typeof window.finishMeasurement==='function'");
  await evaluate("document.getElementById('measurement-mode-toggle').click();window.finishMeasurement();window.measurementDelay=false;undefined");
  await pause(75);
  assert.equal(await evaluate("!!map.getSource('map-measurement') || document.querySelectorAll('.mm-point').length>0"),false);
  await evaluate("window.fetch=window.measurementTestFetch;document.getElementById('prediction-mode-toggle').click();map.jumpTo({center:[1.9,42],zoom:9});addStationLayer();undefined");
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await until('!map.isMoving() && map.isStyleLoaded() && map.getCanvas().clientWidth===1280');
  // Place navigation is independent from prediction and preserves station data.
  assert.equal(await evaluate("document.getElementById('settings-toggle').nextElementSibling.id"),'place-search-toggle');
  assert.equal(await evaluate("document.getElementById('place-search-toggle').nextElementSibling.id"),'terrain-mode-toggle');
  const beforePlaces=calls;
  await evaluate(`window.placeTestFetch=window.fetch;window.placeTestCalls=0;
    window.fetch=(url,options)=>String(url).startsWith('https://photon.komoot.io/api/')?
      (window.placeTestCalls++,Promise.resolve(new Response(JSON.stringify({features:[
        {geometry:{type:'Point',coordinates:[2.4,42.35]},properties:{name:'Molló <b>literal</b>',county:'Ripollès',country:'España',type:'city'}},
        {geometry:{type:'Point',coordinates:[null,42]},properties:{name:'invalid'}}]}),{status:200}))):window.placeTestFetch(url,options);
    applyLanguage('es');document.getElementById('place-search-toggle').click();
    document.getElementById('place-search-input').value='Molló';document.getElementById('place-search-form').requestSubmit()`);
  await until("document.querySelectorAll('#place-search-results button').length===1");
  assert.equal(await evaluate("document.querySelectorAll('#place-search-results b').length"),0);
  assert.equal(await evaluate("getComputedStyle(document.getElementById('place-search-panel')).backgroundColor"),'rgb(255, 255, 255)');
  await evaluate("document.querySelector('#place-search-results button').click()");
  await until('!map.isMoving() && Math.abs(map.getCenter().lat-42.35)<.0001');
  assert.equal(await evaluate('Math.abs(map.getCenter().lat-42.35)<.0001'),true);
  assert.equal(await evaluate("document.querySelector('.map-place-marker').textContent"),'Molló <b>literal</b>');
  assert.equal(await evaluate("document.querySelectorAll('.map-place-marker b').length"),0);
  await evaluate("document.querySelector('.map-place-marker').click()");
  assert.equal(calls,beforePlaces);
  // Starting the next query immediately removes the previous POI, even with no result.
  await evaluate(`window.fetch=(url,options)=>String(url).startsWith('https://photon.komoot.io/api/')?
    new Promise(resolve=>{window.finishPlaceTest=()=>resolve(new Response('{"features":[]}',{status:200}))}):window.placeTestFetch(url,options);
    document.getElementById('place-search-toggle').click();document.getElementById('place-search-input').value='Unknown';document.getElementById('place-search-form').requestSubmit()`);
  assert.equal(await evaluate("document.querySelectorAll('.map-place-marker').length"),0);
  await until("typeof window.finishPlaceTest==='function'");
  await evaluate('window.finishPlaceTest();undefined');
  await until("!document.getElementById('place-search-submit').disabled");
  assert.ok(await evaluate("document.getElementById('place-search-status').textContent.includes('No se han encontrado')"));
  await send('Emulation.setDeviceMetricsOverride',{width:360,height:640,deviceScaleFactor:1,mobile:true});
  assert.equal(await evaluate(`(()=>{const r=document.getElementById('place-search-panel').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})()`),true);
  await evaluate("document.getElementById('place-search-input').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))");
  assert.equal(await evaluate("document.getElementById('place-search-panel').hidden"),true);
  await evaluate("window.fetch=window.placeTestFetch; map.jumpTo({center:[1.9,42],zoom:9}); undefined");
  // iPhone login: guard the text size that triggers native focus zoom, and
  // ensure the keyboard's focused field is released before hiding the overlay.
  // Chrome emulation checks layout/focus; native iOS zoom still needs a device check.
  for (const height of [664, 844]) {
    await send("Emulation.setDeviceMetricsOverride", {width:390,height,deviceScaleFactor:1,mobile:true});
    await evaluate("showLogin()");
    await until("document.activeElement.id === 'login-username'");
    const inputSizes = await evaluate("Array.from(document.querySelectorAll('.login-card input'), e=>parseFloat(getComputedStyle(e).fontSize))");
    assert.ok(inputSizes.every(size=>size>=16), `Mobile login input sizes: ${inputSizes}`);
    await evaluate("hideLogin()");
    assert.equal(await evaluate("document.getElementById('login-overlay').contains(document.activeElement)"),false);
    await pause(100);
    const bounds=await evaluate(`['.topbar','.map-floating-controls','.maplibre-rain-legend','.period-timeline'].map(selector=>{
      const r=document.querySelector(selector).getBoundingClientRect();
      return {selector,left:r.left,top:r.top,right:r.right,bottom:r.bottom,width:innerWidth,height:innerHeight};
    })`);
    assert.ok(bounds.every(r=>r.left>=0 && r.top>=0 && r.right<=r.width+1 && r.bottom<=r.height+1),JSON.stringify(bounds));
  }
  const loginShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'mobile-after-login.png'),Buffer.from(loginShot.data,'base64'));
  // A reload with a saved session restores filters and a taller summary after
  // MapLibre has already measured its canvas. The map must fit the remainder.
  for (const [width,height] of [[360,640],[390,744]]) {
    await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:true});
    await send('Page.reload');
    await until("!!document.getElementById('prediction-mode-toggle') && !!map.getLayer('station-circles')");
    assert.equal(await evaluate("document.getElementById('login-overlay').hidden"),true);
    await evaluate("applyLanguage('ca'); minRainFilter=1; updateSummary('07d.geojson',1231,1995); document.getElementById('generated-at').textContent='15/09/26 - 23:56'");
    // The header can reflow before ResizeObserver resizes MapLibre's canvas.
    await until("Math.abs(map.getCanvas().getBoundingClientRect().bottom - document.querySelector('main').getBoundingClientRect().bottom) <= 1");
    const layout=await evaluate(`(()=>{
      const header=document.querySelector('.topbar').getBoundingClientRect(), main=document.querySelector('main').getBoundingClientRect(), canvas=map.getCanvas().getBoundingClientRect();
      return {headerBottom:header.bottom,mainTop:main.top,mainBottom:main.bottom,canvasBottom:canvas.bottom,viewport:innerHeight,scrollWidth:document.documentElement.scrollWidth,width:innerWidth};
    })()`);
    assert.ok(layout.mainBottom<=layout.viewport+1 && Math.abs(layout.canvasBottom-layout.mainBottom)<=1 && layout.scrollWidth<=layout.width,JSON.stringify(layout));
  }
  const reloadShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'mobile-after-reload.png'),Buffer.from(reloadShot.data,'base64'));
  await evaluate("minRainFilter=0;updateSummary('21d.geojson',1)");
  await send("Emulation.setDeviceMetricsOverride", {width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await evaluate("map.jumpTo({center:[1.9,42],zoom:9}); applyLanguage('es')");
  await evaluate("document.getElementById('settings-toggle').click();document.getElementById('settings-tab-prediction').click()");
  assert.equal(await evaluate("document.querySelectorAll('.map-settings-section.is-active').length"),1);
  assert.equal(await evaluate("document.querySelector('.map-settings-section.is-active').id"),"prediction-settings");
  assert.equal(await evaluate("document.getElementById('prediction-execution-selector').value"),"worker");
  assert.equal(await evaluate("document.getElementById('prediction-timezone-selector').value"),"Europe/Madrid");
  assert.equal(await evaluate("document.getElementById('prediction-competing-selector').value"),'inherit');
  assert.equal(await evaluate("document.getElementById('prediction-k-value').value"),'');
  await send('Emulation.setTimezoneOverride',{timezoneId:'Pacific/Honolulu'});
  await evaluate("document.getElementById('prediction-timezone-selector').value='Pacific/Kiritimati';document.getElementById('prediction-timezone-selector').dispatchEvent(new Event('change'))");
  const settingsShot = await send("Page.captureScreenshot",{format:"png"});
  await fs.writeFile(path.join(profile,"prediction-settings.png"),Buffer.from(settingsShot.data,"base64"));
  await evaluate("document.getElementById('settings-tab-general').click()");
  assert.equal(await evaluate("document.querySelectorAll('.map-settings-section.is-active').length"),1);
  await evaluate("document.getElementById('settings-toggle').click()");
  assert.equal(await evaluate("document.getElementById('estimated-field-toggle').nextElementSibling.id"), "prediction-mode-toggle");
  assert.equal(await evaluate("performance.getEntriesByType('resource').some(r=>r.name.includes('prediction-mode.js'))"), false);
  await evaluate("document.getElementById('prediction-mode-toggle').click()");
  await until("document.getElementById('prediction-mode-toggle').getAttribute('aria-pressed')==='true'");
  assert.ok(await evaluate("document.querySelector('.pm-demo-banner').textContent.includes('Predicción experimental')"));
  const beforeStation = calls;
  const stationPoint = await evaluate("(()=>{const p=map.project([1.9,42]);const r=map.getCanvas().getBoundingClientRect();return {x:r.left+p.x,y:r.top+p.y}})()");
  await send("Input.dispatchMouseEvent", { type: "mouseMoved", ...stationPoint });
  await until("!!hoverPopup && !currentPopup");
  assert.equal(calls, beforeStation);
  await clickAt(1.9, 42);
  await until("!!document.querySelector('.maplibregl-popup')");
  assert.equal(calls, beforeStation);
  assert.equal(await evaluate("!!document.querySelector('.pm-result')"), false);
  delay = 450;
  // The weather popup points right; click free map space on its left.
  await clickAt(1.78, 42.07);
  await until("!!document.querySelector('.pm-wait[open]')");
  await until("!!document.querySelector('.pm-result')");
  assert.equal(await evaluate("!!document.querySelector('.pm-wait[open]')"), false);
  assert.equal(await evaluate("document.querySelectorAll('.pm-species li').length"), 3);
  assert.equal(lastExecution,"worker");
  assert.equal(lastCalendar,'Pacific/Kiritimati');
  const expectedDay=await evaluate("(()=>{const p=new Intl.DateTimeFormat('en-CA',{timeZone:'Pacific/Kiritimati',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());return ['year','month','day'].map(k=>p.find(x=>x.type===k).value).join('-')})()");
  assert.equal(lastStartDate,expectedDay);
  assert.ok(await evaluate("document.querySelector('.pm-result').textContent.includes('Pacific/Kiritimati')"));
  assert.equal(deviceSettings.prediction_timezone,'Pacific/Kiritimati');
  assert.ok(await evaluate("document.querySelector('.pm-execution').textContent.startsWith('Worker ·')"));
  assert.ok(await evaluate("(()=>{const node=document.querySelector('.pm-result'), r=node.getBoundingClientRect();return node.scrollWidth<=node.clientWidth && r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight})()"));
  assert.ok(await evaluate("document.querySelector('.pm-result').textContent.includes('predicción simulada')"));
  assert.equal(await evaluate("document.querySelector('.pm-municipality').textContent"), "Municipio de prueba <b>literal</b>");
  assert.equal(await evaluate("document.querySelector('.pm-municipality b')"), null);
  assert.equal(await evaluate("document.querySelector('.pm-terrain').open"),false);
  assert.ok(await evaluate("document.querySelector('.pm-summary-altitude').textContent.includes('765.3 m')"));
  assert.ok(await evaluate("document.querySelector('.pm-summary-ph').textContent.includes('≈ 6.7')"));
  assert.ok(await evaluate("!document.querySelector('.pm-summary-ph').textContent.includes('cm')"));
  assert.ok(await evaluate("document.querySelector('.pm-summary-ph').textContent.includes('84 m')"));
  assert.equal(await evaluate("document.querySelectorAll('.pm-tree-chip').length"),4);
  assert.equal(await evaluate("document.querySelector('.pm-tree-chip b')"),null);
  const beforeHostLanguage = calls;
  for (const [language, expected] of [["en",["Soil undetermined","Holm oak","Quercus","Pinos"]],
                                    ["ca",["Sòl no determinat","Alzina","Roures","Pinos"]],
                                    ["es",["Suelo no determinado","Encinas <b>literal</b>","Robles","Pinos"]]]) {
    await evaluate(`applyLanguage('${language}')`);
    assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-tree-chip'),n=>n.textContent)"),expected);
  }
  assert.equal(calls,beforeHostLanguage);
  assert.ok(await evaluate("document.querySelector('.pm-terrain-summary').getBoundingClientRect().left > document.querySelector('.pm-municipality').getBoundingClientRect().left"));
  assert.ok(await evaluate(`(()=>{
    const coords=document.querySelector('.pm-coordinates'), name=document.querySelector('.pm-municipality');
    const range=document.createRange();range.selectNodeContents(coords);
    return range.getClientRects().length===1 && coords.getBoundingClientRect().bottom-name.getBoundingClientRect().top<44;
  })()`),'Coordinates stay on one line and place block uses two rows');
  await evaluate("document.querySelector('.pm-terrain').open=true");
  assert.ok(await evaluate("document.querySelector('.pm-altitude').textContent.includes('765.3 m')"));
  assert.equal(await evaluate("document.querySelectorAll('.pm-ph-table tbody tr').length"), 3);
  assert.equal(await evaluate("document.querySelectorAll('.pm-ph-table tbody tr')[1].children[1].textContent"), "—");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-ph-openlandmap tbody td'),n=>n.textContent)"),["6.7","5.6","7.9"]);
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-ph-table tbody tr')[0].children,n=>n.textContent)"),["0–5 cm","6.3","4.3","8.0"]);
  assert.ok(await evaluate("document.querySelector('.pm-terrain').textContent.includes('0–30 cm')"));
  assert.ok(await evaluate("document.querySelector('.pm-terrain').textContent.includes('ISRIC')"));
  assert.ok(await evaluate("document.querySelector('.pm-land-vegetation').textContent.includes('Bosc <b>literal</b>')"));
  assert.equal(await evaluate("document.querySelector('.pm-land-vegetation b')"), null);
  assert.ok(await evaluate("document.querySelector('.pm-land-geology').textContent.includes('Geologia de prueba')"));
  const beforeDate = calls;
  await evaluate("document.querySelector('.pm-result select').value='2';document.querySelector('.pm-result select').dispatchEvent(new Event('change'))");
  assert.equal(calls, beforeDate);
  assert.ok(await evaluate("document.querySelector('.pm-result').textContent.includes('—')"));
  const screenshot = await send("Page.captureScreenshot", { format: "png" });
  await fs.writeFile(path.join(profile, "popup-desktop.png"), Buffer.from(screenshot.data, "base64"));
  await evaluate("document.querySelector('.pm-result-body').scrollTop=document.querySelector('.pm-result-body').scrollHeight");
  const terrainScreenshot = await send("Page.captureScreenshot", { format: "png" });
  await fs.writeFile(path.join(profile, "terrain-desktop.png"), Buffer.from(terrainScreenshot.data, "base64"));
  await checkFixedHeader();
  await evaluate("document.querySelector('.pm-terrain').open=false;document.querySelector('.pm-weather').open=true;document.querySelector('.pm-weather').scrollIntoView({block:'start'})");
  const beforeWeather = calls;
  await evaluate("document.querySelector('.pm-weather-range').value='7';document.querySelector('.pm-weather-range').dispatchEvent(new Event('change'))");
  assert.ok(await evaluate("document.querySelector('.pm-weather-total').textContent.includes('12.0')"));
  assert.equal(await evaluate("document.querySelectorAll('.pm-weather tbody tr').length"),7);
  assert.equal(await evaluate("document.querySelectorAll('.pm-weather tbody tr')[4].children[1].textContent"),"—");
  assert.equal(await evaluate("document.querySelector('.pm-weather-wind b')"),null);
  assert.equal(await evaluate("document.querySelectorAll('.pm-weather-figure')[1].querySelectorAll('polyline').length"),4);
  const weatherShot = await send("Page.captureScreenshot", {format:"png"});
  await fs.writeFile(path.join(profile,"weather-desktop.png"),Buffer.from(weatherShot.data,"base64"));
  await evaluate("document.querySelector('.pm-weather-range').value='60';document.querySelector('.pm-weather-range').dispatchEvent(new Event('change'))");
  assert.equal(await evaluate("document.querySelectorAll('.pm-weather tbody tr').length"),60);
  assert.equal(calls,beforeWeather);
  assert.equal(await evaluate("document.querySelector('.pm-hydrology-range').value"),'60');
  assert.ok(await evaluate("document.querySelector('.pm-water-brief').textContent.includes('60.0 L/m²')"));
  assert.ok(await evaluate("document.querySelector('.pm-water-brief').textContent.includes('69.5 % · 41.7 L/m²')"));
  assert.ok(await evaluate("document.querySelector('.pm-water-brief').title.includes('11/09/26')"));
  assert.ok(await evaluate("document.querySelector('.pm-hydrology-history-start').textContent.includes('13/09/25')"));
  assert.equal(await evaluate("document.querySelector('.pm-hydrology-assumptions').open"),false);
  await evaluate("document.querySelector('.pm-water-brief').click()");
  assert.equal(await evaluate("document.querySelector('.pm-hydrology').open"),true);
  await evaluate("document.querySelector('.pm-weather').open=false;document.querySelector('.pm-hydrology').open=true;document.querySelector('.pm-hydrology').scrollIntoView({block:'start'})");
  assert.equal(await evaluate("document.querySelectorAll('.pm-hydrology-smi polyline').length"),4);
  assert.equal(await evaluate("document.querySelectorAll('.pm-hydrology-smi polygon').length"),2);
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.pm-hydrology-smi .pm-legend-help')].map(n=>n.textContent)"),['Extracción regulada','Depósito simple']);
  assert.equal(await evaluate("new Set([...document.querySelectorAll('.pm-hydrology-smi polyline')].map(n=>n.getAttribute('stroke'))).size"),2);
  await evaluate("document.querySelector('.pm-hydrology-smi .pm-legend-help').click()");
  assert.ok(await evaluate("!document.querySelector('.pm-hydrology-smi .pm-legend-tooltip').hidden && document.querySelector('.pm-hydrology-smi .pm-legend-tooltip').textContent.includes('Penman–Monteith')"));
  await evaluate("document.querySelectorAll('.pm-hydrology-smi .pm-legend-help')[1].click()");
  assert.ok(await evaluate("document.querySelector('.pm-hydrology-smi .pm-legend-tooltip').textContent.includes('Hargreaves–Samani') && !document.querySelector('.pm-hydrology-smi .pm-legend-tooltip').textContent.includes('Penman–Monteith')"));
  await evaluate("document.querySelectorAll('.pm-hydrology-smi .pm-legend-help')[1].dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))");
  assert.equal(await evaluate("document.querySelector('.pm-hydrology-smi .pm-legend-tooltip').hidden"),true);
  assert.ok(await evaluate("[...document.querySelectorAll('.pm-hydrology-balance rect')].every(r=>Number(r.getAttribute('height'))>=0)"));
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.pm-hydrology-smi svg > text')].slice(0,3).map(n=>n.textContent)"),['0.0','50.0','100.0']);
  await evaluate("document.querySelector('.pm-hydrology-smi svg').dispatchEvent(new KeyboardEvent('keydown',{key:'End',bubbles:true}))");
  assert.ok(await evaluate("document.querySelector('.pm-hydrology-smi .pm-history-tooltip').textContent.includes('69.5 %')"));
  assert.ok(await evaluate("document.querySelector('.pm-hydrology-smi .pm-history-tooltip').textContent.includes('41.7 L/m²')"));
  assert.ok(await evaluate("document.querySelector('.pm-hydrology-reserve').textContent.includes('69.5 % · 41.7 L/m²')"));
  for (const [keys,expected] of [[['Home'],'0.0 % · 0.0 L/m²'],[['ArrowRight'],'100.0 % · 60.0 L/m²'],[['End','ArrowLeft','ArrowLeft'],'— % · — L/m²']]) {
    await evaluate(`for(const key of ${JSON.stringify(keys)}) document.querySelector('.pm-hydrology-smi svg').dispatchEvent(new KeyboardEvent('keydown',{key,bubbles:true}))`);
    assert.ok(await evaluate(`document.querySelector('.pm-hydrology-smi .pm-history-tooltip').textContent.includes(${JSON.stringify(expected)})`));
  }
  await evaluate("document.querySelector('.pm-hydrology-smi svg').dispatchEvent(new KeyboardEvent('keydown',{key:'End',bubbles:true}))");
  const hydrologyShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'hydrology-desktop.png'),Buffer.from(hydrologyShot.data,'base64'));
  await evaluate("document.querySelector('.pm-hydrology-range').value='15';document.querySelector('.pm-hydrology-range').dispatchEvent(new Event('change'))");
  assert.equal(await evaluate("document.querySelector('.pm-weather-range').value"),'15');
  assert.equal(calls,beforeWeather);
  await evaluate("document.querySelector('.pm-hydrology').open=false");
  richTerrain = false;
  await evaluate("document.getElementById('settings-toggle').click();document.getElementById('settings-tab-prediction').click();document.getElementById('prediction-execution-selector').value='worker';document.getElementById('prediction-execution-selector').dispatchEvent(new Event('change'))");
  assert.equal(settingsSaves,1); // Calendar was saved on the first settings close.
  assert.equal(await evaluate("localStorage.getItem('rainmapperPredictionExecution:test')"),null);
  await evaluate("document.getElementById('settings-toggle').click()");
  await until("!document.body.classList.contains('settings-open')");
  await pause(100);
  assert.equal(settingsSaves,2);
  assert.equal(deviceSettings.prediction_execution,"worker");
  assert.ok(deviceSettings.period);
  await evaluate("document.querySelector('.pm-close').click()");
  delay = 700;
  await clickAt(2.04, 42.08);
  await until("!!document.querySelector('.pm-wait[open]')");
  await evaluate("document.querySelector('.pm-wait button').click()");
  await pause(800);
  assert.equal(await evaluate("!!document.querySelector('.pm-result') || !!document.querySelector('.pm-wait[open]')"), false);
  failure = true; delay = 0;
  await clickAt(2.04, 42.08);
  await until("document.querySelector('.pm-wait h2')?.textContent.includes('No se ha podido')");
  await evaluate("document.querySelector('.pm-wait button').click()");
  failure = false;
  // A finished measurement stays visible while normal map queries work again.
  // Use nearby vertices away from the station so its real click target is free.
  const beforeFinishedMeasurement=calls;
  await evaluate(`(async()=>{
    window.measurementQueryFetch=window.fetch;
    const canvas=document.createElement('canvas');canvas.width=canvas.height=256;
    const ctx=canvas.getContext('2d');ctx.fillStyle='rgb(128,100,0)';ctx.fillRect(0,0,256,256);
    const blob=await new Promise(resolve=>canvas.toBlob(resolve));
    window.fetch=(url,options)=>String(url).startsWith('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/')?
      Promise.resolve(new Response(blob)):window.measurementQueryFetch(url,options);
    map.jumpTo({center:[1.9,42],zoom:13});document.getElementById('measurement-mode-toggle').click();
  })()`);
  await clickAt(1.903,42.001);await clickAt(1.908,42.003);
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(calls,beforeFinishedMeasurement);
  assert.ok(await evaluate("mapMeasurement.capturing && !map.doubleClickZoom.isEnabled()"));
  await clickMeasurementPoint(1);
  assert.ok(await evaluate("mapMeasurement.enabled && !mapMeasurement.capturing && map.doubleClickZoom.isEnabled()"));
  // Editing a vertex on a finished path captures the gesture, then restores
  // consultation without turning that drag into a prediction or a new segment.
  const finishedVertex=await evaluate("(()=>{const r=document.querySelectorAll('.mm-point')[0].getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...finishedVertex,button:'none'});
  await send('Input.dispatchMouseEvent',{type:'mousePressed',...finishedVertex,button:'left',clickCount:1});
  for(let i=1;i<=4;i++)await send('Input.dispatchMouseEvent',{type:'mouseMoved',x:finishedVertex.x+6*i,y:finishedVertex.y+5*i,button:'left',buttons:1});
  assert.equal(await evaluate('mapMeasurement.capturing'),true);
  await send('Input.dispatchMouseEvent',{type:'mouseReleased',x:finishedVertex.x+24,y:finishedVertex.y+20,button:'left',clickCount:1});
  await until("!mapMeasurement.capturing && document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(calls,beforeFinishedMeasurement);
  assert.equal(await evaluate("document.querySelectorAll('.mm-point').length"),2);
  assert.notEqual(await evaluate("getComputedStyle(map.getCanvas()).cursor"),'crosshair');
  const retainedMeasurement=await evaluate("({values:document.querySelector('.mm-values').textContent,geometry:map.getSource('map-measurement')._data})");
  await clickAt(1.895,41.997);
  await until("!!document.querySelector('.pm-result')");
  assert.equal(calls,beforeFinishedMeasurement+1,'Finished measurement allows point prediction');
  assert.deepEqual(await evaluate("({values:document.querySelector('.mm-values').textContent,geometry:map.getSource('map-measurement')._data})"),retainedMeasurement);
  const coexistShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'measurement-with-prediction.png'),Buffer.from(coexistShot.data,'base64'));
  await evaluate("document.querySelector('.pm-close').click()");
  const activeStationPoint=await evaluate("(()=>{const p=map.project([1.9,42]),r=map.getCanvas().getBoundingClientRect();return {x:r.left+p.x,y:r.top+p.y}})()");
  await send('Input.dispatchMouseEvent',{type:'mouseMoved',...activeStationPoint});
  await until('!!hoverPopup && !currentPopup');
  await clickAt(1.9,42);
  await until("!!currentPopup && activeStationPopupId!==null");
  assert.ok(await evaluate("!!currentPopup.getElement().querySelector('.popup-metrics') && activeStationPopupProperties.Code==='TEST'"));
  assert.equal(calls,beforeFinishedMeasurement+1,'Finished measurement allows station info without a prediction');
  const infoPoint=await evaluate("(()=>{const p=map.project([1.886,41.99]),r=map.getCanvas().getBoundingClientRect();return {x:r.left+p.x,y:r.top+p.y}})()");
  for(const type of ['mouseMoved','mousePressed','mouseReleased'])await send('Input.dispatchMouseEvent',{type,...infoPoint,button:type==='mouseMoved'?'none':'right',clickCount:type==='mouseMoved'?0:1});
  await until('!!currentPopup && activeStationPopupId===null');
  assert.ok(await evaluate("Math.abs(currentPopup.getLngLat().lng-1.886)<.0001"));
  assert.deepEqual(await evaluate("({values:document.querySelector('.mm-values').textContent,geometry:map.getSource('map-measurement')._data})"),retainedMeasurement);
  await clickMeasurementPoint(1);
  assert.ok(await evaluate("mapMeasurement.capturing && !currentPopup && !hoverPopup"));
  await clickAt(1.9,42);
  await until("document.querySelectorAll('.mm-point').length===3 && document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  assert.equal(calls,beforeFinishedMeasurement+1,'Resuming measurement captures clicks again, including stations');
  assert.equal(await evaluate('!!currentPopup || !!hoverPopup'),false);
  await evaluate("map.fire('contextmenu',{lngLat:{lng:1.9,lat:42},point:map.project([1.9,42]),originalEvent:{target:map.getCanvas()}});undefined");
  assert.equal(await evaluate('!!currentPopup'),false,'Point info is blocked only while drawing');
  await clickMeasurementPoint(2);
  assert.equal(await evaluate('mapMeasurement.capturing'),false);
  await evaluate("document.querySelector('.mm-undo').click()");
  assert.equal(await evaluate('mapMeasurement.capturing'),true);
  await until("document.querySelector('[data-measure=terrain]').textContent.includes('≈')");
  await clickMeasurementPoint(1);
  await evaluate("document.querySelector('.mm-reset').click()");
  assert.ok(await evaluate("mapMeasurement.capturing && document.querySelectorAll('.mm-point').length===0"));
  assert.equal(calls,beforeFinishedMeasurement+1,'Measurement controls never query predictions');
  await evaluate("document.getElementById('measurement-mode-toggle').click();window.fetch=window.measurementQueryFetch;map.jumpTo({center:[1.9,42],zoom:9});undefined");
  // A successful transport carrying a failed model reader must not look like
  // a scientific result without IFF. Test both executors and old workers.
  for (const execution of ['worker', 'local']) {
    await evaluate(`document.getElementById('prediction-execution-selector').value='${execution}';document.getElementById('prediction-execution-selector').dispatchEvent(new Event('change'))`);
    for (const code of ['quality_read_limit', null, '<script>private</script>']) {
      modelFixture = {data_mode:'prediction', species:[], model_status:'unavailable',
        ...(code ? {model_error:code} : {})};
      await clickAt(2.04,42.08);
      await until("document.querySelector('.pm-wait h2')?.textContent.includes('No se ha podido')");
      const detail = await evaluate("document.querySelector('.pm-error-detail').textContent");
      assert.ok(detail.includes(code === 'quality_read_limit' ? code : 'model_runtime_failed'));
      assert.ok(detail.includes(execution === 'worker' ? 'Worker' : 'Servidor local'));
      assert.ok(detail.includes(executionRequests.at(-1).request_id));
      assert.ok(!detail.includes('private'));
      assert.equal(await evaluate("!!document.querySelector('.pm-result')"), false);
      await evaluate("document.querySelector('.pm-wait button').click()");
    }
  }
  modelFixture = null;
  await evaluate("document.getElementById('prediction-execution-selector').value='worker';document.getElementById('prediction-execution-selector').dispatchEvent(new Event('change'))");
  const savesBeforeFailure=settingsSaves;
  for (const unavailable of ['busy','offline']) {
    busyWorker=unavailable==='busy'; unavailableWorker=unavailable==='offline';
    const before=executionRequests.length;
    await clickAt(1.78,42.07);
    await until("document.querySelector('.pm-wait h2')?.textContent.includes('No se ha podido')");
    const reason = labels[busyWorker ? "worker_busy" : "executor_unavailable"].es;
    assert.ok((await evaluate("document.querySelector('.pm-wait').textContent")).includes(reason));
    assert.deepEqual(executionRequests.slice(before).map(r=>r.execution),['worker']);
    assert.equal(await evaluate("document.getElementById('prediction-execution-selector').value"),'worker');
    assert.equal(deviceSettings.prediction_execution,'worker');
    assert.equal(settingsSaves,savesBeforeFailure);
    await evaluate("document.querySelector('.pm-wait button').click()");
  }
  // An explicit Local selection bypasses Worker even when it is unavailable.
  await evaluate("document.getElementById('prediction-execution-selector').value='local';document.getElementById('prediction-execution-selector').dispatchEvent(new Event('change'))");
  const beforeExplicitLocal=executionRequests.length;
  await clickAt(1.78,42.07); await until("!!document.querySelector('.pm-result')");
  assert.deepEqual(executionRequests.slice(beforeExplicitLocal).map(r=>r.execution),['local']);
  await evaluate("document.querySelector('.pm-close').click();document.getElementById('prediction-execution-selector').value='worker';document.getElementById('prediction-execution-selector').dispatchEvent(new Event('change'))");
  busyWorker=false; unavailableWorker=false;
  for (let i = 0; i < 4; i++) await evaluate("document.getElementById('prediction-mode-toggle').click()");
  const beforeOne = calls;
  await clickAt(2.04, 42.08);
  await until("!!document.querySelector('.pm-result')");
  assert.equal(calls, beforeOne + 1);
  assert.equal(lastExecution,"worker");
  assert.ok(await evaluate("document.querySelector('.pm-execution').textContent.includes('Worker')"));
  assert.equal(await evaluate("!!document.querySelector('.pm-municipality')"), false);
  assert.equal(await evaluate("!!document.querySelector('.pm-ph-table')"), false);
  assert.equal(await evaluate("document.querySelector('.pm-summary-altitude strong').textContent"),'—');
  assert.equal(await evaluate("document.querySelector('.pm-summary-ph strong').textContent"),'—');
  assert.ok(await evaluate("document.querySelector('.pm-summary-trees').textContent.includes('Pendiente')"));
  assert.ok(await evaluate("(() => { const t=document.querySelector('.pm-summary-trees').getBoundingClientRect();const h=document.querySelector('.pm-place-heading').getBoundingClientRect();return Math.abs(t.left-h.left)<1 && Math.abs(t.width-h.width)<1; })()"));
  assert.equal(await evaluate("!!document.querySelector('.pm-weather-wind')"), false);
  richTerrain = true;
  // Near either vertical edge, a lateral popup must retain useful height and
  // keep its pointer on the clicked coordinate. Desktop can exceed 650 px.
  for (const [x, y] of [[0.2, 0.05], [0.8, 0.05], [0.2, 0.85], [0.8, 0.85]]) {
    await evaluate("document.querySelector('.pm-close')?.click()");
    const location = await evaluate(`map.unproject([map.getCanvas().clientWidth*${x},map.getCanvas().clientHeight*${y}]).toArray()`);
    await clickAt(...location);
    await until("!!document.querySelector('.pm-result')");
    await evaluate("document.querySelector('.pm-terrain').open=true;document.querySelector('.pm-weather').open=true");
    await pause(80);
    const geometry = await evaluate(`(()=>{
      const p=document.querySelector('.pm-popup'), r=p.getBoundingClientRect(),
        c=map.getCanvas().getBoundingClientRect(), tip=p.querySelector('.maplibregl-popup-tip').getBoundingClientRect(),
        point=map.project(${JSON.stringify(location)}), body=document.querySelector('.pm-result');
      return {inside:r.top>=c.top && r.bottom<=c.bottom && r.left>=c.left && r.right<=c.right,
        height:body.clientHeight, tipError:Math.abs(tip.top+tip.height/2-c.top-point.y),scrollTop:body.scrollTop};
    })()`);
    assert.ok(geometry.inside, JSON.stringify(geometry));
    assert.ok(geometry.height > 650, JSON.stringify(geometry));
    assert.ok(geometry.tipError < 2, JSON.stringify(geometry));
    assert.equal(geometry.scrollTop, 0);
  }
  const edgeShot = await send("Page.captureScreenshot", {format:"png"});
  await fs.writeFile(path.join(profile,"popup-desktop-edge.png"),Buffer.from(edgeShot.data,"base64"));
  await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await evaluate("map.resize();document.querySelector('.pm-close').click();map.jumpTo({center:[1.9,42],zoom:8});void 0");
  await clickAt(1.98, 42.01);
  await until("!!document.querySelector('.pm-result')");
  assert.ok(await evaluate("(()=>{const node=document.querySelector('.pm-result'), r=node.getBoundingClientRect();return node.scrollWidth<=node.clientWidth && r.width<=innerWidth && r.top>=0 && r.bottom<=innerHeight && r.left>=0 && r.right<=innerWidth})()"));
  assert.ok(await evaluate("(()=>{const r=document.querySelector('.pm-popup').getBoundingClientRect();return r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight})()"));
  const mobile = await send("Page.captureScreenshot", { format: "png" });
  await fs.writeFile(path.join(profile, "popup-mobile.png"), Buffer.from(mobile.data, "base64"));
  await evaluate("document.querySelector('.pm-terrain').open=true;document.querySelector('.pm-result-body').scrollTop=document.querySelector('.pm-result-body').scrollHeight");
  assert.ok(await evaluate("(()=>{const n=document.querySelector('.pm-result'), t=document.querySelector('.pm-ph-table').getBoundingClientRect(), r=n.getBoundingClientRect();return n.scrollWidth<=n.clientWidth && t.left>=r.left && t.right<=r.right && t.bottom<=r.bottom})()"));
  const mobileTerrain = await send("Page.captureScreenshot", { format: "png" });
  await fs.writeFile(path.join(profile, "terrain-mobile.png"), Buffer.from(mobileTerrain.data, "base64"));
  await evaluate("document.querySelector('.pm-terrain').open=false;document.querySelector('.pm-weather').open=true;document.querySelector('.pm-weather').scrollIntoView({block:'start'})");
  const weatherMobile = await send("Page.captureScreenshot", {format:"png"});
  await fs.writeFile(path.join(profile,"weather-mobile.png"),Buffer.from(weatherMobile.data,"base64"));
  await evaluate("document.querySelector('.pm-weather-records').open=true;document.querySelector('.pm-result-body').scrollTop=document.querySelector('.pm-result-body').scrollHeight");
  assert.ok(await evaluate("(()=>{const n=document.querySelector('.pm-result');return n.scrollWidth<=n.clientWidth && document.documentElement.scrollWidth<=innerWidth})()"));
  await evaluate("document.querySelector('.pm-weather').open=false;document.querySelector('.pm-hydrology').open=true;document.querySelector('.pm-hydrology').scrollIntoView({block:'start'})");
  assert.ok(await evaluate("(()=>{const n=document.querySelector('.pm-result');return n.scrollWidth<=n.clientWidth && document.documentElement.scrollWidth<=innerWidth})()"));
  await evaluate("(()=>{const s=document.querySelector('.pm-hydrology-smi svg'),r=s.getBoundingClientRect();s.dispatchEvent(new MouseEvent('click',{clientX:r.right-10,bubbles:true}))})()");
  assert.equal(await evaluate("document.querySelector('.pm-hydrology-smi .pm-history-tooltip').hidden"),false);
  const waterMobile=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'hydrology-mobile.png'),Buffer.from(waterMobile.data,'base64'));
  // Real ecological eligibility must suppress every simulated percentage.
  richTerrain = false;
  ecologyFixture = {status:"available", abstention_reason:null, mapped_context:{
    hosts:[{id:"host_quercus_suber",label:{es:"Alcornoque",ca:"Surera",en:"Cork oak"}}],
    habitats:[{id:"meadow",label:{es:"Prado",ca:"Prat",en:"Meadow"}}],
    lithologies:[{id:"limestone",label:{es:"Caliza"}},{id:"sandstone",label:{es:"Arenisca"}}],
    soil_tendencies:[{id:"calcareous",label:{es:"Calizo"}},{id:"sandy",label:{es:"Arenoso"}}]
  }, species:[
    {name:"Compatible <b>literal</b>", scientific_name:"Species one", status:"compatible", daily_statuses:Array(7).fill("compatible"),daily_season_phases:Array(7).fill("main")},
    {name:"Sin hospedador compatible", scientific_name:"Species two", status:"unknown", reasons:["hosts_unknown","altitude_outside"], daily_statuses:Array(7).fill("unknown"),daily_season_phases:Array(7).fill("unknown")}
  ]};
  await evaluate("document.querySelector('.pm-close').click();map.jumpTo({center:[1.9,42],zoom:8});void 0");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-ecology')");
  assert.equal(await evaluate("document.querySelectorAll('.pm-species li').length"),1);
  assert.equal(await evaluate("document.querySelector('.pm-species strong').textContent"),"Compatible <b>literal</b>");
  assert.equal(await evaluate("document.querySelector('.pm-species b')"),null);
  assert.ok(await evaluate("document.querySelector('.pm-ecology-exclusions').textContent.includes('Falta un hospedador compatible identificado')"));
  assert.equal(await evaluate("!!document.querySelector('.pm-chart')"),false);
  assert.ok(await evaluate("!document.querySelector('.pm-result').textContent.includes('Especie de ejemplo')"));
  assert.equal(await evaluate("document.querySelector('.pm-summary-trees-label').textContent"),"Terreno");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-tree-chip'),n=>n.textContent)"),["Calizo","Arenoso","Alcornoque","Prado"]);
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-summary-trees .pm-soil-chip'),n=>n.textContent)"),["Calizo","Arenoso"]);
  assert.ok(await evaluate("document.querySelector('.pm-soil-tendencies').textContent.includes('Calizo, Arenoso')"));
  assert.ok(await evaluate("document.querySelector('.pm-materials').textContent.includes('Caliza, Arenisca')"));
  const unifiedTerrain = await send("Page.captureScreenshot", {format:"png"});
  await fs.writeFile(path.join(profile,"unified-terrain-mobile.png"),Buffer.from(unifiedTerrain.data,"base64"));
  await evaluate("document.querySelector('.pm-ecology-exclusions').open=true;document.querySelector('.pm-ecology-exclusions').scrollIntoView({block:'center'})");
  assert.ok(await evaluate("(()=>{const n=document.querySelector('.pm-ecology-exclusions li'), title=n.querySelector('strong').getBoundingClientRect(), reasons=Array.from(n.querySelectorAll('small'),x=>x.getBoundingClientRect());return reasons.length===3 && reasons[0].top>=title.bottom && reasons[1].top>=reasons[0].bottom && reasons[2].top>=reasons[1].bottom && document.querySelector('.pm-result').scrollWidth<=document.querySelector('.pm-result').clientWidth})()"));
  const exclusionsShot=await send("Page.captureScreenshot",{format:"png"});
  await fs.writeFile(path.join(profile,"exclusions-mobile.png"),Buffer.from(exclusionsShot.data,"base64"));
  await checkFixedHeader();
  await evaluate("document.querySelector('.pm-ecology-exclusions').open=false");
  await evaluate("document.querySelector('.pm-result-header select').value='1';document.querySelector('.pm-result-header select').dispatchEvent(new Event('change'))");
  assert.equal(await evaluate("document.querySelectorAll('.pm-species li').length"),1);
  assert.ok(await evaluate("document.querySelector('.pm-ecology-status').textContent.includes('temporada seleccionada')"));
  for (const fixture of [{status:"available",abstention_reason:"host_data_missing",species:ecologyFixture.species},
                         {status:"available",abstention_reason:"terrain_context_missing",species:ecologyFixture.species},
                         {status:"unavailable",species:[]}]) {
    ecologyFixture=fixture;
    await evaluate("document.querySelector('.pm-close').click()");
    await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-ecology')");
    assert.equal(await evaluate("document.querySelectorAll('.pm-species li').length"),0);
    assert.equal(await evaluate("!!document.querySelector('.pm-chart')"),false);
    const expected = fixture.status!=="available" ? "No se puede evaluar" : fixture.abstention_reason==="terrain_context_missing" ? "falta información de terreno" : "falta información de hospedadores";
    assert.ok(await evaluate(`document.querySelector('.pm-ecology-status').textContent.includes('${expected}')`));
    assert.ok(await evaluate("document.querySelector('.pm-result').scrollWidth<=document.querySelector('.pm-result').clientWidth"));
  }
  ecologyFixture={status:"available",abstention_reason:null,species:
    ["lactarius_vinosus","lactarius_deliciosus","another","zero"].map((id,i)=>({species_id:id,
      name:["Rovelló · vinosus","Rovelló · deliciosus","Otra","Cero"][i],scientific_name:id,
      status:"compatible",reasons:i===1 ? ["ph_conflict_soil_supported"] : i===2 ? ["soil_ph_conditional"] : [],
      daily_statuses:Array(7).fill("compatible"),daily_season_phases:Array(7).fill("main")}))};
  modelFixture={data_mode:"prediction",species:[
    {species_id:"lactarius_deliciosus",label_key:"lactarius_deliciosus",status:"available",probabilities:[.2,.9,null,.3,.5,null,null]},
    {species_id:"another",label_key:"another",status:"available",probabilities:[.8,.1,...Array(5).fill(null)]},
    {species_id:"zero",label_key:"zero",status:"available",probabilities:Array(7).fill(0)}]};
  await evaluate("document.querySelector('.pm-close')?.click()");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-ecology')");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-species li'),n=>n.dataset.speciesId)"),
    ["another","lactarius_deliciosus","zero","lactarius_vinosus"]);
  assert.ok(await evaluate("document.querySelector('.pm-species li:last-child').textContent.includes('Sin IFF calculado')"));
  await evaluate("document.querySelector('.pm-species li:last-child .pm-iff-score').click()");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.pm-species li:last-child .pm-iff-help')).display"), 'block');
  assert.equal(await evaluate("document.querySelector('.pm-species li:last-child .pm-iff-band')"), null);
  await evaluate("document.querySelector('.pm-species li:last-child .pm-iff-score').blur()");
  assert.ok(await evaluate("document.querySelector('.pm-species').textContent.includes('No se ha confirmado descalcificación')"));
  assert.ok(await evaluate("document.querySelector('.pm-soil-ph-supported').textContent.includes('intervalo de pH solapado')"));
  assert.ok(await evaluate("document.querySelector('.pm-species [data-species-id=zero]').textContent.includes('0/100')"));
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=zero] .pm-iff-band').textContent"), 'Desfavorable');
  const bands = [[0,0,0],[.19,19,0],[.2,20,1],[.39,39,1],[.4,40,2],[.59,59,2],
    [.6,60,3],[.79,79,3],[.8,80,4],[.94,94,4],[.95,95,5],[1,100,5],[.596691,60,3],[.945,95,5]];
  assert.deepEqual(await evaluate(`import('./prediction-mode.js').then(m=>${JSON.stringify(bands)}.map(([v])=>[v,m.iffScore(v),m.iffBand(v)]))`),bands);
  assert.deepEqual(await evaluate("import('./prediction-mode.js').then(m=>[null,true,'0.65',NaN,Infinity,-1,1.1].map(v=>[m.iffScore(v),m.iffBand(v)]))"),Array(7).fill([null,null]));
  await evaluate("document.querySelector('.pm-iff-score').click()");
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.pm-iff-help')).display"), 'block');
  assert.ok(await evaluate("document.querySelector('.pm-iff-help').textContent.includes('condiciones óptimas')"));
  await evaluate("document.querySelector('.pm-iff-score').blur()");
  assert.equal(await evaluate("document.querySelectorAll('.pm-weekly-chart g[data-species-id]').length"),3);
  assert.equal(await evaluate("document.querySelectorAll('.pm-weekly-chart [data-species-id=lactarius_deliciosus] polyline').length"),2);
  assert.equal(await evaluate("document.querySelectorAll('.pm-weekly-chart [data-species-id=lactarius_deliciosus] circle').length"),4);
  assert.equal(await evaluate("document.querySelectorAll('.pm-weekly-chart [data-species-id=zero] circle').length"),7);
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-weekly-peak').textContent"),'Máx.: 90/100 · domingo 13/09/26');
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=zero] .pm-weekly-peak').textContent"),'Máx.: 0/100 · sábado 12/09/26');
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_vinosus] .pm-weekly-peak')"),null);
  const iffColors=await evaluate(`(()=>{
    const row=document.querySelector('.pm-species [data-species-id=lactarius_deliciosus]');
    const wrap=row.querySelector('.pm-iff-value'),score=row.querySelector('.pm-iff-score'),band=row.querySelector('.pm-iff-band'),peak=row.querySelector('.pm-iff-peak-value');
    const original=wrap.dataset.iffBand;
    const colors=Array.from({length:6},(_,i)=>{wrap.dataset.iffBand=String(i);peak.dataset.iffBand=String(i);return [getComputedStyle(score).color,getComputedStyle(band).color,getComputedStyle(peak).color];});
    wrap.dataset.iffBand=original;peak.dataset.iffBand='4';
    return {colors,missing:document.querySelector('.pm-species [data-species-id=lactarius_vinosus] .pm-iff-value').dataset.iffBand??null};
  })()`);
  assert.equal(new Set(iffColors.colors.map(c=>c[0])).size,6);
  assert.ok(iffColors.colors.every(c=>c.every(v=>v===c[0])));
  assert.equal(iffColors.missing,null);
  const luminance=rgb=>rgb.map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((sum,v,i)=>sum+v*[.2126,.7152,.0722][i],0);
  const background=luminance([233,237,240]); // Translucent popup over a dark map.
  assert.ok(iffColors.colors.every(([rgb])=>(background+.05)/(luminance(rgb.match(/\d+/g).map(Number))+.05)>=4.5),JSON.stringify(iffColors));
  const seriesColors = await evaluate("Array.from(document.querySelectorAll('.pm-weekly-chart g[data-species-id]'),g=>[g.dataset.speciesId,g.getAttribute('stroke')]).sort()");
  assert.ok(await evaluate("Array.from(document.querySelectorAll('.pm-weekly-chart g[data-species-id]'),g=>getComputedStyle(g).stroke===getComputedStyle(document.querySelector('.pm-species [data-species-id='+g.dataset.speciesId+'] .pm-species-color')).backgroundColor).every(Boolean)"));
  await checkFixedHeader();
  const weeklyMobile=await send("Page.captureScreenshot",{format:"png"});
  await fs.writeFile(path.join(profile,"weekly-chart-mobile.png"),Buffer.from(weeklyMobile.data,"base64"));
  await evaluate("document.querySelector('.pm-close').click()");
  await send("Emulation.setDeviceMetricsOverride", {width:1280,height:1000,deviceScaleFactor:1,mobile:false});
  await evaluate("map.resize();map.jumpTo({center:[1.9,42],zoom:8});void 0");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-weekly-chart svg')");
  await evaluate("document.querySelector('.pm-terrain').open=true");
  await checkFixedHeader();
  const weeklyDesktop=await send("Page.captureScreenshot",{format:"png"});
  await fs.writeFile(path.join(profile,"weekly-chart-desktop.png"),Buffer.from(weeklyDesktop.data,"base64"));
  await evaluate("document.querySelector('.pm-close').click()");
  await send("Emulation.setDeviceMetricsOverride", {width:390,height:844,deviceScaleFactor:1,mobile:true});
  await evaluate("map.resize();map.jumpTo({center:[1.9,42],zoom:8});void 0");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-weekly-chart svg')");
  const predictionCalls=calls;
  await evaluate("document.querySelector('.pm-result-header select').value='1';document.querySelector('.pm-result-header select').dispatchEvent(new Event('change'))");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-species li'),n=>n.dataset.speciesId)"),
    ["lactarius_deliciosus","another","zero","lactarius_vinosus"]);
  assert.equal(calls,predictionCalls);
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-weekly-chart g[data-species-id]'),g=>[g.dataset.speciesId,g.getAttribute('stroke')]).sort()"),seriesColors);
  await evaluate("applyLanguage('en')");
  await until("document.querySelector('.pm-result h2')?.textContent==='Prediction by species · 7 days'");
  assert.equal(await evaluate("document.querySelector('.pm-result-header select').value"),'1');
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-weekly-peak').textContent"),'Max: 90/100 · Sunday 13/09/26');
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-season-phase').textContent"),'Main season');
  assert.ok(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_vinosus]').textContent.includes('No IFF calculated')"));
  assert.ok(await evaluate("document.querySelector('.pm-weekly-chart svg').getAttribute('aria-label').includes('IFF by species')"));
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-iff-band').textContent"), 'Very favorable');
  assert.ok(await evaluate("document.querySelector('.pm-iff-help').textContent.includes('Index of Fruiting Favorability')"));
  await evaluate("applyLanguage('ca')");
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-iff-band').textContent"), 'Molt favorable');
  assert.ok(await evaluate("document.querySelector('.pm-iff-help').textContent.includes('condicions òptimes')"));
  assert.equal(calls,predictionCalls);
  await evaluate("applyLanguage('es')");
  await until("document.querySelector('.pm-result h2')?.textContent==='Predicción por especies · 7 días'");
  await evaluate("document.querySelector('.pm-weekly-chart circle').dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:document.querySelector('.pm-weekly-chart svg').getBoundingClientRect().left+30}))");
  assert.equal(await evaluate("document.querySelector('.pm-result-header select').value"),'0');
  assert.equal(calls,predictionCalls);
  // Terrain stays compatible, but the visible list changes with seasonal phase.
  compactMobileFixture=true; richTerrain=true;
  const compactMeasurements=[];
  for (const [width,height,language] of [[360,640,'es'],[390,744,'ca'],[390,844,'en']]) {
    await evaluate("document.querySelector('.pm-close').click()");
    await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:true});
    await evaluate(`applyLanguage('${language}');map.jumpTo({center:[1.9,42],zoom:8});void 0`);
    await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-weekly-chart svg')");
    const compact=await evaluate(`(()=>{
      const box=s=>document.querySelector(s).getBoundingClientRect();
      const coordinates=box('.pm-coordinates'),altitude=box('.pm-summary-altitude'),ph=box('.pm-summary-ph');
      const date=box('.pm-date-title'),timezone=box('.pm-calendar-timezone'),select=box('.pm-calendar select');
      const popup=box('.pm-result'),body=box('.pm-result-body');
      const baseline=s=>{const marker=document.createElement('span');marker.style.cssText='display:inline-block;width:0;height:0;vertical-align:baseline';document.querySelector(s).append(marker);const y=marker.getBoundingClientRect().top;marker.remove();return y;};
      return {width:innerWidth,height:innerHeight,bodyFraction:body.height/popup.height,
        coordinatesTop:coordinates.top,altitudeTop:altitude.top,phTop:ph.top,
        dateCenter:(date.top+date.bottom)/2,timezoneCenter:(timezone.top+timezone.bottom)/2,
        selectCenter:(select.top+select.bottom)/2,
        dateBaseline:baseline('.pm-date-title'),timezoneBaseline:baseline('.pm-calendar-timezone'),selectHeight:select.height,selectWidth:select.width,
        zoneFirst:timezone.right<=date.left && date.right<=select.left,
        zoneCaptionVisible:getComputedStyle(document.querySelector('.pm-zone-caption')).display!=='none',
        noticeHidden:!document.querySelector('.pm-simulation') || getComputedStyle(document.querySelector('.pm-simulation')).display==='none',
        timezoneCaptionHidden:getComputedStyle(document.querySelector('.pm-timezone-caption')).display==='none',
        noOverflow:document.querySelector('.pm-result').scrollWidth<=popup.width+1,
        selectFont:parseFloat(getComputedStyle(document.querySelector('.pm-calendar select')).fontSize)};
    })()`);
    assert.ok(await evaluate(`(()=>{
      const dates=[...document.querySelectorAll('.pm-chart-label tspan[dy]')].map(n=>n.getBoundingClientRect());
      return dates.every((r,i)=>!i || r.left>=dates[i-1].right);
    })()`),'Chart dates must not overlap on mobile');
    // Long band labels share the scientific-name row, below the IFF score.
    const bandLayout = await evaluate(`(()=>{
      const row=document.querySelector('.pm-species li'),band=row.querySelector('.pm-iff-band');
      band.textContent=({es:'Moderadamente favorable',ca:'Moderadament favorable',en:'Moderately favorable'})[document.documentElement.lang];
      const b=band.getBoundingClientRect(),s=row.querySelector('small').getBoundingClientRect(),score=row.querySelector('.pm-iff-score').getBoundingClientRect();
      const range=document.createRange();range.selectNodeContents(band);
      return {lines:range.getClientRects().length,top:b.top,scientificTop:s.top,left:b.left,scientificRight:s.right,right:b.right,scoreRight:score.right,overflow:row.scrollWidth>row.clientWidth};
    })()`);
    assert.ok(bandLayout.lines===1 && Math.abs(bandLayout.top-bandLayout.scientificTop)<2 && bandLayout.left>=bandLayout.scientificRight && Math.abs(bandLayout.right-bandLayout.scoreRight)<1 && !bandLayout.overflow,JSON.stringify(bandLayout));
    const seasonLayout=await evaluate(`(()=>{
      const row=document.querySelector('.pm-species li'),summary=row.querySelector('.pm-season-summary');
      const phase=summary.querySelector('.pm-season-phase'),peak=summary.querySelector('.pm-weekly-peak');
      const a=phase.getBoundingClientRect(),b=peak.getClientRects()[0];
      return {text:summary.textContent,phaseColor:getComputedStyle(phase).color,peakColor:getComputedStyle(peak).color,
        sameFirstLine:Math.abs(a.top-b.top)<2,overflow:row.scrollWidth>row.clientWidth,
        height:summary.getBoundingClientRect().height,lineHeight:parseFloat(getComputedStyle(summary).lineHeight)};
    })()`);
    assert.ok(seasonLayout.sameFirstLine && !seasonLayout.overflow && seasonLayout.phaseColor!==seasonLayout.peakColor && seasonLayout.text.includes(' — ') && seasonLayout.height<=seasonLayout.lineHeight*2+1,JSON.stringify(seasonLayout));
    compactMeasurements.push(compact);
    const layoutShot=await send('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(os.tmpdir(),'rainmapper-water-header.png'),Buffer.from(layoutShot.data,'base64'));
    assert.ok(compact.noticeHidden && compact.timezoneCaptionHidden && compact.noOverflow,JSON.stringify(compact));
    assert.ok(compact.altitudeTop>compact.coordinatesTop && Math.abs(compact.altitudeTop-compact.phTop)<3,JSON.stringify(compact));
    assert.ok(Math.abs(compact.dateBaseline-compact.timezoneBaseline)<1 && Math.abs(compact.dateCenter-compact.selectCenter)<4,JSON.stringify(compact));
    assert.ok(compact.bodyFraction>=.45 && compact.selectFont>=11 && compact.selectHeight<=24 && compact.selectWidth<=140,JSON.stringify(compact));
    assert.ok(compact.zoneFirst && compact.zoneCaptionVisible,JSON.stringify(compact));
    const shot=await send('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(profile,`compact-header-${language}.png`),Buffer.from(shot.data,'base64'));
  }
  // Calendar presentation must not depend on the browser time zone.
  const calendarChecks = await evaluate(`(async()=>{
    const {formatCalendarDate}=await import(new URL('prediction-weather.js',document.querySelector('script[src*=prediction-bootstrap]').src));
    return ['es','ca','en'].map(lang=>[formatCalendarDate('2026-09-16',lang),formatCalendarDate('2028-02-29',lang)]);
  })()`);
  assert.deepEqual(calendarChecks,[['miércoles 16/09/26','martes 29/02/28'],['dimecres 16/09/26','dimarts 29/02/28'],['Wednesday 16/09/26','Tuesday 29/02/28']]);
  await evaluate("document.querySelector('.pm-close')?.click()");
  for (const [width,height] of [[1280,800],[375,667],[360,640]]) {
    await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<500});
    for (const language of ['es','ca','en']) {
      await evaluate(`applyLanguage('${language}');document.getElementById('help-toggle').click()`);
      const help = await evaluate(`(()=>{
        const p=document.getElementById('map-help'),r=p.getBoundingClientRect();
        const titles=Array.from(p.querySelectorAll('[data-help-control]')).filter(n=>!n.hidden).map(n=>n.dataset.helpControl);
        return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:innerHeight,width:innerWidth,
          scrollable:p.scrollHeight>p.clientHeight,titles,text:p.textContent};
      })()`);
      assert.ok(help.top>=0 && help.bottom<=height && help.left>=0 && help.right<=width && help.scrollable,JSON.stringify(help));
      assert.deepEqual(help.titles,['place-search-toggle','prediction-mode-toggle','quick-metric-toggle','heatmap-toggle','estimated-field-toggle']);
      const beforeZoom=await evaluate('map.getZoom()');
      await send('Input.dispatchMouseEvent',{type:'mouseWheel',x:(help.left+help.right)/2,y:(help.top+help.bottom)/2,deltaX:0,deltaY:10000});
      await pause(500);
      const scroll = await evaluate("(()=>{const p=document.getElementById('map-help'),r=p.getBoundingClientRect();return {top:p.scrollTop,height:p.clientHeight,total:p.scrollHeight,target:document.elementFromPoint((r.left+r.right)/2,(r.top+r.bottom)/2)?.outerHTML.slice(0,180)}})()");
      assert.ok(scroll.top>0 && scroll.top+scroll.height>=scroll.total-2,JSON.stringify({width,height,language,scroll}));
      assert.equal(await evaluate('map.getZoom()'),beforeZoom);
      if (language==='es') {
        const shot=await send('Page.captureScreenshot',{format:'png'});
        await fs.writeFile(path.join(profile,`help-bottom-${width}.png`),Buffer.from(shot.data,'base64'));
      }
      await send('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape'});
      await send('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape'});
      assert.ok(await evaluate("document.getElementById('map-help').hidden && document.activeElement.id==='help-toggle'"),JSON.stringify(await evaluate("({hidden:document.getElementById('map-help').hidden,active:document.activeElement.outerHTML.slice(0,200)})")));
    }
  }
  console.log(JSON.stringify({compact_header:compactMeasurements}));
  compactMobileFixture=false; richTerrain=false;
  await evaluate("applyLanguage('es')");
  // Continue the season changes with the original fixture.
  ecologyFixture.species[0].daily_season_phases=Array(7).fill('out_of_season');
  ecologyFixture.species[0].status='incompatible';
  ecologyFixture.species[0].daily_statuses=Array(7).fill('incompatible');
  ecologyFixture.species[0].reasons=['ph_outside'];
  ecologyFixture.species[1].daily_season_phases=['out_of_season','secondary',...Array(5).fill('main')];
  ecologyFixture.species[2].daily_season_phases=Array(7).fill('unknown');
  await evaluate("document.querySelector('.pm-close')?.click()");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-ecology')");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-species li'),n=>n.dataset.speciesId)"),['zero']);
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-ecology-exclusions li'),n=>n.dataset.speciesId)"),
    ['lactarius_vinosus','lactarius_deliciosus','another']);
  assert.equal(await evaluate("document.querySelectorAll('.pm-ecology-exclusions [data-species-id=lactarius_vinosus] small').length"),2);
  assert.ok(await evaluate("document.querySelector('.pm-ecology-exclusions [data-species-id=lactarius_deliciosus]').textContent.includes('Fuera de temporada')"));
  assert.ok(await evaluate("document.querySelector('.pm-ecology-exclusions [data-species-id=another]').textContent.includes('Temporada no determinada')"));
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-weekly-chart g[data-species-id]'),g=>g.dataset.speciesId)"),['zero']);
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=zero] .pm-season-phase').textContent"),'Temporada principal');
  const seasonalCalls=calls;
  await evaluate("document.querySelector('.pm-result-header select').value='1';document.querySelector('.pm-result-header select').dispatchEvent(new Event('change'))");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-species li'),n=>n.dataset.speciesId)"),['lactarius_deliciosus','zero']);
  assert.equal(await evaluate("document.querySelector('.pm-ecology-exclusions [data-species-id=lactarius_deliciosus]')"),null);
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-season-phase').textContent"),'Temporada secundaria');
  await evaluate("document.querySelector('.pm-result-header select').value='2';document.querySelector('.pm-result-header select').dispatchEvent(new Event('change'))");
  assert.equal(await evaluate("document.querySelector('.pm-species [data-species-id=lactarius_deliciosus] .pm-season-phase').textContent"),'Temporada principal');
  assert.equal(calls,seasonalCalls);
  // Regression: a large catalogue must not consume colors for absent curves.
  const plottedIds=['boletus_edulis','boletus_pinophilus','lactarius_deliciosus'];
  ecologyFixture={status:'available',abstention_reason:null,species:[
    ...plottedIds.map((id,i)=>({species_id:id,name:['Edulis','Pinícola','Rovelló · deliciosus'][i],
      scientific_name:id,status:'compatible',daily_statuses:Array(7).fill('compatible'),daily_season_phases:Array(7).fill('main')})),
    ...Array.from({length:18},(_,i)=>({species_id:`unplotted_${i}`,name:`Unplotted ${i}`,scientific_name:`Taxon ${i}`,
      status:'unknown',daily_statuses:Array(7).fill('unknown'),daily_season_phases:Array(7).fill('main')}))]};
  modelFixture={data_mode:'prediction',species:plottedIds.map((id,i)=>({species_id:id,label_key:id,status:'available',
    models:[0,1,0,0,0,0,0],model_labels:['Smooth Partial–V6w','ET–V2'],
    model_details:[{estimator:'smooth_partial_pooling_logistic_v1',inputs:['smi','rain','temperature','humidity','season'],window_days:30},
      {estimator:'extra_trees_restricted_v1',inputs:['rain','temperature','humidity'],window_days:60}],
    probabilities:Array.from({length:7},(_,day)=>[.54,.4,.6][i]+day*.006)}))};
  await evaluate("document.querySelector('.pm-close').click()");
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:1000,deviceScaleFactor:1,mobile:false});
  await evaluate("map.resize();map.jumpTo({center:[1.9,42],zoom:8});void 0");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-weekly-chart svg')");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-weekly-chart g[data-species-id]'),g=>[g.dataset.speciesId,g.getAttribute('stroke')]).sort()"),
    plottedIds.map((id,i)=>[id,['#0072b2','#d55e00','#7b3294'][i]]));
  assert.ok(await evaluate("Array.from(document.querySelectorAll('.pm-weekly-chart g[data-species-id]'),g=>getComputedStyle(g).stroke===getComputedStyle(document.querySelector('.pm-species [data-species-id='+g.dataset.speciesId+'] .pm-species-color')).backgroundColor).every(Boolean)"));
  const distinctColors=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'distinct-species-colors.png'),Buffer.from(distinctColors.data,'base64'));
  const beforeHoverCalls=calls;
  const immediateHover=await evaluate(`(()=>{
    const svg=document.querySelector('.pm-weekly-chart svg');
    const point=svg.querySelector('[data-species-id=lactarius_deliciosus] circle[data-day="6"]');
    const r=point.getBoundingClientRect();
    svg.dispatchEvent(new PointerEvent('pointermove',{clientX:r.x+r.width/2,clientY:svg.getBoundingClientRect().bottom-20}));
    const tip=document.querySelector('.pm-chart-tooltip'),b=tip.getBoundingClientRect(),s=svg.getBoundingClientRect();
    return {visible:!tip.hidden,text:tip.textContent,bounded:b.left>=s.left&&b.right<=s.right+1,
      nativeTitles:svg.querySelectorAll('circle title').length};
  })()`);
  assert.equal(immediateHover.visible,true);
  assert.ok(immediateHover.text.includes('Rovelló · deliciosus'));
  assert.ok(immediateHover.text.includes('IFF:64/100'));
  assert.ok(immediateHover.text.includes('Edulis'));
  assert.ok(immediateHover.text.includes('Pinícola'));
  assert.equal(await evaluate("document.querySelectorAll('.pm-chart-tooltip-row').length"),3);
  assert.equal(immediateHover.bounded,true);
  assert.equal(immediateHover.nativeTitles,0);
  const hoverShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'prediction-hover-immediate.png'),Buffer.from(hoverShot.data,'base64'));
  await evaluate("document.querySelector('.pm-weekly-chart svg').dispatchEvent(new PointerEvent('pointerleave'))");
  assert.equal(await evaluate("document.querySelector('.pm-chart-tooltip').hidden"),true);
  await evaluate("document.querySelector('.pm-weekly-chart [data-species-id=boletus_edulis] circle').focus()");
  assert.ok(await evaluate("!document.querySelector('.pm-chart-tooltip').hidden && document.querySelector('.pm-chart-tooltip').textContent.includes('Edulis')"));
  await evaluate("document.querySelector('.pm-weekly-chart svg').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))");
  assert.equal(await evaluate("document.querySelector('.pm-chart-tooltip').hidden"),true);
  assert.equal(calls,beforeHoverCalls);
  for (const row of modelFixture.species) row.probabilities[3]=null;
  await evaluate("document.querySelector('.pm-close').click()");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-weekly-chart svg')");
  await evaluate("(()=>{const svg=document.querySelector('.pm-weekly-chart svg'),r=svg.getBoundingClientRect();svg.dispatchEvent(new PointerEvent('pointermove',{clientX:r.left+r.width*213/400,clientY:r.top+20}))})()");
  assert.ok(await evaluate("document.querySelector('.pm-chart-tooltip').textContent.includes('Sin IFF calculado')"));
  assert.equal(await evaluate("document.querySelectorAll('.pm-chart-tooltip-row').length"),0);
  // Competing selection is opt-in, compact and honest about missing votes.
  const changeCompeting = async (enabled, k) => {
    await evaluate(`document.getElementById('settings-toggle').click();document.getElementById('settings-tab-prediction').click();
      document.getElementById('prediction-competing-selector').value='${enabled}';
      document.getElementById('prediction-competing-selector').dispatchEvent(new Event('change'));
      document.getElementById('prediction-k-value').value='${k}';
      document.getElementById('prediction-k-value').dispatchEvent(new Event('change'));
      document.getElementById('settings-toggle').click()`);
  };
  assert.equal(await evaluate("document.querySelectorAll('.pm-competing').length"),0);
  modelFixture.species[0].competing = {evidence:'temporal_history',labels:['LR–V3'],selection_date:'2099-10-10',
    criteria:[...'ABCD'].map(method=>({method,years:[2025],days:Array.from({length:7},()=>method==='D'?[null,null,null]:[.8,0,12.5,false])}))};
  // Prepared evidence may postdate the requested weather date. The explicit
  // selection reference binds the response without rewriting the point date.
  modelFixture.species[0].competing.comparison = {protocol:'common_selection_walk_forward_v1',k:2.5,cutoff:'2099-10-10',
    species:{boletus_edulis:{status:'ready',visits:4,positive:2,total_visits:5,start:'2019-09-01',end:'2019-10-31',missing:{weather_missing:1},
      winners:['habitual','A'], methods:Object.fromEntries(['habitual','A','B','C','D'].map((method,i)=>{
        const [tp,fp]=[[2,0],[2,0],[2,2],[1,0],[0,0]][i];
        return [method,{ik:100*(tp-2.5*fp)/2,tp,fp,calls:tp+fp,abstentions:0,precision:tp+fp?tp/(tp+fp):null,recall:tp/2}];
      }))}}};
  await changeCompeting('true','2.5');
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-competing')");
  assert.equal(executionRequests.at(-1).k_value,2.5);
  assert.ok(executionRequests.at(-1).start_date < '2099-10-10');
  assert.ok(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-competing').textContent.includes('referencia de selección:')"));
  assert.ok(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-competing summary').textContent.includes('3/4 · 1 modelos distintos')"));
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-competing').open"),false);
  await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-competing').open=true");
  assert.equal(await evaluate("document.querySelectorAll('.pm-competing-row').length"),5);
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.pm-comparison-winner')].map(e=>e.dataset.method)"),['habitual','A']);
  assert.ok(await evaluate("document.querySelector('.pm-competing-row[data-method=habitual]').textContent.includes('Iₖ de comparación: 100')"));
  assert.equal(await evaluate("document.querySelectorAll('.pm-competing-row > details[open]').length"),0);
  for (const width of [320,390]) {
    await evaluate("document.querySelector('.pm-close').click()");
    await send('Emulation.setDeviceMetricsOverride',{width,height:740,deviceScaleFactor:1,mobile:true});
    await evaluate("map.resize();map.jumpTo({center:[1.9,42],zoom:8});void 0");
    await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-competing')");
    await evaluate("(()=>{const p=document.querySelector('[data-species-id=boletus_edulis] .pm-competing');p.open=true;p.scrollIntoView({block:'start'})})()");
    await pause(100);
    assert.ok(await evaluate("(()=>{const r=document.querySelector('.pm-result').getBoundingClientRect();return r.left>=0 && r.right<=innerWidth+1 && r.top>=0 && r.bottom<=innerHeight+1})()"));
    assert.ok(await evaluate("(()=>{const p=document.querySelector('[data-species-id=boletus_edulis] .pm-competing');return p.scrollWidth<=p.clientWidth+1})()"));
    const shot=await send('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(profile,`competing-${width}.png`),Buffer.from(shot.data,'base64'));
  }
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await evaluate('map.resize(); void 0');
  modelFixture.species[0].competing.comparison = null;
  modelFixture.species[0].competing.comparison_unavailable_reason = 'historical_not_prepared';
  await evaluate("document.querySelector('.pm-close').click()");
  await until("!document.querySelector('.pm-competing')");
  await pause(250);
  await clickAt(1.981,42.012); await until("!!document.querySelector('.pm-competing')");
  const historicalMessage = await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-competing').textContent");
  assert.ok(historicalMessage.includes('Comparación por fecha sin preparar'), historicalMessage);
  assert.ok(!historicalMessage.includes('pendiente para este K'), historicalMessage);
  assert.equal(await evaluate("document.querySelectorAll('.pm-comparison-winner').length"),0);
  delete modelFixture.species[0].competing;
  await changeCompeting('inherit','');
  assert.equal(deviceSettings.prediction_competing_selection,null);
  assert.equal(deviceSettings.prediction_k_value,null);
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-species')");
  assert.equal(executionRequests.at(-1).competing_selection,false);
  assert.equal(executionRequests.at(-1).k_value,4);
  assert.equal(await evaluate("document.querySelectorAll('.pm-competing').length"),0);
  // Reversible agreement: retain the IFF, visibly withhold recommendation,
  // and disclose missing-data exclusions even for a high-scoring model.
  modelFixture.species[0].probabilities[0]=.99;
  modelFixture.species[0].selection_notices=Array(7).fill(0);
  modelFixture.species[0].selection_notice_details=[{
    data_availability:{candidate_family_count:33,evaluated_family_count:33,data_rejected_count:9,
      better_ranked_data_rejected_count:9,reason_counts:{rain_history:9,soil_water:3}},
    recommendation_decision:{mode:'prudent',rule_version:'consensus_v1',status:'disagreed',
      legacy_recommend:true,prudent_recommend:false}}];
  await evaluate("document.querySelector('.pm-close').click()");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-species')");
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-iff-score').textContent"),'IFF:99/100');
  assert.ok(await evaluate("document.querySelector('.pm-species [data-species-id=boletus_edulis]').textContent.includes('9 de 33')"));
  assert.ok(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-iff-band').textContent.includes('Sin recomendación')"));
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-iff-value').dataset.iffBand"),undefined);
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.pm-consensus-message')).color"),'rgb(180, 35, 24)');
  modelFixture.species[0].selection_notice_details[0].recommendation_decision.mode='shadow';
  Object.assign(modelFixture.species[0].selection_notice_details[0].recommendation_decision, {
    status:'agreed', prudent_recommend:true,
    comparators:[{label:'LR–V3 · core',probability:.60,status:'favorable'},
      {label:'Smooth Shared–V6w · smooth_window_30d_plus_physical_state',probability:.72,status:'favorable'}]});
  await evaluate("document.querySelector('.pm-close').click()");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-species')");
  assert.ok(await evaluate("document.querySelector('.pm-species [data-species-id=boletus_edulis]').textContent.includes('Solo comparación')"));
  assert.ok(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-iff-value').dataset.iffBand !== undefined"));
  assert.ok(await evaluate("document.querySelector('.pm-species [data-species-id=boletus_edulis]').textContent.includes('Comprobación superada')"));
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.pm-consensus-message')).color"),'rgb(40, 112, 59)');
  assert.equal(await evaluate("document.querySelector('.pm-consensus').open"),false);
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.pm-consensus')).borderTopWidth"),'0px');
  assert.equal(await evaluate("document.querySelector('.pm-consensus').previousElementSibling.className"),'pm-season-summary');
  await evaluate("document.querySelector('.pm-consensus-toggle').click()");
  assert.deepEqual(await evaluate("[...document.querySelectorAll('.pm-species [data-species-id=boletus_edulis] .pm-consensus-model')].map(c=>[c.querySelector('.pm-consensus-model-name').textContent,c.querySelector('.pm-consensus-model-score').textContent,c.querySelector('.pm-consensus-profile code').textContent])"),
    [['LR–V3','IFF:60/100','core'],['Smooth Shared–V6w','IFF:72/100','smooth_window_30d_plus_physical_state']]);
  for (const width of [1280,320]) {
    await send('Emulation.setDeviceMetricsOverride',{width,height:900,deviceScaleFactor:1,mobile:false});
    assert.ok(await evaluate("(()=>{const cards=[...document.querySelectorAll('.pm-species [data-species-id=boletus_edulis] .pm-consensus-model')];const boxes=cards.map(c=>c.getBoundingClientRect());return boxes[0].bottom<=boxes[1].top && cards.every(c=>c.scrollWidth<=c.clientWidth+1 && c.querySelector('.pm-consensus-model-name').getBoundingClientRect().right<=c.querySelector('.pm-consensus-model-score').getBoundingClientRect().left)})()"));
  }
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  const consensusShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'consensus-models.png'),Buffer.from(consensusShot.data,'base64'));
  assert.equal(await evaluate("document.querySelectorAll('.pm-consensus details').length"),0);
  assert.ok(await evaluate("document.querySelector('.pm-consensus-profile code').getBoundingClientRect().height > 0"));
  delete modelFixture.species[0].selection_notices;
  delete modelFixture.species[0].selection_notice_details;
  // Applicability warnings use the selected day; absent models are distinct.
  modelFixture.species[0].applicability=[0,1,null,null,null,null,null];
  modelFixture.species[0].applicability_details=[
    {status:'caution',outside:33,total:460,examples:[{feature:'temp_min_c__lag_009',value:22.83,training_min:-7.63,training_max:22.73}]},
    {status:'outside_domain',outside:1,total:160,examples:[]}];
  modelFixture.species[0].probabilities[1]=null;
  modelFixture.species[0].reasons=['calculated','outside_domain',...Array(5).fill('calculated')];
  modelFixture.species[1].status='no_model';
  modelFixture.species[1].probabilities=Array(7).fill(null);
  modelFixture.species[1].reasons=Array(7).fill('model_unavailable');
  await evaluate("document.querySelector('.pm-close').click()");
  await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-applicability')");
  assert.ok(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-applicability summary').textContent.includes('IFF con extrapolación')"));
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_pinophilus] .pm-iff-score').textContent"),'Sin modelo disponible');
  await evaluate("document.querySelector('.pm-applicability summary').click()");
  assert.ok(await evaluate("document.querySelector('.pm-applicability').textContent.includes('33 de 460')"));
  assert.ok(await evaluate("document.querySelector('.pm-applicability').textContent.includes('Temperatura mínima')"));
  await until("document.querySelector('.pm-applicability-count').textContent.includes('32 de 33')");
  assert.ok(await evaluate("(()=>{const x=document.querySelector('.pm-applicability-list');return x.scrollHeight>x.clientHeight && getComputedStyle(x).overflowY==='auto'})()"));
  await evaluate("document.querySelector('.pm-applicability button').click()");
  await until("document.querySelector('.pm-applicability-count').textContent.includes('33 de 33')");
  assert.equal(await evaluate("document.querySelector('.pm-applicability-list').childElementCount"),33);
  assert.ok(await evaluate("document.querySelector('.pm-applicability button').hidden"));
  assert.ok(await evaluate("(()=>{const x=document.querySelector('.pm-applicability-list');x.scrollTop=x.scrollHeight;return x.scrollTop>0})()"));
  for (const scenario of ['changed','failure']) {
    applicabilityDetailChanged = scenario === 'changed';
    applicabilityDetailFailure = scenario === 'failure';
    await evaluate("document.querySelector('.pm-close').click()");
    await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-applicability')");
    await evaluate("document.querySelector('.pm-applicability summary').click()");
    await until(`document.querySelector('.pm-applicability-count').textContent.includes(${JSON.stringify(scenario === 'changed' ? 'han cambiado' : 'lista mostrada es parcial')})`);
    assert.equal(await evaluate("document.querySelector('.pm-applicability-list').childElementCount"),1);
  }
  applicabilityDetailChanged = applicabilityDetailFailure = false;
  await evaluate("document.querySelector('.pm-weekly-chart [data-species-id=boletus_edulis] circle').focus()");
  assert.ok(await evaluate("document.querySelector('.pm-chart-tooltip').textContent.includes('IFF con extrapolación')"));
  await evaluate("(()=>{const s=document.querySelector('.pm-calendar select');s.value='1';s.dispatchEvent(new Event('change'))})()");
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-iff-score').textContent"),'Fuera de rango');
  assert.ok(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-applicability').textContent.includes('IFF descartado')"));
  // Provenance follows the selected date and is independent of whether an IFF exists.
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_edulis] .pm-model-name').textContent"),'ET–V2');
  assert.equal(await evaluate("document.querySelector('[data-species-id=boletus_pinophilus] .pm-model-name')"),null);
  for (const width of [1280,375,320]) {
    await send('Emulation.setDeviceMetricsOverride',{width,height:900,deviceScaleFactor:1,mobile:width<500});
    await evaluate("document.querySelector('.pm-close')?.click();map.resize();map.jumpTo({center:[1.9,42],zoom:8});void 0");
    await clickAt(1.98,42.01); await until("!!document.querySelector('.pm-iff-heading')");
    for (const day of [0,3]) {
      await evaluate(`(()=>{const s=document.querySelector('.pm-calendar select');s.value='${day}';s.dispatchEvent(new Event('change'))})()`);
      assert.equal(await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-name').textContent"),'Smooth Partial–V6w');
      assert.equal(await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-iff-score').textContent"),day===0?'IFF:60/100':'Sin IFF calculado');
      const layout=await evaluate(`Array.from(document.querySelectorAll('.pm-species li'),row=>{
        const heading=row.querySelector('.pm-iff-heading'),r=row.getBoundingClientRect(),h=heading.getBoundingClientRect();
        const name=row.querySelector('.pm-species-name').getBoundingClientRect();
        return {overflow:row.scrollWidth>row.clientWidth+1,bounded:h.left>=r.left-1&&h.right<=r.right+1,separate:name.right<=h.left+1};
      })`);
      assert.ok(layout.every(r=>!r.overflow&&r.bounded&&r.separate),JSON.stringify({width,day,layout}));
    }
    const shot=await send('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(profile,`model-labels-${width}.png`),Buffer.from(shot.data,'base64'));
  }
  // Model help is distinct from IFF help, translated, and usable on touch/keyboard.
  for (const [lang,smi,balance] of [['es','Usa SMI: Sí','entrada directa: No'],['ca','Usa SMI: Sí','entrada directa: No'],['en','Uses SMI: Yes','direct input: No']]) {
    await evaluate(`applyLanguage('${lang}')`);
    await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-name').click()");
    const tip = await evaluate(`(()=>{const row=document.querySelector('.pm-species [data-species-id=lactarius_deliciosus]');
      const tip=row.querySelector('.pm-model-help'),box=tip.getBoundingClientRect();
      return {text:tip.textContent,visible:!tip.hidden,iff:getComputedStyle(row.querySelector('.pm-iff-help')).display,
        bounded:box.left>=0&&box.right<=innerWidth};})()`);
    assert.ok(tip.visible && tip.bounded && tip.iff==='none',JSON.stringify(tip));
    assert.ok(tip.text.includes(smi)&&tip.text.includes(balance)&&tip.text.includes('30'),tip.text);
    await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-name').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))");
    assert.equal(await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-help').hidden"),true);
  }
  await evaluate("applyLanguage('es')");
  await evaluate("(()=>{const s=document.querySelector('.pm-calendar select');s.value='1';s.dispatchEvent(new Event('change'))})()");
  assert.ok(await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-help').textContent.includes('Usa SMI: No')"));
  // Hovering or focusing the model cannot expose IFF help.
  await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-name').dispatchEvent(new MouseEvent('mouseenter'))");
  assert.equal(await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-help').hidden"),false);
  await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-name').dispatchEvent(new MouseEvent('mouseleave'))");
  assert.equal(await evaluate("document.querySelector('[data-species-id=lactarius_deliciosus] .pm-model-help').hidden"),true);
  modelFixture=null;
  ecologyFixture=null;
  await evaluate("document.querySelector('.pm-close').click();map.jumpTo({center:[2.15,42.2],zoom:9});document.getElementById('settings-toggle').click();document.getElementById('settings-tab-general').click();document.getElementById('save-map-view-default').click();document.getElementById('settings-toggle').click()");
  await pause(100);
  assert.equal(deviceSettings.map_view.lng,2.15);
  assert.equal(deviceSettings.map_view.lat,42.2);
  predictionAllowed = false;
  role = "free";
  await send("Page.navigate", { url: origin + "/protected/prediction-map/index.html" });
  await until("typeof map?.getLayer === 'function' && !!map.getLayer('station-circles')"); await pause(150);
  assert.equal(await evaluate("!!document.getElementById('prediction-mode-toggle')"), false);
  assert.equal(await evaluate("!!document.getElementById('settings-tab-prediction')"), false);
  await evaluate("document.getElementById('settings-toggle').click();markDeviceSettingsChanged();document.getElementById('settings-toggle').click()");
  await pause(100);
  assert.equal(deviceSettings.prediction_execution,"worker");
  predictionAllowed = true;
  role = "basic";
  await send("Page.navigate", { url: origin + "/protected/prediction-map/index.html" });
  await until("!!document.getElementById('prediction-execution-selector')");
  assert.equal(await evaluate("document.getElementById('prediction-execution-selector').value"),"worker");
  assert.equal(await evaluate("document.getElementById('prediction-timezone-selector').value"),'Pacific/Kiritimati');
  await until("Math.abs(map.getCenter().lng-2.15)<0.0001 && Math.abs(map.getCenter().lat-42.2)<0.0001");
  await send("Page.navigate", { url: origin + "/protected/maplibre/index.html" });
  await until("typeof map?.getLayer === 'function' && !!map.getLayer('station-circles')");
  await until("!!document.getElementById('settings-tab-prediction')");
  assert.equal(await evaluate("!!document.getElementById('prediction-mode-toggle')"), true);
  predictionAllowed = false; role = "admin";
  await evaluate("validateStoredSession()");
  await until("!document.getElementById('prediction-mode-toggle')");
  await evaluate("document.getElementById('settings-toggle').click();markDeviceSettingsChanged();document.getElementById('settings-toggle').click()");
  await pause(100);
  assert.equal(deviceSettings.prediction_execution,"worker");
  // Historical mode: independent opt-in, spatial requests, explicit execution and rollback.
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  assert.equal(await evaluate("!!document.getElementById('historical-mode-toggle')"),false);
  predictionAllowed=true;historyAllowed=true;observationsAllowed=true;sitesAllowed=true;
  await send('Page.navigate',{url:origin+'/protected/prediction-map/index.html'});
  await until("!!document.getElementById('historical-mode-toggle') && !!map.getLayer('station-circles')");
  assert.equal(await evaluate("document.getElementById('prediction-mode-toggle').nextElementSibling.id"),'historical-mode-toggle');
  await evaluate("applyLanguage('es');map.jumpTo({center:[1.9,42],zoom:11});document.getElementById('historical-mode-toggle').click()");
  assert.ok(await evaluate("document.querySelector('#historical-mode-dialog .hm-help').textContent.includes('zona visible')"));
  assert.equal(await evaluate("getComputedStyle(document.getElementById('historical-mode-dialog')).backgroundColor"),'rgb(255, 255, 255)');
  const beforeCalendar=historyCalls.length;
  await evaluate("document.querySelector('.hm-year').value='2024';document.querySelector('.hm-year').dispatchEvent(new Event('change'));document.querySelector('.hm-month').value='2';document.querySelector('.hm-month').dispatchEvent(new Event('change'));document.querySelector('.hm-day[data-date=\"2024-02-29\"]').click()");
  assert.equal(await evaluate("document.querySelector('.hm-selected-date').textContent"),'29/02/2024');
  await evaluate("document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}))");
  assert.equal(await evaluate("document.querySelector('.hm-selected-date').textContent"),'01/03/2024');
  await evaluate("document.querySelector('.hm-year').value='2000';document.querySelector('.hm-year').dispatchEvent(new Event('change'));document.querySelector('.hm-month').value='1';document.querySelector('.hm-month').dispatchEvent(new Event('change'))");
  assert.equal(await evaluate("document.querySelector('.hm-prev').disabled"),true);
  await evaluate("document.querySelector('.hm-yesterday').click()");
  assert.equal(await evaluate("document.querySelector('.hm-next').disabled"),true);
  assert.ok(await evaluate("[...document.querySelectorAll('.hm-day')].filter(b=>b.dataset.date>document.querySelector('#historical-mode-dialog input').max).every(b=>b.disabled)"));
  await evaluate("document.querySelector('.hm-year-ago').click()");
  assert.equal(await evaluate("Number(document.querySelector('.hm-year').value)"),Number(await evaluate("document.querySelector('#historical-mode-dialog input').max.slice(0,4)"))-1);
  assert.equal(historyCalls.length,beforeCalendar,'Browsing calendar must not run weather calculations');
  await evaluate("document.querySelector('.hm-year').value='2026';document.querySelector('.hm-year').dispatchEvent(new Event('change'));document.querySelector('.hm-month').value='9';document.querySelector('.hm-month').dispatchEvent(new Event('change'));document.querySelector('.hm-day[data-date=\"2026-09-12\"]').click()");
  const calendarViewport=await evaluate('({width:innerWidth,height:innerHeight})');
  for(const viewport of [{width:360,height:640},{width:390,height:844},{width:1280,height:900}]) {
    await send('Emulation.setDeviceMetricsOverride',{...viewport,deviceScaleFactor:1,mobile:viewport.width<700});
    assert.ok(await evaluate("(()=>{const r=document.getElementById('historical-mode-dialog').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight})()"));
    assert.ok(await evaluate("[...document.querySelectorAll('.hm-day')].every(b=>b.getBoundingClientRect().height>=40)"));
    const shot=await send('Page.captureScreenshot',{format:'png'});await fs.writeFile(path.join(profile,`historical-calendar-${viewport.width}.png`),Buffer.from(shot.data,'base64'));
  }
  await send('Emulation.setDeviceMetricsOverride',{...calendarViewport,deviceScaleFactor:1,mobile:calendarViewport.width<700});
  const historyCalendarShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'historical-calendar.png'),Buffer.from(historyCalendarShot.data,'base64'));
  unavailableWorker=false;
  await evaluate("Object.defineProperty(crypto,'randomUUID',{value:undefined,configurable:true});void 0");
  await evaluate("document.querySelector('#historical-mode-dialog input').value='2026-09-12';document.querySelector('#historical-mode-dialog form').requestSubmit()");
  assert.ok(await evaluate("document.getElementById('historical-mode-dialog').classList.contains('hm-busy') && getComputedStyle(document.querySelector('#historical-mode-dialog .hm-picker')).display==='none'"));
  await until("historicalMap?.date==='2026-09-12' && !document.getElementById('historical-mode-dialog').open");
  assert.equal(historyCalls.at(-1).execution,'worker');
  assert.ok(historyCalls.at(-1).bounds[2]-historyCalls.at(-1).bounds[0]<5);
  assert.equal(await evaluate("daysAgo('11/09/2026')"),1);
  assert.equal(await evaluate("document.getElementById('generated-at').textContent"),'12/09/2026');
  assert.equal(await evaluate("document.getElementById('historical-mode-toggle').getAttribute('aria-pressed')"),'true');
  assert.ok(await evaluate("document.getElementById('historical-mode-badge').getBoundingClientRect().top>=document.querySelector('.topbar').getBoundingClientRect().bottom"));
  assert.equal(await evaluate("currentData.features[0].properties.Total"),7);
  await until("!!document.getElementById('observations-mode-toggle')");
  assert.equal(await evaluate("document.getElementById('historical-mode-toggle').nextElementSibling.id"),'observations-mode-toggle');
  await evaluate("document.getElementById('observations-mode-toggle').click()");
  await until("document.querySelectorAll('#observations-species option').length===2");
  assert.equal(await evaluate("document.querySelectorAll('#observations-species option')[1].textContent"),'Observed species (4)');
  await evaluate("document.getElementById('observations-species').value='obs-sp';document.getElementById('observations-species').dispatchEvent(new Event('change'))");
  await until("!!document.querySelector('.om-cluster')");
  await until("!!document.getElementById('known-sites-mode-toggle')");
  assert.equal(await evaluate("document.getElementById('observations-mode-toggle').nextElementSibling.id"),'known-sites-mode-toggle');
  assert.equal(sitesCalls,0,'Known sites load only on activation');
  const beforeSitesCalls=calls;
  await evaluate("document.getElementById('known-sites-mode-toggle').click()");
  await until("!!map.getLayer('known-sites-line')");
  assert.equal(calls,beforeSitesCalls,'Overlay must not request prediction or weather');
  assert.equal(await evaluate("document.getElementById('observations-mode-toggle').getAttribute('aria-pressed')"),'true');
  assert.equal(await evaluate("map.getSource('known-sites')._data.features.length"),2);
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.ks-labels')).pointerEvents"),'none');
  await evaluate("map.jumpTo({zoom:13});void 0");
  await until("document.querySelector('.ks-labels').textContent.includes('<b>Test microarea</b>')");
  assert.equal(await evaluate("document.querySelectorAll('.ks-labels b').length"),0);
  assert.ok(await evaluate("document.querySelector('.ks-legend').getBoundingClientRect().left>document.querySelector('.rain-legend').getBoundingClientRect().right"));
  const sitesShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'known-sites.png'),Buffer.from(sitesShot.data,'base64'));
  await evaluate("map.setStyle({version:8,sources:{},layers:[]});void 0");
  await until("map.isStyleLoaded() && !!map.getLayer('known-sites-line')");
  await evaluate("addStationLayer();map.jumpTo({zoom:11});void 0");
  await until("!!map.getLayer('station-circles')");
  assert.equal(sitesCalls,1,'Style changes must reuse the already loaded geometries');
  await evaluate("document.getElementById('known-sites-mode-toggle').click()");
  assert.equal(await evaluate("!!map.getSource('known-sites')"),false);
  assert.equal(await evaluate("document.querySelectorAll('.ks-labels span').length"),0);
  sitesDelay=200;
  await evaluate("document.getElementById('known-sites-mode-toggle').click()");
  await pause(30);
  await evaluate("document.getElementById('known-sites-mode-toggle').click()");
  await pause(250);
  assert.equal(await evaluate("!!map.getSource('known-sites')"),false,'Late responses must not reactivate a hidden layer');
  sitesDelay=0;sitesFailure=true;
  await evaluate("document.getElementById('known-sites-mode-toggle').click()");
  await until("document.querySelector('.ks-legend').textContent.includes('No se pudieron')");
  sitesFailure=false;
  await evaluate("document.getElementById('known-sites-mode-toggle').click();document.getElementById('known-sites-mode-toggle').click()");
  await until("!!map.getLayer('known-sites-line')");
  assert.equal(await evaluate("document.querySelector('.om-outcome-filter input:checked').value"),'all');
  assert.ok(await evaluate("document.querySelector('.om-outcome-filter').getBoundingClientRect().bottom<document.getElementById('observations-species').getBoundingClientRect().top"));
  const beforeOutcomeFilter=observationCalls;
  await evaluate("document.querySelector('.om-outcome-filter input[value=favorable]').click()");
  assert.equal(await evaluate("document.querySelectorAll('#observations-species option')[1].textContent"),'Observed species (2)');
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.om-marker'),n=>n.dataset.observationId).sort()"),['obs-a','obs-d']);
  assert.equal(await evaluate("document.querySelector('.om-status').textContent"),'2 / 2');
  await evaluate("document.querySelector('.om-outcome-filter input[value=unfavorable]').click()");
  assert.equal(await evaluate("document.querySelector('.om-cluster').textContent"),'2');
  await evaluate("document.querySelector('.om-cluster').click()");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.om-spider'),n=>n.dataset.observationId).sort()"),['obs-b','obs-c']);
  await evaluate("document.querySelector('.om-outcome-filter input[value=all]').click()");
  assert.equal(await evaluate("document.querySelectorAll('.om-spider').length"),0);
  assert.equal(await evaluate("document.querySelector('.om-status').textContent"),'4 / 4');
  assert.ok(await evaluate("!document.getElementById('observations-mode-panel').textContent.includes('Todas las fechas')"));
  assert.equal(observationCalls,beforeOutcomeFilter,'Filtering uses the in-memory catalog and loaded points');
  await evaluate("document.getElementById('prediction-mode-toggle').click()");
  await until("document.getElementById('prediction-mode-toggle').getAttribute('aria-pressed')==='true'");
  const beforeObservationClick=calls;
  await evaluate("document.querySelector('.om-cluster').click()");
  await until("document.querySelectorAll('.om-date').length===3");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.om-date'),n=>n.textContent)"),['01/01/2020','01/01/2030','01/01/2030']);
  assert.equal(await evaluate("document.querySelectorAll('.om-legs line').length"),3);
  const observationShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'observations-spiderfy.png'),Buffer.from(observationShot.data,'base64'));
  await evaluate("document.querySelector('.om-spider[data-observation-id=obs-b]').click()");
  await until("!!document.querySelector('.om-detail dl')");
  assert.ok(await evaluate("document.querySelector('.om-detail').textContent.includes('<script>Not HTML</script>')"));
  assert.equal(await evaluate("document.querySelectorAll('.om-detail script').length"),0);
  assert.equal(await evaluate("document.querySelector('.om-field-coordinates dd').textContent"),'42.000000, 1.900000');
  assert.equal(await evaluate("document.querySelector('.om-field-uncertainty dd').textContent"),'500 m · asignada');
  assert.ok(await evaluate("document.querySelector('.om-detail').textContent.includes('Quercus (GIS aceptado)')"));
  assert.ok(await evaluate("document.querySelector('.om-detail').textContent.includes('Pinar (GIS aceptado)')"));
  assert.equal(await evaluate("document.querySelector('.om-moon figcaption').textContent"),'Menguante');
  assert.ok(await evaluate("(()=>{const m=document.querySelector('.om-moon').getBoundingClientRect(),d=document.querySelector('.om-field-date').getBoundingClientRect();return m.left>=d.right && document.querySelector('.om-detail').scrollWidth<=document.querySelector('.om-detail').clientWidth;})()"),'Moon fits to the right of date without horizontal scrolling');
  await until("!!document.querySelector('.om-photo-thumb:not([hidden])')");
  assert.equal(await evaluate("document.querySelector('.om-field-uncertainty dt').textContent"),'Incertidumbre');
  assert.equal(await evaluate("document.querySelector('.om-field-forest dt').textContent"),'Bosque');
  assert.ok(await evaluate("(()=>{const a=document.querySelector('.om-google-maps'),u=new URL(a.href);return a.textContent==='Cómo llegar'&&u.origin==='https://www.google.com'&&u.pathname==='/maps/dir/'&&u.searchParams.get('api')==='1'&&u.searchParams.get('destination')==='42,1.9'&&!u.searchParams.has('origin')&&!u.searchParams.has('travelmode')&&a.target==='_blank'&&a.rel.includes('noopener');})()"));
  assert.ok(await evaluate("(()=>{const d=document.querySelector('.om-detail').getBoundingClientRect(),p=document.querySelector('.om-photo-thumb').getBoundingClientRect(),a=document.querySelector('.om-google-maps').getBoundingClientRect();return p.bottom<=d.bottom+1&&a.left>=p.right;})()"),'Photo fits and Maps link sits to its right');
  await fs.writeFile(path.join(profile,'observation-compact-footer.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate("document.querySelector('.om-photo-thumb').click()");
  await until("document.querySelector('.om-photo-viewer img')?.naturalWidth>0");
  assert.ok(await evaluate("document.querySelector('.om-detail dl').hidden"));
  assert.equal(await evaluate("document.querySelector('.om-detail-footer').hidden"),true);
  assert.equal(await evaluate("document.querySelectorAll('.om-popup').length"),1);
  await fs.writeFile(path.join(profile,'observation-photo-expanded.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate("document.querySelector('.om-photo-viewer button').click()");
  assert.equal(await evaluate("document.querySelector('.om-detail dl').hidden"),false);
  assert.equal(await evaluate("document.querySelector('.om-detail-footer').hidden"),false);
  assert.equal(await evaluate("document.querySelector('.om-field-id dd').textContent"),'obs-b');
  for (const [category, fraction, waxing, caption] of [['waxing',.875,true,'Creciente'],['full',.999,true,'Llena'],['new',.001,false,'Nueva'],['waning',.0815,false,'Menguante']]) {
    observationMoon={category,illuminated_fraction:fraction,waxing};
    const beforeClose=observationCalls;
    await evaluate("document.querySelector('.om-spider[data-observation-id=obs-b]').click()");
    assert.equal(await evaluate("document.querySelectorAll('.om-popup').length"),0,'Same observation closes its popup');
    assert.equal(observationCalls,beforeClose,'Closing must not fetch another detail');
    await evaluate("document.querySelector('.om-spider[data-observation-id=obs-b]').click()");
    await until(`document.querySelector('.om-moon figcaption')?.textContent===${JSON.stringify(caption)}`);
    const shot=await send('Page.captureScreenshot',{format:'png'});
    await fs.writeFile(path.join(profile,`observations-moon-${category}.png`),Buffer.from(shot.data,'base64'));
  }
  await evaluate("document.querySelector('.om-spider[data-observation-id=obs-c]').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-c'");
  assert.equal(await evaluate("document.querySelectorAll('.om-photo-thumb').length"),0,'No thumbnail without a photo');
  assert.equal(await evaluate("document.querySelectorAll('.om-google-maps').length"),1,'Maps link also available without a photo');
  assert.equal(await evaluate("document.querySelectorAll('.om-popup').length"),1,'Another observation replaces the popup');
  await evaluate("document.querySelector('.om-marker[data-observation-id=obs-d]').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-d'");
  await evaluate("document.querySelector('.om-marker[data-observation-id=obs-d]').click()");
  assert.equal(await evaluate("document.querySelectorAll('.om-popup').length"),0,'Unclustered marker toggles too');
  await evaluate("(()=>{const b=document.querySelector('.om-marker[data-observation-id=obs-d]');b.click();b.click();})()");
  assert.equal(await evaluate("document.querySelectorAll('.om-popup').length"),0,'Same marker closes during loading');
  await evaluate("document.querySelector('.om-spider[data-observation-id=obs-b]').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-b'");
  const beforeGroupClose=observationCalls;
  await evaluate("document.querySelector('.om-cluster').click()");
  assert.equal(await evaluate("document.querySelectorAll('.om-spider,.om-legs line,.om-popup').length"),0,'Same group folds away its icons, lines and detail');
  assert.equal(observationCalls,beforeGroupClose,'Folding the group requires no request');
  await evaluate("document.querySelector('.om-cluster').click()");
  assert.equal(await evaluate("document.querySelectorAll('.om-spider').length"),3,'Folded group can reopen');
  await evaluate("document.querySelector('.om-spider[data-observation-id=obs-b]').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-b'");
  assert.equal(calls,beforeObservationClick,'Observation click must not query a prediction');
  assert.equal(await evaluate('historicalMap.date'),'2026-09-12');
  await evaluate("document.getElementById('prediction-mode-toggle').click()");
  // An observation check works without enabling prediction clicks on the map.
  await evaluate("document.querySelector('.om-spider[data-observation-id=obs-a]').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-a'");
  assert.equal(await evaluate("document.querySelector('.om-check-prediction').textContent"),'Comprobar predicción');
  assert.equal(await evaluate("document.querySelector('.om-field-altitude dd').textContent"),'734 m');
  assert.ok(await evaluate("document.querySelector('.om-field-altitude').getBoundingClientRect().top>document.querySelector('.om-field-date').getBoundingClientRect().top && document.querySelector('.om-field-altitude').getBoundingClientRect().top<document.querySelector('.om-field-area').getBoundingClientRect().top"));
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.om-popup .maplibregl-popup-tip')).display"),'block');
  assert.ok(await evaluate("['Top','Bottom','Left','Right'].some(side=>getComputedStyle(document.querySelector('.om-popup .maplibregl-popup-tip'))['border'+side+'Color']==='rgb(255, 255, 255)')"));
  assert.ok(await evaluate("document.querySelector('.om-check-prediction').getBoundingClientRect().top>=document.querySelector('.om-google-maps').getBoundingClientRect().bottom"));
  const checkCalls=calls, checkHistory=historyCalls.length;
  await evaluate("document.querySelector('.om-check-prediction').click()");
  await until("!!document.querySelector('.pm-observation-comparison')");
  assert.equal(calls,checkCalls+1);
  assert.equal(lastStartDate,'2020-01-01');
  assert.deepEqual(executionRequests.at(-1).point,{lat:42,lon:1.9});
  assert.deepEqual(executionRequests.at(-1).species_ids,[]);
  assert.equal(executionRequests.at(-1).horizon_days,7);
  assert.equal(executionRequests.at(-1).observation_id,'obs-a');
  assert.equal(await evaluate("document.querySelector('.pm-training-usage').dataset.state"),'used');
  for (const [day,state] of [[1,'not_used'],[2,'legacy'],[3,'unavailable'],[0,'used']]) {
    await evaluate(`{const select=document.querySelector('.pm-popup select');select.value='${day}';select.dispatchEvent(new Event('change'));}`);
    assert.equal(await evaluate("document.querySelector('.pm-training-usage').dataset.state"),state);
    assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.pm-observed-species'),n=>n.dataset.speciesId)"),['lactarius_deliciosus']);
  }
  assert.equal(historyCalls.length,checkHistory,'No station historical map is loaded for a point check');
  assert.equal(await evaluate('historicalMap.date'),'2026-09-12');
  assert.equal(await evaluate("document.getElementById('prediction-mode-toggle').getAttribute('aria-pressed')"),'false');
  assert.ok(await evaluate("document.querySelector('.pm-observation-comparison').textContent.includes('Abundante') && document.querySelector('.pm-observation-comparison').textContent.includes('Usada para entrenar: SÍ')"));
  assert.ok(await evaluate("document.querySelector('.pm-species').textContent.includes('37/100') && document.querySelector('.pm-species').textContent.includes('LR-V3')"));
  assert.ok(await evaluate("document.querySelector('.pm-species [data-species-id=amanita_caesarea]').textContent.includes('80/100')"));
  assert.equal(await evaluate("getComputedStyle(document.querySelector('.pm-observed-species')).borderTopWidth"),'2px');
  assert.equal(await evaluate("document.querySelectorAll('.pm-result-header select option').length"),7);
  assert.ok(await evaluate("!!document.querySelector('.pm-weather') && !!document.querySelector('.pm-hydrology')"),'Observation checks retain observed weather and SMI');
  await fs.writeFile(path.join(profile,'observation-prediction-check.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'));
  await evaluate("document.querySelector('.pm-observation-back').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-a'");
  delay=2500;
  await evaluate("document.querySelector('.om-check-prediction').click()");
  await until("!!document.querySelector('.pm-wait[open]')");
  await evaluate("document.querySelector('.pm-wait button').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-a'");
  await pause(2600);delay=0;
  assert.equal(await evaluate("document.querySelectorAll('.pm-result').length"),0,'Cancelled check cannot reopen a result');
  failure=true;
  await evaluate("document.querySelector('.om-check-prediction').click()");
  await until("!!document.querySelector('.pm-wait[open] .pm-error-detail:not([hidden])')");
  await evaluate("document.querySelector('.pm-wait button').click()");
  await until("document.querySelector('.om-field-id dd')?.textContent==='obs-a'");
  failure=false;


  await evaluate("document.querySelector('.om-popup .maplibregl-popup-close-button').click();map.fire('click',{point:map.project([1.95,42])});void 0");
  await until("document.querySelectorAll('.om-spider').length===0");
  await evaluate("document.getElementById('observations-mode-toggle').click()");
  assert.equal(await evaluate("document.querySelectorAll('.om-marker').length"),0);
  observationFavorableFlags={normal:0,scarce:1,absent:0};
  await evaluate("document.getElementById('observations-mode-toggle').click()");
  await until("document.querySelectorAll('#observations-species option').length===2");
  assert.equal(await evaluate("document.querySelector('.om-outcome-filter input:checked').value"),'all','Re-entering resets to All');
  await evaluate("document.querySelector('.om-outcome-filter input[value=favorable]').click()");
  assert.equal(await evaluate("document.querySelectorAll('#observations-species option')[1].textContent"),'Observed species (1)','Re-entering reloads the catalog classification');
  await evaluate("document.getElementById('observations-species').value='obs-sp';document.getElementById('observations-species').dispatchEvent(new Event('change'))");
  await until("document.querySelector('.om-status').textContent==='1 / 1'");
  assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.om-marker'),n=>n.dataset.observationId)"),['obs-d']);
  await evaluate("document.getElementById('observations-mode-toggle').click()");
  observationFavorableFlags={normal:1,scarce:1,absent:0};
  const beforeMobile=observationCalls;
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await until("!document.getElementById('observations-mode-toggle')");
  assert.equal(await evaluate('historicalMap.date'),'2026-09-12','Mobile availability must not reset history');
  assert.ok(await evaluate("!!document.getElementById('known-sites-mode-toggle') && !!map.getLayer('known-sites-line')"));
  assert.ok(await evaluate("(()=>{const r=document.querySelector('.ks-legend').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth})()"));
  const sitesMobileShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'known-sites-mobile.png'),Buffer.from(sitesMobileShot.data,'base64'));
  assert.equal(observationCalls,beforeMobile);
  await evaluate('viewerConfig.predictionMap.observationsMobileEnabled=true');
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await until("!!document.getElementById('observations-mode-toggle')");
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:844,deviceScaleFactor:1,mobile:true});
  await pause(200);
  assert.equal(await evaluate("!!document.getElementById('observations-mode-toggle')"),true);
  await send('Emulation.setDeviceMetricsOverride',{width:1280,height:900,deviceScaleFactor:1,mobile:false});
  await evaluate('viewerConfig.predictionMap.observationsMobileEnabled=false');
  await pause(600);
  const historyMapShot=await send('Page.captureScreenshot',{format:'png'});
  await fs.writeFile(path.join(profile,'historical-map.png'),Buffer.from(historyMapShot.data,'base64'));
  const loadedCalls=historyCalls.length;
  await evaluate('map.setZoom(13);void 0');await pause(600);
  await evaluate('map.setZoom(12);void 0');await pause(600);
  await evaluate('map.setZoom(11);void 0');await pause(600);
  assert.equal(historyCalls.length,loadedCalls,'Zoom within cached coverage must not recalculate');
  await evaluate("openStationPopup(currentData.features[0])");
  assert.equal(await evaluate("document.getElementById('historical-mode-dialog').open"),false);
  await until("!!currentPopup && !historicalMap.busy");
  assert.equal(historyCalls.at(-1).station.code,'TEST');
  const afterStation=historyCalls.length;
  await evaluate("currentPopup.remove();openStationPopup(currentData.features[0])");await pause(300);
  assert.equal(historyCalls.length,afterStation,'Station details are cached in the tab');
  await evaluate("currentPopup.remove();document.getElementById('prediction-mode-toggle').click()");
  await until("document.getElementById('prediction-mode-toggle').getAttribute('aria-pressed')==='true'");
  await clickAt(1.925,42.005);
  await until("!!document.querySelector('.pm-result')");
  assert.equal(lastStartDate,'2026-09-12');
  await evaluate("document.querySelector('.pm-close').click()");
  const beforeMove=historyCalls.length;
  await evaluate("map.jumpTo({center:[3,42],zoom:11});void 0");
  await until("historicalMap && !historicalMap.busy && currentData.metadata.bounds[0]>2");
  assert.ok(historyCalls.length>beforeMove);
  assert.ok(historyCalls.at(-1).exclude_bounds.length>0,'New region excludes the previous coverage');
  const afterMove=historyCalls.length;
  await evaluate("map.jumpTo({center:[1.9,42],zoom:11});void 0");await pause(600);
  assert.equal(historyCalls.length,afterMove,'Returning to a previously loaded region must not recalculate');
  historyFailure=true;
  await evaluate("document.getElementById('historical-mode-badge').click()");
  assert.equal(await evaluate("document.getElementById('historical-mode-dialog').open"),true);
  assert.equal(await evaluate('historicalMap.date'),'2026-09-12');
  await evaluate("document.querySelector('#historical-mode-dialog input').value='2026-09-10';document.querySelector('#historical-mode-dialog form').requestSubmit()");
  await until("!historicalMap.busy && document.querySelector('#historical-mode-dialog .hm-status').textContent.includes('No se ha podido')");
  assert.equal(await evaluate('historicalMap.date'),'2026-09-12');historyFailure=false;
  await evaluate("document.querySelector('#historical-mode-dialog .hm-today').click()");
  await until("!historicalMap.date && currentData.features[0].properties.Total===20");
  // A failed worker request keeps the previous map and never runs on HA.
  for(const [code,key,language] of [
    ['map_data_updating','history_failure_updating','es'],
    ['map_data_not_ready','history_failure_updating','ca'],
    ['map_data_syncing','history_failure_syncing','en'],
    ['worker_busy','history_failure_busy','es'],
    ['query_queue_full','queue_full','ca'],
    ['executor_unavailable','executor_unavailable','es'],
    ['worker_history_unsupported','history_failure_unsupported','es'],
    ['history_timeout','history_failure_timeout','es'],
    ['history_invalid_response','history_failure_invalid','es'],
    ['query_failed','history_error','es'],
    ['toString','history_error','es'],
  ]) {
    const before=historyCalls.length;
    historyWorkerError=code;
    await evaluate(`applyLanguage('${language}');document.getElementById(historicalMap.date?'historical-mode-badge':'historical-mode-toggle').click();document.querySelector('#historical-mode-dialog input').value='2025-09-15';document.querySelector('#historical-mode-dialog form').requestSubmit()`);
    const expected=labels[key][language];
    await until(`document.querySelector('#historical-mode-dialog .hm-status').textContent.includes(${JSON.stringify(expected)})`);
    assert.deepEqual(historyCalls.slice(before).map(r=>r.execution),['worker']);
    assert.ok(!await evaluate('historicalMap.date'));
    await evaluate("document.querySelector('.hm-cancel').click()");
  }
  historyWorkerError=null;
  await evaluate("applyLanguage('es');document.getElementById('historical-mode-toggle').click();document.querySelector('#historical-mode-dialog input').value='2025-09-15';document.querySelector('#historical-mode-dialog form').requestSubmit()");
  await until("historicalMap?.date==='2025-09-15' && !document.getElementById('historical-mode-dialog').open");
  assert.equal(await evaluate("document.getElementById('historical-mode-toggle').title"),labels.history_today.es);
  await evaluate("document.getElementById('historical-mode-toggle').click()");
  assert.equal(await evaluate("document.getElementById('historical-mode-dialog').open"),false);
  await until("!historicalMap.date && currentData.features[0].properties.Total===20");
  assert.equal(await evaluate("document.getElementById('historical-mode-toggle').getAttribute('aria-pressed')"),'false');
  assert.equal(await evaluate("document.getElementById('historical-mode-badge').hidden"),true);
  predictionAllowed=false;
  await evaluate('validateStoredSession()');
  await until("!!document.getElementById('historical-mode-toggle') && !document.getElementById('prediction-mode-toggle')");
  historyAllowed=false;sitesAllowed=false;
  await evaluate('validateStoredSession()');
  await until("!document.getElementById('historical-mode-toggle')");
  await until("!!document.getElementById('observations-mode-toggle')");
  await evaluate("document.getElementById('observations-mode-toggle').click()");
  await until("document.querySelectorAll('#observations-species option').length===2");
  await evaluate("map.jumpTo({center:[1.9,42],zoom:11});document.getElementById('observations-species').value='obs-sp';document.getElementById('observations-species').dispatchEvent(new Event('change'))");
  await until("!!document.querySelector('.om-cluster')");
  await evaluate("document.querySelector('.om-cluster').click();document.querySelector('.om-spider[data-observation-id=obs-a]').click()");
  await until("!!document.querySelector('.om-field-id')");
  assert.equal(await evaluate("document.querySelectorAll('.om-check-prediction').length"),0,'Observation access does not grant prediction access');
  for (const language of ['ca','en','es']) {
    await evaluate("applyLanguage('" + language + "')");
    await until("!!document.querySelector('.om-google-maps')");
    assert.ok(await evaluate("!document.querySelector('.om-field-area,.om-field-microarea,#known-sites-mode-toggle') && document.querySelector('.om-google-maps').href.includes('destination=')"));
  }
  observationsAllowed=false;
  await evaluate('validateStoredSession()');
  await until("!document.getElementById('observations-mode-toggle')");
  assert.equal(await evaluate("document.querySelectorAll('.om-marker,.om-panel,.om-popup').length"),0);
  assert.equal(await evaluate("!!document.getElementById('known-sites-mode-toggle') || !!map.getSource('known-sites')"),false);
  predictionAllowed=false;historyAllowed=false;observationsAllowed=false;
  await evaluate('validateStoredSession()');
  await until("!!document.getElementById('measurement-mode-toggle') && !document.getElementById('prediction-mode-toggle')");
  await evaluate("document.getElementById('measurement-mode-toggle').click()");
  assert.equal(await evaluate("document.getElementById('measurement-mode-toggle').getAttribute('aria-pressed')"),'true','No map-specific permissions required for measuring');
  await evaluate('showLogin()');
  await until("!document.getElementById('measurement-mode-toggle')");
  assert.equal(await evaluate("!!map.getSource('map-measurement') || document.querySelectorAll('.mm-point').length>0"),false);
  assert.equal(errors.length, 0, JSON.stringify(errors));
  console.log(JSON.stringify({ ok: true, checks: "shared viewer, lazy module, station hover/click, modal, popup, dates, cancellation, errors, repeated toggles, mobile, non-admin, original route, historical opt-in, historical prediction date, viewport coverage cache, explicit execution, rollback", screenshots: profile, demo_requests: calls, historical_requests:historyCalls.length }));
  }
} finally {
  unloadWhisper();
  ws?.close(); chrome.kill("SIGTERM"); server.closeAllConnections(); server.close(); clearTimeout(watchdog);
}
