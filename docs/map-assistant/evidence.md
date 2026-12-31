# Comprobaciones y límites del prototipo

[Inicio](README.md) · [Diseño](design.md) · [Pruebas pendientes](tasks.md)

**28/12/2026 · Mac local.** Revisión documental de Rainmapper en `inicial`
(`b3d11db11`) y del trabajo separado en `feature/local-llm` (`c20d3c6da`).
Las mediciones de Qwen, archivos y síntesis son del Mac. No acreditan una
instalación de la función en HA, Safari ni Android.

## Capacidades comprobadas

| Función | Resultado y fuente |
|---|---|
| Servidor de texto del 28/12 | `GET /health` en `127.0.0.1:9931` devolvió `ok`. `GET /props` informó `b13368-7b923e60a`, con `vision`, `video` y `audio` desactivados. `GET /v1/models` declaró texto de entrada y salida. `GET /lora-adapters` devolvió una lista vacía. |
| Modelo | `Qwen4-35B-A3B-GSQ-RCO-Q3_K`, contexto de 65.536 tokens en el servidor. `lsof` confirmó los dos archivos abiertos, de 16.614.736.160 y 40.960.917.696 bytes. |
| Componente visual | `mmproj-Qwen4-35B-A3B-BF16.gguf` ya existía, 902.822.048 bytes. Su cabecera GGUF declara `general.type=mmproj`, `clip.has_vision_encoder=true` y `clip.projector_type=qwen3vl_merger`. |
| Visión en proceso aislado | Dos pruebas con el modelo y ese proyector, ambas correctas. El servidor de chat mantuvo su PID, configuración y modalidades. El resultado no implica que la interfaz actual admita subir una foto. |
| Voz de entrada | El servidor de Qwen consultado no anuncia entrada de audio. Se probó [Whisper por separado](prototype.md) con audio sintético, sin activar el micrófono físico. |
| Voz de salida | El servidor anuncia salida de texto. El sintetizador de macOS produjo muestras con sonido en castellano y catalán. La disponibilidad de voces en cada móvil sigue pendiente. |
| GPS | Se probó el visor con ubicaciones y permisos simulados. No se leyó ninguna ubicación personal. Falta comprobar teléfonos físicos. |

