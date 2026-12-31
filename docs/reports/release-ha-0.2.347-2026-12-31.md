# Rainmapper HA 0.2.347 · 31/12/2026

El asistente de solo lectura usa la sesión del mapa para consultar Rainmapper
en HA. Qwen y el dictado se ejecutan en el Mac por un enlace independiente
del worker y de Cherry. La instalación conserva los permisos existentes.
El asistente requiere vinculación y permiso individual.

## Validación local aceptada

- Se reconstruyó la imagen local y se ejecutó `assistant.evaluation.map_ha_local`.
  Se comprobaron 25 huellas SHA-256 dentro del contenedor, la plantilla vacía
  de observaciones, las lecturas HTTP, la revocación y la paridad con el Predictor.
- Con el servidor de prueba de `assistant.evaluation.map_bridge_check`, cuentas
  temporales y Chrome a 390 × 700 se confirmó la especie y se mostraron 5 de
  14 zonas en 100 km. En ambas vistas quedaron 7 px entre la pregunta y el título.
  Con el panel cerrado, la desconexión se vio a los 30,6 s y la recuperación a los
  60,6 s desde el inicio del ensayo. El intervalo de consulta es de 30 s.
- Pasaron `tests/map_assistant_browser.mjs` mediante el visor de prueba,
  20 pruebas de `tests/map_assistant.test.mjs` y 5 de `tests/test_map_assistant_bridge.py`.
  `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` terminó correctamente
  con 2.304 pruebas y 55 omitidas. Tras la aceptación solo cambiaron metadatos,
  referencias de versión en los dos visores y documentación.
- No se modificó el worker ni se lanzaron entrenamientos o precálculos operativos.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Se compararon ambas
etiquetas de `ghcr.io/cginebrosa/rainmapperha` mediante
`docker buildx imagetools inspect` después de la subida.

| Objeto | SHA-256 común a `0.2.347` y `latest` |
|---|---|
| Índice | `sha256:e86da73a937817241808a33eba5e25185dfe051ce1b118e323ba86d63b51d28a` |
| linux/amd64 | `sha256:2b7ed59f9cfa2d067504ef5e4f92f86193331868ac39b793bc4d10cd5f34cc98` |
| linux/arm64 | `sha256:8d9b95e57c8a1244843e5b1a367c44fc0cb6e652b471360718d29b436b82094b` |

## Pendiente en HA real

Instalar la actualización, [vincular el Mac y conceder acceso](../map-assistant/conexion-ha.md)
y comprobar desde el iPhone el acceso externo, los datos de HA, el dictado,
la lectura en voz alta y la recuperación del enlace. La prueba local no acredita
la conexión con la Raspberry Pi ni el audio en Safari.
