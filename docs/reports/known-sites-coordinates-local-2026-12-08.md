# Coordenadas en el buscador de setales — 08/12/2026

Implementación local en `inicial`, sin release ni actualización de HA real.
La imagen, huella y smoke de este informe corresponden al estado previo al
[ajuste posterior de espera Photon](photon-search-local-2026-12-08.md), validado
después con pruebas dirigidas y otra reconstrucción local.

## Cambio

El usuario mostró una búsqueda DMS que acababa en el error genérico de Photon.
La reproducción sobre `coordinateQuery` confirmó que sólo reconocía pares
decimales y enviaba DMS al buscador de nombres. La captura no acredita la causa
concreta del fallo de red; una consulta directa desde el Mac también agotó 20 s.

`rainmapper-app/app/known-sites.js` convierte ahora DMS directamente en el
navegador, por ejemplo `41°23'21.2"N 1°15'37.8"E`, sin consulta a Photon.
Conserva las coordenadas decimales con punto, signo, espacio, coma separadora o
punto y coma; la coma decimal requiere punto y coma entre latitud y longitud.

DMS acepta comillas ASCII y tipográficas, `°`/`º`, segundos con punto o coma,
hemisferios N/S y E/W/O y ambos órdenes cuando los hemisferios identifican los
ejes. Rechaza minutos/segundos ≥60, valores fuera de rango, ejes duplicados y
entradas DMS incompletas sin enviarlas al servicio online. Los nombres de lugares
conservan Photon. No cambia geometrías, datos, modelos ni procesos operativos.

## Validación local

- `node tests/known_sites_coordinates_check.mjs`: 15 entradas válidas, 15
  inválidas y cuatro nombres. Incluido en el smoke con propagación del fallo.
- `node tests/known_sites_coordinates_browser_check.mjs`: Chrome real sobre
  HA local reconstruida; seis búsquedas decimales/DMS, centrado comprobado,
  un único marcador, tres entradas inválidas sin mover el mapa y cero llamadas
  Photon en esos casos. Consulta de nombre comprobada con respuesta simulada.
  Sin excepciones JavaScript ni cambios en las geometrías. La prueba elimina
  su perfil temporal y no guarda datos de setales.
- HA local reconstruida y recreada desde el mismo worktree, conservando montajes
  y claves AEMET/Google mediante comparación previa y posterior, sin exponerlas.
  Agenda local desactivada, `max_threads: 1`. Worker y MCP no operados.
- Imagen local:
  `sha256:354b274cd8e45d7e364e57ad6dd77872342fd4c8adc400107b624effd8d7699f`.
- SHA-256 de `known-sites.js`, idéntico en repo y `/app/known-sites.js`:
  `3b46275e0ed51561e03567bbe43d450e61339688eb02a2997377a7578636abf0`.
- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh`: **correcto, exit 0**.
  Batería Python: **2.194 pruebas en 135,241 s, 55 omitidas**. La primera pasada
  terminó con siete `PermissionError` del sandbox al utilizar procesos/servidores
  de prueba; se repitió fuera de esa restricción sin cambiar código de dominio.
- `git diff --check`: correcto. Temporales propios del build y navegador retirados.

Logs de construcción, navegador, ambas pasadas del smoke y recibo de paridad en
`local/evidence/sites-coordinates-20261208.K0Xy8v/`, fuera de Git.

La publicación fue solicitada después por el usuario y se completó como
[HA 0.2.342](release-ha-0.2.342-2026-12-08.md), con las ampliaciones posteriores
del contador y de coordenadas en lluvias. Este informe conserva la evidencia de
la primera etapa, anterior a esos cambios.
