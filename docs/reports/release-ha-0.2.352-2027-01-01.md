# Rainmapper HA 0.2.352 · 01/01/2027

## Alcance

- Consultar capturas propias por cuenta, con permiso independiente para todas las observaciones y otro para los setales. Mantener las coordenadas y la navegación. No se han migrado los observadores históricos.
- Proteger la administración de usuarios y la revisión de observaciones mediante Ingress en la app de HA.
- Traducir permisos, gestión de usuarios, captura y revisión al castellano, catalán e inglés.
- Carlos instala la actualización y prueba en el iPhone **Nueva observación → GPS del móvil** desde el icono de inicio y Safari. Sigue pendiente confirmar el permiso de ubicación en el dispositivo.

## Validación local

- Pasaron 139 pruebas dirigidas y las pruebas de Chrome de `tests/prediction_map_browser_check.mjs` en modo general y con `--capture`. La geolocalización móvil se simuló.
- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` finalizó correctamente con 2325 pruebas y 55 omitidas. El Python local carece de `osgeo`. No se validó la recuperación GIS real.
- Tras cambiar la versión, se verificaron los tres metadatos y seis referencias de caché. `tests/map_capture_ha_local.py` comprobó 26 huellas en la imagen reconstruida 0.2.352 para es, ca y en, con Ingress simulado y cuentas de igual nombre. Pasaron aislamiento de fotos y puntos, revocación, EXIF, precisión, altitud y microárea. El catálogo de prueba contenía 21 especies y 7 niveles en 2130 bytes.
- Sin cambios de worker, entrenamiento o precálculo.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Se compararon las dos etiquetas de GHCR con `docker buildx imagetools inspect`.

| Objeto | Huella común a 0.2.352 y latest |
|---|---|
| Índice | `sha256:9c07cfa4b005ecd1f3d5eb60ba806f1b23559142068200447f19761814196509` |
| linux/amd64 | `sha256:319010c454508a9d8af3eb90a668e5a9af7bda26ab2932254e44434b38ec923c` |
| linux/arm64 | `sha256:5328eaf4f01228e1385f546d3840ffe4f5ed09fbd384a0ee90c5b6349528fb5b` |
