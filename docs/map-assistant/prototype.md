# Prueba del asistente en el mapa

[Inicio](README.md) · [Diseño](design.md) · [Pruebas pendientes](tasks.md)

**31/12/2026 · Rama `feature/map-assistant` · Solo desarrollo local**

El mapa de lluvias del Mac puede usar Qwen4 para elegir herramientas y Whisper
para transcribir. La demo de navegación conserva dos zonas ficticias para
probar el diálogo. Los destinos autorizados se prueban por separado.
El [MCP de Llama Chat](mcp.md) es independiente de esta prueba.

## Destinos del mapa

En castellano, desde el estado inicial del panel, el visor reconoce órdenes
concretas. Tras dictar, revisa el texto y pulsa enviar.

| Petición | Resultado |
|---|---|
| «Muéstrame Alinyà» | Punto de referencia del área guardada. Un nombre ambiguo requiere aclaración. |
| «Muéstrame Sant Iscle de Vallalta» | Si no hay área ni microárea guardada con ese nombre, busca el municipio exacto en el IGN. El punto es el centro aproximado de su envolvente y puede quedar fuera del casco urbano. |
| «Muéstrame la última observación de níscalos» | Ficha con la posición registrada y su incertidumbre. Puede ser una ausencia. |
| «Muéstrame las zonas favorables del Predictor para rovellones a 30 km de Berga» | Hasta cinco resultados favorables del día. Admite «mañana». |
| «Muéstrame la segunda» | Abre la referencia numerada de la lista actual. |
| «Muéstrame las zonas compatibles para camagrocs» | Microáreas con hábitat compatible. No acredita fructificación. |

«Muéstrame la última» recupera los filtros de registros. «Muéstrame las
alternativas» recupera los de hábitat. «¿Otra hipótesis?» pide a Qwen una
explicación posible y una medición para contrastarla. Esa idea por sí sola
no genera ubicaciones.

Las rutas `read/map-{site,records,forecast,conditions}` usan la sesión del visor.
Se requiere acceso al asistente y a observaciones, además de Predictor para
pronósticos o histórico para condiciones. En móviles, la capa de observaciones
debe estar habilitada. El visor local de HA exige el modo de demostración.
El ensayo de Chrome usa destinos simulados. La vista previa anónima del Mac
no sirve datos privados. La cuenta temporal del ensayo conversacional queda
pendiente de sustituir por autorización por sesión en T05 y T05a.

El Predictor selecciona un área por identificador. Se usa su referencia
interior o, si cae fuera o en un hueco, un punto interior comprobado. El filtro
de radio conserva el centroide usado por el Predictor, que puede diferir del
marcador. Una microárea tiene su propia referencia. No se asigna la predicción
del área a una microárea concreta. El enlace a Google Maps comunica el destino
al pulsarlo. No se ha comprobado el acceso por carretera.

## Lecturas de campo en Chrome

