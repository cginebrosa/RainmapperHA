// Manual evaluation. Observe Llama Chat's requests without modifying them.
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";

const chats = {
  llambilles: ["que especies puedo ir a buscar mañana segun su temporada", "llambilles",
               "¿Y si solo tengo en cuenta la época del año?"],
  diciembre: ["¿Qué setas están en temporada en diciembre?"],
  meses: ["¿En qué meses se suelen encontrar camagrocs?", "¿Y cuándo los hemos encontrado nosotros? ¿Coincide?"],
  berga: ["On aniries a buscar ceps demà a prop de Berga?"],
  predictor: ["Quiero buscar ceps mañana en un radio de 20 km de Llambilles. ¿Dónde irías?"],
  lluvia: ["¿Cuánto ha llovido los últimos siete días cerca de Llambilles?"],
  permisos: ["¿Qué puedo consultar con mi cuenta de Rainmapper?"],
  recuento: ["¿Cuáles son las tres especies con más observaciones?"]
};

export async function runLiveChats({root, page, send, ws, pause, until}, cases) {
  if (!cases.length) cases = Object.keys(chats);
  for (const name of cases) assert(Object.hasOwn(chats, name), "Caso desconocido: " + name);
  const prompt = (await readFile(new URL("../../docs/map-assistant/Rainmapper-Qwen.txt", import.meta.url), "utf8")).trim();
  assert(prompt);
  const tools = (await (await fetch(root + "/tools")).json())
    .filter(t => t.mcp_server === "rainmapper" && t.type === "mcp" && t.permissions.write === false)
    .map(t => t.tool);
  assert.equal(tools.length, 7);
  console.log("Herramientas de lectura", tools);
  const click = async label => {
    await page('[...document.querySelectorAll("button,[role=menuitem],a")].find(b=>' +
      '[b.innerText?.trim(),b.title,b.getAttribute("aria-label")].includes(' + JSON.stringify(label) + ')).click()');
    await pause(400);
  };
  let requests = [];
  ws.addEventListener("message", e => {
    const {method, params} = JSON.parse(e.data);
    if (method === "Network.requestWillBeSent" && params.request.url === root + "/v1/chat/completions") {
      requests.push(JSON.parse(params.request.postData));
    }
  });
  await click("Settings");
  await page("document.querySelector('textarea').focus()");
  await send("Input.insertText", {text:prompt});
  await pause(600);
  await click("Close");
  for (const name of cases) {
    await click("New chat");
    await pause(500);
    let turn = 0;
    for (const text of chats[name]) {
      const slot = await fetch(root + "/slots?fail_on_no_slot=1");
      await slot.body?.cancel();
      assert.equal(slot.status, 200, "Modelo ocupado");
      requests = [];
      console.log(name, ++turn, text);
      await page("document.querySelector('[contenteditable=true]').focus()");
      await send("Input.insertText", {text});
      await pause(450);
      const start = Date.now();
      await click("Send");
      await until("document.body.innerText.includes('Stop') || document.body.innerText.includes('Processing')");
      let local = 0, other = 0, reply = "";
      while (Date.now() - start < 240000) {
        await pause(500);
        const body = await page("document.body.innerText");
        if (body.includes("Allow once")) {
          const question = body.replace(/\s+/g," ").split("Allow once").at(-2).split("Allow use of ").at(-1).trim();
          const tool = question.match(/^rainmapper_(permisos|especies|observaciones|municipio|registros|meteorologia|recomendaciones) from rainmapper\?$/);
          const allowed = (tool && tools.includes("rainmapper_" + tool[1])) || question === "get_datetime from Browser Tools?";
          assert(tool?.[1] === "especies" ? ++local <= 25 : ++other <= 6, "Demasiadas consultas, turno incompleto");
          console.log(allowed ? "Permitir una vez" : "Denegar", question);
          await click(allowed ? "Allow once" : "Deny");
          await pause(750);
          continue;
        }
        if (!body.includes("\nStop\n") && body.includes("\nSend\n")) {
          assert(body.includes(text));
          reply = body.slice(body.lastIndexOf(text)+text.length).split("Open command picker")[0]
            .split("Toggle content").at(-1).split("\nQwen4\n")[0].trim();
          break;
        }
      }
      assert(requests.length && reply, "Turno incompleto");
      for (const {messages, tools: delivered} of requests) {
        assert(messages.some(m => m.role === "system" && JSON.stringify(m.content).includes(JSON.stringify(prompt).slice(1,-1))), "Faltan instrucciones");
        assert(tools.every(t => delivered.some(d => d.function.name === t)), "Faltan herramientas");
        assert.equal(messages.filter(m => m.role === "user").length, turn);
        const results = messages.slice(messages.findLastIndex(m => m.role !== "tool") + 1);
        for (const result of results) {
          const call = messages.flatMap(m => m.tool_calls || []).find(c => c.id === result.tool_call_id);
          assert(call);
          console.log(call.function.name, call.function.arguments, result.content);
        }
      }
      console.log("Respuesta", (Date.now()-start)/1000, "s\n", reply);
    }
  }
}
