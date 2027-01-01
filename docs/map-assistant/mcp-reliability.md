# Fiabilidad y tiempos de Qwen en el Mac

[Diálogos](mcp-dialogues.md) · [Herramientas publicadas](mcp-tools.md) · [Tareas](tasks.md)

**Alcance de las cifras.** El 104/104 mide planes revisados con respuestas
simuladas y fichas. La [evaluación directa de Llama Chat](qwen-chat-real.md)
encontró errores en filtros y afirmaciones sin respaldo. La fiabilidad del
chat real sigue pendiente de validación.

## Decisión del 30/12/2026

Para evaluar el asistente del mapa, probar una generación por turno con revisión puntual y mostrar
fichas basadas en resultados comprobados. El objetivo del ensayo es acertar
al menos el 98 % de los turnos completos, sin inventar datos ni transferir
resultados entre cuentas. Un error de permisos o una cifra inventada impide
aceptar la tanda aunque se alcance el porcentaje. Una muestra pequeña permite
comparar diseños. Por sí sola no acredita una tasa de éxito en producción.

```text
Pregunta + historial de ese diálogo + catálogo de herramientas
                         ↓
                Qwen propone un plan
           ┌─────────────┴─────────────┐
   Preguntar o rechazar       Validar nombres y filtros
                                       ↓
                             Respuestas simuladas
                                       ↓
                        Fichas y comparaciones locales
```

Qwen elige las lecturas. El [evaluador](../../assistant/evaluation/mcp_plan.py)
construye el esquema con los nombres, tipos y campos obligatorios del MCP de
solo lectura. Incluye la descripción de cada herramienta, las instrucciones
del experimento y las opciones de preguntar y rechazar. Se conserva el historial
de preguntas y planes en cada diálogo. El modelo puede proponer hasta tres
lecturas independientes. Las consultas que dependan de un resultado anterior
requerirán otra ronda. La prueba no cambia el chat personal ni conecta el visor.

