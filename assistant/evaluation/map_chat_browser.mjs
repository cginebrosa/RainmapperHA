// Check the local Llama Chat UI in a fresh Chrome profile. No Safari history.
import {spawn} from "node:child_process";
import {mkdtemp, readFile, rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {setTimeout as pause} from "node:timers/promises";
import {once} from "node:events";
import assert from "node:assert/strict";

const root = "http://127.0.0.1:9931";
const profile = await mkdtemp(join(tmpdir(), "rainmapper-chat-"));
const chrome = spawn(process.env.RAINMAPPER_TEST_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  ["--headless", "--no-first-run", "--disable-background-networking", "--disable-component-update",
   "--remote-debugging-port=0", "--user-data-dir=" + profile, "about:blank"], {stdio:"ignore"});
const tasks = new Map();
let ws, serial = 0;
const live = process.argv.includes("--live");
const timeout = setTimeout(() => { ws?.close(); chrome.kill("SIGTERM"); }, live ? 1200000 : 160000);
function send(method, params = {}) {
  const id = ++serial;
  return new Promise((resolve,reject) => {
    tasks.set(id, {resolve,reject});
    ws.send(JSON.stringify({id,method,params}));
  });
}
async function page(expression) {
  const {result,exceptionDetails} = await send("Runtime.evaluate", {expression, returnByValue:true, userGesture:true});
  if (exceptionDetails) throw Error(exceptionDetails.text);
  return result.value;
}
async function until(expression, tries = 50) {
  for (let n = 0; n < tries; ++n) {
    if (await page(expression)) return;
    await pause(250);
  }
  throw Error("No se cumple " + expression);
}
try {
  let port;
  for (let n = 0; n < 80 && !port; ++n) {
    await pause(100);
    try {port = (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0]} catch {}
  }
  assert(port);
  const tabs = await (await fetch("http://127.0.0.1:" + port + "/json/list")).json();
  ws = new WebSocket(tabs.find(t => t.type === "page").webSocketDebuggerUrl);
  await once(ws,"open");
  ws.addEventListener("message", e => {
    const {id,error,result,method,params} = JSON.parse(e.data);
    if (method === "Network.responseReceived" && params.response.url.startsWith(root)) {
      const path = new URL(params.response.url).pathname;
      if (path.includes("chat/completions") || path.includes("tools")) console.log(path,params.response.status);
    }
    if (!tasks.has(id)) return;
    const job = tasks.get(id);
    tasks.delete(id);
    if (error) job.reject(error); else job.resolve(result);
  });
  await send("Page.enable");
  await send("Network.enable");
  await send("Network.setBlockedURLs", {urls:["https://*"]});
  await send("Page.navigate", {url:root + "/"});
  await until("document.querySelector('textarea,[contenteditable=true]') !== null");
  await pause(1400);
  await page("Array.from(document.querySelectorAll('button')).find(b => b.innerText==='Tools').click()");
  await pause(500);
  assert.match(await page("document.body.innerText"), /rainmapper\s+7\/7 tools/);
  const press = async (key,code) => {
    for (const type of ["keyDown","keyUp"]) await send("Input.dispatchKeyEvent",{type,key,code:key,windowsVirtualKeyCode:code});
  };
  await press("Escape",27);
  await pause(450);
  const visual = process.argv.includes("--vision");
  if (live) {
    const {runLiveChats} = await import("./map_live_chats.mjs");
    await runLiveChats({root, page, send, ws, pause, until}, process.argv.slice(process.argv.indexOf("--live")+1));
  } else if (!process.argv.includes("--observations") && !visual) {
    console.log("Rainmapper 7/7");
  } else {
    const slot = await fetch(root + "/slots?fail_on_no_slot=1");
    assert.equal(slot.status, 200, "Modelo ocupado, no enviar");
    await slot.body.cancel();
    await page("document.querySelector('[contenteditable=true]').focus()");
    if (visual) {
      assert.equal((await (await fetch(root+"/props")).json()).modalities.vision,true);
      // Synthetic, text-free clipboard fixture. Never access the system clipboard.
      await page(`(()=>{
        const c = document.createElement('canvas');
        c.width=384; c.height=256;
        const ctx=c.getContext('2d');
        ctx.fillStyle='white'; ctx.fillRect(0,0,c.width,c.height);
        ctx.fillStyle='blue'; ctx.beginPath(); ctx.arc(96,128,64,0,Math.PI*2); ctx.fill();
        ctx.fillStyle='red'; ctx.fillRect(224,64,128,128);
        c.toBlob(blob=>{
          const transfer = new DataTransfer();
          transfer.items.add(new File([blob],"test.png",{type:"image/png"}));
          document.querySelector('[contenteditable=true]').dispatchEvent(new ClipboardEvent("paste",
            {bubbles:true,cancelable:true,clipboardData:transfer}));
        });
      })()`);
      await pause(1200);
      assert(!await page("document.body.innerText.includes('File Upload Error')"));
      await until("Array.from(document.images).some(i=>i.src.startsWith('blob:')||i.src.startsWith('data:image'))");
    }
    const text = visual ? "¿Qué forma y de qué color hay a la izquierda y a la derecha de la imagen? Una frase."
      : "Según Rainmapper, ¿cuántas observaciones reales de camagrocs hay y cómo se reparten por meses? Usa la herramienta de registros. Responde en menos de 70 palabras sin predecir.";
    await send("Input.insertText", {text});
    await pause(350);
    await until("Array.from(document.querySelectorAll('button')).some(b=>b.innerText==='Send' && !b.disabled)");
    await page("Array.from(document.querySelectorAll('button')).find(b => b.innerText==='Send' && !b.disabled).click()");
    await until("document.body.innerText.includes('Stop') || document.body.innerText.includes('Processing')");
    let allowed = false;
    for (let i=0; i<125; ++i) {
      await pause(1000);
      const body = await page("document.body.innerText");
      if (body.includes("Allow once")) {
        assert(!visual && !allowed && /Allow use of rainmapper_registros\s+from rainmapper\?/.test(body)
               && /Using rainmapper_registros\s+camagrocs\s/.test(body), "Solicitud imprevista");
        allowed = true;
        await page("Array.from(document.querySelectorAll('button')).find(b => b.innerText==='Allow once').click()");
        await pause(1200);
      }
      if ((visual || body.includes("Used")) && !body.includes("\nStop\n") && body.includes("\nSend\n")) break;
    }
    const body = await page("document.body.innerText");
    const reply = body.slice(body.lastIndexOf(text)+text.length).split("Open command picker")[0];
    const answer = (visual ? reply : reply.split("Toggle content").at(-1)).split("\nQwen4\n")[0];
    console.log(answer.slice(0,600));
    if (visual) {
      assert.match(answer,/c[ií]rculo (?:de color )?azul/i);
      assert.match(answer,/cuadrado (?:de color )?rojo/i);
    } else {
      assert(allowed);
      assert.match(reply,/Used 1 tool|Used rainmapper_registros/);
      if (!/noviembre/i.test(answer)) {
        await page("Array.from(document.querySelectorAll('button')).find(b => b.innerText.includes('Toggle content'))?.click()");
        await pause(450);
        const detail = await page("document.body.innerText");
        console.log("Diagnóstico", ["Tailscale","interrumpida","verificables","por_mes","error","timeout","sesión"].filter(s=>detail.includes(s)));
      }
      assert.match(answer,/\b(6|seis)\b/i);
      assert.match(answer,/noviembre/i);
      assert.match(answer,/septiembre/i);
      assert.match(answer,/octubre/i);
    }
  }
} finally {
  clearTimeout(timeout);
  ws?.close();
  if (chrome.exitCode === null && chrome.signalCode === null && chrome.kill("SIGTERM")) await once(chrome,"exit");
  await rm(profile,{recursive:true,force:true,maxRetries:3});
}
