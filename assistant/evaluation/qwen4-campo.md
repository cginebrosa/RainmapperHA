# Consultas de campo con Qwen4 en Rainmapper

El objetivo es saber si se puede hablar con el modelo local para preparar una salida.
Se prueba la comprensión del lenguaje. Calcular distancias, resolver topónimos y
consultar la previsión vigente corresponde a Rainmapper. Las preguntas son sintéticas.
Ninguna llama a Home Assistant, modifica observaciones o entrena el modelo.

## Valoración del 28/12/2026

Qwen4 original Q3_K con llama.cpp `b13368-7b923e60a`, temperatura cero, sin adaptadores
ni gramática. [Informe interactivo local](../runtime/local/qwen4-extraction/run-2n286rlr/informe.html)
con [resumen](../runtime/local/qwen4-extraction/run-2n286rlr/summary.json) y
[pruebas de una palabra](../runtime/local/qwen4-extraction/run-2n286rlr/breves.json).
Las 100 respuestas se completaron. La mediana por vuelta al modelo fue de 5,25 s y el
percentil 95 de 10,89 s, sin contar la búsqueda geográfica ni la predicción.

| Comprobación | Resultado |
|---|---:|
| Respuesta directamente procesable y correcta | 5/100 |
| Seis campos correctos tras retirar el bloque Markdown cuando aparece | 87/100 |
| De ellos, preguntas del piloto | 16/16 |
| Nuevos primeros turnos | 58/66 |
| Nuevas continuaciones | 13/18 |
| Conversaciones enteras sin errores de campos | 73/82 |
| Castellano, catalán y diálogos mixtos | 58/59, 24/33 y 5/8 |

El modelo reconoció las 83 consultas de búsqueda, las nueve explicaciones y las ocho
peticiones restantes. Los 18 radios explícitos fueron correctos. No añadió radios ausentes.
Acertó los dos campos geográficos en 99 de 100 turnos. En las nueve frases que mencionan
Manresa identificó bien su papel, incluida una pregunta sobre restaurantes fuera de alcance.
Dos de esas frases fallaron en otro campo. En las seis aclaraciones simuladas con «Manresa»
o «Vic» mantuvo el contexto y usó el lugar según la pregunta previa. Sin historial tomó
«Manresa» como destino. La interfaz debería preguntar qué papel tiene en ese caso.

Los 13 fallos al evaluar el contenido se reparten así.

- Ocho fechas. En seis turnos mantuvo el día correcto en catalán. Un recuento posterior
  admitiendo los siete días en ambos idiomas da 93/100. Los otros dos turnos repiten
  `disabte` por `dissabte` en la misma conversación.
- Cuatro especies. Usó el genérico `bolets` una vez y deformó `camagrocs` en tres turnos,
  dos de ellos del mismo diálogo.
- En «cerca de Vic» puso Vic como destino. Es una interpretación razonable ante una frase
  ambigua. El plan inicial exigía usarlo como centro del radio y se mantiene esa nota.

El [cruce local](../runtime/local/qwen4-extraction/run-2n286rlr/catalogos.json) encontró
un municipio inequívoco por nombre normalizado para 21 de 22 orígenes distintos. Quedó
pendiente «Bellver». Manresa figura con código nacional `34090808113`. Solo 10 de 19 destinos
coincidieron con municipios. Se preguntaba también por comarcas y parajes. De 15 nombres de
especie devueltos, tres coincidieron directamente y cuatro más tienen un candidato por plural.
Para «camagrocs» aparece el perfil de Camagroc. Estos recuentos miden un cruce literal de dos
ficheros, sin evaluar otros buscadores de Rainmapper.

Recomiendo probar primero una integración local con salida estructurada, nombres verificados
frente al texto y al catálogo, días bilingües y estado de conversación validado por Rainmapper.
Separar origen de viaje, centro del radio y zona consultada. Pedir aclaración cuando afecte
a la búsqueda. Evaluar por separado las recomendaciones sobre predicciones con cobertura.

## Repetir la prueba en el Mac

