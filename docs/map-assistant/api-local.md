# Lecturas del asistente · 30/12/2026

[Contrato, límites y permisos](mcp.md#límites-de-la-api) · [Herramientas](mcp-tools.md)

## Fuente de los datos

Qwen y el servidor MCP se ejecutan en el Mac. El [cliente de producción](../../assistant/map/rainmapper_read.py)
consulta a Rainmapper en HA por la red privada con la sesión del usuario.
No requiere una réplica actualizada en Docker. Los datos locales sirven para probar
el código antes de publicar. Las rutas de esta rama requieren una instalación compatible.

Rainmapper resuelve el lugar con su capa IGN y la especie con los perfiles
de la instalación. Una coincidencia directa tiene prioridad sobre los alias
lingüísticos. Un alias solo puede referirse a un perfil existente. Los meses
se toman del perfil y los nombres de hospedadores y bosques de los catálogos
editables. El calendario usa la fecha y zona horaria del servidor.
Si los archivos necesarios faltan o hay un error, el MCP no consulta las
plantillas del repositorio. La recomendación depende del artefacto semanal
publicado. No se recalcula al preguntar.

## Ampliación del 31/12/2026

Se añadieron [consultas de campo](investigacion.md) a la lectura local.
El ensayo actualizado pasó 96 llamadas, incluidos errores esperados, y las
ocho comparaciones por stdio. El contenedor aislado comprobó las huellas
de 14 archivos, la revocación del acceso a condiciones y la paridad del
31/12 con el Predictor. Para el 01/01 la consulta a 80 km de Manresa
devolvió `sin_cobertura` dentro del intervalo de la publicación.
El caso comprueba ese estado por separado de la clasificación del 31/12.
Las cifras siguientes corresponden al ensayo anterior.

## Cómo se verificó el 30/12

El [ensayo](../../assistant/evaluation/map_read_local.py) llamaba directamente a
las siete herramientas disponibles entonces. Usa el controlador HTTP de Rainmapper con una cuenta
temporal, un puerto de bucle local y los datos de `docker-data` y `docker-media`.
Sustituye el destino de red y traduce la ruta del registro de modelos de Docker
en una copia temporal del manifiesto. Mantiene el reloj del sistema. Bloquea el
lector del catálogo de referencia del Mac y comprueba que el gestor de trabajos
no se inicia. No se generan respuestas conversacionales.

El mismo ensayo abre otro proceso mediante `--stdio` con su propia cuenta
temporal y servidor HTTP de bucle local. El cliente MCP compara las instrucciones,
las descripciones y los esquemas recibidos con los del servidor. Compara también
una lectura por herramienta con su equivalente directo. Esta comprobación
es independiente de la batería de 87 llamadas y de la prueba en Docker.

Desde la raíz, con los dos entornos Python del Mac y la copia del 29 de diciembre:

```sh
.venv/bin/python -B -m unittest discover -s tests -p 'test_map_assistant*.py'
mcp/.venv/bin/python -B -m unittest assistant.evaluation.test_mcp_dialogues assistant.evaluation.test_mcp_plan
mcp/.venv/bin/python -B -m assistant.evaluation.map_read_local
docker build -f rainmapper-app/Dockerfile -t rainmapperha:map-read-check .
.venv/bin/python -B -m assistant.evaluation.map_ha_local
node --test tests/map_assistant.test.mjs
PYTHON_BIN=.venv/bin/python bash scripts/smoke-test.sh
```

El ensayo con datos está ligado a esta copia y al día objetivo 31/12/2026.
Cuando caduque la publicación, habrá que actualizar los casos y verificar de
nuevo las expectativas. No debe desplazarse el reloj ni reactivar artefactos.

| Herramienta | Llamadas, incluidos rechazos | Máximo de la respuesta estructurada en bytes |
|---|---:|---:|
| permisos | 1 | 106 |
| municipio | 2 | 239 |
| especies | 46 | 1282 |
| observaciones | 5 | 1584 |
| registros | 5 | 1151 |
| meteorologia | 11 | 2068 |
| recomendaciones | 17 | 3125 |

Se cumplieron las expectativas de las 87 llamadas y las siete comparaciones
por stdio. Los tamaños miden el JSON del resultado MCP, sin transporte ni
plantilla del modelo. Pasaron 52 pruebas dirigidas de Python (33 + 19) y
10 de Node. El smoke general terminó correctamente con 2.262 pruebas de
Python, 55 omitidas. Las baterías se solapan.

## Resultados de la copia local

- El 30/12/2026, en Europe/Madrid, `especies(fecha="mañana")` devolvió 7
  especies en temporada principal y 6 en secundaria para el 31/12, también
  tras retirar el permiso de observaciones. Se verificaron «hoy», «avui»,
  «mañana» y «demà» frente a fechas absolutas para calendario y Predictor.
- La copia tenía 603 observaciones, 27 de noviembre de 2024 y 15 de noviembre
  de cualquier año a 30 km de Berga.
- En la estación más cercana a Llambilles, del 23 al 29 de diciembre, se
  midieron 0,25 mm, la última lluvia fue el 28 y hubo un día con mínima bajo
  cero. Las siete filas diarias de `IQUART61` se contrastaron con Parquet.
- Para el 31/12, ceps a 20 km de Llambilles devolvió `sin_candidatos`.
  A 30 km de Berga, con todas las especies, la cobertura era parcial.
  De 20 pares zona-especie clasificados, 14 eran favorables. Los cinco
  primeros eran de rovellons. El resumen por especie incluía también un
  par favorable de ceps, confirmado al consultar solo esa especie.

## Imagen de HA local

La [prueba HTTP](../../assistant/evaluation/map_ha_local.py) recreó un contenedor
efímero sin red externa, con montajes de solo lectura y credenciales temporales.
Ejecutó el controlador de la imagen y comprobó las huellas SHA-256 de 13 archivos
frente al árbol de trabajo. El archivo de observaciones de fábrica estaba vacío.
El servidor leyó las 603 observaciones de la instalación montada.

Se verificaron los códigos 200, 400, 401 y 403, incluida la revocación en una
sesión abierta. El histórico de Manresa hasta el 08/12 devolvió cuatro estaciones
con siete días completos. La huella de ejecución del precálculo coincidió con
la publicación vigente del 29/12 al 04/01 sin sustituir el registro de modelos
ni alterar el reloj. Para Manresa a 80 km el 31/12 se clasificaron 30 pares,
22 favorables, y hubo 29 abstenciones. La entrada del día coincidió con
`lookup_active_artifact`. El gestor de trabajos del mapa permaneció inactivo.

## Preguntas y criterios

| Pregunta de control | Verificación directa |
|---|---|
| ¿Qué está en temporada mañana? | Consultar especies por fecha sin lugar. Contrastar las dos temporadas de los doce meses con los perfiles. |
| ¿Qué árboles y bosques corresponden a esta especie? | Contrastar los 21 perfiles con las referencias principales del catálogo. Incluir nombres con barra y nombres comunes. |
| ¿Cuántas observaciones hubo en noviembre de 2024? ¿Y en noviembre a 30 km de Berga, cualquier año? | Separar los dos filtros. Rechazar municipio sin radio. |
| ¿Cómo se reparten por mes los camagrocs y qué hábitat consta en la última ficha? | Contrastar los recuentos con los registros originales y excluir los campos privados de la respuesta. |
| ¿Cuándo llovió por última vez cerca de Llambilles? ¿Hubo heladas? | Comparar los siete días de la estación más cercana con el Parquet diario, sin sumar estaciones ni completar huecos. |
| ¿Qué ocurre si pido un día, tres, dos semanas, 30 o 60 días? | Comprobar el intervalo inclusivo. Rechazar 61 días. |
| ¿Qué especies tienen resultados favorables cerca de Berga? | Comparar el resumen con lecturas individuales y comprobar el día contra la entrada canónica. Los cinco primeros pares pueden ocultar otras especies favorables. |
| ¿Qué pasa sin modelo, sin cobertura o sin permiso? | Distinguir estados. Revocar observaciones en la cuenta temporal y comprobar que las lecturas protegidas se deniegan y el calendario sigue disponible. |

## Pendiente

La [evaluación posterior de Qwen](qwen-api-local.md) usa el MCP local y examina
por separado las llamadas y las respuestas del modelo. Queda resolver los
fallos de conversación. Antes de publicar, seguir el [flujo de release](../release-flow.md)
y obtener la aceptación expresa de la validación local.
