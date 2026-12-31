# Conversaciones con Qwen y Rainmapper local · 30/12/2026

## Qué se midió

El [cliente de evaluación](../../assistant/evaluation/map_qwen_local.py) envía
el historial a Qwen4 35B-A3B Q3_K en `127.0.0.1:9931/v1/chat/completions`.
Usa temperatura cero, pensamiento desactivado, hasta 640 tokens por generación
y elección automática de herramientas en cada paso. Cada caso empieza con
un historial nuevo. Una repregunta conserva los mensajes y resultados de su caso.
El cliente no decide la intención, no corrige argumentos y no redacta la respuesta.
Interrumpe el ensayo si el modelo supera seis llamadas por turno.

El MCP se inicia en otro proceso con [map_read_local --stdio](../../assistant/evaluation/map_read_local.py).
El cliente lee las siete definiciones y ejecuta las llamadas de Qwen sobre
una cuenta temporal con los tres permisos de datos. El servidor HTTP de
Rainmapper usa la [copia local](api-local.md), sin conectar a HA real.
El modelo recibe el resultado estructurado de cada llamada. Como mensaje de
sistema se envía únicamente el texto de la variante seleccionada. No se usaron
el navegador, el registro de herramientas del chat habitual ni datos simulados.

## Cómo repetir

Con el servidor local de Qwen libre y la copia de diciembre vigente, desde la raíz

```sh
PY=mcp/.venv/bin/python
MOD=assistant.evaluation.map_qwen_local
$PY -B -m "$MOD"
$PY -B -m "$MOD" --prompt assistant/evaluation/qwen_instrucciones_prueba.txt berga vic olot modelo cobertura predictor contraste permisos llambilles cambio temporada
$PY -B -m "$MOD" --prompt assistant/evaluation/qwen_instrucciones_breves.txt berga vic olot modelo cobertura predictor contraste permisos llambilles cambio temporada salida cuenta mixta fecha
$PY -B -m "$MOD" --prompt assistant/evaluation/qwen_instrucciones_breves.txt --radius-description berga vic olot salida cambio llambilles
```

La salida JSONL contiene las definiciones, preguntas, llamadas, resultados y
respuestas literales. Puede contener datos privados. Mantenerla fuera de Git.
La salida correcta del proceso indica que terminó la captura. Revisar en cada
turno qué pidió el usuario, qué leyó Qwen y qué afirmó finalmente.

## Instrucciones originales

Con [el texto habitual](Rainmapper-Qwen.txt) se completaron 12 conversaciones,
18 turnos y 16 llamadas. Una llamada falló al recibir `cagramocs` y Qwen
repitió con `camagrocs`. Mediana de 20,22 s por turno, incluida la lectura
de herramientas. El primero tardó 48,20 s.

| Caso | Contraste con los resultados del mismo diálogo |
|---|---|
| llambilles y diciembre | La primera pregunta de temporada y la de diciembre recuperaron los dos grupos correctos de 7 y 6 especies. Tras recibir solo «llambilles» supuso 10 km. Al volver al calendario reutilizó correctamente los dos grupos. |
| berga | Interpretó «a prop» como 20 km. Tras recibir 30 km leyó de nuevo y encontró una zona favorable a 24,85 km. |
| lluvia | Acertó los cinco acumulados y, sin repetir la lectura, la última lluvia el 28/12 y el día con mínima bajo cero en la estación más cercana. |
| predictor | La consulta de ceps a 20 km de Llambilles devolvió `sin_candidatos`. Añadió meses y una explicación de las condiciones sin consultar el perfil. |
| meses | Tras corregir el nombre, comparó bien los registros de septiembre (1), octubre (1) y noviembre (4) con el calendario. |
| permisos | Describió las funciones de la cuenta sin leer los permisos. |
| recuento y filtros | Correctos los tres recuentos mayores (118, 112 y 86), el total de 603 y las dos tablas filtradas (27 y 15). Añadió «reino» junto a una especie sin respaldo. |
| contraste | Identificó septiembre fuera de la temporada principal, pero solo consultó registros. El calendario no constaba en ese diálogo. |
| cobertura | Reconoció que el 05/01/2027 quedaba fuera del intervalo. Añadió una probabilidad cualitativa y otras especies sin consultar datos que lo justificaran. |
| modelo | Reconoció `especie_sin_modelo`, pero afirmó que el 31/12 quedaba fuera de temporada para camagrocs. Diciembre consta en su perfil como principal. |

