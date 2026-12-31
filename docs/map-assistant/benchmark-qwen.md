# Tiempo hasta el primer token de Qwen en el Mac

31/12/2026 · Prueba local para [el asistente del mapa](design.md).

## Docker y la entrada del modelo

Segundos hasta recibir el primer token por HTTP local. En cada pareja, primero
se procesó toda la entrada y después se cambió únicamente su último token.
El servidor procesó cuatro tokens en las repeticiones. Se excluyó una prueba
de 1.000 que recuperó 996 tokens en el supuesto arranque en frío.

| Tokens de entrada | Docker en reposo | Docker cerrado | Docker restaurado |
|---:|---:|---:|---:|
| 1.000 | 7,039 / 0,142 | 7,035 / 0,132 | 7,827 / 0,135 |
| 4.000 | 31,741 / 0,145 | 31,385 / 0,142 | 31,573 / 0,119 |
| 10.000 | 100,642 / 0,173 | 98,886 / 0,144 | 97,773 / 0,136 |

Con Docker en reposo, el servidor dedicó 100,602 s a la entrada de 10.000
tokens (99,4 tokens/s) y 1,756 s a la generación (17,7 tokens/s). La petición
completa duró 102,401 s. Sin Docker, la entrada ocupó 98,765 s (101,3 tokens/s)
y la generación 1,699 s (18,2 tokens/s). La petición duró 100,586 s.

El swap ocupado pasó de 5.438,94 a 3.424,38 MiB al cerrar Docker
(`sysctl vm.swapusage`). Durante esas dos entradas de 10.000, la variación
global de `Swapouts` fue 0 MiB y la de `Swapins`, 1 y 2 MiB respectivamente
(`vm_stat`, contadores convertidos a MiB enteros). El sistema puede seguir
usando memoria comprimida y leyendo archivos mapeados. Un valor alto de
swap ocupado por sí solo no demuestra paginación durante la consulta.

Una primera medición de 1.000 coincidió con el final del precálculo del
worker y tardó 11,676 s. La de 4.000 coincidió parcialmente con la entrega
del resultado y tardó 34,101 s. Se repitieron ambas en reposo. La de 10.000
empezó después del acuse de recepción del trabajo. El orden, la carga de
otros procesos y la temperatura no se controlaron. Una muestra por celda
no permite atribuir diferencias pequeñas a Docker ni aislar el efecto de
un trabajo activo.

## Continuar una conversación

Con Docker restaurado, se amplió la última entrada conservando su prefijo.
Se omitieron los 32 tokens de salida sintética al preparar la petición siguiente.

| Entrada | En caché | Evaluados | Primer token | Total con 32 de salida |
|---:|---:|---:|---:|---:|
| 10.000 | 0 | 10.000 | 97,773 s | 99,336 s |
| 10.000 | 9.996 | 4 | 0,136 s | 1,768 s |
| 10.100 | 9.996 | 104 | 2,182 s | 3,770 s |
| 10.400 | 10.096 | 304 | 4,661 s | 6,237 s |

Para el mapa, priorizar el [prefijo estable](design.md) y registrar cuántos
tokens se reutilizan en la primera pregunta, también tras usar otro asistente.
Colocar fecha, posición, consulta y resultados tras la parte estable. Medir
por separado espera de cola, primer token, lecturas de Rainmapper y tiempo
hasta una respuesta útil. El primer token podría iniciar una llamada a una
herramienta. Los tiempos de esta tabla no garantizan la latencia del móvil.

## Lotes y Flash Attention

Con Docker restaurado, se reinició el servidor para cada variante en el
puerto local 9932, sin otra instancia de Qwen. Se hizo una petición previa
de 256 tokens y luego se midieron 2.000 sin prefijo reutilizado. Se usó el
mismo método de entrada y salida. Las mediciones no incluyen arrancar el
proceso ni la petición de preparación.

| Cambio sobre el perfil de Cherry | Primer token (s) | Entrada (tokens/s) | Generación (tokens/s) |
|---|---:|---:|---:|
| Perfil habitual | 14,812 y 14,044 | 135 y 142 | 21,7 y 21,9 |
| Lote físico `-ub 256` | 18,661 | 107 | 18,5 |
| Lote físico `-ub 1024` | 13,151 y 13,110 | 152 y 153 | 20,0 y 20,1 |
| Lote lógico `-b 512` | 14,343 | 140 | 20,5 |
| Flash Attention `-fa off` | 18,488 | 108 | 19,1 |

