# Diseño del asistente del mapa

[Inicio](README.md) · [Requisitos](requirements.md) · [Tareas](tasks.md) · [Evidencia](evidence.md)

**Diseño objetivo.** El [prototipo local](prototype.md) cubre parte del visor,
la selección de salida, el dictado, la lectura y la interpretación local con
Qwen. El [canal implementado](conexion-ha.md) se inicia en el Mac. La comparación
del Predictor se ha probado por separado en la imagen HA local.
Los puntos de reutilización se identifican al final con su fuente.

## 1. La experiencia ocurre en el visor

Un botón **Asistente** abre una conversación en la instancia MapLibre existente.
El panel permanece accesible mientras se consulta el mapa. En móvil se pliega
hasta una franja con el resumen, el micrófono y el control de lectura. El panel
expandido respeta el teclado, las zonas seguras y los controles de navegación.

```text
┌───────────────────────────────────────────┐
│  Mapa de lluvias                 Asistente│
│                                           │
│   ○ Origen        ① Área       ② Área    │
│         Círculo de búsqueda               │
│                                           │
├───────────────────────────────────────────┤
│ Camagrocs · mañana · 30 km                │
│ ¿Desde dónde sales?                      │
│ [Mi ubicación] [Elegir punto] [Lugar]     │
│ [Hablar] [Escribe tu pregunta…] [Enviar] │
│ [Escuchar] [Detener] [Nueva búsqueda]     │
└───────────────────────────────────────────┘
```

El dibujo ilustra controles y marcas posibles. Las marcas aparecen solo después
de resolver la consulta. El mapa mantiene separados los resultados anteriores
y el borrador. Una nueva consulta invalida la selección ordinal previa. Una
acción de cámara conserva la vista anterior para **Volver**. Un clic se interpreta
como selección de origen únicamente en el modo explícito **Elegir punto**.
Cancelar ese modo restaura la interacción previa con estaciones, medida y
predicción. La escucha no secuestra gestos del mapa.

## 2. Componentes y límites de confianza

```text
Android / iPhone / escritorio
  Visor MapLibre + texto + micrófono + ubicación + lectura
              │ conexión autenticada del mapa
              ▼
Rainmapper en HA local
  Sesión, permisos, turnos y acciones permitidas
  Catálogo y geografía → lectura del Predictor → resultados verificados
              ▲
              │ canal privado autenticado iniciado por el Mac
              ▼
Mac del usuario
  Adaptador del asistente
    ├─ transcripción local de voz, por validar
    ├─ llama.cpp en loopback con Qwen4 original
    └─ síntesis local opcional cuando el móvil carezca de voz
```

- El navegador se comunica con el origen autenticado de Rainmapper. Evitar llamadas
  al puerto de llama.cpp desde el teléfono. El loopback del teléfono apunta al teléfono.
- Para usar el mapa en casa y en el campo, se propone que el Mac abra un canal saliente
  cifrado y revocable con el servicio de Rainmapper. Probar primero con intercambios
  simulados. Validar en HA local el proxy, la autenticación y el coste antes de
  escoger el transporte definitivo. Sin aperturas públicas, credenciales nuevas
  en el navegador ni cambios del coordinador del worker.
- El Mac anuncia capacidades independientes de interpretación, transcripción,
  síntesis e imagen. El servidor autoriza cada turno según la sesión, la función
  solicitada y el Mac vinculado. La presencia del Mac nunca concede acceso a datos.
  Si el Mac pierde conexión, cancelar la espera. No acumular preguntas para más tarde.
- El adaptador solo transforma entradas acotadas. Qwen no recibe tokens de sesión,
  rutas de archivos, acceso a red, fotografías de observaciones ni herramientas de
  escritura. Las coordenadas del dispositivo viajan separadas del texto hacia
  Rainmapper. Sustituir coordenadas literales por referencias antes de invocar el
  modelo de texto. El audio dictado puede contener ubicaciones y es igualmente privado.

### Identidad y permisos en cada canal