El 31/12/2026 se añadió un ensayo automatizado en castellano con
`--assistant --qwen --field-copy`. [Comandos y resultados](lecciones-aprendidas.md#datos-e-interpretación-en-el-visor).
Solo está habilitado en el navegador de prueba con clave efímera. Se rechaza
en la vista previa interactiva. Usa una cuenta ficticia en la copia del Mac
y una lectura por pregunta, sin enviar trabajos al Predictor.

Al abrir el panel se solicita la preparación del prefijo de Qwen. La prueba
espera a que termine antes de medir. En preguntas de campo se prepara el
servidor de prueba mientras Qwen elige la herramienta. El servidor comprueba
los permisos al leer los datos. El visor presenta primero la evidencia y luego,
si pasa los controles, la interpretación. Reiniciar borra ambas. Los casos
cubren una última observación, fechas sin especie y compatibilidad de hábitat
con y sin especie. Las zonas de navegación siguen simuladas.

Tras una lectura de condiciones, probar «¿Y en los últimos 7 días?» y
«¿Y las heladas?». Se mantienen especie, municipio, radio y periodo en memoria
del panel. También se puede acotar el radio con «¿Y a 20 km?» si hay municipio.
Cada pregunta vuelve a pasar por Qwen y por una lectura con permisos. Reiniciar,
cerrar el panel o cambiar de idioma borra los filtros. El alcance se limita a
[formas concretas de repreguntar](../../rainmapper_core/viewers/prediction-map/assistant-qwen.js).
No se envía al modelo el historial de respuestas.

## Recorrido corto

1. Abre el [mapa de prueba en el Mac](http://127.0.0.1:8127/protected/maplibre/index.html?assistant=demo)
   con la vista previa activa. Pulsa **Asistente** y elige ES o CA.
2. Pulsa el ejemplo, escribe o toca el micrófono. Prueba «¿Dónde buscarías
   camagrocs mañana a menos de 30 km?». Para terminar antes de 12 segundos,
   vuelve a tocar el botón. Revisa la transcripción y pulsa la flecha.
3. Responde «Manresa» o usa **Marcar punto**. Si prefieres **Mi ubicación**,
   revisa la hora y la precisión y confirma el punto. Si la lectura es antigua
   o carece de precisión, vuelve a pulsar **Mi ubicación** para actualizarla.
   También puedes revisar las coordenadas y elegir **Usar como punto fijo**.
   Esa opción requiere pulsar el botón y nunca identifica tu ubicación actual.
4. Di «Mejor el domingo a 20 kilómetros». Pulsa **Ver ambas**, luego pide
   «Muéstrame la segunda» y «Vuelve». Con Qwen prueba también «La que me
   quede más cerca, porfa» o «Enséñame la que me pilla más lejos».
   La flecha hacia abajo pliega el panel y conserva las marcas.
   La cruz del encabezado limpia la conversación.
5. Pulsa **Escuchar** o activa **Leer tras dictar**. Solo se ofrecen voces
   declaradas locales por el navegador. Si faltan, se conserva la respuesta
   escrita. Para probar en catalán usa «Camagrocs demà a trenta quilòmetres»,
   «Sortim de Vic», «Millor diumenge a vint quilòmetres» y «Ensenya'm la segona».

El ejemplo admite Manresa, Vic, Berga, Girona y Barcelona como referencias
municipales del IGN, y camagrocs, rovellons y ceps. Admite radios numéricos de
1 a 100 km. Las marcas 1 y 2 se sitúan al 40 % y al 75 % del radio. El
[simulador sin Qwen](../../rainmapper_core/viewers/prediction-map/assistant-demo.js)
usa reglas de ejemplo. Comprueba los filtros visibles al corregir una
pregunta. Quedan pendientes las ambigüedades, separar origen y destino, y
resolver otros lugares y especies con catálogos autorizados.

## Arranque en el Mac

Desde la raíz, con Node, el entorno Python del proyecto y las copias locales de
MapLibre GL JS y CSS 4.7.1. La máquina de prueba usa estas rutas ignoradas por Git.
En otro equipo adapta `MAPLIBRE` y comprueba los datos locales de lluvia.

```bash
MAPLIBRE=local/evidence/2026-09-27-observation-checks/observation-popup-layout
node tests/prediction_map_browser_check.mjs "$MAPLIBRE/maplibre.js" "$MAPLIBRE/maplibre.css" \
  --preview --assistant --whisper --qwen --port 8127
```

Con la dirección anterior ya activa no hace falta iniciar otra instancia.
Para salir, pulsa Ctrl+C en la terminal que ejecutó la orden. El servidor de
pruebas escucha en `127.0.0.1` y usa una sesión ficticia. La lluvia de
`docker-data/PublicData` se lee en local. El fondo cartográfico mantiene los
proveedores del visor y puede solicitar teselas según la vista. No expongas
este servidor a la red ni lo uses con credenciales de HA.

Con `--qwen` debe estar activo llama.cpp en `127.0.0.1:9931` con el Qwen4
previsto y sin adaptadores. Comprueba el indicador **Qwen4** y la etiqueta
**Simulación**. La [vista previa](../../tests/prediction_map_browser_check.mjs)
recibe el turno en `/assistant-preview/interpret` sin credenciales. Envía al
[intérprete](../../assistant/map/interpret.py) hasta 2.048 bytes de entrada
con texto y estado mínimo. Acepta una petición de texto o dictado a la vez.
Si el modelo falla, mantiene el estado. Omitir `--qwen` selecciona las reglas
desde el arranque. No hay cambio automático de motor.

Sin `--whisper`, el [cliente de voz](../../rainmapper_core/viewers/prediction-map/assistant-voice.js)
solo intenta reconocer voz cuando el navegador confirma que tiene el idioma
disponible [en el dispositivo](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/processLocally).
Si falta, permite escribir. El modo con Whisper requiere el entorno local
independiente y el modelo multilingüe [Whisper Small](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-small.bin).
En un Mac nuevo, instala [pywhispercpp](https://github.com/absadiki/pywhispercpp)
en el entorno indicado y verifica el archivo antes de usarlo.

```bash
VOICE=local/runtime/map-assistant
.venv/bin/python -m venv "$VOICE/venv"
"$VOICE/venv/bin/python" -m pip install pywhispercpp==1.5.3
curl -fL https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin -o "$VOICE/ggml-small.bin"
shasum -a 256 "$VOICE/ggml-small.bin"
```

SHA-256 del archivo verificado, de 487.601.967 bytes,
`1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b`.

## Límites y privacidad

- El [visor](../../rainmapper_core/viewers/prediction-map/assistant.js) solo
  pide una ubicación al tocar el botón. Muestra hora y precisión, avisa si supera
  100 m y caduca a los dos minutos desde la lectura del dispositivo. Renovar
  el permiso no cambia la fecha de captura. Una lectura sin coordenadas o
  sin fecha válida se indica como no disponible. Las respuestas y los plazos
  de una petición cancelada se descartan. Los datos del diálogo están en memoria. Al
  cambiar de sesión se eliminan el panel, las marcas y las operaciones pendientes.
- El audio del modo Mac se procesa en memoria. La [vista previa](../../tests/prediction_map_browser_check.mjs)
  exige el mismo origen, un idioma permitido y PCM mono a 16 kHz, 16 bits,
  entre 8.000 y 384.000 bytes. Admite una transcripción simultánea. El
  [lector Python](../../assistant/map/transcribe.py) usa cuatro hilos de CPU y
  un vocabulario fijo, sin contexto entre turnos. El proceso se descarga tras
  60 segundos de inactividad. Cancelar descarta la respuesta, aunque el lector
  puede terminar una transcripción ya recibida.
- En HA local se exige `RAINMAPPER_APP_VERSION=local-ha-ui`,
  `RAINMAPPER_MAP_ASSISTANT_DEMO=true`, sesión con permiso de asistente
  y `?assistant=demo`. El [servidor](../../rainmapper-app/app/mushroom_prediction_map_ui.py)
  no ofrece el transcriptor del Mac. La opción de Compose viene desactivada.
  El [arranque](../../rainmapper_core/viewers/prediction-map/prediction-bootstrap.js)
  monta el panel en el mapa existente al confirmar las capacidades. La API y
  el cliente de llama.cpp se tratan en el [diseño](design.md).
- Para un iPhone o Android se necesita una URL privada del visor autenticado
  que el teléfono pueda abrir con HTTPS de confianza. No hace falta cable.
  `127.0.0.1` siempre apunta al propio dispositivo. Comprobar los permisos de
  [ubicación](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation/getCurrentPosition)
  y [micrófono](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)
  tanto en navegador como en la vista integrada de HA. El canal de audio desde
  un móvil al Mac queda pendiente. No abrir el puerto de llama.cpp.

## Validación del 28/12/2026

```bash
.venv/bin/python -B -m unittest tests.test_mushroom_prediction_map tests.test_maplibre_translations
.venv/bin/python -B -m unittest tests.test_map_assistant_tools tests.test_map_assistant_mcp
.venv/bin/python -B -m unittest tests.test_web_server_auth.AuthDeviceLimitTests.test_map_assistant_permission_is_independent_and_revocable
node --test tests/map_assistant.test.mjs
node tests/prediction_map_browser_check.mjs "$MAPLIBRE/maplibre.js" "$MAPLIBRE/maplibre.css"
node tests/prediction_map_browser_check.mjs "$MAPLIBRE/maplibre.js" "$MAPLIBRE/maplibre.css" --assistant
node tests/prediction_map_browser_check.mjs "$MAPLIBRE/maplibre.js" "$MAPLIBRE/maplibre.css" \
  --assistant --whisper --qwen --test-wav local/evidence/2026-12-28-map-assistant-onjkfgub/mic.wav
```

- En la primera versión, 26 pruebas Python y 6 de Node correctas. El recorrido anterior del visor en
  Chrome pasó con el asistente desactivado. Los dos [recorridos del asistente](../../tests/map_assistant_browser.mjs)
  pasaron sin solicitar predicciones, históricos, observaciones ni setales.
  Se probaron anchos de 320, 390, 844 y 1.280 px, plegado, selección sobre
  una estación, medición, filtros, revocación y ubicación simulada, incluida
  una respuesta GPS tardía. Se simuló la síntesis, su interrupción y la
  ausencia de una voz local. No se usaron micrófonos ni teléfonos físicos.
- En Chrome se inyectó audio sintético en un flujo de micrófono, se comprobó
  la liberación de las pistas y se obtuvo una transcripción real con Whisper.
  El WAV es una pregunta de Mónica sobre camagrocs mañana a menos de treinta
  kilómetros. Se rechazaron la petición sin origen válido y el audio excesivo.
- Prueba directa del lector con cuatro frases por idioma, voces sintéticas
  Mónica y Montse. Entre 19.924 y 109.500 bytes PCM por frase. En la repetición
  el lector tardó entre 0,74 y 1,27 s, mediana 0,795 s. Pico de memoria de
  los procesos hijos medido en el Mac de 916.766.720 bytes, incluido el
  conversor de audio en la medición. La prueba usa el vocabulario de la demo.
  Reconoció «Manresa» en ambos idiomas. Cambió «On» por «Com» y «Ensenya'm
  la segona» por «Ensenya-hi amb la segona». No demuestra precisión en campo.
- Imagen de prueba `rainmapperha:assistant-demo-check` construida desde
  `rainmapper-app/Dockerfile`. En un contenedor efímero de solo lectura y
  sin red coincidieron ocho hashes del visor y del controlador. Se comprobó
  la ausencia de directorios locales de IA, pesos y pywhispercpp. Compose
  resolvió la opción a `false`. No se inició el servicio de HA local ni se
  actualizó HA real. Falta la validación completa de [T12](tasks.md).

### Seguimiento de los avisos de Safari

El usuario oyó la lectura en Safari a pesar del aviso de voz y vio un aviso de
caducidad al volver a autorizar la ubicación. No se capturaron datos personales
ni los eventos de su pestaña. En una vista aislada WKWebView del Mac la primera
consulta devolvió cero voces locales en español y otra posterior devolvió dos.
La síntesis local de una frase de prueba a volumen cero terminó con el evento
`end`. El visor consulta las voces al abrir, espera hasta 1,2 s si la lista
está vacía y escucha [cambios de voces](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/voiceschanged_event).
La cancelación y la interrupción ya no se presentan como falta de voz.

Se repitieron los recorridos del asistente en Chrome con y sin Whisper. En
Chrome y en la prueba aislada de WebKit se simularon carga tardía de voces,
errores de lectura, reinicio, permisos, posición antigua, precisión ausente,
caducidad efectiva y renovación. Queda por comprobar una posición real en Safari.
La prueba de empaquetado anterior corresponde al prototipo previo a estos ajustes.

### Fecha de ubicación en Safari

Una captura posterior mostró 1995 en una consulta de 2026. La diferencia de
978.307.200.000 ms coincide con la diferencia entre las referencias de 1970
y 2001. Se reprodujo el aviso anterior y se corrigió la interpretación en
[locationProposal](../../rainmapper_core/viewers/prediction-map/assistant-demo.js#L14).
No se ha identificado qué componente produjo el desfase. Se probaron con
coordenadas sintéticas la fecha de la captura, una fecha Unix normal, el
límite de dos minutos, una fecha futura y un día bisiesto. Pasaron 7 pruebas
de Node y el recorrido de ubicación en Chrome y WKWebView. Falta confirmar
la corrección con una lectura nueva en Safari del usuario.