La [ficha del GGUF de ISTA-DASLab](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF#images)
documenta la entrada de imágenes. La [guía multimodal de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)
describe el uso del proyector. Los marcadores de audio de una plantilla de chat
no acreditan soporte de audio. Las capacidades observadas corresponden a esta
configuración.

## Prueba de visión

Se fijaron los colores, figuras y posiciones antes de generar respuestas.
Dos PNG sintéticos de 384 × 256 sin texto. Nombres de archivo neutros, misma
pregunta sobre el color y la forma a cada lado. Se usó `llama-mtmd-cli`
1.2.0, build 13368, sin red, con los archivos del Mac. Parámetros relevantes
`--mmproj`, `--load-mode mmap`, `--lazy-mode on`, `--no-warmup`, `-ngl 0`,
`--no-mmproj-offload`, `--device none`, `-c 2048`, `-t 4`, `--temp 0`,
`-n 120` y `--jinja`.

| Prueba | Figura izquierda | Figura derecha | Resultado | Codificación visual |
|---|---|---|---|---:|
| A | Círculo rojo | Cuadrado azul | Ambas correctas | 39,527 s |
| B | Cuadrado verde | Círculo naranja | Ambas correctas | 39,567 s |

La herramienta avisó de que el ajuste automático de memoria no encontró una
configuración y de tensores sin usar. Las dos ejecuciones terminaron con código
0. Los tiempos corresponden solo a la codificación en CPU. No son una medida
de rendimiento con Metal ni del chat. No se probó identificación de setas.

## Prueba de voz

`say -v '?'` enumeró las voces. La primera ejecución restringida generó
archivos vacíos. Con acceso al sintetizador de macOS se usó `say -v` con salida
a archivo para una pregunta de ubicación en cada idioma. `afinfo` y la lectura
de muestras PCM confirmaron audio no silencioso. No se reprodujo ni se evaluó
la pronunciación.

| Voz | Idioma | Duración | Datos de audio |
|---|---|---:|---:|
| Mónica | Castellano | 3,84 s | 169.278 bytes |
| Montse | Catalán | 3,49 s | 154.020 bytes |

Evidencia privada fuera de Git en `local/evidence/map-assistant-20261228.6P1TyH/`.
Los archivos válidos son `voz-es.aiff` y `veu-ca.aiff`. Las imágenes, salidas
finales y registros de visión usan los prefijos `a` y `b`.

## Por qué cambiamos de enfoque

La prueba textual previa, guardada en
`assistant/runtime/local/qwen4-extraction/run-2n286rlr/`, tiene 100 turnos en
82 conversaciones. Se revisaron `summary.json`, `breves.json` y la explicación
de `assistant/evaluation/qwen4-campo.md` del espacio local. Solo cinco respuestas
cumplían directamente el formato. Al retirar un bloque Markdown se obtuvieron
87/100 turnos correctos. Acertó los 16 del piloto y 71 de los 84 nuevos.
Estos últimos incluyen 58/66 primeros turnos y 13/18 continuaciones.
Aceptar también los días en catalán recuperó seis turnos en un análisis posterior.
La mediana de 5,25 s mide el intercambio con el modelo de texto.

En las nueve frases con «Manresa» acertó el papel del lugar, aunque dos fallaron
en otros campos. También acertó las seis aclaraciones de una palabra con pregunta
previa. Sin contexto, interpretó «Manresa» como destino. La ubicación se debe resolver
con el contexto y el catálogo. Las sustituciones de «camagrocs» y el arrastre
de errores a turnos posteriores justifican validar nombres antes de conservarlos.
La batería no mide el acierto de una recomendación ni la calidad de la voz.

## Herramientas nativas de Qwen en el mapa · 28/12/2026

Se ejecutó `.venv/bin/python -B -m assistant.evaluation.map_turns` con
el [evaluador](../../assistant/evaluation/map_turns.py) y el
[intérprete](../../assistant/map/interpret.py). El modelo recibe un resumen
sintético sin fecha, GPS ni respuesta esperada. De 100 turnos en 82 conversaciones,
89 produjeron un plan válido y 78 eligieron la familia de herramienta esperada.
Desglose de aciertos de familia por idioma: 48/59 en castellano, 25/33 en
catalán y 5/8 mixtos. En seis aclaraciones adicionales con un municipio,
resolvió las tres salidas y falló los tres destinos. Para los 106 turnos,
mediana de 3,79 s, máximo de 7,02 s. El evaluador midió máximos de 202 bytes
de contexto con la pregunta y 135 de plan serializado. No incluye el esquema
de herramientas, la instrucción del modelo ni el transporte HTTP.

Este resultado mide qué herramienta escogió el modelo. No mide los argumentos
ni una recomendación real. No es comparable al 87/100 de la extracción textual.

## Sesiones, permisos y MCP · 28–29/12/2026

- En la rama local, el permiso de asistente se edita en **Users**. Se
  comprobaron altas, registros sin campo, edición, inicio de sesión y revocación
  en los cuatro roles. Un usuario con solo ese permiso no puede leer observaciones
  o setales ni enviar consultas del Predictor. En [pruebas de API](../../tests/test_mushroom_prediction_map.py)
  se verificó también la separación en sentido inverso. La autenticación de
  turnos desde HA real y la conexión al Mac siguen pendientes.
- El [doble local del transporte](../../tests/test_map_assistant_mcp.py) pasa
  por el controlador HTTP de Rainmapper con datos sintéticos. Se verificaron
  un único inicio de sesión seguido de tres GET, permiso retirado, revocación
  del dispositivo, bloqueo simultáneo, destino distinto, archivo de sesión
  inseguro, redirección y respuesta excesiva. Una instantánea local de
  observaciones produjo 17 especies y 603 observaciones en 2.057 bytes del
  contrato agregado. El tamaño se midió en la instantánea local.
- En el primer piloto, SDK MCP 2.3.0 por stdio y llama.cpp con dos herramientas
  `rainmapper_permisos` y `rainmapper_observaciones`. `GET /tools` devolvió
  solo esas dos, ambas con `write=false`. El cliente de prueba sin sesión y
  la captura del chat mostraron el rechazo por falta de sesión. El sondeo
  sin credenciales de `GET /api/mushrooms/prediction-map/capabilities` en la
  red privada devolvió 401.
- El 29/12 se comprobó una sesión válida en HA con `GET /auth/session`.
  La cuenta `free` tenía los tres permisos de datos desactivados. En la
  0.2.343, `/capabilities` deniega esa combinación. Se corrigió el MCP para
  leer los permisos directamente de la sesión. La prueba local con el
  controlador real confirma que, al conceder solo observaciones, la misma
  sesión accede a los recuentos sin una nueva contraseña.
- Tras activar **Observation map access** en HA real, se verificaron las dos
  herramientas desde un cliente MCP por stdio en el Mac con la sesión guardada.
  `permisos` confirmó solo observaciones, con predicción e histórico desactivados.
  `observaciones` devolvió 17 especies y 603 observaciones. Esta prueba cubre
  el conector y la API. La prueba posterior de interfaz figura más abajo.
- En Chrome pasaron el flujo de reglas y el recorrido con Qwen, Whisper y
  micrófono sintético, sin trabajos. Al compartir el modelo con el chat, una
  ejecución previa se detuvo al comprobar «Manresa». En la repetición pasó.
  Se ha añadido una comprobación previa del único turno disponible mediante
  [slots de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#get-slots-returns-the-current-slots-processing-state).
  Se observaron 503 ocupado y 200 libre. Es una comprobación previa, no una
  reserva atómica frente a un cliente independiente.
- 44 pruebas Python dirigidas de asistente, autenticación, rutas del mapa y
  traducciones, más 10 de Node en la fase inicial.

## 29/12/2026 · Chat personal de Rainmapper

### Servidor, herramientas y procedencia

- En `127.0.0.1:9931/tools` se registraron siete herramientas de Rainmapper,
  todas con `permissions.write=false`. El [lanzador](../../assistant/map/llama_chat.py)
  conserva una ranura y el MCP por stdio. El [conector](../../assistant/map/rainmapper_read.py)
  consulta exclusivamente la API de Rainmapper del equipo Tailscale vinculado.
  Los dos catálogos del Mac no requieren conexión a HA. No hay conmutación a
  registros de la copia de Docker.
- La cuenta de prueba conservaba solo el permiso de observaciones según
  `/auth/session`. Por el MCP, la consulta global dio 603 registros y 17 especies.
  El detalle de camagrocs devolvió los campos de altitud, hospedadores y bosque.
  No se registraron los valores privados en este informe.
- Se resolvieron los 21 perfiles del catálogo del repositorio y se comprobaron
  Manresa, Berga y Vic en la capa IGN del Mac. La posición municipal es aproximada.
  «Camagrocs» se resuelve como `cantharellus_lutescens` y «rossinyols» como
  `cantharellus_cibarius_sl`. El número de perfiles puede diferir del de especies
  que aparecen en las observaciones o en la publicación del Predictor.

### Pruebas independientes de Qwen4

Desde la raíz, con el modelo libre, ejecutar una prueba cada vez.
Las variantes con `--observations` leen observaciones de la cuenta vinculada.
El resto usa el servidor local y catálogos del Mac.

```bash
mcp/.venv/bin/python -B -m assistant.evaluation.map_chat --plain --extended
mcp/.venv/bin/python -B -m assistant.evaluation.map_chat --observations
node assistant/evaluation/map_chat_browser.mjs --observations
node assistant/evaluation/map_chat_browser.mjs --vision
```

- El [evaluador](../../assistant/evaluation/map_chat.py) toma las definiciones
  reales de `/tools` y llama a `/v1/chat/completions` con temperatura cero,
  selección automática y una petición por turno. El primer ensayo corto
  acertó 3/5. Hubo confusión de especie y una resolución de municipio innecesaria.
  Tras precisar los textos de las herramientas acertó 5/5. El ensayo con
  instrucción ejecutó municipio, perfil y registros, y comprobó la selección
  de meteorología y recomendaciones sin llamar a las API nuevas. El texto de
  sistema usado en ese ensayo fue «Usa Rainmapper para consultar datos. Copia
  literalmente los nombres de especies y municipios en los argumentos, sin
  traducirlos ni cambiar el plural. Responde brevemente en el idioma del usuario,
  con la fuente. No inventes resultados ni deduzcas comestibilidad.»
- El ensayo ampliado **sin esa instrucción** acertó herramienta y argumentos
  principales en 12/12 casos ES y CA. Incluye permisos, histórico meteorológico,
  ficha, mes y año, radio y una petición de todas las especies. Solo ejecutó
  municipio y catálogo. Es un conjunto fijo de casos, sin puntuación general
  de la calidad de las predicciones. No se instaló un mensaje de sistema en Safari.
- En la [interfaz de Llama Chat](../../assistant/evaluation/map_chat_browser.mjs)
  con perfil temporal de Chrome, se comprobó «rainmapper 7/7» y se autorizó
  una llamada de `rainmapper_registros` para camagrocs. La consulta real produjo
  seis registros. Qwen contestó cuatro en noviembre, uno en septiembre y uno en
  octubre, en concordancia con el resultado del conector. No se usó el historial
  del usuario. La comprobación de ranura impide enviar otra pregunta cuando
  el servidor informa de que está ocupado.
- El servidor de texto ocupaba el puerto 9931 cuando se intentó iniciar la
  variante con imágenes. Se cerró ese proceso en reposo y se inició con
  `--vision`. El lanzador ahora avisa si detecta un proceso escuchando.
  `/props` anunció `vision=true`, `video=true`, `audio=false`. Se pegó un PNG
  sintético de 384 × 256 sin texto en Chrome y Qwen reconoció correctamente
  el círculo azul a la izquierda y el cuadrado rojo a la derecha. La prueba
  no evalúa vídeo, Safari, identificación de especies ni comestibilidad.

### Incidencia de conectividad del 29/12/2026

Horas del Mac en CET. Durante la repetición de la consulta de camagrocs con la
visión activa se agotó el tiempo de respuesta. También falló la lectura directa
del conector. Tras precisar el mensaje de desconexión, Qwen indicó que no podía
confirmar el recuento y evitó reutilizar la cifra anterior. Se suspendieron las
consultas de datos de las pruebas a HA real.

- En `docker logs --timestamps --since 6h --tail 12000 rainmapper-worker`, el
  primer `claim_failed` de la muestra fue a las 07:44:26. Hubo 36 eventos
  `heartbeat_failed` o `claim_failed` entre las 11:00 y las 11:14:46, con
  recuperaciones intermedias. Son eventos del worker, no peticiones del chat
  ni 36 caídas independientes.
- La portada externa llegó a devolver HTTP 530 con código 1033. Por LAN se
  establecía la conexión TCP al puerto 8123, pero una lectura de la portada
  agotó siete segundos sin respuesta HTTP. El worker registró
  `heartbeat_restored` a las 11:14:07. A las 11:15:09, `curl` sin credenciales
  obtuvo HTTP 200 en 0,44 s por LAN y 0,39 s por la dirección externa. Esto
  comprueba las portadas en ese instante. No verifica la sesión interactiva
  ni la estabilidad posterior.
- Entre las 11:14:08 y las 12:56:46, con las pruebas del chat contra HA
  pausadas, `docker logs --timestamps` del worker registró 12 esperas agotadas
  (6 `heartbeat_failed` y 6 `claim_failed`). En 11 casos el siguiente
  `heartbeat_restored` llegó 5–6 s después del aviso y en uno, 21 s después.
  El último par fue a las 12:49:56 y las 12:50:01. Son intervalos entre
  mensajes del worker y no permiten medir la disponibilidad de todo HA.
  En la captura posterior del panel, el usuario observó funcionamiento normal
  con memoria al 73,5 %, CPU al 11 % y disco al 49,2 %. La gráfica muestra
  temperatura. La revisión posterior del histórico se recoge a continuación.
- La [batería de selección](../../assistant/evaluation/map_chat.py#L120) sin
  `--observations` solo ejecuta las herramientas locales. La [lectura de
  registros](../../assistant/map/queries.py#L69) pide especies y puntos,
  con un tercer GET opcional de detalle. El [conector](../../assistant/map/rainmapper_read.py#L99)
  serializa el acceso a la sesión y limita cada llamada a tres GET sin
  reintentos. La [autenticación](../../rainmapper-app/app/web_server.py#L20978)
  actualiza la última conexión del dispositivo. Una consulta puede consumir
  recursos incluso en modo de lectura.

#### Diagnóstico posterior desde el Mac

Se autorizó a Codex por OAuth en la ruta principal `/api/mcp` de HA.
Esta conexión es independiente del MCP de Rainmapper para Qwen. En
`mcpServerStatus/list` las 31 herramientas ofrecidas tenían `readOnlyHint=true`.
Se limitó el servidor `homeassistant` en la configuración de usuario de Codex
mediante `enabled_tools`. Se verificó con `codex mcp get homeassistant --json`
y en una sesión nueva que solo quedaban las seis lecturas siguientes.

- `history__search_statistics` y `history__get_history`
- `hassio__get_apps` y `hassio__get_logs`
- `system_health__get_system_info` y `system_log__get_entries`

La selección restringe herramientas, no las entidades o las líneas que
cada una puede leer. Limitar los intervalos y las fuentes de registro y
evitar publicar detalles privados. Las URL individuales de la
[integración MCP de Home Assistant](https://www.home-assistant.io/integrations/mcp_server/#configuration-options)
ignoran el ajuste de solo lectura de la URL principal.

Estadísticas de cinco minutos del 29/12/2026 en hora local. Se usaron
`sensor.memory_use_percent`, `sensor.system_monitor_memory_free` y
`sensor.processor_use`. Los extremos de una fila pueden corresponder a
instantes distintos.

| Inicio | Memoria media | Máxima | Mínimo libre | CPU media | Máxima |
|---|---:|---:|---:|---:|---:|
| 10:55 | 72,8 % | 73,5 % | 1.002,8 MiB | 6,3 % | 8 % |
| 11:00 | 81,1 % | 83,6 % | 622,5 MiB | 25,7 % | 57 % |
| 11:05 | 82,3 % | 83,7 % | 616,3 MiB | 41,1 % | 78 % |
| 11:10 | 79,8 % | 82,7 % | 653,9 MiB | 36,0 % | 61 % |
| 11:15 | 72,6 % | 75,8 % | 916,6 MiB | 34,5 % | 45 % |
| 11:25 | 69,1 % | 70,1 % | 1.130,6 MiB | 7,1 % | 10 % |
| 13:05 | 72,9 % | 73,8 % | 993,4 MiB | 9,4 % | 21 % |

Entre las 10:55 y las 11:25, `sensor.disk_use_percent` se mantuvo al 49,3 %
y `sensor.system_monitor_disk_free` registró un mínimo de 56,7 GiB. La
ocupación de disco no mide la latencia de lectura o escritura.

En `hassio__get_logs` se observaron los siguientes eventos.

- Rainmapper inició `all` por calendario a las 11:00:12 y `update` a las
  11:00:17. El host registró 13 avisos de presión de memoria entre las
  11:02:04 y las 11:13:06. Entre las 10:59 y las 11:20, los filtros
  `oom`, `out of memory` e `I/O error` no devolvieron entradas del host.
- A las 11:05:20 el Supervisor registró una falta de respuesta de Core.
  De 11:06:17 a 11:08:02 inició reinicios de Cloudflared, Samba, Node-RED,
  Tailscale, Mosquitto y Zigbee2MQTT. Cuatro salidas con código 137
  posteriores a las órdenes de parada no demuestran por sí solas un cierre
  por falta de memoria.
- `update` terminó con código 2 a las 11:14:12. La fase `maps` terminó con
  código 0 a las 11:19:08 y la acción completa con 2 a las 11:20:06.
  El [código del repositorio](../../rainmapper_core/rainmapper.py#L799)
  clasifica el 2 como una actualización con alguna fuente degradada.
  El resumen no identifica la fuente.
- Como comparación, la actualización de las 05:00 coincidió con avisos de
  presión de memoria y un máximo horario del 84,4 %. En la ventana de
  08:00 a 08:15 no hubo esos avisos. Ambas fases `update` acabaron con 0.

En la revisión, `hassio__get_apps` mostró Rainmapper 0.2.343 y los seis
servicios afectados iniciados, y Glances detenido. La búsqueda de estadísticas
no devolvió series para Glances ni Rainmapper. No se arrancó ningún servicio.
#### Comparación con los diagnósticos internos de Rainmapper

Se leyó una vez el [ZIP de diagnóstico](../runtime-diagnostics.md#uso-sin-vigilancia-manual)
de la versión 0.2.343 por Tailscale, exportado a las 12:13:25 UTC
(2.216.766 bytes). El ZIP y sus registros no se incluyen en el repositorio.
No se ejecutó otra actualización. En `runtime_summary.jsonl` se seleccionaron
las 156 acciones anteriores de la misma versión con `action=all` y
`source=schedule`, entre el 9 y el 29 de diciembre. Se enlazó cada hijo
`runner_update` con su padre por `parent_operation_id`.

| Duración | Mediana anterior | 29/12 a las 11:00 |
|---|---:|---:|
| Acción completa | 9 min 31 s | 19 min 54 s |
| Proceso hijo de actualización | 3 min 47 s | 13 min 44 s |
| AEMET | 55 s | 1 min 13 s |
| Meteoclimatic | 54 s | 1 min 20 s |
| Meteocat | 35 s | 2 min 18 s |
| Wunderground | 1 min 03 s | 8 min 47 s |

Las medianas de fases no se suman. El paso `update` medido por el padre,
incluidos arranque y cierre, duró 835 s. El archivo posterior tardó 239 s y
los mapas 56 s, frente a medianas de 252 y 55 s en las ocho ejecuciones
anteriores con detalle de pasos. Wunderground aportó unos 465 s adicionales
respecto a su mediana. Dentro de sus 500 s de recogida se solaparon 176 s
de la fase `api_key`. `last_run.log` registró fallos temporales de resolución
de nombres en Meteocat y el resumen confirmó que se reutilizaron sus datos
anteriores. Las otras tres fuentes acabaron con estado `OK`.

El [muestreo interno](../../rainmapper_core/runtime_diagnostics.py#L271)
permite distinguir memoria del host y del contenedor. Al inicio quedaban
1.028 MiB disponibles en la Raspberry, el mínimo registrado fue 532 MiB y
a los diez minutos del final había 1.195 MiB. El contenedor pasó de 532 MiB
a un máximo muestreado de 1.068 MiB y a 667 MiB tras esos diez minutos.
La mediana previa del máximo fue 1.023 MiB. No hubo incremento de los
contadores de OOM del contenedor. Hay huecos de hasta 85 s en los latidos
del proceso de actualización, por lo que faltan muestras durante el bloqueo.

Como aproximación al reposo, entre el 22 y el 29 de diciembre a las 13:00
se recibieron 166 horas de estadísticas de HA. Se seleccionaron las 95 horas
con CPU media inferior al 10 % y comienzo a las 03, 04, 06, 07, 09, 10, 12,
13, 15, 16, 18, 19, 21 o 22 h para evitar las actualizaciones habituales.
La mediana de la memoria media horaria fue 69,5 % y 9 de esas 95 horas
alcanzaron el 73 %. Una captura puntual no equivale a una media horaria.
En las muestras `recovery_600s`, el disponible mediano del host bajó de
1.478 MiB del 9 al 15 de diciembre a 1.198 MiB del 23 al 29. En los mismos
grupos el uso mediano del contenedor pasó de 726 a 674 MiB. Estos datos
justifican revisar el conjunto de servicios antes de atribuir la subida a
Rainmapper. El host no registró avisos de presión de memoria de 11:30 a 13:10.

No se conoce el consumo de los demás procesos durante el incidente ni el
volumen total de peticiones. La coincidencia temporal no demuestra qué
inició la presión de memoria o los fallos de red. Las pruebas de las dos API
nuevas se ejecutaron en los contenedores aislados descritos a continuación.

### Conexión del MCP de HA desde Llama Chat

El 29/12/2026, la petición previa `OPTIONS` a `/api/mcp` con origen
`http://127.0.0.1:9931` devolvió 403 por origen no permitido. Se comprobó
el proxy de llama.cpp b13368-7b923e60a primero con un proceso temporal sin
modelo y después en el [lanzador del Mac](../../assistant/map/llama_chat.py)
con `--vision --ui-mcp-proxy`. Se conservó `--offline`. El proxy se limitó
a destinos públicos. No se modificó la configuración de HA.

- Tras el reinicio en reposo, `/health` devolvió `ok`, `/props` indicó
  `modalities.vision=true` y `cors_proxy_enabled=true`. En `/tools` seguían
  las siete herramientas de Rainmapper con `permissions.write=false`.
- Por el proxy, `initialize` sin credenciales recibió el desafío HTTP 401
  con `WWW-Authenticate`. Se leyó el documento de recurso protegido y el
  servidor de autorización respondió 200 con PKCE S256. No anunció una
  ruta de registro dinámico. El [cliente de esta versión](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/ui/apps/chat/src/lib/extensions/mcp/oauth/flow.svelte.ts#L274-L304)
  permite introducir el identificador de cliente si falla ese registro.
- El usuario completó la autorización en Safari. Su captura de **MCP Servers**
  muestra HA por HTTP con **Signed in**, **Connected**, 31 herramientas y un
  prompt. Rainmapper aparece conectado por stdio con siete herramientas.
  La captura confirma el descubrimiento de herramientas. Falta verificar
  una lectura de HA solicitada a Qwen desde el chat.
- Se comparó el comando del proceso activo (`ps`) con el del lanzador con
  visión. La única opción añadida fue `--ui-mcp-proxy`. La conexión de HA se
  configuró en Llama Chat y Rainmapper sigue en `--mcp-servers-json`.
- Pasaron 23 pruebas de `tests.test_map_assistant_read` y
  `tests.test_map_assistant_mcp`, incluida la activación opcional del proxy.

#### Latencia de una pregunta sobre HA en Llama Chat

El 29/12/2026 se observaron los contadores de `/slots` y los tiempos de
`llama-server` b13368-7b923e60a durante dos envíos del usuario. La pregunta
pedía el uso de memoria y los complementos activos de HA.

- En el hilo anterior, el primer turno tras el reinicio partió con cero
  tokens en caché. Procesó 4.096 en 56,38 s (7 %) y 10.286 en 158,21 s
  (18 %). Se canceló antes de generar la respuesta. Los porcentajes
  redondeados apuntan a unos 57.000 tokens de entrada. No se midió el
  desglose por historial, imágenes o definiciones de herramientas.
- En el chat nuevo, con una captura adjunta, se reutilizaron 8.238 tokens.
  Los cuatro tokens que mostró la interfaz al principio eran parciales.
  En la primera inferencia se evaluaron 2.137 tokens nuevos en 57,97 s
  y se generaron 131 en 8,12 s. Los 66,09 s corresponden solo a esa
  inferencia. Tras las peticiones por el proxy se reutilizaron 10.505 tokens
  y se tardó 93,20 s en procesar 4.077 nuevos. La primera actualización
  de progreso de ese paso tardó 45,77 s en llegar.
- Desde el inicio de la primera inferencia del chat nuevo hasta el fin de
  la quinta transcurrieron 372,53 s. El servidor dedicó 230,93 s a procesar
  entradas y 125,76 s a generar. Quedaron unos 16 s entre inferencias,
  incluidas las llamadas por el proxy al MCP de HA. Estos intervalos no
  miden por separado el tiempo de HA ni confirman el contenido de cada
  resultado.

Para comprobar la latencia de una consulta de datos, usar un chat nuevo,
solo texto y las herramientas necesarias. Distinguir la preparación de la
entrada, la generación y los turnos posteriores. El [servidor de esta versión](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/tools/server/README.md)
puede reutilizar el comienzo común de dos peticiones. El tiempo estimado
al inicio de un bloque de imagen puede variar al terminar de procesarlo.

#### Texto de planificación visible en Llama Chat

En la captura del usuario aparecía texto de planificación en inglés seguido
de la respuesta en español dentro del mismo mensaje. En el Mac, `ps` mostró
`--reasoning off` y `/slots` indicó `reasoning_format=auto` para la última
inferencia. El primer ajuste controla la plantilla y el segundo cómo se
separa el razonamiento en la respuesta.

Con `/apply-template` y un resultado ficticio de herramienta, **Default** y
**Off** produjeron la misma entrada, con esfuerzo `off` y el bloque
`<think></think>` ya cerrado. **Low** dejó abierto el bloque. Se usaron las
[opciones que envía Llama Chat](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/ui/apps/chat/src/lib/stores/chat/index.svelte.ts#L450-L472).
La prueba no ejecutó el modelo. Sin la respuesta original de la API no se
puede distinguir con certeza si ese texto llegó como contenido normal o
si falló la separación. La opción **Disable reasoning content parsing**
debe quedar desmarcada si se desea que el servidor separe el razonamiento
que reconoce.

#### Memoria del Mac durante la consulta

- En la captura del Monitor de Actividad, con 32 GB físicos, la presión
  aparecía en amarillo. `sysctl vm.swapusage` pasó de 3.596,75 a 3.899,44 MiB
  entre las 13:53:48 y las 13:56:00. En `vm_stat` aumentó el contador de
  salidas en 19.372 páginas de 16 KiB. Hasta las 13:58:39 se mantuvieron
  estables tanto las salidas como la ocupación de intercambio. Esto indica
  un incremento puntual y no determina qué proceso lo causó.
- La máquina virtual de Docker figuraba con 7,90 GB en la captura.
  `docker stats --no-stream` mostró un único contenedor activo, el worker,
  con 1,775 GiB. La [CLI de Docker](https://docs.docker.com/reference/cli/docker/container/stats/)
  descuenta la caché inactiva del contenedor. Dentro de la máquina virtual,
  [`/proc/meminfo`](https://www.kernel.org/doc/html/latest/filesystems/proc.html)
  indicó 4,09 GiB en `Cached` y 8,31 GiB en `MemAvailable`. Son cifras
  del sistema invitado. La cantidad que macOS recuperaría no se midió.
  Se mantuvieron el worker y la configuración de Docker.

#### Consultas de HA y desconexión del 29/12 por la tarde

El proxy de Llama Chat registró peticiones al MCP de HA. En la respuesta
compartida por el usuario, Qwen enumeró 14 complementos en marcha y 9
detenidos, aunque escribió 15 y 8 en los encabezados. A las 14:24, la lectura
independiente de Codex con `hassio__get_apps` devolvió 14 en marcha, 9
detenidos y 2 con error. Glances estaba parado. `history__get_history`
devolvió para las 14:15–14:20 una media de uso del 79,7 % y 767 MiB libres
de media. No se verificaron los argumentos de las llamadas de Qwen.

El primer aviso del Supervisor por falta de respuesta de Core llegó a las
14:07:07. Durante los mapas, el worker registró un fallo a las 14:24:23.
Las dos lecturas de Codex a partir de las 14:24:29 y el último turno de
Qwen coinciden con parte de la incidencia. No se midió su contribución.
Al cancelar el usuario la pregunta, el servidor local quedó inactivo y los
cortes continuaron de forma intermitente. El [plan de diagnóstico](../plan-diagnostico-rpi4.md)
compara ambas fases con los runs anteriores y define las comprobaciones pendientes.

### API de solo lectura en imagen HA local

El [ensayo del 30/12/2026](api-local.md) usa el calendario del servidor y el
registro instalado. La reproducción de noviembre documentada a continuación
corresponde a una versión anterior de la prueba.

```bash
docker build -f rainmapper-app/Dockerfile -t rainmapperha:map-read-check .
.venv/bin/python -B -m assistant.evaluation.map_ha_local
.venv/bin/python -B -m unittest tests.test_map_assistant_read tests.test_map_assistant_mcp
node --test tests/map_assistant.test.mjs
bash scripts/smoke-test.sh
```

- [Prueba de imagen](../../assistant/evaluation/map_ha_local.py) con dos
  contenedores efímeros consecutivos, `--network none`, sistema de archivos
  de solo lectura, credenciales sintéticas en memoria temporal y servidor
  HTTP interno. Las huellas de seis archivos de la imagen coincidieron con el
  árbol de trabajo. Se comprobaron 401, 403, 200 y revocación en la sesión
  existente. No se instanció el intermediario de trabajos del mapa.
- La copia de observaciones dio 2.057 bytes agregados, hasta 7.902 bytes para
  una página de 118 puntos y hasta 769 bytes de detalle en la muestra medida.
  El visor de áreas y setales contenía 199 elementos en 424.999 bytes. El
  contrato del chat evita enviar geometrías y el mapa meteorológico completo.
- Meteorología de Manresa, 7 días hasta el 08/12/2026, cuatro estaciones con
  datos completos y 1.225 bytes por HTTP. Con el calendario actual de la prueba,
  la copia devolvió `sin_datos` para el periodo reciente. No equivalía a 0 mm.
- El artefacto local cubría del 07 al 13/11/2026. La consulta actual dio
  `caducado`. En la reproducción interna del día 08, la política de la copia
  difería de la publicación y el servidor respondió 503. Para el segundo
  contenedor, se verificó la huella del registro sellado y se montó **solo
  en esa prueba** en lugar del registro posterior. No se modificaron los
  archivos del Mac, el reloj del sistema ni las comprobaciones del lector.
- La entrada de un día contenía 141 pares y diez especies. En la medición
  previa el máximo fue 894.650 bytes comprimidos y 4.151.204 descomprimidos.
  Para Manresa, todas las especies, 80 km y el 08/11, se obtuvieron 57 pares
  clasificados, 40 favorables y 26 abstenciones, con cobertura parcial. El
  resumen HTTP ocupó 1.539 bytes. El conjunto científico de entrada coincidió
  con `lookup_active_artifact`. Los camagrocs no tenían modelo en **esa copia**.
  Estos resultados no describen la cobertura actual de la Raspberry.
- 60 pruebas Python dirigidas y 10 de Node correctas. El smoke general necesitó
  acceso a procesos secundarios y puertos de bucle local. Pasó con 2.232
  pruebas Python, 55 omitidas, antes de las dos pruebas específicas del
  lanzador y del diagnóstico de desconexión del Mac.
  Para autorizar una versión hay que revisar el estado que se vaya a publicar,
  seguir el [flujo de release](../release-flow.md) y obtener aceptación expresa.

## Integración con HA 0.2.346 en el Mac · 30/12/2026

Se incorporó `inicial` hasta `b2603463` al prototipo guardado en `421d8567`.
El smoke pasó con 2.257 pruebas Python, 55 omitidas. Las diez pruebas de
`node --test tests/map_assistant.test.mjs` pasaron. Se comprobó también que
el permiso exclusivo de asistente deja al worker del mapa en reposo.

- En Chrome, el recorrido del asistente pasó con Whisper y también con
  Whisper y Qwen4, sin crear trabajos. Se usaron el audio sintético y las
  zonas ficticias del [prototipo](prototype.md). Dos intentos con Qwen
  fallaron en la primera pregunta. Se observó el servidor ocupado en una
  comprobación independiente. El recorrido completo pasó tras repetir el
  primer turno con la caché caliente. Queda por medir el arranque en frío.
- El visor ordinario agotó el tiempo de una prueba y en otra midió el lienzo
  antes de que terminase el ajuste de tamaño. Después del smoke se sustituyó
  la pausa fija de 150 ms en el test móvil por una espera de alineación
  con el mismo margen de un píxel. Pasó el recorrido completo en Chrome
  con 69 consultas de demostración y 16 de histórico.
- Se reconstruyó la imagen en local y se probó en un contenedor efímero sin
  red externa y con montajes de solo lectura. Se adaptaron solo en memoria
  las fechas y la reproducción de `assistant/evaluation/map_ha_local.py`
  a la revisión local 1008, del 29/12 al 04/01. Coincidieron los seis archivos
  verificados. Pasaron los controles de acceso, revocación, caducidad fuera de
  cobertura y comparación con el Predictor del 30/12 sin iniciar el gestor
  de consultas. Esa versión de la prueba se destinaba al histórico de noviembre.

Estas pruebas preceden al cambio de Docker Desktop del Mac de 11.008 a
5.120 MiB. Tras reiniciar, HA local respondió con HTTP 200 y el worker
1.1.10 volvió a estar disponible con las mismas dos URL. Queda validar
el consumo en los trabajos habituales con el nuevo límite.

## Interpretación de búsquedas y aclaraciones · 30/12/2026

**Qwen propone búsquedas útiles, pero todavía puede cambiar el sentido del
lugar sin avisar.** En el caso 020, «Com està la previsió de rovellons a Vic
dissabte?», trató Vic como salida. Al reproducir el plan con el
[visor de prueba](../../rainmapper_core/viewers/prediction-map/assistant-qwen.js),
aparecieron dos alternativas ficticias con un radio de 30 km. El caso 069,
una pregunta sobre dónde comprar rovellons, también generó dos alternativas.

### Resultados del Mac

Se repitieron los [100 turnos](../../assistant/evaluation/qwen4_cases.py)
y las [seis aclaraciones](../../assistant/evaluation/qwen4_short.py) con
el [intérprete de la rama](../../assistant/map/interpret.py) en `9ed48a59`.
Qwen4 35B-A3B GSQ-RCO Q3_K, 65.536 tokens, sin adaptadores, temperatura 0.
Solo texto sintético. No se consultaron HA, el GPS ni el Predictor.

| Comprobación | Resultado |
|---|---:|
| Herramienta esperada antes de validar | 90/100 |
| Plan aceptado por el intérprete, aunque la acción fuese incorrecta | 89/100 |
| Acción esperada después de validar | 76/100 |
| Acción por idioma tras validar | ES 47/59 · CA 24/33 · mixto 5/8 |
| Acción en continuaciones | 14/18 |
| Primera búsqueda con acción y todos los filtros correctos | 45/66 |
| Búsqueda completa por idioma | ES 28/39 · CA 14/23 · mixto 3/4 |

El validador rechazó seis planes con textos que no coincidían literalmente,
tres radios y dos peticiones con varias especies. Convirtió tres acciones en
aclaraciones por negación. Entre los rechazos había casos recuperables como
«finde» convertido en «fin de semana», el apóstrofo de «Seu d’Urgell» y
«800 m». Este último también queda por debajo del mínimo de 1 km del visor.

| Filtro solicitado en una primera búsqueda | Aciertos |
|---|---:|
| Salida o centro | 26/35 |
| Destinos | 11/20 |
| Especies | 34/41 |
| Día | 44/51 |
| Radio | 10/13 |

El [evaluador](../../assistant/evaluation/map_turns.py) ahora imprime
`first_searches`. Para repetirlo, ejecutar
`.venv/bin/python -B -m assistant.evaluation.map_turns` con Qwen activo.
La [comparación](../../assistant/evaluation/map_fields.py) normaliza nombres,
fechas y genéricos. Un filtro añadido también invalida el turno completo.
Cada denominador incluye los rechazos. Ocho búsquedas requieren listas de
zonas o especies que la herramienta actual solo recibe como un texto por campo.
Se mantuvieron en la nota. Las 18 continuaciones se puntúan solo por acción
porque devuelven cambios y sus etiquetas describen el estado acumulado.

En una reproducción local de las 45 búsquedas bien interpretadas con
`resolve`, estado inicial y fecha 30/12/2026, siete generaron zonas ficticias,
cinco pidieron origen y tres requerían ubicación. Las otras 30 se detuvieron
por destino (10), especie (9), municipio (7) o fecha (4). El visor aún no
genera la fase `area` y rechaza `destino`. La prueba separa las limitaciones
del prototipo de los errores de interpretación. No mide la calidad de las predicciones.

### Respuestas breves y ambigüedad

En las seis aclaraciones originales se repitió el resultado del 28/12,
tres salidas correctas y ningún destino correcto. Se añadieron tres pares
con Berga, Girona y Sant Cugat del Vallès. Se comparó la misma entrada con
y sin una instrucción adicional en memoria. Para un municipio aislado,
«¿Desde dónde sales?» exige solo `salida`, «¿En qué zona buscas?» solo
`destino` y un turno nuevo exige aclarar la ambigüedad.

| Contexto sintético | Original | Con instrucción |
|---|---:|---:|
| Se pregunta por la salida | 6/6 | 6/6 |
| Se pregunta por el destino | 0/6 | 6/6 |
| «Manresa» sin pregunta previa, fuera de la nota | Supuso salida | Turno incompleto |

La instrucción solo se probó en esos 13 casos y no se incorporó al mapa.
Conviene que Rainmapper guarde qué preguntó, resuelva el municipio contra
el catálogo y pida aclaración cuando falte el contexto. Después hay que
repetir las frases completas, incluida la de Vic, y comprobar qué ve el usuario.

### Tiempos y reanudación

Se conservaron los primeros 53 resultados y se retomó desde el 54 tras
reiniciar VS Code. El servidor local volvió a arrancar con el lanzador Python
en modo texto. El primer turno independiente «Acerca el mapa» tardó 16,14 s
con cero tokens en caché, de los que 14,73 s correspondieron a procesar la
entrada. Es una sola observación. En las 106 llamadas completas la mediana
fue 4,05 s, el percentil 95 fue 6,27 s y el máximo 8,52 s. Se usaron los
tiempos individuales de las llamadas al intérprete, excluyendo el intento
interrumpido, la pausa, la comprobación previa de disponibilidad y las
reproducciones locales. El 28/12 la mediana fue 3,79 s. Las condiciones
de caché y carga no se controlaron para aislar el efecto del límite de Docker.

Evidencia local fuera de Git en `local/evidence/qwen-map-20261230-mw6kce46/`.
`calls.jsonl` contiene las llamadas, `metrics.json` las métricas corregidas
por la pausa, `audit.json` la reproducción y `roles.jsonl` la comparación.

## Elección de herramientas y copia de especies · 30/12/2026

En las [pruebas locales de conversación](mcp-dialogues.md) se compararon
cuatro catálogos con los mismos once turnos y respuestas simuladas.
El original acertó las llamadas en 11/11. El ensayo con la pista final
intercambiada acertó ambas elecciones. Se conserva el [texto de cada
herramienta junto a su variante larga](mcp-tools.md).

## Reutilización y compatibilidad por comprobar

- El cliente experimental `assistant/rag/llama_cpp.py` consulta llama.cpp por
  loopback. `assistant/rag/replay.py` es un ejemplo de lectura histórica.
  Los pilotos se conservan en `feature/map-assistant`. Los datos de ejecución
  permanecen fuera del repositorio.
- `git show feature/local-llm:mcp/README.md`, líneas 53–65, describe las
  herramientas de resolución y consulta. `mcp/docs/composable-queries.md`
  en esa rama distingue búsquedas geográficas, paginación y predicciones que
  pueden ejecutar trabajo. No se da por verificada su compatibilidad actual.
- `git show feature/local-llm:mcp/examples/device-location.mjs`, líneas 57–102,
  contiene el ejemplo de ubicación del dispositivo. El usuario controla la lectura.
- El manifiesto de esa rama indica HA 0.2.338 y el de la base revisada indica
  0.2.343. El visor y el servidor han cambiado. Reconciliar contratos antes de
  conectar componentes, preservando la [separación de ramas](../repository-branches.md).
- Comprobar en móvil la [ubicación aproximada o precisa de Android](https://developer.android.com/develop/sensors-and-location/location/permissions),
  el permiso de micrófono en la vista integrada y las voces locales disponibles.
  Para transcripción en el Mac, [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
  se probó con ocho frases sintéticas. El [vocabulario de idiomas de Whisper](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py)
  incluye castellano y catalán. La calidad con topónimos y nombres de setas
  debe medirse con ejemplos del proyecto.