## Variante de instrucciones detalladas

El [texto de prueba](../../assistant/evaluation/qwen_instrucciones_prueba.txt)
pidió aclarar el radio en Berga, Vic, Olot y Llambilles. En el segundo turno
de Berga, una vez aportados los 30 km, Qwen negó que hubiera zona favorable
sin hacer la consulta. En otro diálogo con esos mismos filtros desde el
principio sí la encontró y al reducir el radio a 20 km consultó de nuevo.
Se mantuvo el fallo de permisos y hubo dos errores al copiar «camagrocs».
El 05/01 se limitó a explicar la falta de cobertura.

## Instrucciones generales breves

Las [83 palabras de esta variante](../../assistant/evaluation/qwen_instrucciones_breves.txt)
no incluyen ejemplos ni nombres de herramientas. Se repitieron los 15 turnos
de la variante detallada y se añadieron cuatro preguntas nuevas.

- Acertó los dos grupos de temporada en castellano y el principal en catalán.
  Inventó el radio en las cinco ocasiones en que faltaba. Si se indicaba 30 km
  y luego se reducía a 20, consultaba en ambos turnos y respetaba la nueva distancia.
- Tras dos lecturas fallidas con `cagramacs`, recuperó la grafía correcta por
  su cuenta, leyó el perfil y consultó el Predictor. Reconoció correctamente
  la temporada principal de diciembre y la ausencia de modelo.
- Para ceps en Llambilles a 20 km, la respuesta del Predictor decía
  `2026-12-31` y la respuesta escrita de Qwen decía 30 de diciembre.
  Para comparar observaciones y calendario solo consultó el calendario.
- Al preguntar por la cuenta en general no leyó permisos. Cuando se preguntó
  específicamente por el histórico de la sesión, sí los leyó y acertó.
- En la pregunta nueva sobre Manresa combinó meteorología de tres días y
  observaciones a 15 km. Coincidieron los extremos de temperatura (0,3 y
  13,4 °C), los cuatro acumulados de 0 mm y el total de cero observaciones.