| Canal | Quién autoriza | Qué recibe Qwen |
|---|---|---|
| Mapa conectado a Rainmapper, diseño objetivo | El servidor valida la sesión del usuario, el permiso de asistente y los permisos de la operación. | Texto y estado mínimo del turno. Devuelve una propuesta que valida Rainmapper. |
| Vista previa local del Mac | Sesión ficticia del visor. Sin acceso a HA. | El texto, filtros y distancias ficticias. Sin token ni coordenadas del dispositivo. |
| [Llama Chat con MCP](mcp.md) | Sesión propia del Mac. Cada GET conserva los permisos de la API de Rainmapper. | La instalación de Rainmapper resuelve perfiles, IGN, observaciones, estaciones y comparación semanal. Rutas pendientes de publicación. Sin control del visor. |

El [visor](../../rainmapper_core/viewers/maplibre-viewer/app.js#L674) ya usa
`authFetch` con `Authorization: Bearer …` y `X-Rainmapper-Device`. El
[servidor](../../rainmapper-app/app/web_server.py#L21381) valida el dispositivo
y recarga el usuario. Reutilizar ese flujo, sin reenviar cabeceras a llama.cpp.
La identidad se obtiene de la sesión, nunca de un nombre que proporcione Qwen.

El permiso `can_use_map_assistant` gobierna el panel y los futuros turnos del
asistente. Comprobarlo en la sesión, en las capacidades y en el servidor por
turno. El acceso a observaciones, históricos y predicciones continúa en sus
rutas actuales con sus controles propios. Una petición sin sesión recibe 401.
Si falta un permiso, denegar la operación con 403 antes de recuperar datos.
Al recibir una respuesta tardía, verificar identidad, revisión y permisos de
nuevo. Nunca recurrir al MCP personal del Mac para suplir un permiso denegado.

El MCP personal no interviene en la vista previa. El [intérprete del Mac](../../assistant/map/interpret.py)
entrega a llama.cpp las herramientas del mapa en la propia petición y exige
una única llamada. El [adaptador](../../rainmapper_core/viewers/prediction-map/assistant-qwen.js)
solo aplica acciones admitidas. La vista previa muestra resultados ficticios
incluso si el chat independiente tiene una sesión válida de Rainmapper.

## 3. Un turno de conversación

Para preguntas sobre datos, [evaluar la elección de herramientas por Qwen](mcp-dialogues.md).
El adaptador del Mac enviaría el contexto de la sesión y las definiciones permitidas
en cada petición local. Una pregunta puede exigir varias llamadas al modelo.
El siguiente flujo describe también las acciones del visor y los cambios de filtros.

1. **Capturar.** El visor crea un identificador de turno y conserva el borrador.
   Texto y transcripción siguen el mismo flujo. Un control de interfaz explícito,
   como detener la voz, se atiende localmente.
2. **Interpretar.** Para el modelo preparar el turno, el idioma, la pregunta
   pendiente y un resumen del estado validado. Solicitar una estructura cerrada
   con operaciones por campo. Validar tipos, vocabulario, rango y correspondencia
   con el original. Si falla, pedir aclaración sin cambiar el estado.
3. **Resolver.** Rainmapper resuelve referencias temporales, especies, municipios,
   áreas y setales autorizados. Confirma la posición o pregunta únicamente por
   la ambigüedad que bloquea la búsqueda. Nunca toma la primera coincidencia
   dudosa. Una respuesta de una palabra se interpreta según la pregunta pendiente.
4. **Consultar.** Verificar permisos de nuevo y consultar datos vigentes para
   la fecha y el alcance. Cuando falta un dato, explicar el límite sin lanzar
   trabajos. Si el usuario pide solo mover el mapa, omitir esta fase.
5. **Presentar.** Rainmapper compone una respuesta comprobable a partir del
   resultado. Presentar los marcadores y tarjetas de la misma revisión. Permitir
   una redacción de Qwen solo si mantiene los hechos y cautelas verificables.
   Si falla, usar una plantilla determinista. La voz lee ese resumen validado.
6. **Cerrar.** Confirmar el estado solo para la última revisión de la sesión.
   Cancelar la toma, petición, lectura y marcas al cerrar. Al salir de la sesión,
   expirar o reiniciar, descartar también posición, historial y resultados.

### Mensajes propuestos

No se fijan rutas HTTP ni se presupone que los endpoints experimentales estén
disponibles. Este ejemplo representa una propuesta del modelo para el turno
«Mejor el domingo, a 20 km como máximo» tras una búsqueda de camagrocs desde Manresa.

```json
{
  "intent": "buscar",
  "changes": [
    {"field": "fecha", "op": "set", "literal": "domingo"},
    {"field": "radio", "op": "set", "literal": "20 km"}
  ]
}
```

| Objeto | Quién lo controla | Regla |
|---|---|---|
| Turno | Visor y servidor | ID de conversación y turno, revisión base, idioma, entrada y acción explícita. Vincular al usuario autenticado sin confiar en un ID de usuario enviado. |
| Cambios | Qwen propone, Rainmapper valida | Intenciones acotadas de búsqueda, comparación, explicación, navegación, lectura, reinicio y fuera de alcance. Campos permitidos y operaciones `set`, `add`, `remove`, `clear`. Omitir conserva, borrar exige petición. |
| Estado | Rainmapper | Origen de viaje, centro del radio, destinos, especies, fechas absolutas, radio, pregunta pendiente, revisión e IDs visibles. Conservar origen del dato y texto literal en memoria durante la sesión. |
| Resultado | Rainmapper | Estado de cobertura, fecha y versión de datos, ámbito, IDs autorizados, distancia, dictamen, IFF si existe, confianza, motivos y referencias de visualización. |
| Vista y voz | Visor | Dibujar, enfocar, comparar o leer únicamente referencias devueltas para esa sesión y revisión. Ignorar HTML, scripts, URL y comandos libres del modelo. |

La propuesta se valida con salida estructurada y un lector estricto. Comprobar
en la versión local si permite imponer el esquema. La tolerancia a Markdown
de la batería era diagnóstica. No aplicar reparaciones heurísticas abiertas.
Un comando fuera de la lista, un ordinal inexistente o una revisión caducada
no dispara una consulta. La respuesta antigua nunca sobrescribe una corrección.

## 4. Voz y ubicación

**Entrada de voz.** Pulsar inicia la escucha y detiene cualquier lectura. Ofrecer
finalizar, cancelar y volver a grabar. Obtener solo audio con
[`getUserMedia`](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)
en contexto seguro. Comprobar permiso del navegador, sistema y contenedor
cuando esté integrado en HA. Negociar un formato común mediante
[`MediaRecorder.isTypeSupported`](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder/isTypeSupported_static)
y probar la decodificación real. Limitar tiempo y bytes antes de acumularlos.
Detener todas las pistas al terminar, ocultarse o interrumpirse.

Probar primero un transcriptor local multilingüe en el Mac, como
[whisper.cpp](https://github.com/ggml-org/whisper.cpp). Validar castellano y
catalán, nombres raros y números con muestras consentidas. Evitar reconocimiento
web que pueda remitir audio a terceros. Solo admitir una ruta en el dispositivo
cuando pueda exigirse [procesamiento local](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition/processLocally)
y se haya comprobado para el idioma. Si no está disponible, ofrecer el Mac o texto.

**Salida de voz.** Enumerar [voces instaladas](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/getVoices)
y actualizar cuando cambien. Elegir explícitamente una voz del idioma con
[`localService`](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesisVoice/localService)
verdadero. Si falta, ensayar síntesis en el Mac con devolución de audio efímero
compatible con el móvil. Sin voz adecuada, mantener la tarjeta. Evitar que una
respuesta anterior entre en la cola o que el micrófono oiga al lector.
Mostrar botón de parada y [cancelar la lectura](https://developer.mozilla.org/en-US/docs/Web/API/SpeechSynthesis/cancel)
al cambiar de turno.

**Posición.** Desde una acción explícita, invocar
[`getCurrentPosition`](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation/getCurrentPosition)
con alta precisión solicitada, sin aceptar una lectura almacenada y con un
plazo finito. La [geolocalización web](https://www.w3.org/TR/geolocation/)
puede emplear GPS u otras fuentes. Validar latitud, longitud, antigüedad y
[precisión en metros](https://developer.mozilla.org/en-US/docs/Web/API/GeolocationCoordinates/accuracy).
Mostrar punto y círculo de precisión distinto del radio de búsqueda. Para
distancia estimada `d`, radio `r` y precisión `a` en la misma unidad, tratar
`abs(d − r) ≤ a` como aviso de frontera, nunca como garantía estadística.
La vigencia se calcula desde la [hora de captura](https://developer.mozilla.org/en-US/docs/Web/API/GeolocationPosition/timestamp).
La API web usa milisegundos desde 1970. En el caso observado en Safari, el
desfase coincidió con la [referencia de Apple de 2001](https://developer.apple.com/documentation/foundation/date/timeintervalsincereferencedate-swift.property).
El visor solo considera esa interpretación si al sumar `Date.UTC(2001, 0, 1)`
se obtiene una antigüedad inferior a dos minutos, con una tolerancia de un
segundo para adelantos del reloj. Se conserva la antigüedad de la lectura.
Una posición antigua o sin precisión válida solo puede usarse como referencia
fija tras revisar el punto y pulsar el botón de confirmación específico.
El visor mantiene separadas la ubicación actual y esa referencia manual.
No activar seguimiento. Una posición del mapa se intercambia en campos nombrados
y pasa a GeoJSON como `[longitud, latitud]`.

## 5. Qué datos sustentan la respuesta

- Resolver primero nombres de lugar locales. Los catálogos municipales pueden
  identificar Manresa y no una comarca o paraje. Para un municipio proponer una
  referencia cartográfica verificable y ajustable. Sin referencia pedir un punto.
  Dejar el buscador externo como acción expresa aparte. No pasarle la frase,
  el historial, coordenadas privadas ni el GPS automáticamente.
- «Desde X» indica salida. «Cerca de X» fija el centro de búsqueda. «En Y»
  delimita destino. En ausencia de centro independiente se puede usar la salida
  confirmada. Si faltan ambos y se necesita distancia, pedir uno. Usar línea
  recta al centroide geográfico validado del candidato y etiquetarla. El
  punto de etiqueta, el punto predictivo y el centroide pueden diferir.
- La primera consulta científica usa **áreas** del Predictor semanal. Leer
  el resultado publicado con identidad, vigencia y cobertura verificadas.
  Excluir del ranking lo ausente y las abstenciones. Respetar orden y empates
  del Predictor. Informar por separado de áreas sin señal. No convertir una
  respuesta parcial o antigua en consejo vigente. Sin cobertura, ofrecer
  cambiar fecha o zona. No ejecutar el camino de recálculo.
- Una petición de **setal o punto** requiere datos propios de ese alcance.
  Si faltan, se puede ofrecer una comparación por áreas indicándolo. El mapa
  puntual y el Predictor semanal tienen contratos distintos. No transferir
  dictámenes entre ambos, inventar GIS/DEM ni ampliar permisos.
- Un resultado de área solo se muestra si está autorizada su divulgación.
  Verificar `can_use_prediction_map` para la predicción y además
  `can_use_observations_map` para áreas y setales privados. Verificar por
  separado histórico cuando se solicite. Si no se acredita un permiso,
  denegar esa función antes de obtener datos. Filtrar antes de contar y narrar.

## 6. Presupuesto y fallos

Una sola consulta activa por conversación. Límite de concurrencia del Mac acorde
con su capacidad medida. Cancelación y plazos separados por fase, sin reintentos
en cascada. El Mac conserva la carga de IA. La Raspberry valida y entrega una
proyección pequeña de datos ya publicados. Medir cardinalidad y bytes antes de
definir el transporte. Fijar topes en los productores antes de materializar o
encolar audio, consultas y resultados. Transferir referencias y páginas acotadas.
Evitar duplicar geometrías, matrices científicas y diagnósticos.

Sin persistencia por defecto de audio, transcripciones, GPS ni mensajes en logs,
URLs, almacenamiento web o archivos. Diagnóstico con código de error, fase,
duración y tamaño. Distinguir pérdida de red, servidor ocupado, denegación,
transcripción fallida y datos no disponibles. Conservar los controles ordinarios
del mapa. La desactivación de la función debe restituir el visor habitual.

### Primera consulta desde el móvil

**Decisión del 31/12/2026, probada en la vista previa local.** La primera orden sencilla
debe responder tan rápido como las siguientes. Mantener una sola instancia de
Qwen en el Mac, accesible al adaptador aunque Cherry esté cerrado. Desde el
01/01/2027 Cherry, Llama Chat y el mapa comparten dos ranuras de `llama-server`.

En las [pruebas locales de campo](prototype.md#lecturas-de-campo-en-chrome)
Qwen elige la consulta, Rainmapper valida y muestra la evidencia y Qwen
interpreta los datos en una segunda llamada. El canal autenticado de T05 y
la medición desde un teléfono siguen pendientes.

Al arrancar el servicio del mapa, preparar en segundo plano el prefijo común
del [intérprete](../../assistant/map/interpret.py) con la misma plantilla,
instrucciones y herramientas en el mismo orden. Usar estado sintético, descartar
la salida y no ejecutar herramientas ni consultar HA. Un saludo genérico no
prepara ese contexto. Dejar los datos del usuario y del turno fuera del prefijo.

Al abrir el asistente, comprobar si hace falta recuperar el prefijo, por ejemplo
tras usar Cherry. Aprovechar el tiempo de escritura o dictado solo si la ranura
está libre. Dar prioridad a las peticiones reales, evitar preparaciones duplicadas
y avisar si el modelo está ocupado. No exigir un primer mensaje de prueba.

La [medición local del 30/12](evidence.md#tiempos-y-reanudación) dio 16,14 s
en un único turno en frío y 4,05 s de mediana en 106 llamadas posteriores.
Tomar 4–6 s como objetivo inicial de interpretación de órdenes simples.
Queda medir la espera completa en el móvil y, aparte, las consultas que
requieren varias lecturas de Rainmapper. Ver [T06a y A13](tasks.md#hito-2--qwen-interpreta-y-rainmapper-resuelve).

## 7. Puntos de integración que revisar al implementar

| Fuente concreta | Uso previsto |
|---|---|
| [Visor](../../rainmapper_core/viewers/maplibre-viewer/app.js), líneas 1374, 4184–4262 y 4409 | Instancia de mapa, búsqueda y paneles. El buscador actual puede consultar Photon con centro aproximado. Evitar reutilizar esa llamada automáticamente. |
| [Inicio de predicción](../../rainmapper_core/viewers/prediction-map/prediction-bootstrap.js), líneas 324–417 | Carga de controles según capacidades, sesión, idiomas y limpieza. |
| [Servidor](../../rainmapper-app/app/web_server.py), líneas 11071–11191, 21603–21655 y 26187–26225 | Permisos, consulta del precálculo y recursos protegidos. Revisar la distribución de nuevos módulos y la lista de recursos permitidos. |
| [Predicción](../../rainmapper_core/mushroom_prediction_map.py), líneas 23–46 y [zonas privadas](../../rainmapper_core/mushroom_map_known_sites.py), líneas 10 y 74–127 | Accesos separados y proyección geográfica acotada. |
| [Lectura de precálculo](../../rainmapper_core/mushroom_predictor_precompute.py), líneas 2704–2780 | Verificar `hit`, `stale`, identidad y cobertura. Una coincidencia puede estar desactualizada. |
| [Recomendador](../../rainmapper-app/app/mushroom_predictor_ui.py), líneas 1781–1786 y 2381–2433 | Reutilizar la semántica de orden y abstención sin analizar HTML. |
| [Especificación del mapa de predicción](../mushrooms/prediction-map-specification-es.md) | Mantener alcance, versiones, permisos y coste de las consultas puntuales. |

El trabajo experimental en `feature/local-llm` incluye herramientas de geografía y
consultas combinadas. Antes de conectarlas verificar su contrato y autoridad frente
a la versión del visor. Las consultas que encolan cálculos quedan fuera del prototipo.
El [narrador opcional del worker](../mushrooms/mushroom-worker-local-llm-narrator-design-es.md)
es otra propuesta. Aquí la conversación vive en el mapa y la IA se ejecuta en el Mac.

## 8. Inventario de API antes del prototipo

Revisión de código en `inicial` a 28/12/2026. No se consultó HA real.
Las rutas relativas de la tabla parten de `/api/mushrooms/prediction-map`,
definida en el [contrato](../../rainmapper_core/mushroom_prediction_map.py#L19).
El [controlador](../../rainmapper-app/app/mushroom_prediction_map_ui.py#L146)
exige sesión y comprueba los permisos por operación.

| Ruta | Utilidad y límite |
|---|---|
| `GET /capabilities` | Permisos, zona horaria y ejecutores. No acredita cobertura de una búsqueda. |
| `GET /known-sites` y `GET /observations/…` | Datos protegidos del mapa. No enviar el catálogo ni las observaciones completas al modelo. |
| `GET /read/seasons` | Perfiles de la instalación y hábitat de una especie. |
| `GET /read/municipality` | Referencia municipal de la capa IGN de la instalación. |
| `GET /read/observations` y `GET /read/records` | Recuentos filtrados y detalle de una especie, sin transportar puntos al Mac. |
| `GET /read/weather` | HA local. Cinco estaciones cercanas como máximo, periodo y cobertura por variable. |
| `GET /read/forecast` | HA local. Comparación de áreas con cobertura comprobada y dos permisos. |
| `POST /demo` | Ejemplo del contrato puntual. No es una comparación de áreas. |
| `POST /queries`, `GET /queries/{id}` | Envío y seguimiento de trabajo. Excluirlos de la lectura del asistente. |

El [Predictor](../../rainmapper-app/app/web_server.py#L21649) ya consulta
`lookup_active_artifact`. La [lectura semanal](../../rainmapper_core/mushroom_read_forecast.py)
usa la misma entrada canónica de recomendación de un solo día. Limita la
consulta por clave a 2 MiB comprimidos, 8 MiB tras descomprimir y 512 pares de
especie y área. Verifica identidad, política publicada, huella, fecha y contenido.
Usa el dictamen operativo, su punto medio para desempatar dentro de una clase
y los límites IFF redondeados como en el [Predictor](../../rainmapper-app/app/mushroom_predictor_ui.py#L1781).
Una consulta sin especie puede mostrar varias especies para una misma área.
Se indican los empates que continúan más allá del quinto puesto. No se
inicia cálculo ni se usa el intermediario de trabajos si falta una entrada.

El [resolver municipal](../../rainmapper_core/mushroom_read_places.py) busca
coincidencias exactas normalizadas y usa el centro de la envolvente del IGN.
En caso de ambigüedad pide el código. Rainmapper devuelve el código, el nombre y la edición.
El cliente contrasta el nombre o código solicitado. La [geometría](../../rainmapper_core/mushroom_read_geometry.py)
reutiliza selectivamente las comprobaciones y el centroide de
`c20d3c6d:rainmapper-app/app/mushroom_mcp_places.py` de `feature/local-llm`.
Se omiten geometrías inválidas y se informa de la cobertura incompleta.
La salida del MCP solo incorpora nombres de áreas con permiso. Una marca
del visor necesitará además una referencia vinculada a la sesión del mapa.

En `feature/local-llm:rainmapper-app/app/mushroom_mcp_api.py`, líneas 363–397,
`/api/mcp/v1` contiene rutas para capacidades, especies, lugares y consultas.
Estas últimas también pueden encolar trabajo. Revisar la resolución de nombres
y proximidad de esa rama de forma selectiva, sin mezclar credenciales o sesiones.
