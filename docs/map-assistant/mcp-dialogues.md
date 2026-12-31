# Qwen, herramientas y conversaciones del mapa

[Fiabilidad y tiempos](mcp-reliability.md) · [Diseño](design.md) · [Catálogo y descripciones](mcp-tools.md) · [Chat personal](mcp.md)

## Decisión del 30/12/2026

Mantener el modelo en el Mac. Para el mapa, probar la selección de herramientas
por Qwen mediante la API local de llama.cpp. Rainmapper conserva la autoridad
sobre identidad, límites, datos y acciones del visor. En esta fase solo se ha
probado la selección con respuestas simuladas. El canal multiusuario queda pendiente.

### Qué hay hoy

- **Chat personal.** El [lanzador](../../assistant/map/llama_chat.py#L28) configura
  `llama-server` para iniciar el [MCP de Rainmapper](../../assistant/map/mcp_server.py)
  como proceso Python local por entrada y salida estándar. El código pertenece
  al repositorio RainmapperHA. El servidor MCP corre en el Mac. `especies` y
  `municipio` usan recursos del Mac. Las otras cinco herramientas pueden leer
  la API de Rainmapper en HA con la [sesión personal](../../assistant/map/rainmapper_read.py#L15).
- **Visor de prueba.** Tiene sus propias [acciones](../../assistant/map/interpret.py#L26)
  y permite una llamada por turno con resultados de demostración. Mantener el
  MCP personal fuera del visor.
- **Prueba de conversación.** El [evaluador](../../assistant/evaluation/mcp_dialogues.py#L125)
  envía mensajes y herramientas en cada petición. Qwen puede pedir una aclaración,
  elegir una herramienta y, tras recibir su resultado, elegir otra o responder.
  Los resultados esperados se usan al puntuar. Ninguna palabra de la pregunta
  activa una consulta por código.

### Cómo se usaría en el mapa

```text
Panel del mapa (texto o voz)
       │ pregunta y sesión del usuario
       ▼
Rainmapper en HA ─── canal privado propuesto ─── Adaptador del Mac
  comprueba permisos                              │
  y ejecuta lecturas autorizadas                  ├─ llama-server con Qwen
       │                                          └─ catálogo y referencias locales
       ▼
El panel muestra la respuesta y las zonas verificadas
```

El mapa no necesita una pestaña de Llama Chat. Una conversación puede abarcar
varias peticiones a `POST /v1/chat/completions` en `127.0.0.1:9931`. El adaptador
enviaría solo el contexto necesario de esa sesión en cada llamada. No depende
de la memoria de otro chat. Al principio conoce el texto y los controles
explícitos del visor. Solo conserva filtros nuevos después de recibir y validar
la propuesta de Qwen. Al cambiar de usuario descarta la conversación.

Por ejemplo, «¿En qué mes hay más registros de camagrocs y es un mes principal?»
puede resolverse con tres llamadas a Qwen en el Mac.

1. Qwen pide `registros`. Rainmapper verifica el acceso y devuelve recuentos.
2. Qwen recibe esos datos y pide `especies`. El catálogo local aporta la temporada.
3. Qwen recibe los dos resultados y prepara la comparación. El visor solo debe
   mostrar cifras y conclusiones respaldadas por las fuentes autorizadas.

El orden puede variar. Una herramienta puede necesitar varios GET. Por ejemplo,
[registros](../../assistant/map/queries.py#L61) lee la lista de especies y la página
de puntos, con una ficha opcional. Medir por separado inferencias del Mac,
herramientas y peticiones a HA. Evitar sondeos del mapa para descubrir herramientas.

### Cambiar una herramienta

- Para el chat personal se verificó el reinicio con
  [el script del Mac](../../llama_chat_start.command) y la consulta de `GET /tools`.
  Editar el archivo no actualizó el catálogo del proceso que ya estaba abierto.
  La respuesta de `/tools` permite comprobar definiciones. No confirma qué
  instrucciones generales incluye el navegador en cada turno.
- Para el mapa se propone descubrir las herramientas al conectar el adaptador,
  refrescarlas al cambiar el MCP y enviar la versión vigente a Qwen en cada
  petición. Mantener estable la versión durante un turno. Se pueden variar
  descripciones por API con el modelo cargado. Si cambia el código de ejecución,
  recargar el componente que lo ejecuta. Una operación nueva que requiera otros
  datos, permisos o acciones sí puede exigir cambios en Rainmapper.
- Una guía de tarea puede explicar cómo combinar herramientas. Cada herramienta
  describe una operación concreta. Evitar duplicar en el visor una lista de frases
  que decida qué herramienta usar. Validar argumentos, límites y permisos antes
  de ejecutar, y pedir aclaración si se altera una especie. Nunca prestar la
  sesión personal del Mac a los usuarios del mapa.

## Prueba local en feature/map-assistant

Base de código `9ed48a59`. Una pasada por variante con Qwen4-35B-A3B-GSQ-RCO-Q3_K,
sin adaptadores LoRA, temperatura cero, pensamiento desactivado, hasta 180 tokens
por generación y tres llamadas secuenciales a herramientas por turno. Se usaron
las mismas [instrucciones generales](../../assistant/map/guidance.py) en todas.
El control conserva las descripciones anteriores. Las otras variantes incluyen
ayudas de parámetros. Esto impide atribuir los cambios únicamente a la longitud.

Diez conversaciones en castellano y catalán, once turnos. Para puntuar se exige
el conjunto de llamadas esperado con los argumentos de la simulación, sin
repeticiones ni errores. Se admiten valores por defecto explícitos. Las llamadas
sin respuesta simulada exacta detienen el turno. La calidad del texto se revisó
aparte. Los bytes corresponden al JSON compacto de las herramientas en UTF-8.

| Descripciones | Bytes | Turnos acertados | Mediana por turno | Intentos hacia herramientas que usan HA |
|---|---:|---:|---:|---:|
| Originales | 3.178 | 11/11 | 5,75 s | 8 |
| Primera línea de las largas | 3.807 | 9/11 | 4,66 s | 7 |
| Largas | 5.424 | 9/11 | 5,03 s | 6 |
| Intermedias con ejemplo | 4.382 | 8/11 | 7,67 s | 8 |

**Peticiones reales a HA durante las simulaciones, cero.** Los intentos incluyen
argumentos rechazados. Una interrupción temprana reduce llamadas y duración,
de modo que una mediana menor no demuestra mayor eficiencia. No se aisló la
caché. La primera pregunta tardó entre 28,44 y 39,32 segundos.

- **Originales.** Qwen combinó registros y catálogo, distinguió septiembre
  como secundario y separó los 17 mm de la estación de la falta de cobertura
  del Predictor. Solo pidió municipio cuando faltaba también el radio. El
  segundo turno aportaba ambos. Hubo una introducción en inglés y faltaron
  atribuciones. El 11/11 mide llamadas, sin certificar la respuesta completa.
- **Cortas.** Cambió `camagrocs` por `cama-gròcs`. Inventó un millón de
  observaciones y cien especies sin consultar. La simulación ofrecía 37
  observaciones. Confundió la temporada completa con los meses principales.
- **Largas.** En dos preguntas compuestas escribió `cagamagrocs` y `cagramacs`.
  Al pedir una aclaración sí preguntó por municipio y radio. En una segunda
  prueba sencilla de recuentos por mes, acertó herramienta y nombre literal
  en 14/14 propuestas, en ambos idiomas, sin ejemplos de esas especies en el
  catálogo enviado. Se probaron camagrocs, rossinyols, rovellons, llanegues,
  fredolics, níscalos y angula de monte. Falta aislar qué favorece el error.
- **Intermedias.** Pidió el total global en vez del desglose mensual y añadió
  una consulta global innecesaria en la comparación en catalán. Volvió a
  inventar un millón de observaciones sin consultar. Copió bien la especie
  en las llamadas que la incluían.

**Decisión provisional.** Conservar las descripciones originales y publicar
las instrucciones comunes en el MCP local. Guardar las [variantes](../../assistant/evaluation/mcp_variants.json)
para evaluación. Probar con preguntas nuevas, especies y municipios ausentes
de los ejemplos y diálogos más largos. Antes de integrar, exigir respaldo para
las cifras, comprobar que se mantiene el filtro solicitado y probar el aislamiento
de dos sesiones con permisos distintos. Las instrucciones por sí solas no bastan.

## Preguntas nuevas y consumo en el Mac · 30/12/2026

En [nueve conversaciones nuevas](../../assistant/evaluation/mcp_transfer.py#L29)
Qwen acertó selección y argumentos en **11 de 12 turnos**. Se hicieron 25
peticiones locales a llama.cpp con VS Code abierto. El catálogo, el modelo
y las instrucciones coincidieron con el control anterior al comparar los
dos archivos `setup.json`. Evidencia local en
`local/evidence/mcp-dialogues-za6efoho/turns.jsonl`. Reproducción con
`mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --transfer`.

| Pregunta | Elección de herramientas en segundos | Redacción en segundos | Total en segundos |
|---|---:|---:|---:|
| Total de observaciones, primer turno | 16,32 | 2,00 | 18,32 |
| Fredolics, registros y temporada | 2,88 + 5,29 | 4,24 | 12,42 |
| Angula de monte, registros y temporada | 2,70 + 3,24 | 6,65 | 12,60 |
| Solsona, Predictor y lluvia | 6,75 + 4,11 | 12,03 | 22,89 |
| Sant Hilari Sacalm, solo consultó la lluvia | 13,64 | 12,00 | 25,65 |
| Total de observaciones, último turno | 1,09 | 1,75 | 2,83 |

Mediana de los doce turnos, 10,60 s. Cada intervalo incluye comprobar
disponibilidad y esperar la respuesta completa de la API local. No mide tiempo
al primer token. Las herramientas se simularon sin tráfico a la Pi.

Al revisar el texto, Qwen distinguió meses principales y secundarios y
mantuvo separadas las dos estaciones de Solsona, incluso la de cobertura
parcial. Cambió Berga y 22 km por Olot y 12 km conservando ceps y mañana.
Respetó los totales ficticios de 83, 126 y 83 en historiales separados y se
negó a estimar tras la denegación. Queda probar el aislamiento del servicio
multiusuario real. En Sant Hilari Sacalm dio los 41 mm correctos, pero pidió
precisar la especie sin consultar el Predictor. El [catálogo](../../assistant/map/catalog.py#L13)
ya resuelve `llanegues`. Repetir con más alias y evaluar si indicar que la
herramienta resuelve el nombre evita aclaraciones innecesarias.

### Memoria durante la tanda

Entre las 03:52:35 y las 03:54:46 CET, `sysctl vm.swapusage` pasó de 3.660
a 3.644 MiB usados. En `vm_stat`, el contador global `Swapouts` quedó en
1.663.545 y `Swapins` pasó de 741.641 a 741.994. Hubo lecturas de intercambio
sin nuevas salidas. No se conoce qué aplicaciones originaron el uso previo.

En `vmmap -summary 13973` la huella pasó de 4,5 GiB en la primera muestra
durante la prueba a 4,6 GiB en reposo a las 03:55:02, con pico de 5,2 GiB.
El único slot de llama.cpp estaba libre al final. De los 16,6 GiB residentes,
14,2 correspondían a archivos mapeados limpios. Se identificaron los dos GGUF
con `vmmap -resident`. Las cifras de huella y residencia se solapan.
Esta tanda breve no permite diagnosticar una fuga a largo plazo ni atribuir
los tiempos a VS Code. Ver [memoria de procesos en macOS](https://developer.apple.com/videos/play/wwdc2024/10173/)
y [presión e intercambio](https://support.apple.com/es-es/guide/activity-monitor/-actmntr1004/mac).

## Cómo se comprobó la entrega

El [auditor](../../assistant/evaluation/mcp_delivery.py) coteja el saludo MCP y
el listado por stdio. Con `POST /apply-template` se recuperaron completas las
siete definiciones, sus quince parámetros y la instrucción enviada explícitamente.
La plantilla de prueba ocupó 4.673 bytes con el catálogo original y 6.949 con
el largo. En dos herramientas ficticias se intercambiaron solo los códigos
LIMA y PUMA al final del texto más largo. Qwen eligió A y después B siguiendo
LIMA. La pista final influyó en esas dos elecciones. La API no informó el campo
`truncated` en esas respuestas. Quedan fuera de esta prueba los historiales
largos y el contenido exacto que construye la interfaz de Llama Chat.

El 31/12 se repitió la entrega con ocho herramientas y 30 parámetros.
La plantilla ocupó 6.416 bytes y la extendida 8.873. La primera prueba de
elección con argumentos acabó en el límite de generación en el segundo caso.
Al aislar la elección con dos funciones ficticias sin argumentos se obtuvieron
A y B en el orden esperado. Esto verifica la pista en esa pareja. La corrección
de los argumentos se prueba aparte con preguntas de campo.

## Reproducción desde la raíz del proyecto

```sh
mcp/.venv/bin/python -B -m unittest assistant.evaluation.test_mcp_dialogues
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --describe
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_delivery --probe
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --short
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --detailed
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --intermediate
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --detailed --names
```

Las dos primeras órdenes funcionan sin el modelo. Las demás usan el servidor
local y comprueban su disponibilidad antes de generar. Los ensayos guardan
`setup.json` y `turns.jsonl` en `local/evidence/mcp-dialogues-*`. Los sufijos
locales de esta prueba fueron `x3nppihn`, `hydxhma5`, `_n5r9853`, `0ai6dd0z`
y `abxh6smg`, en el orden de los cinco últimos comandos.
