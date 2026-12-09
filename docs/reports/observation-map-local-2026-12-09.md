# Mapa de observaciones: edición local — 09/12/2026

## Resultado

Trabajo sobre `inicial`, partiendo de `a7cbdad6` (HA 0.2.342). La validación local
se documenta abajo; posteriormente el usuario autorizó publicar y el resultado
se incluyó en **HA 0.2.343**. Véase el
[recibo de release](release-ha-0.2.343-2026-12-09.md) para el smoke final, la
reconstrucción tras el bump y los manifests publicados. El worker y HA real no
se modificaron.

El mapa de una observación ocupa casi toda la ventana, con cabecera y foto
compactas, controles sobre el mapa y acciones en el pie. En móvil usa toda la
pantalla y evita que la tabla de fondo reduzca la escala del navegador.

- Buscador de lugares Photon con límite de 60 s, contador de segundos, mensaje
  de timeout, cancelación y caché acotada a 50 búsquedas. Decimales y DMS se
  resuelven localmente, sin enviar las coordenadas a Photon.
- «Cambiar ubicación» prepara coordenadas, microárea y recuperación GIS/DEM.
  Una microárea que contiene el punto se selecciona automáticamente; varias
  requieren elegir y ninguna deja la asignación vacía. La comprobación utiliza
  Polygon/MultiPolygon completos, incluidos huecos y bordes, sin depender de
  las teselas visibles.
- «Aplicar ubicación» transfiere el conjunto al borrador y mantiene abierto el
  mapa. Cerrar vuelve al formulario; guardar la observación persiste los cambios.
  La evidencia manual se conserva separada de GIS. Un error GIS impide aplicar
  el candidato y permite reintentar o cancelar sin modificar el borrador.
- El mismo espacio se utiliza al crear, editar o duplicar observaciones. La
  asignación manual de microárea tampoco cierra el mapa. Crear/editar geometría
  reutiliza el formulario y API del catálogo de setales: guarda el setal y
  conserva el borrador de observación, sin modificar la observación original
  de una duplicación.
- Consulta GIS serializada, último punto pendiente y descarte de respuestas
  antiguas. Los controles se restauran al reabrir el mapa y se limpia el timer
  del dibujo al destruirlo. La geometría compartida no se duplica en el payload
  de cada observación al aplicar un punto.
- Nuevos textos en ES/CA/EN. El guardado directo de coordenadas desde el mapa
  de una observación existente acepta conjuntamente la microárea y un informe
  GIS ligado a esas coordenadas, sin consultar de nuevo DEM si ya está disponible.

## Fuentes

- `rainmapper-app/app/mushroom_profiles_ui.py`: estructura del modal, espacio
  compartido para borradores y conexión con los controles MapLibre existentes.
- `rainmapper-app/app/observation-map-workspace.js` y `.css`: búsqueda,
  previsualización, selección territorial, recuperación y disposición visual.
- `rainmapper-app/app/web_server.py`: transferencia al borrador, navegación y
  persistencia de coordenadas/microárea/GIS en el camino de guardado directo.
- `mushroom-data/mushroom_labels.json`, `rainmapper-app/Dockerfile` y
  `scripts/smoke-test.sh`: traducciones, empaquetado y comprobación de assets.

## Validación local

Validación previa al bump: HA local reconstruido y recreado desde este worktree. Imagen:
`sha256:a6207bb8f9f093a68b834a325e4b8fe3c0928469c99aeae360ffe03bb37e2cfa`.
Paridad SHA-256 comprobada en los cinco ficheros efectivos de UI/servidor/labels;
montajes y entorno, incluidas las credenciales, conservados. Evidencia privada:
`local/evidence/observation-map-20261209/local-parity.json` y `local-build.log`.

- Smoke del rediseño, anterior al ajuste de apertura vacía descrito abajo,
  `bash scripts/smoke-test.sh`: **2.195 tests, 55 omitidos**,
  batería Python en **133,145 s**, exit 0 y `Smoke test passed`. Registro en
  `local/evidence/observation-map-20261209/smoke.log`.
- `node tests/known_sites_coordinates_check.mjs`: 35 entradas por cada uno de
  los tres buscadores (105 casos), más siete casos de geometría territorial.
- `tests.test_mushroom_gis_recovery.RecoveryFormTests`: siete pruebas correctas,
  incluyendo microárea y GIS juntos, sin repetir DEM ni borrar evidencia manual.
