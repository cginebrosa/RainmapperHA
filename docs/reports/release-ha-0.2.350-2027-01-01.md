# Rainmapper HA 0.2.350 · 01/01/2027

## Registro de campo

Instalación a cargo de Carlos. Activar **Registrar observaciones propias** y,
para quienes necesiten fotos, **Adjuntar fotos a observaciones propias**.
Los dos permisos empiezan desactivados incluso para administradores. Recargar
el mapa con conexión y abrir **+ Observación**. La ficha de esta versión está
en castellano. El servidor toma el nombre del usuario autenticado y, si falta,
su identificador. Se conserva el identificador de autor en los metadatos.

Seleccionar especie y abundancia. Se propone la fecha local. Al importar una
foto con fecha legible se propone la de captura, respetando la corrección
manual. Elegir GPS de la foto, GPS del móvil o un punto en el mapa. La lectura
de metadatos está limitada a JPEG y depende de los datos que entregue el
navegador. Se guarda una copia JPEG de hasta 1600 píxeles por lado y 1 MiB,
sin EXIF. **Añadir otra aquí** conserva punto y fecha.

Abrir el mapa antes de salir para preparar el formulario en el navegador.
Sin red se puede reabrir la ficha en la misma dirección y cuenta. El fondo
cartográfico requiere conexión. Un borrador sin punto se completa en
**Pendientes**. Evitar borrar los datos del navegador hasta confirmar la
recepción. Los pendientes están en IndexedDB, separados por cuenta, en el
perfil del navegador. La sincronización se hace con la página abierta.
El servidor comprueba los permisos y conserva un identificador por autor
y captura para deduplicar reenvíos.

La tabla de observaciones y el detalle del mapa identifican la captura como
pendiente de validar. Se usan los valores `draft`, `review` y la calidad inicial
0,75 del editor. La revisión de microárea, altitud y GIS sigue en el editor
existente. No se asigna automáticamente una zona ni se lanza entrenamiento.

## Evidencia local

- `node tests/prediction_map_browser_check.mjs local-apps/wunderground/code/vendor/maplibre-gl.js local-apps/wunderground/code/vendor/maplibre-gl.css --capture`
  pasó en Chrome con datos simulados a 390 × 844. Incluye GPS, foto sin
  posición, punto manual, reintento tras 503 con los mismos bytes, otra especie
  en el punto, reapertura sin red y envío, GPS no disponible, completar borrador,
  foto con GPS y fecha, falta de espacio simulada y retirada de la sesión.
  También pasó la comprobación general sin `--capture`.
- `docker build -f rainmapper-app/Dockerfile -t rainmapperha:map-capture-check .`
  y `.venv/bin/python tests/map_capture_ha_local.py`. Contenedor nuevo aislado
  con 16 huellas coincidentes y datos temporales. Catálogo de fábrica con 21
  especies y 7 abundancias en 1841 bytes. HTTP, permisos, foto, identidad,
  repetición, estado de revisión y revocación correctos.
- El primer smoke quedó bloqueado en ocho pruebas de sockets y detectó una
  expectativa desactualizada del buscador de usuarios. Tras actualizar esa
  prueba y permitir sockets locales, `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh`
  pasó con 2319 pruebas, 55 omitidas. Incluye `tests/test_mushroom_capture.py`.
- Pendiente la [prueba de campo](../map-assistant/captura-rapida.md) con dos
  personas, las fotos del iPhone y el permiso desde el icono de inicio en iOS.

## Publicación

Carlos delegó la decisión de publicar tras las pruebas locales y reservó la
instalación para él. El script `./scripts/build-push-ha-image.sh` terminó con
código 0. Las consultas `docker buildx imagetools inspect` de
`ghcr.io/cginebrosa/rainmapperha` dieron las mismas huellas para ambos tags.

| Objeto | Huella común a 0.2.350 y latest |
|---|---|
| Índice | `sha256:1598c0c97f1f6cef7b12f20a7db2b806e2d368d6434b90244d54d7073e7e9b2f` |
| linux/amd64 | `sha256:46cbf1a4d1303ec79e6312bbeb8d6ef1d3c5951d6a6973671e3fef504732d2a5` |
| linux/arm64 | `sha256:e96411bb157846a3b3fbb712fc74ca82b75ae4b022884326db7365bb68e7737b` |