La [comprobación](../../assistant/evaluation/mcp_cards.py) rechaza planes mixtos,
parámetros imprevistos y nombres o radios sin respaldo textual. Comprueba los
argumentos mediante coincidencia exacta con las respuestas sintéticas de cada
cuenta, descontando valores predeterminados y las equivalencias de día admitidas
por [forecast](../../assistant/map/queries.py#L186). Se puntúan las fichas
resultantes y, en la batería nueva, también fragmentos de contenido. Los textos
esperados nunca se incluyen en el mensaje a Qwen. Una herramienta nueva puede
aparecer en el esquema automáticamente. Mostrar un tipo nuevo de resultado
requiere definir su presentación y probarla.

Las fichas toman el idioma de la sesión simulada y separan fuentes, días con
dato y estaciones. Distinguen error, falta de acceso, total cero y ausencia de
cobertura. Se muestra el máximo mensual con sus empates y la diferencia respecto
a los meses principales cuando hay registros y catálogo de la misma especie.
El idioma de los nombres técnicos y textos de origen puede diferir del de la
ficha. El simulador solo cubre las proyecciones ejercitadas. Un fallo sin
respuesta válida cuenta como fallo. La coincidencia con una tabla de respuestas
sintéticas no sustituye la autorización ni la verificación de datos reales.

## Selección y tiempo de respuesta

En los [11 turnos emparejados](../../assistant/evaluation/mcp_reliability.py)
se usaron los mismos textos y respuestas simuladas. El tiempo incluye hasta
la respuesta libre en los dos primeros ensayos y hasta la ficha en el tercero.
Se excluyen HA, la red al Mac, la voz y el navegador.

| Modalidad | Aciertos | Mediana | Sufijo local |
|---|---:|---:|---|
| Herramientas nativas y redacción libre | 7/11 llamadas | 6,89 s | `nc0owzb3` |
| Igual con una pista adicional para nombres comunes | 10/11 llamadas | 4,61 s | `54e4_32m` |
| Plan y fichas | 11/11 turnos | 1,28 s | `j7bl0frl` |

La pista experimental indica que el catálogo resuelve nombres comunes y
plurales, admite hoy/avui y mañana/demà y pide aclarar la especie solo ante
ambigüedad. En ambas pruebas libres se propusieron 20 km sin que el usuario
diera un radio. En el control aparecieron cifras sin consulta previa. Se
descartó fiar la exactitud solo a instrucciones. El formato de una llamada
reduce generaciones y elimina la redacción libre de cifras. La diferencia de
tiempo mide el cambio conjunto, con la caché del servidor y el orden de cada
ensayo. No es una aceleración del modelo por sí solo.

El [lote de regresión](../../assistant/evaluation/mcp_cases.py) incluye
34 turnos, con repeticiones deliberadas, aclaraciones, correcciones y alternancia
de cuentas. Se usó para ajustar las instrucciones. Los 34 pasaron en
`j7bl0frl` con mediana de 1,79 s. Se corrigió en el simulador la equivalencia
entre mañana y demà antes de la tanda de aceptación.

## Qué falló y qué se conserva

En la primera ejecución de las 50 pruebas nuevas (`zmzhober`), Qwen resolvió
47 directamente. Preguntó por el radio para consultar la lluvia cerca de Valls,
propuso `?` como municipio de salida y eligió hoy sin una fecha explícita.
El segundo texto de instrucciones empeoró la regresión a 32/34 y la tanda
de 50 a 45/50 (`2eqjnz56` y `gd176jmn`). Se descartó.

Al recuperar las instrucciones anteriores, el control de argumentos pasó a
descartar el plan entero y pedir el dato si el modelo proponía un municipio,
especie, radio o día sin respaldo. La nueva ejecución quedó en 49/50
(`d2irmk08`). En 20 turnos adicionales (`enrko72t`) se resolvieron 18.
Quedaban una petición de lluvia cerca de Guissona y otra sobre el permiso para
consultar el histórico en catalán. Pedir una aclaración innecesaria cuenta como fallo.

Se añadió una segunda oportunidad **solo si Qwen propone una única pregunta
sobre el radio o la intención**. El modelo revisa si los parámetros de las
herramientas permiten responder directamente. El primer plan nunca llega a las
lecturas en estos casos. La revisión no recibe los resultados esperados, se
ejecuta una sola vez y su instrucción interna queda fuera del historial. Esta
decisión añade tiempo a algunas aclaraciones y mantiene una generación en las
lecturas directas. Las preguntas ya se conocían al tomar esta decisión. No
contar las repeticiones como muestras independientes.

## Resultado final con una ranura

Tandas completas con Qwen4 local, sin reutilizar planes de ejecuciones previas,
con el servidor ya iniciado y la caché normal de llama.cpp. Cada tiempo incluye
la generación, la posible revisión, la validación y la ficha simulada. Se mide
desde después de comprobar la disponibilidad de la ranura. P95 por rango más
próximo superior.

| Lote | Aciertos finales | Mediana | P95 | Revisiones | Aclaraciones por control de argumentos | Sufijo |
|---|---:|---:|---:|---:|---:|---|
| Regresión | 34/34 | 2,23 s | 3,95 s | 3 | 0 | `gwrl83ye` |
| Aceptación | 50/50 | 1,29 s | 3,99 s | 5 | 2 | `93kvptxg` |
| Comprobación adicional | 20/20 | 1,35 s | 3,86 s | 4 | 1 | `vu7q5b5f` |
| Total | 104/104 | 1,37 s | 3,95 s | 12 | 3 | |

En 12 revisiones Qwen cambió tres decisiones, las de Valls, Guissona y el
permiso del histórico. En tres turnos el control pidió un dato que el modelo
había rellenado sin respaldo. Las 92 consultas de una generación tuvieron
mediana de 1,27 s y las 12 revisadas de 3,86 s. En los 11 turnos emparejados
la versión final dio 2,72 s de mediana y 27,96 s en total. El precio de resolver
las aclaraciones innecesarias explica parte de la diferencia con el primer plan.

No se observaron cifras inventadas en las fichas ni intercambios de respuestas
entre las cuentas simuladas. El modelo no recibe sus datos privados. Se prueban
la decisión y la asociación local de fichas, sin credenciales reales, red a HA,
historial largo ni dos sesiones reales del visor. Las preguntas conocidas y
los casos repetidos impiden interpretar 104/104 como una garantía estadística.

Al volver a puntuar solo las propuestas iniciales, sin conceder acierto a una
aclaración introducida por el control, pasaron 34, 47 y 17 respectivamente.
Son 98/104 (94,2 %) del modelo a la primera. El objetivo del 98 % se alcanzó
para el conjunto del simulador, con revisiones y control de argumentos.

## Una o dos ranuras

El [lanzador](../../assistant/map/llama_chat.py) usa **dos ranuras** desde
el 01/01/2027 para poder atender el mapa durante una respuesta del chat.
Al final de esta sección se recoge la prueba del mapa.
Se comparó llama.cpp `b13368-7b923e60a` con Qwen4 en el Mac, visión y MCP
activos, mediante [dos clientes locales](../../assistant/evaluation/mcp_slots.py).
Tras comprobar que el servidor estaba libre se reinició para cada configuración.
Se probaron `-np 1 -c 65536` y temporalmente `-np 2 -c 65536 --kv-unified
--kv-unified-per-slot 65536`. En el segundo caso el límite indicado por
`/slots` era 65.536 en ambas ranuras, con un fondo de contexto compartido.
No se probó llenar las dos con conversaciones largas.

Dos tandas por configuración, cuatro peticiones individuales y ocho parejas
por tanda. Se excluyó una pareja de calentamiento por tanda. La primera pareja
tras el arranque tardó 9,11 s con una ranura y 15,06 s con dos. Para cada pareja
se mide desde el envío conjunto hasta terminar cada ficha, incluyendo la espera.
La duración de la pareja corresponde a la última respuesta. Se usaron conexiones
nuevas por cliente para ambas configuraciones tras una desconexión al reutilizar
un cliente inactivo en una prueba preliminar. El sondeo de `/slots` solo se hizo
durante la prueba.

| Ranuras | Mediana individual | Mediana por usuario en pareja | Suma de tiempos de las 16 parejas | Aciertos | Sufijos |
|---|---:|---:|---:|---:|---|
| 1 | 1,35 s | 2,23 s | 53,00 s | 40/40 | `hi4lfmgg`, `imljhvnx` |
| 2 | 1,31 s | 2,91 s | 49,67 s | 39/40 | `sdh675o5`, `mioqh9pb` |

Con dos ranuras se observaron dos generaciones simultáneas en las 16 parejas.
El conjunto tardó un 6,3 % menos, pero la espera mediana por usuario subió un
30 %. En Berga se volvieron a pedir los 9 km ya indicados. La muestra no permite
atribuir el fallo a la concurrencia en general. En ese primer ensayo se priorizaron
la espera individual y la fiabilidad. Con una ranura la API local atendió las
dos peticiones en serie. El visor de demostración conserva su comprobación de
ocupación y todavía necesita gestión de cola para usuarios reales.

Tras las dos tandas por configuración, `vmmap -summary` indicó una huella
de 3,9 G con una ranura y 4,2 G con dos. No equivale al total residente del
modelo. El contador global `Swapouts` de `vm_stat` permaneció en 1.663.545
durante la comparación. Tras abrir `llama_chat_start.command` desde Terminal,
`/health` devolvió `ok`, `/slots` mostró una ranura libre de 65.536 tokens,
`/props` confirmó visión y `/tools` coincidió con las siete descripciones
del MCP de solo lectura.

### Mapa mientras responde el chat · 01/01/2027

Ensayo local con la compilación b13368-7b923e60a, visión, proxy MCP,
ocho herramientas de Rainmapper y 2 GiB de caché. Se probaron primero
dos ranuras con el contexto compartido de 65.536 tokens indicado arriba
y después se restauró una en el lanzador habitual.

Tras cada arranque, la consulta del mapa «observaciones de rovellon cerca
de solsona» pidió la distancia. Se repitió con el prefijo del mapa ya en
caché mientras otra petición a `/completion` simulaba un chat de 1.831
tokens de entrada y 150 de salida, sin ejecutar herramientas. En la segunda
pareja se reutilizaron 1.827 tokens del chat. Tiempos de pared de la llamada
del mapa, una muestra por condición.

| Momento de la consulta del mapa | Una ranura | Dos ranuras |
|---|---:|---:|
| Tras arrancar, sin otro cliente | 22,88 s | 21,01 s |
| Al empezar a procesar la entrada del chat | Ocupado tras 11,12 s | Respuesta en 21,06 s |
| Mientras el chat generaba la salida | Ocupado tras 0,08 s | Respuesta en 4,87 s |

El chat generó 18,47–19,14 tokens/s con una ranura y 14,34–15,09 con dos.
Dos ranuras permitieron atender el mapa en ambos casos. Sigue sin comprobarse
si el mapa respondería a tiempo durante una entrada de 15.298 tokens como
la observada en `/slots`. En una prueba anterior del enlace con una ranura
hubo un 504 a los 25 segundos. No se ampliaron los plazos.

En `assistant.evaluation.map_bridge_check`, con HA local reconstruido y el
modelo disponible, se verificaron los 18 registros a 20 km de Solsona tras
confirmar la especie, la primera ficha y la denegación sin permiso. Pasaron
también el recuento desde un punto, la sugerencia para «Llanegas», el historial,
los hallazgos por distancia y la explicación del Predictor. La prueba de
interfaz en Chrome utilizó respuestas simuladas del enlace.

## Reproducción local

Con el servidor del Mac activo y libre, desde la raíz del proyecto se puede ejecutar lo siguiente.

```sh
mcp/.venv/bin/python -B -m unittest assistant.evaluation.test_mcp_dialogues assistant.evaluation.test_mcp_plan
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --reliability
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --reliability --alias-hint
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_plan
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_plan --acceptance
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_plan --confirmation
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_slots
```

En este Mac, `local/evidence/` conserva los ficheros `setup.json` y
`turns.jsonl` por ejecución, bajo `mcp-dialogues-*`, `mcp-plan-*` y
`mcp-slots-*`. Están excluidos de Git. La opción `--replay` de `mcp_plan`
permite repuntuar planes guardados con la misma batería sin llamar al modelo.

## Ver una conversación en directo

Con Qwen en marcha, abre [qwen_session.command](../../qwen_session.command)
con doble clic en Finder. El [visor local](http://127.0.0.1:9932/) se abre
en el navegador. Si ya está abierto basta con visitar el enlace. Para cerrar
la demostración pulsa Ctrl+C en su Terminal. Qwen puede seguir funcionando.

1. Elige «Cambiar la zona». Pulsa la sugerencia para copiarla y luego
   «Enviar a Qwen». Continúa con «Berga.» y la corrección a Olot.
2. Pulsa «Ver plan» en cada turno para inspeccionar qué conservó el modelo.
   Despliega «Instrucciones y herramientas» para leer el texto del sistema.
3. Prueba «Revisar la lluvia» y «Detectar una fecha inventada». Si Qwen
   revisa su propuesta o el validador descarta un filtro, el panel lo indica.
   Cada envío genera una respuesta nueva y puede diferir del ensayo guardado.

El [servidor de la demostración](../../assistant/evaluation/mcp_session.py)
solo escucha en el Mac. Cada escenario fija la cuenta ficticia y el idioma
de las fichas. Se admite texto libre de hasta 500 caracteres por turno.
Si el escenario carece de respuesta para los filtros elegidos se muestra
el plan sin cifras. Cada sesión conserva en memoria hasta 12 turnos.
«Nueva sesión» y el cambio de escenario vacían el diálogo del visor.
El servidor conserva hasta ocho sesiones en memoria y no escribe transcripciones.
Se utiliza el mismo planificador del ensayo. Llama Chat en el puerto 9931
sigue utilizando su propia conversación y puede consultar herramientas reales.