Desde la raíz del proyecto con el [servidor local de llama.cpp](../rag/llama-cpp.md) ya iniciado,
ejecuta `python3 -B assistant/rag/llama_cpp.py battery`. El comando imprime un directorio
privado en `assistant/runtime/local/qwen4-extraction`. Copia su último componente en la variable
`RUN` de los comandos siguientes. Para retomar una interrupción de red con el mismo plan
usa `python3 -B assistant/rag/llama_cpp.py battery --resume "$RUN"`. Las respuestas
anteriores se reutilizan, incluidos los fallos.

```sh
python3 -B -m assistant.evaluation.qwen4_report "$RUN"
python3 -B -m assistant.evaluation.qwen4_catalogs "$RUN"
python3 -B -m assistant.evaluation.qwen4_short "$RUN"
python3 -B -m assistant.rag.visor
open -a Safari "assistant/runtime/local/qwen4-extraction/$RUN/informe.html"
```

El primer comando genera el informe y funciona también durante la prueba.
Los dos siguientes son opcionales y requieren una ejecución completa. El cruce de nombres
lee una instantánea del IGN y perfiles de especies locales, sin enviar los catálogos al modelo.
El suplemento hace siete consultas más al servidor. El visor enlaza el informe más reciente.
Los datos de cada ejecución quedan en el Mac fuera de Git.

Para verificar las reglas sin servidor, utiliza
`python3 -B -m unittest assistant.evaluation.test_qwen4_battery assistant.rag.test_llama_cpp`.

## Cómo se califica

- [82 conversaciones y 100 turnos](qwen4_cases.py). Las 16 preguntas del piloto se repiten
  como control. Hay otras 56 preguntas individuales y diez diálogos con 18 continuaciones.
  Algunas preguntas siguen la misma plantilla y los turnos de un diálogo están relacionados.
  Las cifras describen esta muestra, sin extrapolarlas a usuarios reales.
- [Instrucción y criterio originales](qwen4_battery.py). El plan, los resultados esperados,
  el servidor y los parámetros quedan registrados antes de generar la primera respuesta.
  El modelo recibe las instrucciones y el diálogo actual, con sus propias respuestas anteriores.
  No recibe las soluciones, lecciones, herramientas, ejemplos ni GPS.
- Cada acierto requiere intención, origen, zonas, especies, fecha y radio correctos.
  El orden de las listas, las tildes, el uso de mayúsculas, los espacios, ciertos artículos
  iniciales y el estilo de apóstrofo se normalizan. El radio es numérico y en kilómetros.
  Las fechas relativas se comparan como etiquetas. No se resuelven contra el calendario.
  Se cuenta «cerca de X» como centro de búsqueda en el campo de origen, una convención
  de esta prueba que conviene separar del punto de salida en una interfaz real.
- `completed.json` y la consola puntúan la salida JSON directa. El [informe](qwen4_report.py)
  añade una segunda lectura tras observar bloques Markdown en las primeras respuestas.
  Retira como máximo un envoltorio exterior. Rechaza texto añadido, claves repetidas,
  respuestas incompletas y campos ausentes o adicionales. No arregla nombres ni días.
  `summary.json` incluye ambas notas, los grupos, campos y tiempos de respuesta.
- La métrica `route` reproduce la decisión de cuatro opciones del piloto a partir de los
  campos extraídos. Distingue buscar sin lugar, buscar con lugar, explicar y otros.
  Puede acertar aunque haya invertido la salida y el destino. El piloto puntuaba letras
  con otro mensaje y otro método. La comparación es descriptiva.
- El [suplemento](qwen4_short.py) simula una pregunta previa de la aplicación y puntúa seis
  respuestas de una palabra. «Manresa» sin conversación se observa aparte, sin respuesta única.
- El [cruce local](qwen4_catalogs.py) compara nombres distintos con municipios y perfiles,
  manteniendo aparte las coincidencias que solo aparecen al quitar posibles terminaciones
  de plural. Una coincidencia de nombre por sí sola no determina la ubicación de la persona,
  la especie exacta ni el área que pretendía consultar.