En el control con registro detallado (`-lv 4`), llama-server informó
`offloaded 24/42 layers to GPU`, `n_batch = 2048`, `n_ubatch = 512` y
`Flash Attention enabled`. Desactivó la variante sobre filas K/V por falta
de soporte. Conservar `auto`. Al forzar `off`, los búferes de cálculo que
indicó `sched_reserve` pasaron de 177 a 2.289 MiB en Metal y de 179 a
2.269 MiB en CPU. Son reservas informadas por el servidor, no una medida
de memoria residente.

Con `-ub 1024` los búferes fueron 336 MiB en Metal y 348 MiB en CPU.
Al repetir con 10.000 tokens tardó 96,180 s hasta el primer token y 0,139 s
con el prefijo reutilizado. Se registraron 11,11 s acumulados a los 2.048
tokens y 71,81 s a los 8.192. La ventaja frente a los 97,773 s del perfil
habitual con Docker restaurado es menor que la dispersión de los dos controles
de 10.000 con Docker. Mantener el lote habitual y centrar la optimización
en los tokens que hay que procesar en cada turno.

## Método

Mac M1 Pro de 32 GiB. Servidor `b13368-7b923e60a`, Qwen4 35B-A3B GSQ RCO
Q3_K de ISTA, dos fragmentos y proyector de visión. Perfil de
[Cherry](../../assistant/map/cherry.py) con [parámetros compartidos](../../assistant/map/llama_chat.py),
contexto 65.536, una ranura, 24 capas solicitadas en GPU, mmap, carga
diferida y 2 GiB de caché de conversaciones. Mismo proceso durante las tres
series de Docker. En frío significa `cache_n=0` con el modelo ya arrancado.
El primer ensayo de 10.000 permitió caché pero procesó los 10.000 tokens.
Las series posteriores desactivaron su lectura en la primera pasada.

Para repetir, con el servidor de Cherry libre y sin usar el chat durante la prueba,
ejecutar desde la raíz del repo. Se ocupa la ranura y puede desplazarse la
caché de otros chats.

```sh
.venv/bin/python -B -m assistant.evaluation.qwen_prefill
.venv/bin/python -B -m assistant.evaluation.qwen_prefill --sizes 10000 --extend
```

El [script](../../assistant/evaluation/qwen_prefill.py) comprueba `/props` y
`/slots`, usa `/tokenize` para un corpus sintético en castellano y envía
IDs a `/completion`. Temperatura 0, semilla 42, 32 tokens de salida.
Registra una línea JSON por petición con la espera del primer token SSE,
el tiempo completo, los contadores de llama-server y muestras de memoria.
La tokenización previa queda fuera del cronómetro. No intervienen Cherry,
herramientas, HA ni la red del móvil. El ensayo aísla el coste de entrada
y no reproduce los [256 s de la conversación de Berga](investigacion.md).

## Plan para reducir la entrada en Cherry y el mapa

