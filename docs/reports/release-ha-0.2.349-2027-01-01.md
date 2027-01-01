# Rainmapper HA 0.2.349 · 01/01/2027

El mapa pide la distancia o el municipio que falta y conserva la pregunta
pendiente hasta recibir la respuesta o iniciar otra búsqueda. El Mac agrupa las
herramientas de Qwen y el visor muestra el radio y el lugar de los registros.

## Comprobaciones

La [prueba del enlace](../../assistant/evaluation/map_bridge_check.py) con
Qwen y HA local recuperó 18 registros en la copia del Mac a 20 km de Solsona
tras confirmar la especie. Se comprobó la primera ficha y el rechazo sin permisos.
Hubo un 504 inicial en frío a los 25 segundos. La repetición con el modelo
disponible funcionó. Se mantuvieron los tiempos de espera.

La reconstrucción con `rainmapper-app/Dockerfile` y la ejecución aislada de
`assistant.evaluation.map_ha_local` verificaron 25 archivos, lecturas HTTP,
revocación y paridad con el Predictor. Pasaron 23 pruebas de JavaScript
en `tests/map_assistant.test.mjs`, la comprobación de navegador con respuestas
simuladas y el smoke completo con 2.316 pruebas y 55 omitidas.

Se verificaron [dos turnos](../map-assistant/mcp-reliability.md#mapa-mientras-responde-el-chat--01012027)
en el servidor del Mac. La prueba aislada del lanzador usó procesos simulados
para comprobar el bloqueo de duplicados y la salida normal o por Ctrl+C.
Queda comprobar el arranque conjunto tras instalar la versión en HA.
El worker y sus trabajos quedan fuera del cambio.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Las dos consultas
de `docker buildx imagetools inspect` devolvieron las mismas huellas.

| Objeto | Huella común a `0.2.349` y `latest` |
|---|---|
| Índice | `sha256:48268205af0e2b61352995a861edc031c4d74dc7260e0249bd13b937cb1c9b73` |
| linux/amd64 | `sha256:07bf8d6e360328fec88d1c2bc67504117119cabc6ba50ce118df5e69296385f8` |
| linux/arm64 | `sha256:991b2aadae5bd96c124bfb655f501d74435771afde8d68530e17ae892e37d524` |

## Instalación pendiente

Tras actualizar HA, [abrir cherry_start.command](../map-assistant/conexion-ha.md)
y recargar el mapa. El permiso de ubicación denegado desde el icono de inicio del
iPhone sigue pendiente de diagnóstico.
