# Qué funcionó al optimizar Qwen, Cherry Studio y llama.cpp

[Inicio](README.md) · [Mediciones](benchmark-qwen.md) · [Pruebas del mapa](prototype.md) · 31/12/2026

**Para repetir el montaje con otro modelo, conservaría tres decisiones.** Preparar el principio del mensaje antes de preguntar, pedir al modelo una consulta concreta y mostrar los datos autorizados en cuanto llegan. Después, dejar que el modelo los interprete. Separar comparación, pregunta y método permitió recuperar las dos interpretaciones de hábitat que faltaban. Hubo variaciones al repetir. [Resultados y límites](#investigar-con-qwen). Ensayo en Chrome de escritorio a 390 × 844 con la copia del Mac y el prefijo preparado. Falta medir en un teléfono conectado a HA.

## Visor privado del Mac

El 31/12/2026 se ensayó la copia local con Qwen4 35B-A3B GSQ RCO Q3_K,
llama.cpp y Whisper. El visor usa la interfaz y las lecturas de Rainmapper
en un proceso de prueba del Mac. El contenedor local se validó por separado.
No se consultó HA real ni se publicaron servicios en Internet.

1. Con la copia local disponible, abrir `mapa_password_local.command` en el Mac.
   Solo crea el perfil de prueba de `carlostest` en `local/runtime/map-assistant/preview/`.
   Conserva el rol básico y habilita asistente, observaciones, Predictor e histórico
   en esta copia. No modifica las cuentas ni dispositivos de HA. Si se cambia
   la contraseña con el visor abierto, reiniciar el proceso.
2. Con llama.cpp en el puerto local 9931, ejecutar
   `.venv/bin/python -B -m assistant.evaluation.map_private`. Abrir
   `http://127.0.0.1:8128/`. Para añadir el móvil, arrancar el mismo comando
   con `--iphone NOMBRE_CORTO` y abrir por Tailscale la URL HTTPS que imprime.
   Requiere MagicDNS, certificados habilitados y los recursos MapLibre y
   Whisper locales indicados en `map_private.py`. El nombre del Mac figura
   en el registro público de certificados. La clave exportada solo se usa
   en un directorio temporal. El servidor limita el acceso a las direcciones
   del Mac y del móvil seleccionado al arrancar. Parar con Ctrl+C al terminar.
   Las sesiones se descartan al cerrar el proceso. Los ajustes generales de
   Tailscale permanecen activos.
3. En español, probar «Muéstrame la última observación de níscalos» y
   «Muéstrame las zonas favorables del Predictor para rovellones». Son
   órdenes directas del visor. Las referencias del Predictor son aproximadas.
   Para probar Qwen, preguntar «¿Cuándo fue la última salida por rovellones?».
   El GPS sirve para marcar la posición. Para filtrar las lecturas por radio,
   indicar municipio y kilómetros. El visor de prueba no ejecuta trabajos
   del predictor ni conserva cambios en los ajustes del dispositivo.

Medición reproducible con `.venv/bin/python -B -m assistant.evaluation.map_private_check
--qwen --wav ARCHIVO.wav` usando audio sintético PCM mono de 16 kHz y 16 bits.
La prueba usa una cuenta efímera y verifica que la revocación impide leer
observaciones y llamar al modelo. El registro y la ficha coincidieron.
Se comprobó el certificado por HTTPS desde el Mac. Los tiempos siguientes son
de HTTP local con el modelo ya cargado y sin el coste de dibujar el mapa.

| Medición | Primera ejecución | Segunda ejecución |
|---|---:|---:|
| Lectura de observaciones para el mapa | 0,04 s | 0,05 s |
| Zonas del Predictor | 0,05 s | 0,05 s |
| Hábitat de camagrocs a 30 km de Berga | 0,29 s | 0,28 s |
| Transcripción de la misma frase | 1,87 s | 2,40 s |
| Preparar el prefijo del modelo | 1,67 s | 0,37 s |
| Primer dato de la consulta con Qwen | Sin medir | 3,79 s |
| Respuesta completa con Qwen | 12,59 s | 9,77 s |

La entrega progresiva adelantó el dato 5,98 s en el segundo ensayo.
Con dos muestras no se puede atribuir la variación a la caché ni garantizar
el objetivo en móvil. Medir aparte la apertura inicial del mapa. El archivo
`01d.geojson` de la copia pesaba 18 849 074 bytes. Quedan pendientes los
tiempos y el GPS del iPhone, además de la conexión a HA real.

### Dictado de topónimos en el iPhone

El 31/12/2026, la captura del iPhone mostró «¡Muestrame a línea!» en el
campo editable antes del envío. En el Mac, añadir Alinyà a una lista de
lugares en `assistant/map/transcribe.py` no resolvió las tres pruebas
sintéticas del nombre. Dar ejemplos breves de órdenes completas en
`initial_prompt` sí ayudó a separar el verbo del lugar en castellano.

Con `ggml-small.bin` y la función `map_private.transcribe` se probaron 12
frases sintetizadas con `say` y convertidas a PCM mono de 16 kHz.
«Muéstrame Alinyà» con Mónica y Montse y «Muéstrame Aliñá» con Mónica
dieron «Muéstrame Alinyà». También interpretó «Muéstrame a línea» como
Alinyà. Conservó «la línea» y «la distancia en línea recta». Reconoció
Girona, Olot, Manresa, Tremp y Vic. Escribió «Bergá», que el mapa normaliza
a «berga». La muestra es pequeña y los nombres del contexto pueden sesgar
el resultado. Mantener la revisión del texto antes del envío.

Tras el cambio, el usuario confirmó que el dictado de «Alinyà» funcionó
con su voz en el iPhone. Es una confirmación puntual de ese topónimo.
El visor privado inicia el transcriptor en cada dictado, así que el cambio
se aplica sin reiniciarlo.

### Cuando el mapa no encuentra un nombre

El 31/12/2026, con «Sant Iscle de Vallalta» escrito correctamente,
`map-site` devolvió 400 y `municipality` devolvió 200 en la copia del Mac.
La primera consulta solo buscaba lugares guardados. Ahora, si no hay
coincidencias guardadas, consulta el IGN y muestra la referencia municipal
aproximada. Si hay varias zonas homónimas, mantiene la ambigüedad. La prueba
de HA local comprueba las coordenadas contra el IGN. Chrome usa coordenadas
sintéticas para comprobar la etiqueta y el enlace de Google Maps.

Por separado, las voces sintéticas Mónica y Montse produjeron «Santíscle»
y «San Isclade». Tras incluir la orden completa en el vocabulario de Whisper,
ambas reconocieron «Sant Iscle de Vallalta». Queda por comprobar el dictado
real de este nombre en el iPhone.

## Referencias del mapa y preguntas de seguimiento

El 31/12/2026, en Chrome a 390 × 844 con Qwen y `--field-copy`, la pregunta
de hábitat de Berga mostró la lectura a los 7,36 s y la interpretación a los
15,91 s. Tras acotar a siete días, «¿Otra hipótesis?» tardó 6,01 s y 13,65 s
respectivamente. Son muestras individuales con el prefijo preparado. Se
conservaron filtros, se volvió a leer la fuente y se pidió una hipótesis y una
medición que compartiesen un factor. Ese control ayuda a descartar respuestas
inconexas. No comprueba que la explicación sea cierta ni que sea inédita.

Para atajos como mostrar la última observación, el visor consulta directamente el servidor.
Así evita una generación de Qwen y mantiene las coordenadas fuera del modelo.
En `assistant.evaluation.map_ha_local`, la imagen reconstruida verificó 22
archivos por SHA256. La consulta de rovellones de ese día devolvió cinco
referencias en 651 bytes, incluida la del área de Alinyà. Se comprobó el
orden frente al Predictor y el rechazo al retirar el permiso de observaciones.
En otra prueba, Whisper local transcribió una voz sintética que pidió la última
observación de níscalos. Chrome abrió la ficha simulada y se validó el destino
del enlace con el tráfico HTTPS bloqueado. Quedan pendientes el recorrido unido
con datos del usuario y el tiempo real desde el móvil.

### Separar especie y periodo en el visor privado

El 31/12/2026, «Muéstrame observaciones de rovellons del mes de noviembre»
llegaba al catálogo con el periodo pegado a la especie. El atajo del visor
interceptaba la petición antes de Qwen. Se descartó mantener una expresión
por cada forma de pedir el mes. En la prueba del Mac, Qwen propone los filtros
de `mostrar_registros`. El visor contrasta el mes mediante `Intl` (es, ca, en)
y ofrece elegir año o todos los años. La selección reutiliza los filtros sin
una segunda generación. Solo la sesión autorizada del mapa obtiene posiciones.
El dictado de esta prueba privada sigue configurado en español.

Con `assistant.evaluation.map_private_check --qwen` y el prefijo caliente, las
frases con «del mes de» y «durante el mes de» tardaron 3,98 y 3,97 s en
interpretarse. Son muestras locales, sin dictado ni red móvil. La copia
devolvió 20 registros y cinco puntos para todos los noviembres, tres y tres
para noviembre de 2026. El MCP local por stdio confirmó los dos recuentos con
`registros(especie="Rovellons", mes=11)` y con `anio=2026`. La interfaz de
Cherry no participa en esta prueba. En Chrome, `--assistant --qwen --field-copy
--month-check` comprueba ambas respuestas a la aclaración con puntos simulados.

### Cuando falla el nombre dictado

En la misma copia, `map-records` aceptó «marçot», «marcot» y «marzuelo»
(38 registros de *Hygrophorus marzuolus*). «marsot», «marçots» y «marzuelos»
devolvieron `unknown_species`. Whisper local conservó «Marçot» con Mónica y
Montse en castellano y Montse leyendo la orden en catalán. En el iPhone,
el usuario obtuvo «Observaciones de Marsot.» por dictado. Con «marsot»
escrito, Qwen conservó el literal. En un ensayo aparte,
con los 39 nombres comunes de la copia y la instrucción de pedir confirmación
ante un posible error fonético, sugirió «Marçot» o «Marzuelo» en 6,91 s.
Son dos nombres del mismo perfil.

El visor privado del Mac ya agrupa los nombres por especie cuando una búsqueda
de registros devuelve `unknown_species`. Solo en ese caso pide a Qwen elegir
un grupo del catálogo por parecido fonético o escrito, con opción de abstenerse.
En la copia probada eran 18 grupos con nombres comunes (688 bytes en JSON
con escapes ASCII). El modelo recibe los nombres y el término rechazado.
El visor conserva los filtros y espera confirmación antes de consultar por el
nombre científico. El usuario también puede volver a editar la pregunta.
Whisper, el catálogo y Cherry quedan sin cambios.

En `assistant.evaluation.map_private_check --qwen`, con el prefijo caliente,
«Observaciones de Marsot.» tardó 3,32 s en interpretarse, 0,01 s en recibir
el rechazo del nombre y 4,75 s en sugerir el grupo Marçot / Marzuelo. Al
simular la confirmación, el mapa recibió 38 registros y cinco puntos. Al
revocar el permiso de observaciones, la petición de sugerencia devolvió 403.
En Chrome, `--assistant --qwen --field-copy --month-check` verifica la edición
y la confirmación con sugerencia y puntos simulados. Falta medir el ciclo
completo de dictado y confirmación con la voz del usuario en el iPhone.

### Cuando Qwen entiende la pregunta y el visor la rechaza

El 31/12/2026, ante «¿Dónde puedo ir a buscar niscalos mañana?», Qwen
propuso `buscar` con especie y día. La lista de acciones del visor privado
excluía esa operación. El HTTP 422 de `/assistant-preview/interpret` acababa
en «No lo tengo claro». Antes de retocar el prompt conviene comprobar la
acción generada, la validación del puente y la respuesta del mapa por separado.

Al admitir la acción validada y conectarla a `/read/map-forecast` con la
sesión del visor, `assistant.evaluation.map_private_check --qwen` midió
3,87 s de interpretación con el prefijo caliente y 0,02 s de consulta
en la copia del Mac. Para el 01/01/2027 el Predictor indicó
`fuera_temporada`. Ese estado no demuestra ausencia de setas. Para el
31/12/2026 la misma copia devolvió 24 zonas favorables y cinco referencias.
La prueba del navegador con Qwen y puntos simulados comprueba que al
cambiar de día se retiran los puntos anteriores. Los tiempos excluyen
el dictado, el iPhone y la Raspberry Pi.

### Separar la intención, el calendario y el catálogo

En las pruebas del 31/12/2026, `locationCommand` interpretaba «Muéstrame
Rovellón este año» como un lugar. Al probar esa frase directamente con
Qwen, propuso `mostrar_registros` con 2025. Repitió el error con «Muéstrame
Observaciones de Rovellón Este Año». El validador rechazaba correctamente
el número sin respaldo, pero la interfaz volvía a preguntar por ambos filtros.

El visor privado conserva el dictado y, para la consulta, convierte el año
actual a cifras según el calendario del mapa y las expresiones de
`Intl.RelativeTimeFormat`. Las frases con meses o años pasan a Qwen antes de
la búsqueda genérica de lugares. Si el catálogo geográfico devuelve
`unknown_place` en una búsqueda directa, el visor da a Qwen la oportunidad de
interpretar la petición. Se mantienen los controles de permisos y de filtros.

Con los nombres comunes solos, Qwen se abstuvo de sugerir una especie para
«Rovellón», incluso al pedirle que comparase nombres completos. Al incluir
los sinónimos existentes de los perfiles instalados, los 18 grupos pasaron
de 571 a 774 bytes de texto UTF-8 con saltos de línea. La lista se envía
solo al pedir una sugerencia. Qwen propuso «Rovelló / Níscalo», conservó
«Marçot / Marzuelo» para «Marsot» y se abstuvo con «Zzzzz». La sugerencia
siempre requiere confirmación.

En el Mac, con la copia local y el año 2026, «Observaciones de Rovello»
tardó 4,06 s en interpretarse y obtener 26 registros y cinco puntos.
«Muéstrame Observaciones de Rovellón» tardó 9,80 s incluida la sugerencia y
la consulta tras simular la confirmación. En otra ejecución con sesión
temporal (`assistant.evaluation.map_private_check --qwen`), la forma corta
«Muéstrame Rovellón» tardó 8,46 s de interpretación y 6,36 s de sugerencia.
Son mediciones individuales sin dictado ni espera humana. Chrome con
`--month-check` comprueba las tres frases originales con Qwen y respuestas
de mapa simuladas, incluida la conservación del año tras confirmar.

### Una abstención no equivale a condiciones desfavorables

En la copia del Mac, para *Hygrophorus latitabundus* el 01/01/2027,
las cinco áreas tenían `available=false` con motivo
`reliability_selection_abstained`. La lectura las contaba como falta de
cobertura. Se corrigió el recuento en `mushroom_read_forecast.rank` sin
cambiar el Predictor. La comprobación de `map-forecast` devolvió
`abstencion` y la de `forecast` dio cinco abstenciones y cero clasificadas.

Prueba separada de redacción con Qwen local, sin herramientas, temperatura
0,4, misma pregunta y petición de brevedad usando solo el resultado. Con
`sin_cobertura` reconstruido a partir del resultado original, afirmó que
no había zonas favorables. Con `abstencion` y cero favorables, dedujo sin
fundamento que las condiciones eran inadecuadas. Al añadir únicamente el
recuento de motivos y el número de zonas clasificadas explicó correctamente
la falta de fiabilidad. Son tres muestras individuales de esa primera prueba.

### Explicar el resultado sin retrasar los puntos del mapa · 31/12/2026

En Cherry, Mushroom Assistant ya distinguía ocho especies fuera de temporada y dos
en temporada secundaria el 01/01/2027. La copia local confirmó cinco abstenciones
para *Hygrophorus latitabundus* y cuatro para *H. marzuolus*. El desglose es diario.
El intervalo 29/12–04/01 indica la cobertura de la publicación.

Al probar en un chat nuevo «¿Qué especies tienen predicción favorable para mañana?»,
Cherry mostró una llamada a `recomendaciones(fecha="mañana")` y 1 min 52 s de
procesamiento. Qwen acertó al decir que ninguna, pero interpretó «fiabilidad» como
un problema meteorológico. El artefacto solo registraba que el selector de modelos
se abstuvo. Se precisó el nombre del contador a `abstenciones_en_seleccion_de_modelo`.
Se volvió a conectar el MCP con ocho herramientas. Falta repetir esa conversación
en Cherry con el nombre final. Un campo más preciso tampoco garantiza una respuesta correcta.

El visor privado rechazaba la búsqueda sin especie. Ahora el modelo puede indicar
`todas=true` en `buscar`. Si omite un filtro sin indicar ese alcance, se mantiene la
aclaración. El visor envía la consulta con los permisos de la sesión. Primero muestra
la lectura y los puntos. La segunda generación usa el mismo prefijo de herramientas,
temperatura 0,4, hasta 128 tokens y una única propiedad de texto. Recibe como máximo
1.800 bytes de hechos del día, sin puntos, nombres de lugar ni cuenta. Si falla, se
conserva la lectura. El texto generado no decide qué marcadores colocar.

Con `assistant.evaluation.map_private_check --qwen` y la misma pregunta, una prueba
en el Mac dio 5,07 s de interpretación, 0,04 s hasta la primera línea de la lectura
y 7,52 s desde la petición de lectura hasta completar la explicación. La preparación
previa del modelo tardó 23,88 s. La clasificación de la especie concreta de llanegues
estaba disponible a los 0,09 s de la lectura y la explicación a los 7,52 s.
Son mediciones locales con sesión de prueba. En navegador se probó el enrutado con
Qwen real y una lectura simulada. Quedan por medir la red del iPhone y HA real.

**Prueba del usuario en Safari del iPhone, 31/12/2026.** Confirmó que prefiere
recibir primero la lectura y después la explicación. En la primera versión,
la explicación desplazaba la pregunta y sustituía el dictamen por la fecha.
Conservar el dictamen arriba y añadir la interpretación debajo, también en
la lectura en voz alta. Actualizar solo el texto de la interpretación para
mantener los marcadores y las tarjetas que ya se pueden utilizar.

La captura también mostraba «en el radio actual» en una consulta global.
La API devuelve `radio_km=0` para ese alcance. Al preparar los hechos para
Qwen se sustituye ese valor por el alcance explícito, sin filtro geográfico.
Con radio positivo se mantienen los kilómetros. En una prueba con datos
del 01/01/2027, Qwen identificó todas las áreas en la consulta global.
Para Berga a 30 km devolvió únicamente «abstencion». La calidad de la
explicación varía, otro motivo para conservar siempre el resultado original.

## Resultados que justifican las decisiones

| Qué se cambió | Resultado medido | Decisión |
|---|---|---|
| Reutilizar el inicio exacto de una entrada de 10.000 tokens | Primer token en 97,773 s con 10.000 nuevos y 0,136 s con 9.996 reutilizados. Al añadir 100, tardó 2,182 s. | Mantener plantilla, herramientas y orden estables. Poner estado y pregunta al final. |
| Preparar el intérprete de navegación con un estado ficticio | La preparación tardó 12,08 s. La siguiente orden de Berga reutilizó 1.132 tokens y procesó 85 en la entrada. Interpretación completa en 4,99 s. Zoom en 2,56 s. | Pagar la preparación en segundo plano si el modelo está libre. Nunca exigir un «hola». |
| Pedir únicamente la última observación de rovellones | 3.562 → 384 bytes, 1.276 → 123 tokens de datos, **90,4 % menos tokens**. Conserva especie, alcance y última observación. | `registros(especie="rovellones", ultima=true)`. Para investigar el histórico conservar la vista completa. |
| Pedir dos ejemplos de hábitat y estaciones en Berga | Para 30 km y 15 días, 2.618 → 1.385 bytes, 1.008 → 520 tokens, **48,4 % menos**. Con 30 días, 1.012 → 520. | Conservar el recuento completo y los días medidos. Para ampliar pedir `detalle=true` desde la página 1. |
| Generar un plan, comprobar los filtros y componer fichas desde el resultado | En 11 turnos simulados emparejados, redacción libre 7/11 llamadas correctas, pista de nombres 10/11, plan inicial 11/11 turnos. El plan revisado pasó 104/104 turnos conocidos con mediana 1,37 s y p95 3,95 s. | Reservar las cifras al código. La batería sintética excluye red, HA, voz y navegador. |
| Distinguir condiciones, fechas y última observación en las instrucciones del mapa | En las cuatro preguntas de campo del Mac, primero 2/4 selecciones correctas y dos rechazadas. Tras dar prioridad explícita a las lecturas, 4/4 entre 4,72 y 5,83 s por turno tras la precarga. | Una función por intención y comprobación de la evidencia. La muestra sirve de regresión, hace falta contrastar preguntas nuevas. |

Fuentes y método en [coste de la entrada](benchmark-qwen.md), [ensayo de planes](mcp-reliability.md) y [lecturas de campo](investigacion.md). Los porcentajes de las fichas usan el JSON compacto UTF-8 tokenizado por el Qwen instalado, sin tokens especiales. El GET de registros y el de condiciones mantienen su tamaño anterior. La reducción se produce al entregar el resultado al modelo.

## Datos e interpretación en el visor

En [el ensayo de campo](../../assistant/evaluation/map_field_turn.py), Qwen elige la herramienta y los filtros. El código contrasta especie literal, municipio, año y unidades con la pregunta antes de consultar. Muestra los datos comprobados y, en otra llamada, envía a Qwen los campos necesarios en JSON, hasta 1.800 bytes. La temperatura de la interpretación es 0,4, máximo 128 tokens. La prosa libre de las primeras pruebas usaba `tool_choice=auto`. Se mantiene en registros y fechas. Para hábitat se adoptó la [salida estructurada](#investigar-con-qwen).

| Pregunta | Antes de solapar la preparación, datos / fin | Preparación simultánea, datos / fin | Campos acotados, datos / fin |
|---|---:|---:|---:|
| Última salida por rovellones | 6,44 / 11,49 s | 4,48 / 9,83 s | 4,65 / 9,80 s |
| Hábitat de camagrocs en 30 km de Berga | 8,26 / 15,05 s | 6,23 / 13,56 s | 6,15 / 12,81 s |
| Fechas a 30 km de Berga en 2026 | 7,43 / 13,80 s | 6,03 / 11,86 s | 5,91 / 12,21 s |
| Especies de temporada en el mismo radio | Sin medir | 4,92 / 11,90 s, solo datos | 5,35 / 13,62 s |

Cada columna es una ejecución por pregunta, en orden fijo. Se midió desde enviar hasta dos fotogramas después de visualizar los datos y de terminar el turno. La preparación previa del prefijo tardó respectivamente 2,24, 1,16 y 2,61 s, fuera del cronómetro y con el servidor en marcha. En la segunda columna se solapó el arranque del servidor de pruebas del Mac con la selección de herramienta y se redujo la espera al cerrarlo. En HA el servicio ya estará en marcha. Ese ahorro local no se puede trasladar al móvil.

En la segunda tanda faltó la interpretación de temporada. En una repetición directa Qwen calificó los ejemplos como los más completos, algo que no podía deducir de la muestra. Las dos estaciones tenían 14 días medidos de 15. Para la tercera tanda se limitaron los campos y se pidió comparar lluvia o heladas y proponer una comprobación de campo. Se presentó una interpretación en los cuatro casos. La prueba comprueba datos visibles y presencia de texto, no su exactitud semántica. Los controles léxicos pueden descartar cautelas válidas y dejar pasar errores expresados con otras palabras.

Como referencia, en la primera pasada de [Chrome con lecturas](../../tests/map_assistant_browser.mjs), sin interpretación posterior, la precarga de 2,46 s llegó tras las pruebas de Python con el mismo prefijo. La ficha de rovellones tardó 6,535 s, el hábitat 8,429 s y las fechas 7,665 s. Todos los ensayos del visor excluyen voz, tránsito a la Raspberry y trabajo en cola. Las dos zonas de navegación del prototipo siguen siendo una simulación.

### Cómo comprobar el contenido

Además de cronometrar el visor, revisamos las interpretaciones de una repetición directa en el Mac. Para camagrocs en 30 km de Berga, una estación registró 21,58 mm de lluvia y dos días con mínima bajo cero. La otra registró 18,1 mm y un día bajo cero. Qwen dedujo una humedad parecida del terreno y descartó heladas fuertes. En la consulta de temporada colocó las heladas después de la lluvia. Los totales no dan ni la humedad del suelo, ni la intensidad de las heladas, ni la secuencia de los episodios. En otra repetición sugirió que la lluvia favorecería la fructificación. Conservar estos casos al cambiar de modelo.

El [ensayo de regresión](../../tests/test_map_assistant_field_turn.py) rechaza esas conclusiones y admite proponer la comprobación de la humedad sobre el terreno. Para valorar otro modelo, leer también el texto completo y contrastarlo con cada muestra. La presencia de números válidos no garantiza que estén relacionados correctamente.

### Resultado tras revisar las interpretaciones

Se añadieron controles para descartar inferencias de humedad, intensidad, cronología y predicción. En una respuesta directa se perdió también la sugerencia de comprobar humedad y orientación de la parcela. La última variante puede recuperar una propuesta breve e independiente al final, comprobándola de nuevo. Si falla la interpretación, la lectura permanece visible.

| Pregunta | Controles, datos / fin | Con recuperación de sugerencia, datos / fin | Interpretación visible en ambas tandas |
|---|---:|---:|---|
| Rovellones | 4,58 / 9,48 s | 4,62 / 11,20 s | Sí |
| Camagrocs | 5,66 / 12,23 s | 6,56 / 12,98 s | No |
| Fechas | 5,90 / 11,00 s | 5,60 / 11,63 s | Sí |
| Temporada | 4,95 / 11,50 s | 5,03 / 11,92 s | No |

Preparación previa de 2,28 y 3,01 s respectivamente. La recuperación funciona en pruebas controladas. No se observó una mejora en el visor. Por privacidad el navegador solo registra tiempos y presencia de interpretación, de modo que no sabemos qué texto se descartó en cada caso. Conviene ensayar por separado una comparación y una propuesta de campo generadas en la misma llamada, y comprobar cada una con datos nuevos. Se mantiene abierto el objetivo de experiencia completa en móvil.

### Investigar con Qwen

Pedir JSON solo en el texto de la herramienta falló en los dos ensayos iniciales. Qwen siguió respondiendo en prosa e incluso atribuyó a los pinares distinta humedad. Al indicar el formato en la petición al [servidor](../../assistant/map/interpret.py), Qwen devolvió por separado el indicador, una pregunta y el método de campo. Se mantuvo la lista de herramientas y su orden para reutilizar el prefijo. La segunda llamada usa `response_format=json_schema` y `tool_choice=none`. En dos turnos directos se reutilizaron 1.660 tokens al elegir la consulta y 1.805 y 1.798 al interpretarla.

El [adaptador de investigación](../../assistant/evaluation/field_research.py) entrega el primer hábitat de cada ejemplo, hasta dos, y solo las mediciones comparables. Omite las etiquetas de áreas y estaciones en esa proyección. La pregunta original puede contener el nombre de un municipio. El modelo elige entre lluvia acumulada, días con lluvia y días con mínima bajo cero, salvo petición expresa de un indicador. El visor toma los valores y denominadores de las estaciones leídas. Qwen redacta la pregunta y cómo comprobarla. Se revisan de forma independiente para conservar una si la otra falla.

Para aceptar un contraste se exigen dos estaciones con nombres distintos y el mismo número positivo de días medidos para ese indicador. Una lectura de cero es válida. El mismo recuento no garantiza que las fechas medidas coincidan. Sin datos comparables queda la investigación de hábitat. Los controles de texto no demuestran que la propuesta sea científicamente válida. Revisar si introduce una premisa falsa, otra especie o bosques ajenos a la muestra. En pruebas directas aparecieron también una palabra en inglés y errores de concordancia.

| Chrome con datos del Mac | Datos visibles | Fin del turno |
|---|---:|---:|
| Última observación de rovellones | 4,28 s | 9,30 s |
| Camagrocs a 30 km de Berga sin Predictor | 6,48 s | 14,41 s |
| ¿Y en los últimos 7 días? | 6,55 s | 12,71 s |
| ¿Y las heladas? | 6,64 s | 12,38 s |
| Fechas en 2026 a 30 km de Berga | 5,76 s | 12,37 s |
| Especies de temporada en el mismo radio | 5,07 s | 12,37 s |

Una tanda en orden fijo, 2,49 s de preparación previa fuera del cronómetro. El [ensayo](../../tests/map_assistant_browser.mjs) registró interpretación en seis turnos. Las dos consultas iniciales de hábitat conservaron 14 de 15 días medidos y la repregunta sobre heladas, 6 de 7. El navegador comprueba el contenido visible sin guardar el texto libre. No equivale a certificar seis conclusiones correctas. En un ensayo directo Qwen propuso comprobar humedad del suelo y espesor de hojarasca en parcelas de pino rojo. Sigue abierta la comparación temporal de la misma estación y la validación con dispositivos físicos.

En la segunda pasada, con preparación de 0,49 s, los seis resultados tardaron 4,85–7,02 s. Hubo cinco interpretaciones. En el caso de temporada se conservaron los datos y falló la nueva comprobación que exige interpretación. Esa repetición quedó interrumpida antes de las pruebas de navegación. La duración del turno por sí sola habría ocultado la regresión.

#### Qué cambió al probar especies nuevas

Las siguientes pruebas se hicieron por API local y se contrastaron con `condiciones` del MCP, sin pasar por Cherry. En todas se usaron los 15 días completos hasta el 30/12. En los ejemplos con estación había mediciones en 14 días. Los recuentos se refieren a compatibilidad de hábitat.

| Pregunta | Leído en la copia | Error que reveló |
|---|---|---|
| Trompetas negras a 40 km de Vic | 6 de 31 microáreas. Los ejemplos tuvieron 20,3 y 64 mm | Qwen llamó encinar al bosque caducifolio asociado a una encina. La especie de árbol no identifica por sí sola el tipo de bosque. |
| Rovellones a 30 km de Manresa | 1 de 3. Una sola muestra | Qwen propuso comparar pino carrasco y pinar montano como si fueran dos lugares. |
| Ceps a 20 km de Berga | 5 de 24. Los dos ejemplos comparten pino rojo y pinar montano | Repitió la confusión entre árbol y bosque. |

Al agrupar cada especie, tipo de bosque y hospedador, y entregar una sola descripción cuando coinciden, aparecieron propuestas de comparar bajo copa y en claros, o al sol y a la sombra dentro de un mismo pinar. En Vic persistió el cambio de nombre de la vegetación. La versión siguiente pide mantener los nombres y evita pedir instrumentos o profundidades inventadas. La geometría de los ejemplos, la identidad de las estaciones y la precipitación histórica no permiten conocer la humedad del suelo. La pregunta de campo debe referirse a algo que se pueda investigar.

Para repetir con otro modelo, alternar los radios de Vic, Manresa y Berga, invertir el orden de las muestras y probar una estación compartida, días sin dato y lluvia cero. Revisar especialmente si la propuesta mide lo mismo que pregunta, si distingue la estación del bosque y si conserva los filtros en una repregunta. Las [pruebas sin modelo](../../tests/test_map_assistant_field_turn.py) cubren el rechazo de datos inventados, la falta de cobertura y la pérdida de acceso entre dos consultas.

#### Repetición con los hábitats agrupados

Tercera pasada en Chrome, con la suite general ejecutándose a la vez. Preparación previa de 2,60 s. Cada pregunta volvió a mostrar datos e interpretación. No usar estos tiempos para atribuir un efecto aislado a la nueva instrucción. La prueba exige que aparezca la comparación con el denominador correcto en las preguntas de hábitat, y específicamente la mínima bajo cero tras cambiar el periodo.

| Pregunta | Datos visibles | Fin del turno |
|---|---:|---:|
| Última observación de rovellones | 4,78 s | 10,76 s |
| Camagrocs en 30 km de Berga | 8,51 s | 17,10 s |
| Últimos 7 días | 8,86 s | 16,75 s |
| Heladas en ese periodo | 7,69 s | 14,20 s |
| Fechas en 2026 | 6,50 s | 15,01 s |
| Especies de temporada | 6,05 s | 13,10 s |

Los tiempos son acumulados desde el envío. La primera columna permite empezar a leer, la segunda incluye la generación y la recuperación del control. En esta pasada las fechas superaron el objetivo de 10 s para una respuesta sencilla completa. La duración real desde el móvil sigue pendiente.

#### Revisar la pregunta y el método por separado

En Manresa, con una sola muestra y sin lluvia en la entrada de interpretación, Qwen preguntó por el suelo «tras las lluvias recientes». Se le indicó que solo disponía del hábitat y se filtraron referencias meteorológicas en ese caso. Al repetir, comparó sombra y sol en el pinar sin presuponer lluvias, pero propuso medir la humedad tocando la hojarasca. En Vic preguntó por la humedad y propuso medir peso y textura.

El [control del método](../../assistant/evaluation/field_research.py#L104) conserva la pregunta si el método omite la variable solicitada o dice medir al tacto. La instrucción ahora pide repetir la variable y controlar otra condición. La coincidencia de palabras es un filtro básico. No valida el diseño experimental. Revisar también si hay medidas repetidas cuando se pregunta por cambios o retención.

Antes de estos dos ajustes del laboratorio, `PYTHON_BIN=.venv/bin/python bash scripts/smoke-test.sh` terminó correctamente (2.280 pruebas de Python, 55 omitidas). Tras ambos ajustes, `.venv/bin/python -B -m unittest discover -s tests -p 'test_map_assistant*.py'` pasó las 53 pruebas, incluidos los dos nuevos casos de regresión. Las cifras de Chrome de la tabla anterior corresponden a la ejecución previa.

Última repetición directa con `assistant.evaluation.map_field_turn.interpret`, Qwen y MCP del Mac. Cuatro consultas en orden fijo con prefijo preparado (1.660 tokens reutilizados). Cronómetro desde el inicio del turno hasta la devolución de datos y hasta terminar la interpretación, sin interfaz ni red móvil.

| Consulta | Datos | Fin | Propuesta de Qwen |
|---|---:|---:|---|
| Temporada, Berga 30 km | 4,99 s | 10,94 s | Medir humedad del suelo en ambos hábitats teniendo en cuenta la lluvia. Quedó sin precisar cómo controlarla. |
| Trompetas negras, Vic 40 km | 4,92 s | 10,32 s | Medir humedad del mantillo con exposición al sol comparable. Ambas estaciones registraron tres días con lluvia, aunque los acumulados eran distintos. |
| Rovellones, Manresa 30 km | 4,69 s | 10,05 s | Reconoció que faltaba una segunda estación comparable y propuso comparar laderas con distinta orientación en el pinar. |
| Lluvia para ceps, Berga 20 km | 4,81 s | 10,86 s | Comparar humedad del suelo al sol y a la sombra en el pinar montano. |

Las cuatro propuestas se centraron en la humedad. La siguiente prueba de calidad debería pedir una hipótesis alternativa y comprobar si la respuesta distingue lo observado de lo que falta medir. En Vic, por ejemplo, el mismo número de días con lluvia no implica la misma cantidad de agua.

### Comprobaciones de la copia local

El 31/12, `assistant.evaluation.map_read_local` completó 101 llamadas de prueba y verificó las ocho herramientas por stdio. El [ensayo de HA local](../../assistant/evaluation/map_ha_local.py) comparó 16 ficheros de la imagen reconstruida con el repositorio en un contenedor sin red, con los datos montados en solo lectura. Verificó la última fecha de rovellones, 92 registros de cualquier especie en el radio de Berga en 2026, 14 de 41 microáreas compatibles con camagroc, 10 con hábitat incompleto, la revocación y el Predictor publicado de la copia. Con todas las especies de temporada, el MCP local devolvió 30 de 41. No se ha medido el acceso al HA de la Raspberry.

## Qué probamos y qué descartamos

| Prueba | Qué aprendimos |
|---|---|
| Cerrar Docker | Con 10.000 tokens nuevos, 100,642 s con Docker en reposo, 98,886 s cerrado y 97,773 s restaurado. La prueba liberó memoria. No demuestra una mejora estable de latencia. |
| Cambiar lotes y Flash Attention | `-ub 1024` dio 96,180 s frente a 97,773 s con 10.000. En 2.000 tokens, `-fa off` tardó 18,488 s frente a 14,044–14,812 s y aumentó las reservas. Conservamos los valores automáticos. [Tabla completa](benchmark-qwen.md#lotes-y-flash-attention). |
| Alargar descripciones de herramientas | [Prueba del 30/12](mcp-dialogues.md) con 11 turnos simulados. Originales 3.178 bytes y 11 aciertos. Largas 5.424 bytes y 9. Intermedias con ejemplo 4.382 bytes y 8. También cambiaron las ayudas de parámetros. Es un resultado de aquel catálogo. |
| Forzar singular o nombre científico | [Siete plurales](qwen-api-local.md) dieron 3 fichas al terminar con el texto habitual y 2 pidiendo el singular. Preferimos enviar el nombre literal y contrastar el científico con el catálogo. Las equivalencias ambiguas se aclaran. |
| Añadir una descripción solo a `radio_km` | [Tanda breve](qwen-api-local.md), pidió el radio en 1/5 casos frente a 0/5. Un número plausible puede estar dentro del rango y ser inventado. Verificar número **y unidad** contra la pregunta. |
| Bajar la temperatura | Hubo errores incluso a 0 en los [ensayos por API](qwen-api-local.md). No se aisló el efecto sobre creatividad o exactitud. Conservamos 0,7 en Cherry y 0 en el intérprete. |
| Generar una respuesta libre después de leer datos | Qwen acertó la fecha en 28,06 s y las 14 coincidencias de Berga en 21,77 s, pero generalizó ejemplos de estación. Son invocaciones directas de laboratorio, independientes de Cherry. La respuesta del mapa separa total, muestra y cobertura. |

## Receta del servidor que se probó

Mac de 32 GiB. Verificado en `ps -axo comm,args`, `sysctl hw.memsize` y `GET http://127.0.0.1:9931/props` el 31/12. Servidor `b13368-7b923e60a`. Modelo ISTA-DASLab `Qwen4-35B-A3B-GSQ-RCO-Q3_K-00001-of-00002.gguf`. El [lanzador común](../../assistant/map/llama_chat.py) comprueba ambos fragmentos y pasa el primero a `-m`. Cherry usa `mmproj-Qwen4-35B-A3B-BF16.gguf`. El directorio de LM Studio contiene los ficheros. La inferencia la ejecuta un solo `llama-server`.

| Capa | Parámetros comprobados |
|---|---|
| Comunes | `-c 65536 -ngl 24 -np 1 --load-mode mmap --lazy-mode on --no-warmup --reasoning off --offline --host 127.0.0.1 --cors-origins http://127.0.0.1:9931 --port 9931` |
| [Cherry](../../assistant/map/cherry.py) | El atajo de Finder activa Llama Chat, el MCP local y `--ui-mcp-proxy`. Solo `./cherry_start.sh` sin opciones usa `--no-webui --no-ui-mcp-proxy`. Ambos usan visión y `--cache-ram 2048`. |
| [Llama Chat](../../llama_chat_start.sh) | Sin argumentos usa `--vision --ui-mcp-proxy --local`. Pasar opciones sustituye esos valores. Para mantener los datos del Mac, incluir siempre `--local` al personalizar. |
| [Intérprete del mapa](../../assistant/map/interpret.py) | `/v1/chat/completions`, temperatura 0, `enable_thinking=false`, `stream=false`, `tool_choice=required`, `parallel_tool_calls=false`, `cache_prompt=true`, 128 tokens máximos, uno en precarga. Comprueba modelo, ausencia de LoRA y disponibilidad de la ranura. |

La precarga de la aplicación usa el mismo esquema que el turno posterior. Es independiente del calentamiento genérico desactivado por `--no-warmup`. La caché evita recalcular el prefijo. Las herramientas vuelven a consultar los datos. Historial, caché y evidencia tienen funciones distintas.

## Cherry y los dos proxies

Seleccionar otro proveedor en una copia del asistente permite comparar qué herramientas ve Qwen. El filtro afecta a las peticiones que atraviesan ese proveedor. No modifica los pesos del modelo. Para el mapa, el cliente construye directamente la petición y prescinde de ese filtro.

En Cherry Studio 2.2.12 comprobamos en lectura las tablas `assistant`, `assistant_mcp_server`, `mcp_server`, `user_model`, `user_provider` y `preference`. Ambos asistentes usaban **Qwen local · llama.cpp**, capacidad `function-call`, streaming, temperatura 0,7, MCP manual, búsqueda web activa y tope de 100 llamadas. Top P y el límite de salida del asistente estaban desactivados. Rainmapper usaba stdio con `mcp/.venv/bin/python -B -m assistant.evaluation.map_read_local --stdio`. En el modelo de Cherry figuraban 128.000 tokens. El servidor ofrecía 65.536. Cambiar esa declaración a 65.536 en la copia dejó la misma entrada de 4.542 tokens.

- **Proxy MCP de Llama Chat.** `--ui-mcp-proxy` permite que la interfaz curse solicitudes MCP a destinos públicos. El modo de solo API lo desactiva.
- **Filtro de contexto experimental de Cherry.** El proveedor alternativo de Mushroom Lab recibió la petición de Chat Completions y conservó las ocho herramientas de Rainmapper y las dos de web. Quitó metadatos `title` del esquema, `automation_repl`, `automation_repl_reset`, `fs_read`, `mcp_resource_list` y `mcp_resource_read`. Se pierden automatización, lectura de ficheros y recursos MCP en ese perfil. El proveedor de medición quedó desactivado. El filtro temporal no forma parte del arranque.

[Prueba en la copia](benchmark-qwen.md#resultados-de-la-copia-en-cherry-studio-2212) con tema nuevo y el mismo saludo. Control 4.902 tokens. Desactivar Browser en esa copia dio 4.838. Añadir el texto breve dio 4.542 (−7,3 % acumulado). Aplicar además el filtro dio 2.643 (**−46,1 % acumulado**, −41,8 % respecto de 4.542). El primer saludo frío todavía consumió 32,87 s en Qwen. La prueba de Berga confundió kilómetros con días. **No adoptamos el filtro**. Faltan comparaciones alternadas con iguales resultados, tiempos completos y fidelidad. Para retomarlo, seleccionar un proveedor alternativo solo en la copia del asistente y volver al directo al terminar. Mantener intactos los ajustes globales. En esta revisión navegador y ordenador estaban activados globalmente y `chat.gen_ui.enabled` desactivado.

## Instrucciones que se usaron

| Texto exacto | Dónde actúa y cómo interpretarlo |
|---|---|
| [Mushroom Assistant](mushroom-assistant-2026-12-31.txt) y [Mushroom Lab](mushroom-lab-2026-12-31.txt) | Instantáneas de `assistant.prompt` leídas el 31/12. Describen los chats del Mac. Son anteriores a los nuevos parámetros compactos. La frase del laboratorio sobre fechas quedó desactualizada. |
| [Instrucción MCP](../../assistant/map/guidance.py) y [ocho descripciones, parámetros y variantes](mcp-tools.md) | El servidor publica la guía al inicializar y los esquemas al listar herramientas. En la copia de Cherry se observó la guía en la petición. Comprobar la entrega en cada cliente. |
| [Original de pruebas](Rainmapper-Qwen.txt), [detallado](../../assistant/evaluation/qwen_instrucciones_prueba.txt), [breve](../../assistant/evaluation/qwen_instrucciones_breves.txt) y [singular](../../assistant/evaluation/qwen_instrucciones_singular.txt) | Variantes de las conversaciones por API. Las pruebas nuevas de respuesta libre usaron directamente `INSTRUCTIONS` de la guía MCP. |
| [Plan y revisión](../../assistant/evaluation/mcp_plan.py) | JSON cerrado en el simulador, una revisión si el modelo solo pide radio o intención. |
| [Navegación](../../assistant/map/interpret.py) y [lecturas de campo](../../assistant/evaluation/map_field_turn.py) | Texto fijo, una llamada, parámetros explícitos y consulta validada. En campo la instrucción adicional da prioridad a condiciones, fechas y última observación. |

Una pauta transferible al siguiente modelo es separar los registros de campo, el catálogo, las condiciones de hábitat, el Predictor y las fuentes web. Para datos privados exigir una lectura autorizada en el turno. Una observación puede registrar una ausencia. Una estación con 14 días medidos de 15 deja un día desconocido. Una abstención del Predictor y un conjunto vacío tienen significados distintos. La web puede completar información general por separado, sin datos privados.

## Reproducción y cambio de modelo

Desde la raíz, en el Mac de pruebas. Usar una única instancia. El primer comando solo comprueba los ficheros. Para arrancar, si el puerto está libre, usar `./cherry_start.sh` o `cherry_start.command` desde Finder. Reservar la ranura para la prueba. El ensayo sintético modifica la caché.

```sh
./cherry_start.sh --check
curl -fsS http://127.0.0.1:9931/props | jq '{build_info,total_slots,n_ctx:.default_generation_settings.n_ctx}'
.venv/bin/python -B -m assistant.evaluation.qwen_prefill --sizes 1000 4000 10000 --extend
mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --describe
mcp/.venv/bin/python -B -m assistant.evaluation.map_read_local
MAPLIBRE=local/evidence/2026-09-27-observation-checks/observation-popup-layout
node tests/prediction_map_browser_check.mjs "$MAPLIBRE/maplibre.js" "$MAPLIBRE/maplibre.css" --assistant --qwen --field-copy
```

El último ensayo usa datos de diciembre de 2026 y una clave efímera, exclusivamente en Chrome automatizado. Renovar las referencias al cambiar la copia. [Cómo se prueba](prototype.md). Para comparar otro modelo:

1. Registrar equipo, memoria, servidor, fichero y cuantización, plantilla, capacidad de herramientas, visión, contexto efectivo y parámetros. Revisar la constante [MODEL](../../assistant/rag/llama_cpp.py), fragmentos y proyector del lanzador. Mantener la comprobación de identidad y adaptar los identificadores de tokens del [ensayo sintético](../../assistant/evaluation/qwen_prefill.py) al tokenizador. Esos valores, los lotes y las capas GPU dependen del modelo.
2. Congelar los datos, el reloj de referencia y los filtros. Comprobar el resultado del MCP antes de evaluar el modelo. Repetir saludo, rovellones, Madrona sin radio, fechas de Berga, hábitat de camagrocs, todas las especies en temporada, Predictor sin cobertura y revocación. Probar también formulaciones nuevas en castellano y catalán.
3. Alternar control y variante al menos tres veces por escenario. Separar inicio del proceso, entrada con `cache_n=0`, primer turno tras preparar, turno consecutivo, vuelta desde otro asistente y servicio ocupado. Medir por invocación `cache_n`, `prompt_n`, `prompt_ms`, `predicted_n`, `predicted_ms`, duración y bytes de cada lectura, primer evento y respuesta visible. Anotar presión de memoria y variación de swap. Con pocas muestras publicar los valores y el rango.
4. Rechazar cualquier variante que ahorre tiempo inventando fechas, perdiendo filtros, omitiendo permisos o prescindiendo de una lectura necesaria. Comparar mediana y p95 con suficientes muestras. Los objetivos del móvil son 5–10 s para consultas sencillas y 15–30 s para investigación. Repetir con HA real solo tras validar HA local, aceptar el resultado y completar la instalación por el usuario.

Para cada ensayo nuevo añadir una fila al registro con fecha, modelo y versión, entorno y datos, cambio único, control, repeticiones, resultado y decisión. Guardar aquí los resúmenes y ejemplos públicos. Excluir tokens de sesión, cabeceras, coordenadas privadas y volcados de chats.

## Próxima comparación con Local Models de Cherry

**T06b · Acordada el 31/12/2026 para después de la optimización. Pendiente de ejecutar.** Probar de verdad la carga bajo demanda, aunque inicialmente parezca preferible mantener el servidor independiente. No dar por hecho qué motor utiliza Cherry.

1. Guardar la referencia de T06a. En una copia del asistente, comparar el proveedor externo de llama.cpp con **Local Models**. Un solo modelo cargado a la vez. Conservar el perfil original y los permisos.
2. Intentar abrir el mismo Qwen4 35B-A3B GSQ RCO Q3_K de ISTA con ambos fragmentos y, si admite visión, el mismo proyector. Confirmar con procesos, parámetros y registros qué motor y versión arranca Cherry. Si no reconoce la segunda parte o no cabe, guardar el error y los ajustes efectivos. Cambiar de cuantización sería otro ensayo.
3. Medir desde el clic hasta la primera respuesta en frío, primera pregunta con modelo cargado, turno consecutivo y vuelta desde otro asistente. Anotar memoria, presión, swap, tokens reutilizados, herramientas realmente enviadas y exactitud con las mismas preguntas de Rainmapper y web.
4. Comprobar si la instancia ofrece una API local reutilizable por el mapa, si mantiene la caché, qué ocurre al cerrar Cherry y cuándo libera el modelo. Mantener el acceso en bucle local. Restituir el proveedor original al terminar y documentar el resultado, incluso si falla. No decidir por el número de procesos.
