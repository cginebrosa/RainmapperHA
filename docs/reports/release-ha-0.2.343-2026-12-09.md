# Release HA 0.2.343 — 09/12/2026

## Alcance y autorización

El usuario autorizó esta publicación tras las pruebas locales: «pues publicamos,
no?». Se publica el mapa de observaciones ampliado, con buscador de lugares y
coordenadas, selección conjunta de punto/microárea/GIS/DEM y apertura de nuevas
observaciones sin coordenadas previas. Aplicar mantiene abierto el mapa; guardar
la observación desde el formulario persiste el borrador.

[Implementación, pruebas y límites](observation-map-local-2026-12-09.md).
No cambia entrenamiento ni precálculo. No se reconstruyó ni reinició el worker,
no se cambiaron sus coordinadores y no se accedió ni actualizó HA real.

## Validación de la candidata

- Rama `inicial`, base `a7cbdad6faedd3a281dad81a66e0594d4155ca67` (0.2.342).
  `git fetch origin inicial` y comparación inicial HEAD/upstream: `0 0`.
- Smoke final: `bash scripts/smoke-test.sh`, exit 0 y `Smoke test passed`.
  **2.195 pruebas, 55 omitidas; batería Python en 101,707 s**. Incluye el ajuste
  de apertura desde cero. Después sólo se cambiaron metadatos de versión,
  cache-busters, changelog y documentación; no se repitió el smoke completo.
- Versión 0.2.343 alineada en `config.yaml`, LABEL y ENV del Dockerfile y los
  seis cache-busters de los visores MapLibre/Leaflet.
- HA local reconstruido/recreado tras el bump, conservando exactamente el entorno
  de Compose y los montajes existentes, incluidas las credenciales sin exponerlas.
  Sólo servicio `rainmapper-ha-ui`; opciones de ejecución conservadas.
- Imagen local efectiva:
  `sha256:fca8eea202e9f6dfa210ec5e0fae50622bcf4d540c156bfaa22114a71e2559ad`.
  LABEL `io.hass.version=0.2.343`; etiqueta visible local `local-ha-ui`.
- SHA-256 de siete archivos efectivos dentro del contenedor idéntico al worktree:
  `mushroom_profiles_ui.py`, `web_server.py`, `observation-map-workspace.js`,
  `observation-map-workspace.css`, `mushroom_labels.json` y ambos `index.html`.
  Los cinco archivos funcionales también coinciden con la validación aceptada
  antes del bump.
- `node tests/observation_map_browser_check.mjs` repetido sobre esa imagen: exit 0,
  13 escenarios, escritorio/móvil, apertura sin coordenadas, clic real,
  aplicación conjunta al borrador, búsqueda, cancelación, errores y duplicación.
  Consulta GIS real en `42.212489, 2.036129`: DEM 1319,29 m, microárea automática
  «Obaga de Tubau», sin huecos reportados. Cero escrituras reales de observaciones
  o geometrías durante la prueba. Perfiles temporales de Chrome eliminados.

## Publicación comprobada

Una única ejecución de `./scripts/build-push-ha-image.sh`, exit 0, seguida de
`docker buildx imagetools inspect` para ambos tags. Las consultas remotas tuvieron
límite de 40 s y finalizaron correctamente. Tags `0.2.343` y `latest`:

```text
Image: ghcr.io/cginebrosa/rainmapperha
Index: sha256:889ae3e5fd55410fca50d21eb764fcf3a519abd92fb8d3051a820a20e5634b98
linux/amd64: sha256:2c170b7b794ae6c32fb7fcbd6a164cdb668e1c5ef339ab4bec9392f2478843a9
linux/arm64: sha256:412c45f824ffffb8a893c28b791b1950d7501f72252a5e1c28f2fd351d95a685
```

Ambos tags tienen el mismo índice y los mismos manifests de plataforma.
Limpieza local de imágenes y caché Buildx completada por el script. No se borraron
tags remotos de GHCR. Código, pruebas, versión, changelog y documentación se
agrupan en un único commit `Release Home Assistant 0.2.343` para `origin/inicial`.

## Evidencia y siguiente paso

Evidencia privada en `local/evidence/release-ha-0.2.343-20261209/`:
`smoke.log`, `local-build.log`, `local-parity.json`, `browser-run.log`,
`browser.json`, capturas de escritorio/móvil/mapa vacío/consulta real,
`build-push.log`, `ghcr-0.2.343.txt`, `ghcr-latest.txt` y
`ghcr-verification.json`. Los hashes completos de paridad están en el recibo JSON.

Instalación de 0.2.343 en HA real pendiente, a cargo del usuario. La última
instalación confirmada por él sigue siendo 0.2.341; no se infiere que 0.2.342
estuviera instalada por haberla publicado.
