# Rainmapper HA 0.2.348 · 31/12/2026

Qwen elige la consulta de observaciones y sus filtros. Se puede consultar
el conjunto de especies, indicar un año y acotar por municipio y radio o
por distancia a un punto confirmado. HA mantiene el origen GPS fuera de la
petición al modelo y comprueba los permisos del usuario.

Para nombres dudosos, [Qwen propone un perfil instalado](../../assistant/evaluation/map_field_turn.py)
y el usuario confirma. El asistente del mapa prescinde de alias manuales
de especies. El MCP independiente conserva sus alias de compatibilidad.
El visor distingue una especie desconocida, una consulta sin registros y
una espera agotada de la desconexión del enlace.

## Validación local aceptada

- Se reconstruyó `rainmapperha:map-read-check`. La prueba `assistant.evaluation.map_ha_local`
  verificó 25 huellas en el contenedor, lecturas HTTP, revocación y paridad con
  el Predictor. La copia de prueba contenía 603 observaciones y 21 perfiles.
- [Prueba del enlace](../../assistant/evaluation/map_bridge_check.py) con Qwen real
  y cuentas temporales. En 2026 a 100 km del punto de prueba [2.17, 41.39]
  se obtuvieron 100 observaciones de 7 especies. El recuento independiente
  desde la referencia municipal de Barcelona dio 102 de 7 especies en la misma copia.
- «Llanegas» produjo `unknown_species` (400). Qwen propuso *Hygrophorus latitabundus*
  y tras confirmar se recuperó la observación del 08/10/2026. Para «robellones»
  propuso *Lactarius deliciosus*. Se verificaron cinco zonas ordenadas en un radio
  de 50 km, el rechazo por permisos (403) y la desconexión del enlace (503).
- Pasaron las 22 pruebas de `node --test tests/map_assistant.test.mjs` y la
  comprobación de navegador con `tests/prediction_map_browser_check.mjs` y
  `--assistant` con respuestas simuladas.
- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` terminó correctamente
  con 2.311 pruebas y 55 omitidas. Tras la aceptación solo cambiaron las
  versiones, las referencias de caché, el historial y la documentación.
  El worker, el entrenamiento y el precálculo quedan fuera del cambio.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Tras la subida se
consultaron las dos etiquetas de `ghcr.io/cginebrosa/rainmapperha` mediante
`docker buildx imagetools inspect`.

| Objeto | Huella común a `0.2.348` y `latest` |
|---|---|
| Índice | `sha256:79e7354bea437778b987e36346cd1832b2d4d8f258ad754ce18accbf554fe735` |
| linux/amd64 | `sha256:7931bedcf7703e270eb91e8b9c0d7abb9181c2dcd9dfa08eb6f13da34294769e` |
| linux/arm64 | `sha256:d3fbfd737d068a3c7713e912cdad26318db06cd964592b51d8b9a73fb826acab` |

## Pendiente en HA real

Instalar en la Pi, [reiniciar el enlace del Mac](../map-assistant/conexion-ha.md)
y probar las consultas desde el iPhone. Los resultados de la copia local
corresponden a sus datos y puntos de referencia. El permiso de ubicación
desde el icono de inicio en iOS sigue pendiente de diagnóstico.
