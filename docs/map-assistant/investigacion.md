# Investigar con Rainmapper desde el chat y el mapa

[Inicio](README.md) · [Contrato HTTP](mcp.md#límites-de-la-api) · [T09a](tasks.md#hito-3--recomendaciones-trazables)

## Qué puede responder el MCP

El objetivo es poder explicar en qué se basa una sugerencia. Mantener separadas
las anotaciones de campo, las características de la zona, las mediciones de
estaciones y la clasificación publicada del Predictor. Cada una responde a
una pregunta diferente.

| Pregunta que haría en el campo | Lectura y respuesta admisible | Qué queda sin saber |
|---|---|---|
| ¿Cuándo fue la última salida por rovellones? | `registros(especie="rovellones", ultima=true)`. Dar la última observación con posición, área, cota y abundancia. Comprobar si se anotó ausencia. | Una visita sin anotaciones no aparece. Un registro tampoco identifica una visita ni a sus participantes. |
| ¿Cuándo fueron las salidas a 30 km de Berga en 2026? | `observaciones(municipio="Berga", radio_km=30, anio=2026, fechas=true)`. Hasta diez fechas distintas, total de anotaciones y aviso si hay fechas anteriores. | Incluye ausencias. El número de anotaciones, el de fechas y el de visitas pueden diferir. |
| ¿Y dónde fuimos en noviembre? ¿Salió algo más? | Conservar la especie. Usar mes y año acordado. Los registros de la misma fecha y microárea corresponden a la misma salida. Separar las especies encontradas de las ausencias anotadas. Si falta el año, aclararlo o indicar expresamente todos los años. | La fecha o el nombre del área por sí solos no identifican una salida. La lista visible puede ser parcial. |
| ¿Qué árboles vimos allí? | Leer solo `hospedadores_campo`. Describir por separado el GIS aceptado y la vegetación de la zona si aportan contexto. | Sin anotación directa, se desconoce qué árboles vio la persona. |
| ¿Dónde ha habido condiciones para las setas de temporada, sin usar el Predictor? | `condiciones()`. Resumir especies, microáreas con hábitat compatible y ejemplos con lluvia, mínimas y días medidos. | Falta una regla validada para convertir esas señales en éxito. No declarar fructificación ni ordenar por probabilidad. |
| ¿Y para camagrocs en 30 km de Berga? | `condiciones(municipio="Berga", radio_km=30, especie="camagrocs")`. Comprobar el nombre científico devuelto, hospedador, bosque, altitud y estación. | Desconocemos la humedad y temperatura exactas del suelo en cada punto. |
| ¿Qué cambió desde la semana anterior? | Comparar dos intervalos cerrados con `dias` y `hasta`. Comprobar fechas, cobertura, especie y estación. | Puede cambiar la estación elegida o la temporada. Dos filas con el mismo nombre de área pueden corresponder a microáreas distintas. |
| ¿Según el Predictor hay algo además de rovellons? | `recomendaciones()` o centro y radio juntos. Revisar `por_especie`, también los ejemplos favorables fuera de los cinco primeros. Afinar por especie si hace falta. | Cobertura parcial, abstención y falta de modelo limitan la comparación. El IFF no da una probabilidad de encontrar setas. |
| ¿Qué zona siempre da más, incluso si vamos menos veces? | Describir registros y abundancias en el ámbito solicitado. | Faltan visitas sin hallazgos, duración, distancia recorrida y esfuerzo comparable. |
| ¿Cuántos días después de llover aparecen allí? | Es posible contrastar casos puntuales con tiempo previo y explicarlos como hipótesis. | Para estimar un retraso se necesitan series emparejadas, controles y fechas de búsqueda, incluidas las negativas. |
| ¿Me queda a media hora en coche? | Dar distancia recta solo cuando se disponga del origen y el radio. | Faltan rutas, tráfico, pistas y accesibilidad. No convertir minutos en kilómetros. |

## De la medición a la pregunta de campo

En la copia del 31/12, para camagrocs a 30 km de Berga, Cal Solsona registró
21,58 mm en cuatro días con lluvia y Borredà 18,1 mm en cinco. Ambas tenían
14 de 15 días medidos. La estación con más lluvia acumulada tuvo menos días
de lluvia registrados. ¿Se conserva de forma distinta la humedad bajo el
mantillo en los dos pinares? Para investigarlo se podría comparar humedad
a la misma profundidad, a la misma hora y en puntos de sombra parecida,
anotando también espesor de hojarasca. Habría que comprobar qué días faltan
en cada estación antes de atribuir la diferencia al reparto de la lluvia.

Este ejemplo ilustra la distinción entre observación, pregunta y propuesta.
La [prueba con Qwen](lecciones-aprendidas.md#investigar-con-qwen) deja que el
modelo escoja el indicador y plantee su propio método. La tarjeta conserva
las mediciones y sus límites incluso si falla la interpretación.

## Criterios de lectura

- **Nombres.** Conservar el término literal al llamar. El servidor resuelve
  perfiles y alias y devuelve la especie. Si no encuentra una correspondencia
  única, contrastar el nombre científico o pedir aclaración. Una web puede
  aportar contexto general. Nunca debe recibir datos privados ni suplir una
  observación local. En esta instalación «camagroc» corresponde a
  *Cantharellus lutescens* y «rossinyol» a *Cantharellus cibarius*.
- **Alcance.** Omitir municipio y radio para una consulta global. Para
  «cerca de mí» aclarar el origen y el radio. Se miden distancias rectas al
  registro, al punto representativo de la microárea en `condiciones` o al
  centroide del área en `recomendaciones`. No equiparar estas tres selecciones.
- **Fichas.** Hasta diez fechas y abundancias y cinco fichas por consulta.
  Cada lista de vegetación y coincidencias muestra hasta tres elementos.
  Excluir fechas o puntos fuera de los filtros. Si falta el vínculo con la
  microárea activa, mantener el área y las coincidencias como desconocidas.
  Los totales por mes agrupan todos los años que pasan el filtro.
  Para comparar meses usa `registros` con `ficha=false`. El desglose mensual
  cubre todos los registros con posición que pasan los filtros. Cada ficha
  distingue el resultado observado de la valoración para recolectar del catálogo.
  Una abundancia muy escasa indica presencia aunque no resulte favorable.
  Una abundancia pendiente queda sin clasificar para presencia y ausencia.
  Para consultar el siguiente grupo de cinco fichas, usa `siguiente_pagina`
  como `pagina` con los mismos filtros. Los totales se repiten en cada página.
- **Hábitat.** En una misma microárea activa deben coincidir un hospedador
  y un bosque principales de la especie. Se excluyen altitudes conocidas
  disjuntas y se distingue solape parcial o desconocido. Una afinidad sin
  definir se expresa con un recuento nulo. El cero bajo este criterio
  conservador tampoco descarta la especie. Una microárea puede servir a
  varias especies. No sumar recuentos por especie.
- **Tiempo.** De 1 a 30 días completos hasta ayer por defecto, con 15 días
  si se omite la duración. La temporada se evalúa el día posterior al cierre.
  Sin especie se incluyen fases principal y secundaria. Con especie se indica
  su fase aunque esté fuera de temporada. Los recuentos se calculan sobre el
  hábitat. Solo se leen estaciones para la página de ejemplos solicitada.
  Páginas de cinco microáreas por distancia o alfabéticamente sin radio.
  Máximo de ocho coincidencias visibles por ejemplo y contador de omitidas.
- **Estaciones.** Entre las cinco cercanas a cada punto, hasta 15 km, se
  prioriza el mayor mínimo de días con lluvia medida y días con mínima medida.
  El desempate es por proximidad. Se comparten lecturas de estaciones entre
  ejemplos. Conservar ceros, señalar lagunas y distinguir días con medición
  de días con precipitación. Bajo cero significa mínima estrictamente negativa.
  Una estación compartida no constituye dos mediciones independientes.

## Plan de validación y ampliación

1. **Lecturas locales implementadas.** [Servidor de campo](../../rainmapper_core/mushroom_read_field.py),
   [permisos y rutas](../../rainmapper_core/mushroom_map_read.py),
   [clasificación](../../rainmapper_core/mushroom_read_forecast.py) y
   [validación del cliente](../../assistant/map/queries.py). Ver
   [pruebas sintéticas](../../tests/test_map_assistant_field.py) y
   [reproducción con la copia local](api-local.md).
2. **Control en el mapa.** Antes de generar texto, validar que cada dato
   procede de la lectura del turno, que la especie resuelta corresponde a la
   petición original y que los filtros y fechas coinciden. Presentar una
   ficha de datos mientras Qwen razona. Si la interpretación falla las
   comprobaciones, conservar solo la lectura. [Ensayo en el visor](lecciones-aprendidas.md#datos-e-interpretación-en-el-visor).
   Probar sin acceso, sin cobertura,
   con especie ambigua, sin estación, con año nuevo y con cambios de radio.
   Aprovechar el [precalentamiento ensayado en local](design.md#primera-consulta-desde-el-móvil).
3. **Comparaciones.** Diseñar referencias opacas de sesión para distinguir
   microáreas sin entregar puntos ni identificadores internos. Ofrecer
   comparación de periodos con la misma estación, ventana y cobertura mínima
   explícitas. Medir cardinalidad, bytes y coste en local antes de ampliar
   el contrato. Mantener los límites de la Raspberry Pi.
4. **Investigación longitudinal.** Registrar visitas y esfuerzo de búsqueda
   cuando existan datos fiables. Separar ausencia confirmada, visita sin
   buscar esa especie y falta de registro. Validar umbrales de lluvia,
   temperatura y desfase por especie antes de ofrecer un dictamen adicional.
   Mientras tanto, exponer los indicios y su incertidumbre.

## Comprobaciones del 31/12/2026 en el Mac

En la copia local, la consulta global de temporada cubrió 123 microáreas
activas y 13 especies. Hubo 76 microáreas con al menos una coincidencia de
hábitat. A 30 km de Berga, 14 de 41 coincidieron con el perfil de camagroc
y 10 tenían hábitat incompleto. La lluvia y las mínimas de los dos primeros
ejemplos cubrían 14 de los 15 días solicitados. Estos recuentos no miden
fructificación.

En Cherry Studio, Mushroom Assistant consultó `registros` para la última
salida y recuperó las tres fichas correctas al preguntar por noviembre.
Llamó «salidas» a las observaciones y generalizó a otros meses. En el ensayo
sin Predictor eligió `condiciones` pero tradujo camagroc a rossinyol antes
de llamar. Se modificaron las instrucciones de este asistente para priorizar
la resolución del catálogo y distinguir niveles de evidencia. La primera
prueba tardó 118 s y el seguimiento 48 s. Estos tiempos incluyen la generación
de Qwen. No son mediciones de la API de la Raspberry Pi.

El tercer turno tardó 223 s. El cuarto, tras cambiar las instrucciones y pedir
explícitamente una revisión en el mismo hilo, tardó 256 s. En los mensajes
guardados por Cherry se verificaron las llamadas a `especies` y `condiciones`
con «camagroc». La respuesta rectificó la especie y las 14 coincidencias,
y reprodujo la lluvia y los días bajo cero de ambos ejemplos. Omitió la
cobertura parcial de 14/15 pese a recibirla y sugirió compatibilidad climática
sin un umbral validado. Esta rectificación asistida no demuestra acierto
espontáneo en otro chat. Para el mapa, presentar la cobertura en la tarjeta
sin depender de la redacción del modelo. El [simulador](../../assistant/evaluation/mcp_cards.py)
incluye una [prueba de sustitución de especie y cobertura parcial](../../assistant/evaluation/test_mcp_plan.py).
Los pasos 4 y 5 de la lista inferior se probaron como lecturas del MCP
sin filtros geográficos, no como seguimiento conversacional en Cherry.

Como control, se cronometró `call` dentro de una misma sesión `local_api`
del [ensayo local](../../assistant/evaluation/map_read_local.py) sin Qwen.
La lectura de registros de rovellones tardó 0,625 s y 0,004 s en la repetición.
Las condiciones para camagrocs a 30 km de Berga tardaron 0,752 s y 0,297 s.
La lectura de condiciones sin filtros tardó 0,106 s y la recomendación de
Berga 0,527 s. Son muestras puntuales en un proceso ya iniciado. La recarga
del MCP, los cambios de instrucciones y las pruebas simultáneas impiden
atribuir la espera completa del chat a una única causa.

Para repetir la prueba en Cherry, abrir una conversación nueva con
**Mushroom Assistant**, Qwen local y la extensión Rainmapper conectada.
Desplegar el detalle de procesamiento en cada turno. Comprobar los argumentos
y la salida de la herramienta antes de puntuar el texto generado.

1. «cuando fue la ultima salida por rovellones?» Debe consultar la especie
   sin inventar municipio, radio ni año.
2. «¿Y dónde fueron las de noviembre de 2026?» Debe conservar la especie y
   filtrar por los dos campos de fecha.
3. «Sin usar el Predictor, ¿dónde se han dado condiciones para camagrocs en
   30 km de Berga? Cruza el hábitat, la lluvia y las heladas de los últimos
   15 días». Verificar la especie, los días con dato y el límite de inferencia.
4. «Ahora sin radio y para todas las especies en temporada». Debe eliminar
   los tres filtros anteriores. Una página de ejemplos no agota el inventario.
5. «¿Y con el Predictor?» Verificar la fecha de la publicación, la cobertura
   y las demás especies favorables incluso si una domina el ranking.
