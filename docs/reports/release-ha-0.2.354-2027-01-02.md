# Rainmapper HA 0.2.354 · 02/01/2027

## Setales desde la edición de observaciones

- Abrir **Gestionar zonas conocidas** en un diálogo dentro de la pestaña actual. Conservar los cambios pendientes, los archivos seleccionados y los filtros de la lista.
- Actualizar el mapa y el selector de microáreas al volver. El usuario elige la microárea y guarda la observación para confirmar la asignación.
- Mostrar el botón de regreso en español, catalán e inglés.

## Verificación local

- Pasaron 48 pruebas dirigidas de Python y `node tests/known_sites_coordinates_check.mjs`.
- En Chrome, `tests/known_sites_navigation_browser_check.mjs` comprobó la vuelta en una sola pestaña, el aviso de cambios pendientes, la conservación del borrador y del archivo, la creación de zonas y la asignación en el borrador. Pendiente probarlo en Safari tras la instalación por Carlos.
- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` terminó correctamente con 2325 pruebas, 55 omitidas. En ese entorno de Python faltaba `osgeo`.
- Se comprobaron los tres metadatos de versión y las seis referencias de caché. Con la imagen local reconstruida 0.2.354, `tests/map_capture_ha_local.py` confirmó 30 archivos coincidentes por idioma (es, ca, en) y superó las pruebas de asignación, reintento, conflicto y reversión con Ingress simulado.
- Sin cambios en el worker, el entrenamiento ni el precálculo.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Se compararon ambas etiquetas de GHCR con `docker buildx imagetools inspect`.

| Objeto | Huella común a 0.2.354 y latest |
|---|---|
| Índice | `sha256:80e0ae89e750f7805881a4a78d62e19d96ee40d4d2029055b1d0756e6316fcf3` |
| linux/amd64 | `sha256:a1b72d1aa823ecbde8a38d6f21760d943adcd3f123bde8872052300583a4b70a` |
| linux/arm64 | `sha256:5fb45df3c9fa7f5faefb49a28c3f20a6e81bbffd7e3261aec0e3770e20161ae4` |