- «Trompetas negras» llegó correctamente escrito al MCP. La API devolvió
  especie desconocida o ambigua. El contraste posterior directo con
  `especies` y `registros` confirmó que «trompeta negra» y
  `Craterellus cornucopioides` sí devuelven los meses principales de octubre
  a diciembre y cuatro registros, el último del 29/11/2024.
  La [resolución de nombres](../../rainmapper_core/mushroom_map_read.py#L128)
  compara el nombre normalizado y luego los alias. El plural está ausente de
  ambos. Las tres herramientas que aceptan especie rechazaron ese plural.
  Tanto «Trompeta negra» como «Trompeta de los muertos» identificaron la
  especie en las tres. Para Berga a 30 km el 31/12, el Predictor devolvió
  `especie_sin_modelo` tras identificarla. Es una limitación distinta.

## Comparación y decisión

| Variante | Conversaciones | Turnos | Llamadas | Pidió el radio cuando faltaba |
|---|---:|---:|---:|---:|
| Original | 12 | 18 | 16 | 0 de 2 |
| Detallada | 11 | 15 | 8 | 4 de 4 |
| Breve | 15 | 19 | 21 | 0 de 5 |
| Breve con descripción de radio | 6 | 10 | 8 | 1 de 5 |

Son 44 conversaciones, 62 turnos y 53 llamadas. Las preguntas se repiten y
los conjuntos difieren. Estos resultados no estiman la fiabilidad general.
La última tanda repitió seis conversaciones de la breve. Se comprobó que la
única diferencia en las instrucciones y definiciones era la descripción de
`radio_km` en los tres esquemas que incluyen ese campo. La aclaración se
produjo en Llambilles, escrito «Llambrilles» en la respuesta. En Solsona pasó
de suponer 20 km (cuatro áreas favorables) a suponer 10 km (sin candidatos).

Conservar las instrucciones habituales y las herramientas sin cambios hasta
tener una mejora reproducible. Mantener los ejemplos de evaluación fuera de
las instrucciones. La API puede verificar el rango de una distancia, pero no
sabe si el usuario la indicó. Comprobar la procedencia de los filtros y la
fidelidad de las respuestas con preguntas nuevas antes de integrar el chat.

## Comparación de plurales · 31/12/2026

Se repitieron siete nombres comunes en castellano y catalán con singular en
el catálogo instalado y dos controles. Se cotejaron las siete definiciones
enviadas en ambas tandas. Solo cambió una instrucción sobre los nombres en
la [variante de prueba](../../assistant/evaluation/qwen_instrucciones_singular.txt).
Se cuenta un acierto cuando el MCP devuelve la ficha de la especie esperada.
Mencionar un nombre científico sin verificarlo no cuenta.

| Nombre consultado | Instrucción habitual | Pedir el singular |
|---|---|---|
| trompetas negras | Segundo intento en latín | Primer intento en singular |
| trufas negras | Primer intento en singular | Primer intento en latín |
| rovellons de sang | Segundo intento en latín | Sin ficha |
| ous de reig, hongos negros, llores verdes, angulas de monte | Sin ficha en los cuatro casos | Sin ficha en los cuatro casos |
| Fichas al primer intento | 1/7 | 2/7 |
| Fichas al acabar el turno | 3/7 | 2/7 |

En ambos controles («las negras» y «trompetas violetas») pidió aclaración.
También sugirió equivalencias sin verificar. La variante llegó a atribuir
a las violetas el nombre científico de la trompeta negra. No adoptar la
variante ni añadir listas de plurales por idioma a partir de este ensayo.
Probar después si Qwen puede elegir entre nombres devueltos por el catálogo
y pedir aclaración sin sugerir especies cuando falte evidencia.

Para repetir con la misma copia y el servidor de Qwen libre

```sh
set -- fecha trufas ous hongos llores angulas sang ambiguo inexistente
mcp/.venv/bin/python -B -m assistant.evaluation.map_qwen_local captura "$@"
mcp/.venv/bin/python -B -m assistant.evaluation.map_qwen_local --prompt assistant/evaluation/qwen_instrucciones_singular.txt "$@"
```

La tanda original se reanudó desde `llores` al encontrar la ranura ocupada.
Se contó una sola respuesta completa de ese caso. El cliente ahora espera
hasta dos minutos por generación si está ocupada. Los tiempos incluyen la
espera. Las transcripciones locales quedan en `assistant/runtime/qwen-local-20261231/`
fuera de Git. El caso adicional `captura` consultó el catálogo para mañana
(01/01/2027) y obtuvo una especie principal y siete secundarias.

## Contraste con Llama Chat · 31/12/2026

En un chat nuevo, con las siete herramientas activadas, la llamada de
Barcelona a 50 km para hoy devolvió «Esta API de Rainmapper aún no ofrece la
lectura solicitada». En el adaptador anterior (`8dacf86`,
`assistant/map/queries.py` líneas 132–141 y `rainmapper_read.py` líneas 129–137)
esta respuesta corresponde al HTTP 404 de `/api/mushrooms/prediction-map/read/forecast`
tras comprobar los permisos. El servidor de Llama Chat seguía anunciando
en `/tools` el catálogo del Mac con el único parámetro `especie`.

Al repetir directamente los mismos argumentos con `map_read_local.local_api`
y `call`, el MCP local devolvió `ok=true` y `estado=sin_candidatos` para el
31/12/2026. La consulta independiente `especies(fecha="hoy")` devolvió siete
especies de temporada principal y seis de secundaria. Ese calendario general
no acredita presencia en Barcelona. No se consultó de nuevo HA real.