- `node tests/observation_map_browser_check.mjs`: editor guardado, observación
  nueva y duplicada; no navegación/guardado al aplicar; solapamientos, ausencia
  de microárea, error GIS/cancelación, peticiones serializadas y respuestas
  antiguas; decimales/DMS, búsqueda de lugares, contador, cancelación y timeout;
  creación/edición de microáreas conservando los otros campos del catálogo.
  Las escrituras del catálogo se simulan y las demás escrituras se bloquean;
  no se guardaron observaciones ni geometrías reales durante las pruebas.
- Consulta GIS real en navegador, al duplicar: `42.212489, 2.036129`, DEM
  **1319,29 m**, tres árboles recuperados, bosque y suelo, `gaps: []`.
  Microárea automática: `coll_de_la_creu_d_en_soler_obaga_de_la_creu_d_en_soler`
  (nombre mostrado por los datos locales: «Obaga de Tubau»).
- Escritorio 1440×1000: modal 1416×976 y mapa de 758 px de alto. Móvil 390×844:
  ancho 390, mapa de 618 px y escala de viewport 1. Capturas revisadas.
  Resultados en `browser.json`, `desktop.png`, `mobile.png` y
  `real-point-preview.png`, dentro de la misma carpeta privada de evidencia.

Los perfiles temporales de Chrome se eliminaron al finalizar cada prueba.
No se ejecutaron entrenamiento, precálculo ni tareas operativas del worker.

## Apertura desde cero — ajuste posterior del 09/12

El usuario detectó que el botón Mapa todavía exigía coordenadas al crear una
observación vacía. La prueba anterior de observación nueva rellenaba esas
coordenadas antes de abrir, por lo que no cubría ese caso.

Se elimina ese requisito en `openObservationDraftMap`. La ausencia de una pareja
válida se representa explícitamente como `location_missing`, con latitud y
longitud nulas en el payload del mapa. La cámara encuadra la microárea elegida,
si tiene geometría, o el conjunto de setales; con catálogo vacío usa la vista
inicial del visor de setales. No se crea marcador de observación, enlace Google
ni consulta GIS en una ubicación ficticia. La pareja explícita `0, 0` sigue
siendo válida; un campo incompleto no se convierte en cero.

El mapa abre directamente en modo «Elegir ubicación». Buscar sólo mueve la
cámara. El clic prepara el candidato y «Aplicar ubicación» transfiere coordenadas,
microárea y GIS/DEM al formulario, crea el marcador y mantiene abierto el mapa.
Cerrar o cancelar antes de aplicar conserva los campos originales, incluidos los
vacíos. El selector GIS de consulta permanece desactivado hasta tener un punto.

Validación del ajuste sobre la imagen reconstruida indicada arriba:

- Sintaxis Python y JavaScript correcta.
- `node tests/known_sites_coordinates_check.mjs`: los 105 casos de búsqueda,
  siete de geometría y cuatro de cámara inicial correctos.
- `python -m unittest tests.test_mushroom_gis_recovery.RecoveryFormTests
  tests.test_observation_lazy_editor`: **11 pruebas correctas**, 1,538 s.
- Navegador local: campos realmente vacíos con microárea seleccionada, sin
  microárea, búsqueda sin asignación, cancelación/cierre, pareja incompleta y
  `0, 0` explícito. Un clic real de puntero seguido de aplicar incorpora
  exactamente las coordenadas del evento, su microárea y GIS/DEM. Sigue pasando
  el recorrido completo de edición y duplicación, incluida la consulta GIS real.
- Captura adicional `local/evidence/observation-map-20261209/new-empty.png`;
  `browser.json` y `local-parity.json` actualizados a este código.

En esta fase no se repitió el smoke completo tras el ajuste acotado. Al preparar
la release autorizada sí se ejecutó sobre el código final: **2.195 tests, 55
omitidos**, batería Python en **101,707 s**, exit 0. Tras el bump a 0.2.343 se
reconstruyó HA local, se verificaron siete archivos efectivos y pasó de nuevo
el recorrido de navegador. Evidencia final en
`local/evidence/release-ha-0.2.343-20261209/`.

## Prueba manual

Abrir <http://127.0.0.1:8101/mushrooms/profiles?section=observations>, editar o
duplicar una observación, o crearla con coordenadas vacías, y pulsar Mapa.
Con ubicación vacía ya queda listo para elegir punto; con ubicación existente,
pulsar «Cambiar ubicación». Pulsar un
punto, revisar microárea y GIS/DEM y aplicar. El mapa debe permanecer abierto.
Cerrar y guardar desde el formulario cuando se quiera persistir el borrador.

El usuario aceptó este resultado y autorizó su publicación con «pues publicamos,
no?». La instalación en HA real queda a cargo del usuario.
