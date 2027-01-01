# Rainmapper HA 0.2.351 · 01/01/2027

La 351 incluye el [registro desde MapLibre de la 350](release-ha-0.2.350-2027-01-01.md).
Carlos probó la ficha en local y pidió publicarla. La instalación en HA queda pendiente.

## Uso y privacidad

En Usuarios, activar **Registrar observaciones propias** y, si procede,
**Adjuntar fotos a observaciones propias**. Recargar el mapa con conexión.
Los permisos de registro y foto no dan acceso de lectura al mapa de observaciones.
**Observation map access** permite la consulta general y el acceso a setales
(`mushroom_map_known_sites.py`). La consulta limitada al autor queda pendiente.

- Elegir una especie registrada en la lista y marcar la abundancia. Se conservan
  los identificadores `obs_map_…` y la deduplicación de reintentos.
- Arrastrar o pegar una foto desde el ordenador. La copia JPEG puede contener
  los EXIF que facilite el navegador, incluida la ubicación de la foto.
  Los EXIF descartados en copias anteriores no se recuperan.
- Conservar la precisión y altitud disponibles de la fuente elegida. Intentar
  recuperar la cota del terreno si falta. Asociar una microárea únicamente
  cuando el punto esté en el interior de una sola. Revisar GIS manualmente.
- Mostrar primero la última archivada del filtro y reconocerla por la miniatura
  y los datos del hallazgo antes de restaurar o borrar. El rechazo de identificadores
  clásicos se corrigió en el visor local de pruebas, externo a la imagen HA.

## Validación local

- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` terminó correctamente.
  La suite informó de 2323 pruebas, 55 omitidas.
- `tests/map_capture_ha_local.py` verificó 20 huellas de la imagen 0.2.351
  reconstruida, 21 especies, 7 niveles y 1841 bytes de catálogo. Pasaron
  permisos, revocación, reintento, JPEG con EXIF, altitud, precisión y microárea.
- `tests/prediction_map_browser_check.mjs --capture` pasó en Chrome con datos
  simulados. Incluyó cambio de especie, borrador, captura sin conexión y fotos.
  El borrado se probó en una copia aislada conservando el vídeo compartido.
- Sin cambios en la ejecución del worker, entrenamiento o precálculo.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Se verificaron los dos
tags en GHCR mediante `docker buildx imagetools inspect`.

| Objeto | Huella común a 0.2.351 y latest |
|---|---|
| Índice | `sha256:896a210c7447b07325f42530f1a939d025dfce64a49ee48ce8792cd802d2a6b2` |
| linux/amd64 | `sha256:67e7f19ee4c0314c5480123cd7d681661e3c03bb4f2df02a6f645bd8c9110488` |
| linux/arm64 | `sha256:9db47ca9d08a4136397f320daf5a871d014bf0945c7d3779e5f4af96b2bab4ab` |