31/12/2026 · [Resultados de la primera prueba](#resultados-de-la-copia-en-cherry-studio-2212). Mantener el
[perfil del servidor](../../assistant/map/cherry.py) durante la comparación.

### Punto de partida

En la base local de Cherry, cruzar `ai_usage_record` (solo `invocation`) con
`message` por `message_id` y con `topic` por `topic_id`. Separar la primera
invocación de las siguientes. El mismo texto «responde unicamente hola»
dejó estas mediciones históricas en tres temas. Cambiaron los ajustes entre
ensayos y no hay una captura completa de las peticiones.

| Tema | Entrada | En caché | Sin caché | Primer token |
|---|---:|---:|---:|---:|
| Cherie · Hola | 8.170 | 0 | 8.170 | 112,966 s |
| Cherie · Hola Hola | 3.374 | 0 | 3.374 | 41,864 s |
| Mushroom Assistant · Hola como puedo ayudarte hoy | 4.545 | 2.858 | 1.687 | 23,216 s |

La revisión de Berga empezó con 10.826 tokens sin caché y 181,949 s al
primer token. Era el cuarto turno de un hilo. En cambio, la primera pregunta
de Madrona reutilizó 4.887 de 4.911. En `message.data.parts` hay ocho llamadas
a `registros` y una a `municipio`. Las diez invocaciones del modelo sumaron
85,262 s. Qwen probó especies y radios que el usuario no había indicado.
Reducir la entrada inicial por sí solo no resuelve ese caso.

### Qué se puede ahorrar

Medición local sin generar respuestas. Usar `/apply-template` con
`enable_thinking=false` y después `/tokenize` con `add_special=false` y
`parse_special=true`. Para la simulación usar ese mismo saludo, concatenar
`assistant.prompt`, dos saltos de línea y [la guía MCP](../../assistant/map/guidance.py).
Convertir `server.list_tools()` del [MCP](../../assistant/map/mcp_server.py) a
funciones con nombre original, descripción y esquema de entrada. Mantener
las ocho funciones. Se excluyen envoltorios, identificadores y herramientas
internas de Cherry, búsqueda web e historial. No restar estas cifras de las
históricas para atribuir tokens concretos a Cherry.

| Petición simulada | Tokens |
|---|---:|
| Solo saludo con plantilla | 28 |
| Con instrucciones del asistente y guía MCP | 716 |
| Con las ocho herramientas | 2.140 |
| Con las ocho, omitiendo solo los campos de metadatos `title` del esquema y propiedades | 1.887 |
| Con las ocho y borrador breve en lugar del prompt personal | 1.844 |
| Con ambos cambios | 1.591 |

Por separado, el prompt actual ocupa 475 tokens y la guía 207. El siguiente
borrador ocupa 179. Se probó únicamente en una copia de laboratorio. Antes de
adoptarlo, comprobar especialmente nombres en catalán, abstenciones, lagunas,
muestreo y separación de fuentes. Mantener la guía MCP y verificar su entrega.

> Responde en el idioma del usuario. Para datos locales exige resultado válido de Rainmapper en este turno. Conserva filtros, nunca uses el historial como evidencia. Distingue error, cero y ausencia. No inventes datos, especies, fechas, radios ni lugares. «Cerca de X» es lugar. Si falta radio o hay ambigüedad, pregunta y para. No repitas errores. Sin especie usa observaciones para recuentos, para fechas sin herramienta suficiente explica el límite. Con especie usa registros para salidas. Envíala literal y comprueba la coincidencia. Distingue observaciones de visitas. Para condiciones cita hábitat, cobertura y límites. Respeta las abstenciones del Predictor. Distingue hechos de hipótesis. Web solo como complemento, cita aparte y omite datos privados. No confirmes identidad o comestibilidad.

### Pruebas por orden de prioridad

1. **Medir sin tocar el asistente de uso diario.** Probar una copia con el
   mismo modelo, prompt, temperatura, Rainmapper y web. Una petición sintética
   por tema. Registrar por invocación los nombres y tamaños de herramientas,
   longitud del sistema, prefijo común, tokens nuevos, primer token, total y
   errores. Si hace falta inspeccionar el cuerpo, usar un receptor local
   temporal solo para la copia. Descartar contenido, cabeceras y credenciales.
   No interceptar conversaciones reales.
2. **Aislar el coste de Cherry.** Comparar la copia con y sin control del
   navegador del asistente. Mantener la búsqueda web por separado y comprobar
   que sigue funcionando. Medir aparte el coste de la web y de Rainmapper,
   retirando uno cada vez solo en controles sintéticos. No desactivar funciones
   globales para esta comparación. `chat.gen_ui.enabled` ya estaba desactivado.
   Revisar también el contexto declarado en `user_model` (128.000) frente
   al efectivo en `/props` (65.536). Corregirlo en la copia y medir si cambia
   la exposición de herramientas. No asumir que reducir la ventana acorta el prompt.
3. **Probar el borrador y los esquemas por separado.** Evitar duplicar reglas.
   La versión instalada incorpora instrucciones MCP en `assembleSystemPrompt`
   si las recibe. `applyDeferExposition` puede sustituir herramientas por
   búsqueda, inspección e invocación. Verificar el conjunto realmente enviado
   y las rondas resultantes. No dar por hecho que cargar bajo demanda compensa.
   Fuente local: `app.asar`, `out/main/streamManager-BnJEt7fS.js`. Ver también
   el [registro de herramientas de Cherry](https://github.com/CherryHQ/cherry-studio/blob/main/docs/references/ai/tool-registry.md).
4. **Cortar reintentos sin perder capacidad de investigación.** Si un lugar
   es ambiguo o falta un filtro necesario, pedirlo sin ensayar otros nombres.
   Probar el caso Madrona sin especie ni radio. Para fechas de varias especies
   comprobar si existe una lectura suficiente. Si falta, documentar la carencia
   antes de ampliar el MCP. Permitir varias lecturas cuando aporten datos nuevos.
5. **Mapa.** Con el [intérprete actual](../../assistant/map/interpret.py)
   se midieron 1.217 tokens para «¿Dónde buscarías camagrocs mañana a menos
   de 30 km de Berga?» con estado inicial en español y radio 30. Usar
   `prepare` y `TOOLS` como en el prototipo. Implementar T06a
   con ese prefijo estable. Repetir tras usar Cherry, con la ranura ocupada y
   tras reiniciar. No compartir estado personal entre sesiones.

### Criterio propuesto de aceptación

Alternar control y variante, tres repeticiones por escenario. Distinguir
entrada sin caché, tema nuevo con el mismo asistente, regreso desde Cherie y
continuación. Comparar mediana y rango. Confirmar con contadores la caché real.
Objetivo exploratorio en Cherry: reducir al menos un 25 % la entrada sin
caché frente a la copia de control, sin empeorar el tiempo total ni perder
aciertos. Probar saludo, última observación de rovellons, Madrona, condiciones
para camagrocs a 30 km de Berga sin Predictor y una ampliación web con fuentes
públicas. Rechazar cifras sin consulta válida, cambios de especie, filtros
inventados, pérdida de cobertura o envío de información privada a la web.
Para el mapa mantener [T06a y A13](tasks.md).

## Resultados de la copia en Cherry Studio 2.2.12

El 31/12/2026 se creó Mushroom Lab como copia independiente. Se comprobó
igualdad de instrucciones, modelo, ajustes y servidor MCP en las tablas
`assistant`, `assistant_mcp_server` y `user_model`. Después se seleccionó
solo para la copia un proveedor de medición temporal en el Mac, con el mismo
ID de GGUF, Chat Completions, herramientas y temperatura 0,7.
Se mantuvieron los ajustes globales, incluido el control del ordenador.

Se contó la petición real de Cherry con la plantilla y el tokenizador del
servidor local. El receptor de recuento devolvió un acuse fijo. Las cifras
siguientes miden tamaño, sin inferencia. Cada tema contenía el mismo saludo
sin historial. Se excluyeron los trabajos de titulación.

| Variante | Entrada | Sin los esquemas de herramientas |
|---|---:|---:|
| Original en la copia | 4.902 | 1.286 |
| Browser apagado en la copia | 4.838 | 1.286 |
| Igual, quitando solo web | 4.076 | 818 |
| Browser apagado y web activa, sin MCP | 2.600 | 976 |
| Browser apagado, web y MCP activos, texto de 179 tokens | 4.542 | 990 |
| Igual con ventana declarada de 65.536 en vez de 128.000 | 4.542 | 990 |

El mensaje de sistema incluyó la guía MCP. Con MCP y web activos llegaron
15 herramientas, incluidas las ocho funciones directas de Rainmapper,
`web_search`, `web_fetch`, `automation_repl`, `automation_repl_reset`,
`fs_read`, `mcp_resource_list` y `mcp_resource_read`. No hubo herramientas
de descubrimiento diferido en ninguno de los dos tamaños de ventana.
Con Browser apagado, las dos de automatización siguieron presentes.

En la petición de 4.542, al retirar por separado cada grupo y volver a
tokenizar se ahorraron 681 tokens de automatización, 562 de lectura de
ficheros y 400 de recursos MCP. Los títulos de los esquemas Rainmapper
supusieron 256. Quitar los cinco auxiliares y esos metadatos conservando
las diez herramientas de consulta dio 2.643 tokens en la prueba con Qwen.
Este filtro afecta a la capacidad de abrir archivos, consultar recursos
MCP y automatizar la interfaz. No aplicarlo a un asistente de uso general.

### Primera pasada con Qwen y las diez herramientas

Se usó un intermediario temporal en el Mac exclusivo para cinco preguntas
de prueba, cada una en un tema nuevo de Mushroom Lab. Se mantuvo la guía
MCP y se filtró la lista en cada invocación. En el saludo, Browser apagado
y el texto breve ahorraron un 7,3 % frente al control de 4.902. Con el
filtro se alcanzó un 46,1 % en total. Son porcentajes de entrada.

Datos de `timings.cache_n` y `timings.prompt_n` de llama-server y reloj
del intermediario. El primer evento con contenido puede ser una llamada
a herramienta. El total suma las peticiones a Qwen y excluye lo que tardan
Cherry, Rainmapper y Exa entre ellas. La segunda entrada nueva incluye
también el formato que Cherry aplica al resultado.

| Tema | Entrada inicial | Reutilizados | Nuevos | Primer evento | Nuevos tras herramienta | Primer evento de la segunda petición | Total Qwen |
|---|---:|---:|---:|---:|---:|---:|---:|
| Solo hola | 2.643 | 0 | 2.643 | 32,12 s | — | — | 32,87 s |
| Salidas cerca de Madrona este año | 2.652 | 2.628 | 24 | 0,91 s | — | — | 3,69 s |
| Última salida por rovellones | 2.656 | 2.628 | 28 | 2,67 s | 2.031 | 22,54 s | 36,56 s |
| Camagrocs a 30 km de Berga sin Predictor | 2.671 | 2.628 | 43 | 4,08 s | 1.581 | 18,39 s | 39,63 s |
| Hábitat de Cantharellus lutescens en la web | 2.670 | 2.628 | 42 | 2,00 s | 1.112 | 12,72 s | 28,87 s |

Comprobación de `message.data.parts` y del texto de Cherry frente a las
lecturas de la copia local del Mac el 31/12/2026.

- Añadió una frase al saludo. En Madrona evitó los reintentos, pero pidió
  especie en vez de aclarar municipio y radio.
- `registros` con «rovellones» y `ficha=true` devolvió el 29/11/2026.
  Qwen acertó la fecha y añadió dos registros anteriores que no se pedían.
- `condiciones` devolvió 14 microáreas compatibles. Qwen generalizó la
  última lluvia a partir de ejemplos y calificó las condiciones de
  favorables sin justificación. Mencionó cobertura parcial sin cuantificarla.
- `web_search` usó Exa con el nombre científico y «habitat». La respuesta
  incluyó dos enlaces presentes en el resultado. No se validó cada afirmación.

### Segunda pasada y límites

Se precisó en el texto breve que ante «cerca de X» sin radio se debe
pedir municipio y radio antes de consultar, sin pedir especie. Se pidió
limitar la última salida a la primera observación y dar dos ejemplos de
condiciones con estación, lluvia y días medidos sobre el periodo.

- Madrona pidió ambos datos sin llamadas. Tras cambiar las instrucciones
  se procesaron 2.664 tokens sin caché, con 38,16 s al primer evento y
  44,49 s en total.
- Berga reutilizó 2.640 tokens y procesó 43 nuevos. Volvió a elegir 30 días
  aunque la pregunta solo indicaba 30 km. El valor predeterminado de
  [condiciones](../../assistant/map/mcp_server.py) es 15 días. Las dos
  peticiones a Qwen sumaron 66,14 s. Tras la herramienta se procesaron otros
  1.581 tokens en 28,10 s. Acertó las 14 coincidencias de 41 y distinguió
  hábitat de fructificación. Omitió que faltaba información de hábitat en
  10 microáreas y no separó la lluvia por estación. Solo se recibieron cinco
  ejemplos y los cinco tenían mediciones de precipitación en 29 de los 30 días.
- Para rovellones no exigió radio. Consultó `registros` sin filtros geográficos,
  devolvió el 29/11/2026 y distinguió observación de salida. Reutilizó 2.640
  tokens y procesó 28 nuevos. De los 61,76 s de Qwen, 35,26 s correspondieron
  a procesar los 2.144 tokens nuevos de la segunda invocación.

### Decisión

Mantener Mushroom Assistant sin cambios. El filtro supera el objetivo de
tamaño en el saludo, pero la variante falla en fidelidad y falta comparar
tiempos con el control alternando tres repeticiones. No se puede atribuir
un ahorro de segundos al filtro. Al terminar se detuvo el intermediario,
se desactivó su proveedor y se reconectó Mushroom Lab al proveedor habitual.
El filtro de diez herramientas ya no se aplica.

Para el paso 4 se probaron las fechas de observaciones sin especie, una
ficha de última observación y dos ejemplos de condiciones con sus estaciones.
La prueba de Berga comprueba 30 km y 15 días por defecto. Ver las
[medidas de tamaño, latencia y calidad](lecciones-aprendidas.md).
