# Mapa mundial de Facilities y Warehouses en Infor M3 con MapLibre

Handoff para Claude · 21 de diciembre de 2026 · RainmapperHA, rama `inicial`, revisión `177d87834304`. El documento se puede usar sin acceso al repositorio.

**Alcance mundial desde el primer arranque.** La vista inicial debe mostrar el mundo, incluso con datos de una sola región. El usuario podrá acercarse a una instalación y volver a la vista mundial. Evita cualquier filtro geográfico implícito por país, recorte regional, centro fijo en España o restricción a Europa. Aplica siempre el ámbito autorizado del usuario en M3.

El objetivo es visualizar qué almacenes dependen de cada instalación, localizar registros sin coordenadas y editar sobre el mapa. Mantén separados el mapa de fondo, los datos de M3 y el borrador de edición. Así se puede cambiar de mapa sin perder una propuesta y mover un almacén sin alterar su dependencia.

**Entrega autónoma para Claude.** Si solo tienes el Markdown, puedes reconstruirlo siguiendo estas instrucciones. Las secciones 1 y 2 explican el modelo y los fondos. Para probar el ejemplo, toma el bloque `localStyle` de la sección 2, el HTML, CSS y arranque de la 3 y todos los bloques JavaScript de la 4 en orden. Guarda el JSON de actividad de la sección 4 en `actividad.json`. Los fragmentos opcionales están delimitados en la sección 5. La sección 5 describe la integración pendiente. La 6 es un índice opcional de procedencia. No hace falta instalar Rainmapper ni Home Assistant.

Empieza por `LEEME.md`. El código del ejemplo está en `ejemplo/` con `index.html`, `editor.css`, `editor.js`, `countries.geojson`, `actividad.json` y la carpeta `vendor/`. Incluye los datos, el código y la licencia necesarios para trabajar sin el repositorio.

## Respuestas rápidas

| Pregunta | Experiencia de Rainmapper | Propuesta para M3 |
|---|---|---|
| ¿Teselas o GeoJSON? | Combinamos teselas de fondo con GeoJSON propio para los elementos interactivos. | Empezar con todos los países en GeoJSON local. Añadir teselas autorizadas si se necesita detalle de calle. |
| ¿De dónde salen las fronteras? | En Satellite+ proceden de la capa vectorial `boundary` de OpenFreeMap. En el híbrido, Esri las entrega dibujadas. | Para una vista general sin red externa, usar polígonos de Natural Earth o cartografía interna. |
| ¿Capas o marcadores? | Estaciones y áreas en capas WebGL. Marcadores HTML para puntos manipulables. | Nodos en `circle`, relaciones en `line`, un `Marker` arrastrable para el nodo activo. |
| ¿Cómo se conecta? | La medición une puntos consecutivos y previsualiza el tramo siguiente. | Usar **Asignar a Facility** o **Conectar almacenes** según el tipo de relación. Mostrar la propuesta antes de guardar. |
| ¿Cómo se busca? | Coordenadas locales y consulta de topónimos a Photon. | El ejemplo incluye nodos, países y coordenadas locales. La sección 5 explica la opción externa. |
| ¿Qué se puede filtrar? | Fuentes, periodos y umbral de lluvia. | Datasets combinables, ventanas temporales y mínimo de transacciones. |
| ¿Cómo se muestra la actividad? | Capa de calor ponderada por la métrica elegida y campo estimado independiente. | Calor por volumen o por número de almacenes, con detalle exacto al seleccionar. |
| ¿Hay arcos? | La medición interpola sobre una esfera. | Usar una Bézier visual y partir los enlaces que cruzan el Pacífico en ±180°. |
| ¿Qué versión? | Lluvias usa **4.7.1**. Setales y observaciones usan **5.24.0**. | Para reproducir la edición descrita, fijar **5.24.0** para JS, CSS y worker. |
| ¿Se probó dentro de H5? | No he encontrado una integración de Rainmapper en H5 ni evidencia de su CSP efectiva. | Se verificó el paquete CSP de v5 en Chrome local con recursos del mismo origen. Falta validarlo en el H5 de destino. |

## 1. Qué representa cada línea

Según [Infor, Define Warehouse Structure](https://docs.infor.com/m3udi/latest/en-us/m3beud/scexechs/rsx1567528920507.html), una Facility puede tener varios Warehouses y tiene un almacén principal. Al crear la estructura se inicia la Facility en **CRS008**, se crea y vincula el almacén principal en **MMS005** y se vuelve a CRS008 para completar la Facility. Son programas funcionales. Hay que descubrir las transacciones disponibles en el entorno concreto.

Propongo este modelo interno de ejemplo. Los campos y códigos son ficticios.

```json
{
  "scope": { "company": "001", "division": "AAA" },
  "facilities": [
    { "id": "F01", "name": "Róterdam", "xy": [4.479, 51.924], "mainWarehouseId": "P01" },
    { "id": "F02", "name": "Tokio", "xy": [139.692, 35.690], "mainWarehouseId": "P02" }
  ],
  "warehouses": [
    { "id": "P01", "name": "Róterdam central", "xy": [4.479, 51.924], "facilityId": "F01" },
    { "id": "P02", "name": "Tokio central", "xy": null, "facilityId": "F02" },
    { "id": "W01", "name": "Nairobi", "xy": [36.822, -1.292], "facilityId": "F01" },
    { "id": "W02", "name": "São Paulo", "xy": [-46.633, -23.551], "facilityId": "F01" },
    { "id": "W03", "name": "Los Ángeles", "xy": [-118.244, 34.052], "facilityId": "F02" },
    { "id": "W04", "name": "Sídney", "xy": [151.209, -33.869], "facilityId": "F02" }
  ]
}
```

- **Pertenencia**. Genera una línea desde la Facility referenciada por `warehouse.facilityId` hasta el Warehouse. Destaca el principal con un distintivo o un trazo más grueso. Evita duplicar la línea en sentido contrario.
- **Ejemplo de edición**. Seleccionar F02 → Asignar a Facility → W02 propone cambiar W02 de F01 a F02. El punto de São Paulo conserva sus coordenadas. Reasignar P01 afectaría al principal de F01. Bloquea ese gesto simple y consulta el flujo de negocio. La posibilidad de modificar una pertenencia ya existente requiere confirmación en M3.
- **Flujos logísticos**. Una ruta de suministro entre dos almacenes tendría tipo, sentido y permisos propios. Mostrarla únicamente si existe una fuente que describa ese flujo. La proximidad geográfica no establece relaciones.
- **Identidad**. Conserva los códigos como texto, incluidos ceros iniciales. Construye claves únicas con el ámbito real, tipo y código, por ejemplo `JSON.stringify([tenant, company, kind, code])`. Añade división si forma parte de la clave. En GeoJSON conserva la clave en `feature.id` y en `properties.key` para seleccionar sin depender del orden.
- **Ubicación**. GeoJSON usa WGS84 en orden `[longitud, latitud]`. Rechaza vacíos antes de convertir a número y comprueba finitud y rangos. Valida los datos en ±180° de longitud y ±90° de latitud. Web Mercator cubre hasta aproximadamente ±85,0511°. Conserva los puntos polares fuera de ese rango en la lista, identificados como «Fuera de proyección». Para editar en los polos evalúa una [proyección de globo](https://maplibre.org/maplibre-style-spec/projection/). Si faltan coordenadas, conserva el registro en «Sin ubicar» y permite situarlo. Evita inventar `[0, 0]`. Cuando coincidan puntos, como F01 y P01, ofrece una lista para elegir y omite la línea de longitud cero. Desplazar una etiqueta no debe modificar la posición real.

## 2. Cómo cargar el mapa y las fronteras

MapLibre GL JS es el motor de renderizado. El **estilo** declara las **fuentes** de datos y el orden de las **capas** que las pintan. Una fuente admite varias capas. `version: 8` identifica la especificación del estilo, independientemente de la versión de la librería. Véanse [fuentes](https://maplibre.org/maplibre-style-spec/sources/) y [capas](https://maplibre.org/maplibre-style-spec/layers/).

### Fondo usado en Rainmapper

Extracto reducido del estilo Satellite+ de lluvias. Estas URL identifican los proveedores utilizados aquí. Antes de utilizarlos en una aplicación corporativa hay que revisar permisos de uso, atribución, disponibilidad y política de red.

```js
const satellite = {
  version: 8,
  sources: {
    imagery: {
      type: 'raster', tileSize: 256, maxzoom: 19, attribution: 'Tiles © Esri',
      tiles: ['https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}']
    },
    openmaptiles: {
      type: 'vector', url: 'https://tiles.openfreemap.org/planet',
      attribution: 'OpenFreeMap · OpenMapTiles · © OpenStreetMap contributors'
    }
  },
  layers: [
    { id: 'satellite', type: 'raster', source: 'imagery' },
    {
      id: 'satellite-boundary', type: 'line', source: 'openmaptiles',
      'source-layer': 'boundary',
      filter: ['all', ['!=', ['get', 'maritime'], 1], ['<=', ['get', 'admin_level'], 6]],
      paint: { 'line-color': 'rgba(255,255,255,0.78)', 'line-dasharray': [2, 2],
               'line-width': ['interpolate', ['linear'], ['zoom'], 5, 0.7, 10, 1.4, 14, 2.2] }
    }
  ]
}
```

`openmaptiles` es un identificador elegido por la aplicación. `planet` entrega metadatos TileJSON. `boundary` identifica la capa dentro de la tesela vectorial, según el [esquema OpenMapTiles](https://openmaptiles.org/schema/). El filtro excluye elementos marcados como marítimos y deja niveles administrativos hasta 6. El significado de cada nivel depende del país. Las fronteras de contexto tampoco definen áreas comerciales.

El estilo completo dibuja carreteras y nombres con `transportation`, `transportation_name` y `place`, y usa `https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf` para glifos. El híbrido usa las capas ráster Esri `World_Transportation` y `World_Boundaries_and_Places`. Una frontera incluida en una imagen carece de geometría seleccionable. Para un fondo vectorial completo también se puede pasar `style: 'https://tiles.openfreemap.org/styles/liberty'` al constructor, como explica [OpenFreeMap](https://openfreemap.org/quick_start/).

### Alternativa local para H5

Para la vista mundial usamos [países de Natural Earth a 1:50 millones](https://www.naturalearthdata.com/downloads/50m-cultural-vectors/50m-admin-0-countries-2/) en [GeoJSON v5.1.2](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/geojson/ne_50m_admin_0_countries.geojson), con 242 entidades cartográficas en el archivo completo del ZIP. Incluye territorios y dependencias, por lo que esa cifra no es un recuento de estados soberanos. Son datos de [dominio público](https://www.naturalearthdata.com/about/terms-of-use/). El archivo conserva los atributos de país. Verifica los códigos frente al catálogo M3 y respeta el criterio de fronteras de la organización en territorios disputados. Esta escala sirve para contexto general y exige un fondo más detallado para ubicar una nave con precisión.

```js
const localStyle = {
  version: 8,
  sources: {
    countries: { type: 'geojson', data: './countries.geojson', attribution: 'Natural Earth' }
  },
  layers: [
    { id: 'sea', type: 'background', paint: { 'background-color': '#dcebf3' } },
    { id: 'land', type: 'fill', source: 'countries', paint: { 'fill-color': '#f7f5ef' } },
    { id: 'borders', type: 'line', source: 'countries', paint: { 'line-color': '#a0aebb' } }
  ]
}
```

En GeoJSON se omite `source-layer`. Aquí la línea sigue todo el contorno del polígono, incluida la costa. Para seleccionar un país se consulta `land`. Si solo interesan límites interiores, usa un conjunto de líneas específico. El fichero puede venir del mismo origen que la app o sustituirse por un objeto `FeatureCollection` ya cargado en memoria.

## 3. Arranque en H5 y CSP

Primero identifica el contenedor. [Infor distingue H5 Script y Web Application](https://docs.infor.com/m3core/2026.x/en-us/useradminlib_cloud/config_mgt_m3/vgd1709935416448.html). Para un editor con mapa, lista y borrador consideraría una aplicación SDK si está autorizada. Un script integrado comparte el entorno del panel. Una aplicación en iframe puede tener su propio origen y restricciones adicionales.

El [paquete de MapLibre GL JS 5.24.0](https://unpkg.com/maplibre-gl@5.24.0/dist/?meta) incluye el [script CSP](https://unpkg.com/maplibre-gl@5.24.0/dist/maplibre-gl-csp.js), el [worker CSP](https://unpkg.com/maplibre-gl@5.24.0/dist/maplibre-gl-csp-worker.js), el [CSS](https://unpkg.com/maplibre-gl@5.24.0/dist/maplibre-gl.css) y la [licencia](https://unpkg.com/maplibre-gl@5.24.0/dist/LICENSE.txt). Se pueden extraer del directorio `dist` del paquete `maplibre-gl@5.24.0` y servir bajo `vendor/` con la aplicación. Mantén juntos los cuatro archivos. La [guía de migración a v6](https://maplibre.org/maplibre-gl-js/docs/guides/v5-to-v6-migration-guide/) describe otro empaquetado. Evita mezclar ejemplos de ambas versiones.

Organiza los recursos así en el alojamiento web autorizado. Abre la página por HTTP(S) para que el worker y el GeoJSON tengan un origen válido. También puedes dejar el mapa sin fronteras durante la primera prueba eliminando la fuente `countries` y las capas `land` y `borders`.

```text
index.html
editor.css
editor.js
countries.geojson       ← cobertura mundial de Natural Earth, sin recortes
actividad.json          ← contenido de la sección 4
vendor/
  maplibre-gl.css
  maplibre-gl-csp.js
  maplibre-gl-csp-worker.js
  LICENSE.txt
```

Los siguientes bloques forman un ejemplo mínimo para un documento propio. Si H5 lo monta en un componente, adapta las rutas al directorio real de recursos, limita el CSS al componente y pasa el elemento del mapa directamente. Comprueba que ninguna otra instancia del mismo contexto depende de otra configuración global de worker.

**HTML**. Cargar los scripts en este orden, usando archivos externos.

```html
<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Red mundial de Facilities y Warehouses</title>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; object-src 'none'">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="vendor/maplibre-gl.css">
<link rel="stylesheet" href="editor.css">
</head>
<body>
<main id="editor">
<header><strong>Red mundial</strong> <span>Facilities y Warehouses · Datos ficticios</span></header>
<form id="search" role="search">
  <label for="query">Buscar</label>
  <input id="query" type="search" maxlength="160" placeholder="Código, nombre, país o coordenadas" required>
  <button type="submit" id="find">
    <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor"
         stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="M15 15 L22 22"/></svg>
    Buscar
  </button>
  <button type="button" id="clearSearch">Limpiar</button>
  <output id="searchState" aria-live="polite"></output>
  <div id="results"></div>
</form>
<fieldset id="filters" disabled>
  <legend>Datasets</legend>
  <label><input type="checkbox" value="A" checked> Red A</label>
  <label><input type="checkbox" value="B" checked> Red B</label>
  <button type="button" id="all">Todos</button>
  <output id="count" aria-live="polite"></output>
</fieldset>
<fieldset id="activity" disabled>
  <legend>Actividad de ejemplo</legend>
  <label>Vista <select id="metric">
    <option value="off">Estructura</option>
    <option value="transactions">Calor · Transacciones</option>
    <option value="sites">Calor · Concentración de almacenes</option>
  </select></label>
  <label>Periodo <select id="period">
    <option value="7">7 días</option><option value="30">30 días</option>
  </select></label>
  <label>Mínimo de transacciones <input id="threshold" type="number" min="0" step="1" value="0"></label>
  <label>Radio <input id="radius" type="range" min="16" max="90" value="52"></label>
  <label>Opacidad <input id="opacity" type="range" min="10" max="100" value="82"></label>
  <output id="total" aria-live="polite"></output>
  <span id="legend" hidden>Baja <i></i> Alta · Intensidad relativa</span>
</fieldset>
<div id="tools">
  <button type="button" id="world">Ver mundo</button>
  <label>Nodo <select id="picker" disabled></select></label>
  <button type="button" id="move" disabled>Mover punto</button>
  <button type="button" id="link" disabled>Asignar a Facility</button>
  <button type="button" id="route" disabled>Conectar almacenes</button>
  <label><input id="showRoutes" type="checkbox" checked disabled> Rutas</label>
  <button type="button" id="cancel" disabled>Cancelar gesto</button>
  <button type="button" id="reset" disabled>Descartar cambios</button>
  <output id="message" aria-live="polite"></output>
</div>
<div id="routes" aria-label="Rutas de almacenes"></div>
<div id="map" aria-label="Mapa mundial de instalaciones y almacenes"></div>
</main>
<script defer src="vendor/maplibre-gl-csp.js"></script>
<script defer src="editor.js"></script>
</body>
</html>
```

**editor.css**

```css
body { margin: 0; font: 15px/1.4 system-ui, sans-serif; color: #17314b; background: #f5f8fb }
header { padding: 14px 18px 4px; display: flex; flex-wrap: wrap; align-items: center; gap: 12px }
header strong { font-size: 22px }
header span, output { color: #445e75 }
#editor { display: flex; flex-direction: column; min-height: 100vh; background: #f5f8fb }
#editor:fullscreen { overflow: auto }
#map { flex: 1 0 55vh; width: 100%; min-height: 320px; background: #dcebf3 }
#search, #results, #filters, #activity, #routes { display: flex; align-items: center; flex-wrap: wrap; gap: 8px }
#search { margin: 8px 18px }
#query { width: min(340px, 100%); padding: 8px }
#find svg { vertical-align: middle }
#results { flex-basis: 100%; max-height: 115px; overflow: auto }
#results:empty { display: none }
#filters, #activity, #routes { margin: 0 18px; border: 1px solid #bacbd8; border-radius: 8px }
#filters legend, #activity legend { font-weight: 600 }
#filters output, #activity output { flex-basis: auto }
#threshold { width: 76px }
#activity input[type=range] { width: 90px; vertical-align: middle }
#legend i { display: inline-block; width: 90px; height: 10px;
  background: linear-gradient(90deg, #76caff, #00a68b, #ffcc50, #ce1d45) }
#routes { border: 0; padding-bottom: 6px }
#routes button { background: white; border: 1px solid #b1b8cb; padding: 5px 9px; border-radius: 6px }
.direction { pointer-events: none; color: #8427a2; font: bold 22px/1 system-ui; text-shadow: 0 0 3px white }
#editor button, #editor input { font: inherit }
#search button, #filters button { padding: 6px 10px; border: 1px solid #bacbd8;
  border-radius: 6px; background: white; color: inherit; cursor: pointer }
#tools { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 10px 18px }
#tools button, select { font: inherit; border: 1px solid #bacbd8; border-radius: 6px;
  min-height: 40px; padding: 5px 10px; background: white; color: inherit; cursor: pointer }
#tools button:disabled { opacity: .5; cursor: default }
#tools #world, #tools #link:enabled { color: white; background: #1757b9 }
output { flex-basis: 100% }
@media (max-width: 600px) { #map { flex-basis: 96vw } }
```

**editor.js**. Copia primero `localStyle` de la sección 2 y añade los bloques JavaScript siguientes en orden. El ejemplo utiliza una sola instancia y seis nodos de prueba en seis continentes. El fondo local del ejemplo funciona sin proveedores externos. Puedes sustituir `localStyle` por `satellite` si has incluido ese objeto y se han autorizado los orígenes correspondientes en la política de red y en la CSP del ejemplo.

```js
const gl = window.maplibregl
const el = id => document.getElementById(id)
gl.setWorkerUrl(new URL('vendor/maplibre-gl-csp-worker.js', document.baseURI).href)
const MAX_LAT = 85.0511287798066
const inView = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite)
  && Math.abs(p[0]) <= 180 && Math.abs(p[1]) <= MAX_LAT
const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x))
const map = new gl.Map({
  container: el('map'), style: localStyle, center: [0, 0], zoom: 0, minZoom: -2,
  renderWorldCopies: false, maxPitch: 0,
  locale: {
    'NavigationControl.ZoomIn': 'Acercar', 'NavigationControl.ZoomOut': 'Alejar',
    'NavigationControl.ResetBearing': 'Orientar al norte',
    'FullscreenControl.Enter': 'Pantalla completa', 'FullscreenControl.Exit': 'Salir de pantalla completa'
  },
  transformConstrain: (center, zoom) => ({
    center: new gl.LngLat(clamp(center.lng, -180, 180), clamp(center.lat, -MAX_LAT, MAX_LAT)),
    zoom: clamp(zoom, -2, 20)
  })
})
map.addControl(new gl.NavigationControl({
  showZoom: true, showCompass: true, visualizePitch: false
}), 'bottom-right')
map.addControl(new gl.ScaleControl({ maxWidth: 100, unit: 'metric' }), 'bottom-left')
if (document.fullscreenEnabled) {
  map.addControl(new gl.FullscreenControl({ container: el('editor') }), 'top-right')
}
let overview = true
function world() {
  const size = Math.min(el('map').clientWidth, el('map').clientHeight)
  if (size <= 32) return
  overview = true
  map.jumpTo({ center: [0, 0], bearing: 0, pitch: 0, zoom: Math.log2((size - 32) / 512) })
}
el('world').onclick = () => { clearSearch(); world() }
map.on('movestart', e => { if (e.originalEvent) overview = false })
const observer = new ResizeObserver(() => {
  map.resize()
  if (overview) world()
})
observer.observe(el('map'))
map.on('error', e => { el('message').textContent = e.error.message })
```

El botón **Ver mundo** encuadra una sola copia completa del planisferio y deja margen para los nodos junto a ±180°. Usamos el lado menor del contenedor y los 512 píxeles de mundo al nivel 0. La función `transformConstrain` evita que el [ajuste automático de Mercator en v5.24.0](https://github.com/maplibre/maplibre-gl-js/blob/v5.24.0/src/geo/projection/mercator_transform.ts#L419-L505) vuelva a recortar el mundo para llenar el panel. Las bandas sobrantes son intencionales. En el arranque evita ajustar la cámara solo a los registros cargados. Si añades «Ver selección», calcula el intervalo de longitudes más corto para no encuadrar 358° al seleccionar 179° E y 179° O.

### Iconos, posiciones y controles

MapLibre crea los botones del mapa con `map.addControl(control, esquina)`. El CSS de la misma versión aporta sus iconos. Admite `top-left`, `top-right`, `bottom-left` y `bottom-right`. Los controles añadidos a la misma esquina se agrupan. Si aparecen cuadrados vacíos comprueba primero que se ha cargado `maplibre-gl.css`, que las reglas de H5 para botones no lo sobrescriben y que la CSP permite los iconos en `data:`. La lupa del formulario es un SVG propio y lleva texto accesible.

| Control | Cómo se instala o adapta |
|---|---|
| Acercar y alejar | [NavigationControl](https://maplibre.org/maplibre-gl-js/docs/API/classes/NavigationControl/) crea + y − con `showZoom: true`. Para botones propios usa `map.zoomIn()` y `map.zoomOut()`. En Rainmapper se ubican arriba a la izquierda en lluvias y abajo a la derecha en setales. |
| Brújula | `showCompass: true` incluye el restablecimiento del norte. Rainmapper oculta esta brújula para usar su propio botón con `map.easeTo({ bearing: 0, duration: 500 })`. Para volver a norte y vista plana usa `map.resetNorthPitch()`. |
| Escala | [ScaleControl](https://maplibre.org/maplibre-gl-js/docs/API/classes/ScaleControl/) calcula la barra en función del zoom. El ejemplo usa metros y kilómetros. |
| Pantalla completa | [FullscreenControl](https://maplibre.org/maplibre-gl-js/docs/API/classes/FullscreenControl/) recibe el contenedor del editor para conservar buscador y filtros. Se muestra si el documento lo admite. En iframe confirma la política de permisos. |
| Ver mundo | El botón llama a `world()` y limpia la referencia de búsqueda. Conserva filtros y cambios. Ajustar la cámara y descartar cambios son operaciones independientes. |
| Capas | Con los dos fondos ya cargados usa `map.setLayoutProperty(id, 'visibility', visible ? 'visible' : 'none')` para cada capa de fondo. Mantén nodos y líneas por encima. Ocultar una capa tampoco elimina un dataset del buscador. |
| Mi posición, opcional | [GeolocateControl](https://maplibre.org/maplibre-gl-js/docs/API/classes/GeolocateControl/) requiere un contexto y permisos compatibles. Solo con acción del usuario. La ubicación del operador jamás sustituye la del Warehouse automáticamente. |

Para añadir lupas, embudos o una leyenda flotante dentro del mapa implementa [IControl](https://maplibre.org/maplibre-gl-js/docs/API/interfaces/IControl/). En `onAdd(map)` devuelve un contenedor con clases `maplibregl-ctrl maplibregl-ctrl-group`, un botón `type="button"`, SVG, `title`, `aria-label` y, si abre un panel, `aria-expanded` y `aria-controls`. Evita propagar clic y doble clic al lienzo. Al abrir enfoca el campo, al cerrar con Escape devuelve el foco al botón. En `onRemove()` desconecta eventos y retira el nodo. En un iframe pequeño es más sencillo dejar los formularios fuera del lienzo, como aquí.

### Qué se verificó y qué queda por comprobar

En Chrome local, con 5.24.0, se cargaron el worker, el CSS y los polígonos desde el mismo origen. Una prueba previa e independiente, con cinco nodos ficticios y encuadre regional, verificó selección, previsualización, reasignación en memoria, arrastre sin cambiar la pertenencia, Escape, descarte y conexión con dos toques en emulación móvil. El ejemplo mundial se comprobó aparte con Node, la proyección de MapLibre 5.24.0 y simulaciones de la interfaz. Se probaron geometrías en ±180°, búsqueda, filtros, agregados, rutas, asignación y descarte. Su representación visual y la integración en el H5 de destino siguen pendientes de validación. La prueba anterior usó esta política en el documento de prueba, sin peticiones HTTP externas de la aplicación.

```text
default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; object-src 'none'
```

La política anterior sirve para reproducir una prueba aislada. **La compatibilidad con el H5 del cliente queda abierta**. Comprueba las cabeceras reales, la consola, Network y los permisos del contenedor. Una etiqueta `meta` adicional no puede relajar las restricciones ya impuestas por el servidor.

| Síntoma | Comprobación en el marco real |
|---|---|
| Mapa en blanco | Tamaño del contenedor al hacerse visible, CSS, WebGL, errores del mapa y respuesta real de cada URL. Un 200 con HTML de inicio de sesión rompe un worker. |
| Error al crear el worker | Revisa [`worker-src`](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/worker-src), origen exacto, MIME, ruta resuelta y `sandbox` del iframe. Si intenta usar `blob:` revisa el paquete y el momento de `setWorkerUrl`. |
| Fondo visible pero faltan nombres o iconos | Inspecciona los glifos, fuentes, sprite JSON e imagen. El origen puede diferir del del estilo. Revisa `connect-src`, `img-src` y CORS. |
| Funciona fuera de H5 | Compara el origen del documento, `document.baseURI`, políticas efectivas, aislamiento del iframe, autenticación, permisos de red y ciclo de vida del panel. |

Empieza en H5 con una capa `background`, `sources: {}` y un punto en memoria. Luego añade países, después datos M3 de solo lectura y finalmente los permisos de edición. Si el marco bloquea WebGL o los workers, consulta con el administrador la opción de un contenedor admitido y conserva la lista editable como alternativa. Evita abrir políticas generales para resolver un único recurso. Las peticiones de teselas revelan la zona visible. Mantén los códigos, direcciones y credenciales de M3 fuera de servicios públicos.

## 4. Nodos, arcos y edición en el mapa

El ejemplo para Claude modela la pertenencia de almacenes secundarios y las conexiones dirigidas entre ellos. Todos los cambios quedan en memoria. Para que el gesto se vea claramente, se muestran seis puntos separados en Europa, Asia, África, América del Sur, América del Norte y Oceanía. Los casos con almacén principal o posición desconocida se tratan como se indica en la sección 1.

### Datos y arcos

Guarda los extremos por ID. Calcula la línea a partir del borrador de posiciones. Para el arco visual, mueve el punto de control de una Bézier cuadrática perpendicularmente al segmento en [MercatorCoordinate](https://maplibre.org/maplibre-gl-js/docs/API/classes/MercatorCoordinate/). Elige la copia más cercana del destino y corta el trazado en el meridiano de 180° según [RFC 7946, sección 3.1.9](https://www.rfc-editor.org/rfc/rfc7946#section-3.1.9). Las dos partes de un enlace transpacífico siguen siendo una única entidad de negocio. La longitud del arco no mide distancia de transporte.

```js
const original = [
  { id: 'F01', dataset: 'A', kind: 'facility', name: 'Róterdam', xy: [4.479, 51.924] },
  { id: 'F02', dataset: 'B', kind: 'facility', name: 'Tokio', xy: [139.692, 35.690] },
  { id: 'W01', dataset: 'A', kind: 'warehouse', name: 'Nairobi', xy: [36.822, -1.292], facilityId: 'F01' },
  { id: 'W02', dataset: 'A', kind: 'warehouse', name: 'São Paulo', xy: [-46.633, -23.551], facilityId: 'F01' },
  { id: 'W03', dataset: 'B', kind: 'warehouse', name: 'Los Ángeles', xy: [-118.244, 34.052], facilityId: 'F02' },
  { id: 'W04', dataset: 'B', kind: 'warehouse', name: 'Sídney', xy: [151.209, -33.869], facilityId: 'F02' }
]
const nodes = new Map()
const fc = features => ({ type: 'FeatureCollection', features })
let selected = 'F01', mode = 'select', marker = null, pointer = null, candidate = null, frame = 0
const current = () => nodes.get(selected)
const enabled = new Set(['A', 'B'])
let activity = null
const tx = n => activity?.[el('period').value]?.[n.id] ?? null
const visible = n => {
  if (!n || !enabled.has(n.dataset)) return false
  const minimum = Math.max(0, Number(el('threshold').value) || 0)
  return n.kind === 'facility' || !minimum || (Number.isFinite(tx(n)) && tx(n) >= minimum)
}
const visibleNodes = () => [...nodes.values()].filter(visible)
const xy = n => n.id === selected && candidate ? candidate : n.xy

function arc(a, b, bend = 0.18, steps = 48) {
  if (!inView(a) || !inView(b)) return null
  const M = gl.MercatorCoordinate
  const p = M.fromLngLat(a), q = M.fromLngLat(b)
  if (q.x - p.x > 0.5) q.x -= 1
  if (q.x - p.x < -0.5) q.x += 1
  const dx = q.x - p.x, dy = q.y - p.y
  if (Math.hypot(dx, dy) < 1e-12) return null
  const cx = (p.x + q.x) / 2 - bend * dy
  const cy = clamp((p.y + q.y) / 2 + bend * dx, 0, 1)
  const parts = []
  let previousZone, last = p
  // Cada trozo queda dentro de una sola copia del mundo.
  function append(u, v) {
    const zone = Math.floor((u.x + v.x) / 2)
    const ll = r => new M(clamp(r.x - zone, 0, 1), clamp(r.y, 0, 1)).toLngLat().toArray()
    if (zone !== previousZone) parts.push([ll(u)])
    parts.at(-1).push(ll(v))
    previousZone = zone
  }
  for (let i = 1; i <= steps; i++) {
    const t = i / steps, u = 1 - t
    const next = {
      x: u*u*p.x + 2*u*t*cx + t*t*q.x,
      y: u*u*p.y + 2*u*t*cy + t*t*q.y
    }
    const cut = Math.floor(Math.min(last.x, next.x)) + 1
    if (cut < Math.max(last.x, next.x)) {
      const f = (cut - last.x) / (next.x - last.x)
      const edge = { x: cut, y: last.y + f * (next.y - last.y) }
      append(last, edge)
      append(edge, next)
    } else append(last, next)
    last = next
  }
  return parts.length === 1
    ? { type: 'LineString', coordinates: parts[0] }
    : { type: 'MultiLineString', coordinates: parts }
}
```

El signo de `bend` determina el lado del arco. Para un vínculo recto, pasa `0` y mantén el corte en ±180°. Tokio–Los Ángeles termina en el borde derecho del planisferio y continúa a la misma altura desde el izquierdo. Solo se omiten los trazos de longitud cero o sin posiciones representables. En Rainmapper la medición usa interpolación esférica y corrige el salto de longitud. Esa geometría responde a otra necesidad.

### Filtros por dataset y sincronización

En lluvias, las casillas de fuentes alimentan un `Set` llamado `enabledStationSources`. `filteredFeatures` combina pertenencia a ese conjunto y umbral de lluvia. `refreshFilteredData` regenera la colección visible, actualiza el resumen y trata de restaurar la selección por ID. El mapa de calor tiene su propio criterio de métrica válida. Traslada esta separación a M3.

- **Datos y permisos.** Carga el conjunto autorizado y conserva una copia editable. En el ejemplo, Red A y Red B son grupos ficticios dentro de ese conjunto. Si un dataset representa otro entorno, cliente o escenario, usa claves con ese ámbito y bloquea reasignaciones entre ámbitos incompatibles. Un filtro de interfaz nunca concede acceso.
- **Combinación.** Las casillas de dataset se suman con OR. Combina dimensiones distintas con AND, por ejemplo dataset activo, país, tipo y estado. Si una entidad pertenece a varias colecciones, evalúa `n.datasets.some(id => enabled.has(id))` y deduplica por clave canónica. Decide por separado si «Todos» incluye o excluye archivados.
- **Conexiones.** Una relación se dibuja cuando ambos extremos son visibles. Si la empresa quiere mantener contexto, muestra el extremo externo autorizado en gris, sin acciones de edición. Un filtro nunca borra la asociación. En la lista sigue visible la referencia a la Facility aunque el arco esté oculto.
- **Interacción.** Impide quitar el último dataset como en lluvias. Si se oculta la selección, límpiala. Desactiva los filtros durante un arrastre o enlace y conserva el borrador al reactivarlos. Un cambio de dataset limpia resultados antiguos y mantiene la cámara.
- **Escala.** Para conjuntos pequeños deriva las colecciones y llama a `setData`. Para miles de nodos estables guarda `dataset`, `fromDataset` y `toDataset` en las propiedades y cambia las expresiones con `setFilter` como se explica en la sección 5. Calcula buscador, lista, resumen y exportación con el mismo predicado. Para datasets remotos usa paginación, cancelación y una revisión de carga para ignorar respuestas antiguas.

### Mapa de calor de transacciones M3

**Pregunta de negocio**. ¿Dónde se concentra la actividad registrada durante siete o treinta días? Un Warehouse con 900 movimientos debe aportar más que uno con 20. Si el peso es siempre uno, se representa la concentración de Warehouses. El selector permite comparar ambas lecturas con los mismos filtros.

**Preparación de datos**. Acordar qué cuenta como transacción, el instante de corte, zona horaria, ámbito, exclusión de anulaciones y duplicados. Para una transferencia entre dos almacenes decidir si se cuenta la salida, la entrada o dos eventos. Atribuir el volumen una sola vez al nivel elegido. Evitar sumar en el mismo mapa el total de la Facility y otra vez el de sus Warehouses. Conservar la ubicación histórica cuando corresponda.

Ejemplo de `actividad.json` ya agregado en origen. El número exterior indica los días de la ventana, con el mismo fin para ambas. Las ventanas se solapan y se consultan por separado. Faltante significa desconocido. Cero significa ausencia de actividad confirmada.

```json
{
  "7":  { "W01": 120, "W02": 530, "W03": 900, "W04": 0 },
  "30": { "W01": 760, "W02": 2100, "W03": 3800, "W04": 340 }
}
```

El mínimo afecta a los Warehouses y mantiene las Facilities visibles como contexto. La suma abarca los almacenes representables que pasan los filtros, incluso al hacer zoom fuera de ellos. En la aplicación real solicita una fila por clave de almacén y ventana con su recuento agregado. Mantén fuera del navegador las líneas de transacción individuales. El ejemplo usa coordenadas del borrador, de modo que mover un punto también desplaza su calor en la simulación. Para informes históricos fija la posición del periodo y distingue la simulación de los hechos.

La [capa heatmap de MapLibre](https://maplibre.org/maplibre-style-spec/layers/#heatmap) recibe puntos de una fuente propia. Se instala antes de las conexiones y los nodos para conservar la selección.

| Propiedad | Decisión de diseño |
|---|---|
| `heatmap-weight` | Contribución de cada punto. En la vista de transacciones se divide el total por una referencia fija de 1.000 o 4.000 según el periodo y se limita a 1. Son cifras ilustrativas. La vista de concentración usa 1 por almacén, incluso con actividad cero. |
| `heatmap-radius` | Alcance en píxeles. Al cambiar el zoom cambia la distancia física del halo. Prueba 16–90 px. |
| `heatmap-intensity` | Ganancia general. Si todo se satura, revisar primero duplicados, escala y radio. |
| `heatmap-color` | Rampa aplicada a la densidad acumulada. Los colores son relativos. Conserva un total y una ficha numérica por almacén. |
| `heatmap-opacity` | Transparencia de toda la capa. Para ocultarla utiliza `visibility`. |

Mantén la referencia constante al filtrar datasets de una misma ventana. Para comparar periodos de distinta duración, usa transacciones por día y una escala común. Para comparar países o regiones con cifras auditables, agrega con claves territoriales, muestra un mapa por polígonos y una tabla. No interpretes el halo como transacciones ocurridas entre almacenes.

```js
function installHeat() {
  map.addSource('activity', { type: 'geojson', data: fc([]) })
  map.addLayer({
    id: 'heat', type: 'heatmap', source: 'activity', layout: { visibility: 'none' },
    paint: {
      'heatmap-weight': ['get', 'weight'], 'heatmap-intensity': 1.1,
      'heatmap-radius': 52, 'heatmap-opacity': 0.82,
      'heatmap-color': ['interpolate', ['linear'], ['heatmap-density'],
        0, 'rgba(118,202,255,0)', 0.08, '#76caff', 0.3, '#00a68b',
        0.6, '#ffcc50', 1, '#ce1d45']
    }
  })
}
async function loadActivity() {
  try {
    const response = await fetch('./actividad.json', { credentials: 'same-origin' })
    if (!response.ok) throw Error('activity')
    activity = await response.json()
    el('activity').disabled = mode !== 'select'
    refreshHeat()
  } catch {
    el('total').textContent = 'Actividad no disponible. El mapa de estructura sigue operativo.'
  }
}
function refreshHeat() {
  if (!activity) return
  const metric = el('metric').value, period = el('period').value
  const reference = period === '7' ? 1000 : 4000
  let sum = 0, unknown = 0
  const features = []
  for (const n of visibleNodes()) {
    if (n.kind !== 'warehouse' || !inView(xy(n))) continue
    const count = tx(n)
    const valid = Number.isFinite(count) && count >= 0
    if (valid) sum += count
    else unknown++
    const weight = metric === 'sites' ? 1 : valid ? Math.min(1, count / reference) : 0
    if (weight > 0) features.push({
      type: 'Feature', properties: { key: n.id, weight },
      geometry: { type: 'Point', coordinates: xy(n) }
    })
  }
  map.getSource('activity').setData(fc(features))
  el('total').textContent = sum.toLocaleString('es-ES') + ' transacciones filtradas · ' + period +
    ' días · ' + unknown + ' sin dato' + (current()?.kind === 'warehouse'
    ? ' · ' + selected + ' · ' + (tx(current()) ?? 'sin dato') : '')
}
function heatControls() {
  const hidden = el('metric').value === 'off'
  map.setLayoutProperty('heat', 'visibility', hidden ? 'none' : 'visible')
  el('legend').hidden = hidden
  refreshHeat()
}
el('metric').onchange = heatControls
el('radius').oninput = () => map.setPaintProperty('heat', 'heatmap-radius', Number(el('radius').value))
el('opacity').oninput = () => map.setPaintProperty('heat', 'heatmap-opacity', Number(el('opacity').value) / 100)
el('period').onchange = el('threshold').onchange = filterChanged
```

### Conexiones Warehouse → Warehouse

Hay dos herramientas. **Asignar a Facility** cambia la dependencia de un almacén en el borrador. **Conectar almacenes** crea una ruta dirigida entre dos Warehouses existentes y conserva la Facility de cada uno. El ejemplo pinta la estructura en gris y las rutas en morado, con una flecha orientada según la tangente del arco. Para separar ida y vuelta, aplica el mismo signo de curvatura al invertir los extremos. Si hay varias rutas paralelas del mismo sentido, asigna curvaturas diferentes y etiquetas.

El ejemplo arranca con W03 Los Ángeles → W04 Sídney. Selecciona W04, pulsa **Conectar almacenes** y elige W03 en el mapa o en el selector. Aparecerá la vuelta, sin cambiar `facilityId`. También puedes conectar W02 → W01. **Cancelar gesto** abandona la línea discontinua. La casilla **Rutas** controla la visibilidad y el botón de cada ruta la quita del borrador. **Descartar cambios** recupera los vínculos iniciales.

La ruta de ejemplo tiene un volumen ficticio por periodo. El ancho se calcula con ese volumen. Una ruta propuesta todavía no tiene operaciones. Su línea fina permite revisarla sin atribuirle actividad inventada. No sumes automáticamente el flujo a los conteos de los almacenes.

```js
const initialRoutes = [{ from: 'W03', to: 'W04', volume: { '7': 38, '30': 185 } }]
let routes = structuredClone(initialRoutes)
const arrows = new Map()
const connecting = () => mode === 'link' || mode === 'route'
function installRoutes() {
  map.addSource('flows', { type: 'geojson', data: fc([]) })
  map.addLayer({
    id: 'warehouse-routes', type: 'line', source: 'flows',
    paint: {
      'line-color': '#8427a2',
      'line-width': ['interpolate', ['linear'], ['get', 'volume'], 0, 2, 50, 4, 200, 8]
    }
  })
}
function arrow(key, geometry) {
  const parts = geometry.type === 'LineString' ? [geometry.coordinates] : geometry.coordinates
  const path = parts.reduce((a, b) => a.length >= b.length ? a : b)
  const i = Math.floor(path.length / 2)
  const a = gl.MercatorCoordinate.fromLngLat(path[i-1])
  const b = gl.MercatorCoordinate.fromLngLat(path[i])
  if (!arrows.has(key)) {
    const element = document.createElement('span')
    element.textContent = '➤'
    element.className = 'direction'
    element.setAttribute('aria-hidden', 'true')
    arrows.set(key, new gl.Marker({ element, rotationAlignment: 'map', anchor: 'center' })
      .setLngLat(path[i]).addTo(map))
  }
  arrows.get(key).setLngLat(path[i]).setRotation(Math.atan2(b.y-a.y, b.x-a.x) * 180/Math.PI)
}
function drawRoutes() {
  const used = new Set(), features = []
  const list = el('routes')
  list.replaceChildren()
  if (el('showRoutes').checked) for (const route of routes) {
    const from = nodes.get(route.from), to = nodes.get(route.to)
    if (!visible(from) || !visible(to)) continue
    const key = JSON.stringify([route.from, route.to])
    const volume = route.volume?.[el('period').value]
    const geometry = arc(xy(from), xy(to))
    if (geometry) {
      features.push({ type: 'Feature', properties: {
        from: route.from, to: route.to, volume: volume ?? 0
      }, geometry })
      arrow(key, geometry)
      used.add(key)
    }
    const label = route.from + ' → ' + route.to + ' · ' + (volume == null ? 'propuesta' : volume + ' movimientos')
    const remove = document.createElement('button')
    remove.type = 'button'
    remove.textContent = label + ' · Quitar'
    remove.disabled = mode !== 'select'
    remove.onclick = () => {
      routes = routes.filter(r => r !== route)
      update('Ruta retirada del borrador.')
    }
    list.append(remove)
  }
  for (const [key, pin] of arrows) {
    if (!used.has(key)) { pin.remove(); arrows.delete(key) }
  }
  map.getSource('flows').setData(fc(features))
}
function connectTo(n) {
  if (current()?.kind !== 'warehouse' || n.kind !== 'warehouse' || selected === n.id)
    return update('Elige otro almacén.')
  if (routes.some(r => r.from === selected && r.to === n.id))
    return finish('Esa ruta ya existe.')
  routes.push({ from: selected, to: n.id })
  finish('Propuesta de ruta · ' + selected + ' → ' + n.id)
}
el('showRoutes').onchange = schedule
el('route').onclick = () => {
  clearSearch()
  el('showRoutes').checked = true
  mode = 'route'
  update('Elige un almacén de destino.')
}
```

En producción almacena un ID de relación estable, origen, destino, clase de flujo, vigencia y ámbito. Distingue rutas configuradas, rutas observadas a partir de transacciones y propuestas aún sin guardar. Valida origen distinto del destino, duplicados por sentido, permisos en ambos extremos y compatibilidad funcional antes de escribir. Las flechas HTML sirven para pocos vínculos. Para muchos, usa una capa `symbol` con icono local y `symbol-placement: 'line'`, `icon-rotation-alignment: 'map'` e `icon-keep-upright: false`. Prueba ambos sentidos al girar el mapa. El arco representa conectividad, sin afirmar que exista una carretera o un itinerario concreto.

### Capas y repintado

Pinta primero las líneas y encima los puntos. La línea discontinua es provisional. La geometría puede tener varios tramos y sigue usando una sola capa de tipo `line`. En este ejemplo azul significa Facility, verde Warehouse y borde naranja selección. Para nombres a escala usa una capa `symbol` con glifos permitidos. En una maqueta pequeña también sirven etiquetas HTML con `textContent` y `pointer-events: none`.

```js
function draw() {
  frame = 0
  const points = [], links = []
  function line(a, b, preview) {
    const geometry = arc(a, b)
    if (geometry) links.push({ type: 'Feature', properties: { preview }, geometry })
  }
  for (const n of visibleNodes()) {
    if (!inView(xy(n))) continue
    points.push({
      type: 'Feature', id: n.id,
      properties: { key: n.id, kind: n.kind, selected: n.id === selected },
      geometry: { type: 'Point', coordinates: xy(n) }
    })
    const parent = nodes.get(n.facilityId)
    if (visible(parent) && inView(xy(parent))) line(xy(parent), xy(n), false)
  }
  drawRoutes()
  if (connecting() && pointer) line(current().xy, pointer, true)
  el('count').textContent = points.length + ' de ' + nodes.size + ' nodos · ' +
    links.filter(f => !f.properties.preview).length + ' vínculos de pertenencia'
  refreshHeat()
  map.getSource('links').setData(fc(links))
  map.getSource('nodes').setData(fc(points))
}
function schedule() {
  if (!frame) frame = requestAnimationFrame(draw)
}
map.once('load', () => {
  for (const id of ['links', 'nodes']) map.addSource(id, { type: 'geojson', data: fc([]) })
  installHeat()
  for (const preview of [false, true]) map.addLayer({
    id: preview ? 'preview' : 'membership', type: 'line', source: 'links',
    filter: ['==', ['get', 'preview'], preview],
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-width': 3, 'line-color': preview ? '#c16012' : '#56748d',
             ...(preview ? { 'line-dasharray': [2, 2] } : {}) }
  })
  installRoutes()
  map.addLayer({
    id: 'points', type: 'circle', source: 'nodes',
    paint: {
      'circle-radius': 10, 'circle-color': ['match', ['get', 'kind'], 'facility', '#1757b9', '#007b68'],
      'circle-stroke-color': ['case', ['get', 'selected'], '#ff9524', '#ffffff'], 'circle-stroke-width': 3
    }
  })
  reset()
  world()
  loadCountries()
  loadActivity()
})
```

### Mover un nodo y conectar dos nodos

El modo **Mover punto** crea un [marcador arrastrable](https://maplibre.org/maplibre-gl-js/docs/examples/create-a-draggable-marker/) sobre el punto seleccionado. Solo `dragend` cambia el borrador. El modo **Asignar a Facility** toma una Facility como origen y permite terminar sobre un Warehouse. El puntero dibuja la línea discontinua con el ratón. En táctil basta con seleccionar los dos extremos y la acción, sin depender de un evento de movimiento.

```js
function update(text) {
  el('message').textContent = (current() ? selected + ' · ' + current().name + ' · ' : '') + text
  el('activity').disabled = !activity || mode !== 'select'
  el('filters').disabled = mode !== 'select'
  el('find').disabled = el('query').disabled = mode !== 'select'
  const picker = el('picker')
  picker.disabled = mode === 'move'
  picker.replaceChildren(new Option('Elegir…', ''))
  for (const n of visibleNodes()) {
    if (connecting() && n.kind !== 'warehouse') continue
    if (mode === 'route' && n.id === selected) continue
    const label = n.id + ' · ' + n.name + (n.facilityId ? ' → ' + n.facilityId : '')
    picker.add(new Option(label, n.id))
  }
  picker.value = connecting() ? '' : (selected || '')
  el('move').disabled = mode !== 'select' || !inView(current()?.xy)
  el('link').disabled = mode !== 'select' || current()?.kind !== 'facility' || !inView(current()?.xy)
  el('route').disabled = mode !== 'select' || current()?.kind !== 'warehouse' || !inView(current()?.xy)
  el('showRoutes').disabled = mode !== 'select'
  el('cancel').disabled = mode === 'select'
  el('reset').disabled = mode !== 'select'
  schedule()
}
function finish(text) {
  marker?.remove()
  marker = candidate = pointer = null
  mode = 'select'
  update(text)
}
function reset() {
  routes = structuredClone(initialRoutes)
  nodes.clear()
  for (const n of structuredClone(original)) nodes.set(n.id, n)
  selected = visibleNodes()[0]?.id || null
  finish('Azul · Facility. Verde · Warehouse.')
}
function cancel() {
  if (mode !== 'select') finish('Gesto cancelado.')
}
function choose(id) {
  const n = nodes.get(id)
  if (!visible(n) || mode === 'move') return
  if (mode === 'route') return connectTo(n)
  if (mode === 'link') {
    if (n.kind !== 'warehouse' || current().kind !== 'facility') return
    if (n.facilityId === selected) return finish('Ya pertenece a esta instalación.')
    const before = n.facilityId
    n.facilityId = selected
    return finish('Propuesta para ' + id + ' · ' + before + ' → ' + selected)
  }
  selected = id
  update(n.facilityId ? 'Pertenece a ' + n.facilityId : 'Instalación seleccionada.')
}
el('move').onclick = () => {
  clearSearch()
  mode = 'move'
  overview = false
  map.jumpTo({ center: current().xy, zoom: Math.max(3, map.getZoom()) })
  const pin = new gl.Marker({ draggable: true, color: '#c16012' })
    .setLngLat(current().xy).addTo(map)
  marker = pin
  pin.on('drag', () => {
    if (marker !== pin) return
    const position = pin.getLngLat().toArray()
    candidate = inView(position) ? position : null
    schedule()
  })
  pin.on('dragend', () => {
    if (marker !== pin) return
    const p = pin.getLngLat().toArray()
    if (!inView(p)) return finish('Posición inválida.')
    current().xy = p
    finish('Posición en borrador · ' + p.map(v => v.toFixed(5)).join(', '))
  })
  update('Arrastra el marcador. Escape cancela.')
}
el('link').onclick = () => {
  clearSearch()
  mode = 'link'
  update('Elige el almacén que quieres vincular.')
}
el('cancel').onclick = cancel
el('reset').onclick = () => { clearSearch(); reset(); world() }
el('picker').onchange = e => choose(e.target.value)
map.on('mousemove', e => {
  if (!connecting()) return
  pointer = e.lngLat.toArray()
  schedule()
})
map.on('click', e => {
  if (mode === 'move' || !map.getLayer('points')) return
  const { x, y } = e.point
  const hits = map.queryRenderedFeatures([[x-6, y-6], [x+6, y+6]], { layers: ['points'] })
  const ids = [...new Set(hits.filter(f => !connecting() || f.properties.kind === 'warehouse')
                              .map(f => f.properties.key))]
  if (ids.length > 1) return update('Varios puntos. Amplía el mapa o elige desde la lista.')
  if (ids.length === 1) choose(ids[0])
  else cancel()
})
function keydown(e) { if (e.key === 'Escape') cancel() }
window.addEventListener('keydown', keydown)
window.addEventListener('blur', cancel)
map.getCanvas().addEventListener('pointercancel', cancel)
map.once('remove', () => {
  clearSearch()
  for (const pin of arrows.values()) pin.remove()
  observer.disconnect()
  cancelAnimationFrame(frame)
  window.removeEventListener('keydown', keydown)
  window.removeEventListener('blur', cancel)
  marker?.remove()
})
```

### Buscador y filtros operativos

Este último bloque completa `editor.js`. Busca primero en los nodos visibles por nombre o código, incluidos códigos numéricos con ceros iniciales. A continuación interpreta coordenadas decimales o grados, minutos y segundos (DMS). También se puede buscar un país por nombre o código. La lista de países procede de la misma fuente de fondo y queda independiente de los datasets de negocio.

Prueba `W03`, `Sao Paulo`, `Japón`, `-33.869, 151.209`, `-33,869; 151,209` y `35°41'24"N 139°41'31.2"E`. El formulario interpreta latitud y longitud. El motor recibe longitud y latitud. Un resultado geográfico deja una marca temporal morada. Buscar y centrar jamás reasigna un almacén.

```js
const checks = [...el('filters').querySelectorAll('input[type=checkbox]')]
function filterChanged() {
  enabled.clear()
  for (const box of checks) if (box.checked) enabled.add(box.value)
  if (!visible(current())) selected = null
  clearSearch()
  update('Filtro aplicado. Se conserva el borrador.')
}
for (const box of checks) box.onchange = () => {
  if (!checks.some(c => c.checked)) {
    box.checked = true
    return update('Mantén al menos un dataset activo.')
  }
  filterChanged()
}
el('all').onclick = () => {
  for (const box of checks) box.checked = true
  filterChanged()
}

const fold = text => String(text ?? '').normalize('NFD')
  .replace(/\p{M}/gu, '').toLowerCase().trim()
let countries = [], reference = null
async function loadCountries() {
  const source = map.getSource('countries')
  if (!source) return
  try {
    const data = await source.getData()
    countries = data.features.map(f => {
      const p = f.properties
      return {
        label: p.NAME_ES || p.NAME, xy: [p.LABEL_X, p.LABEL_Y],
        terms: [p.NAME_ES, p.NAME, p.NAME_EN, p.ISO_A2, p.ISO_A3].filter(Boolean).map(fold)
      }
    }).filter(c => inView(c.xy))
  } catch {
    el('searchState').textContent = 'Países no disponibles. Puedes buscar nodos o coordenadas.'
  }
}
function coordinates(text) {
  const s = text.trim().replace(/º/g,'°').replace(/[′’‘]/g,"'").replace(/[″“”]/g,'"')
  const decimal = s.match(/^([+-]?(?:\d+(?:\.\d*)?|\.\d+))(?:\s*[,;]\s*|\s+)([+-]?(?:\d+(?:\.\d*)?|\.\d+))$/)
    || s.match(/^([+-]?\d+(?:,\d+)?)\s*;\s*([+-]?\d+(?:,\d+)?)$/)
  if (decimal) {
    const [lat, lon] = decimal.slice(1).map(v => Number(v.replace(',','.')))
    return inView([lon, lat]) ? [lon, lat] : false
  }
  if (!s.includes('°')) return /^[+\-\d.,;\s]+$/.test(s) ? false : null
  const part = /(\d{1,3})\s*°\s*(\d{1,2})\s*'\s*(\d{1,2}(?:[.,]\d+)?)\s*"\s*([NSWEO])/gi
  const groups = [...s.matchAll(part)]
  if (groups.length !== 2 || !/^[\s,;]*$/.test(s.replace(part, ''))) return false
  const pair = []
  for (const [, d, m, raw, h] of groups) {
    const sec = Number(raw.replace(',','.')), axis = /[NS]/i.test(h) ? 1 : 0
    if (+m >= 60 || sec >= 60 || pair[axis] !== undefined) return false
    pair[axis] = (+d + m/60 + sec/3600) * (/[SWO]/i.test(h) ? -1 : 1)
  }
  return inView(pair) ? pair : false
}
function clearSearch() {
  reference?.remove()
  reference = null
  el('results').replaceChildren()
  el('searchState').textContent = ''
  el('query').value = ''
}
function locate(result) {
  if (mode !== 'select' || !inView(result.xy)) return
  clearSearch()
  overview = false
  if (result.id) choose(result.id)
  else reference = new gl.Marker({ color: '#743aa8' }).setLngLat(result.xy).addTo(map)
  el('searchState').textContent = result.label
  map.easeTo({ center: result.xy, zoom: result.zoom, duration: 450 })
}
function showResults(items) {
  const out = el('results')
  out.replaceChildren()
  if (items.length === 1) return locate(items[0])
  el('searchState').textContent = items.length
    ? 'Elige un resultado · ' + items.length + ' coincidencias'
    : 'Sin coincidencias locales. Revisa los datasets activos.'
  for (const item of items.slice(0, 12)) {
    const button = document.createElement('button')
    button.type = 'button'
    button.textContent = item.label
    button.onclick = () => locate(item)
    out.append(button)
  }
}
el('clearSearch').onclick = clearSearch
el('search').onsubmit = e => {
  e.preventDefault()
  const raw = el('query').value.trim(), q = fold(raw)
  if (!q || mode !== 'select' || !map.getLayer('points')) return
  clearSearch()
  el('query').value = raw
  const active = visibleNodes()
  const matches = active.filter(n => fold(n.id) === q && inView(n.xy))
  const item = n => ({ id: n.id, xy: n.xy, label: n.id + ' · ' + n.name, zoom: 4 })
  if (matches.length) return showResults(matches.map(item))
  const position = coordinates(raw)
  if (position) return locate({ xy: position, label: raw, zoom: 6 })
  const results = active.filter(n => inView(n.xy) &&
    (fold(n.id).includes(q) || fold(n.name).includes(q))).map(item)
  if (position === false && !results.length) {
    el('searchState').textContent = 'Código desconocido o coordenadas no válidas para Mercator.'
    return
  }
  for (const c of countries) {
    if (c.terms.some(v => v === q || (q.length > 2 && v.includes(q))))
      results.push({ xy: c.xy, label: 'País · ' + c.label, zoom: 3 })
  }
  showResults(results)
}
el('query').onkeydown = event => {
  if (event.key === 'Escape') { event.stopPropagation(); clearSearch() }
}
```

El campo busca dentro de los datasets visibles. Si se pide un código oculto, **Todos** permite ampliar la búsqueda a las dos redes autorizadas. Para países, `LABEL_X` y `LABEL_Y` sitúan una etiqueta de referencia. No son las coordenadas de un almacén. En producción, ofrece paginación si hay más de 12 resultados y deja accesibles desde la lista los registros sin ubicación.

**Pruebas de aceptación mundial**

1. En el arranque se ven los seis puntos. **Ver mundo** vuelve al encuadre inicial en escritorio y móvil. Pantallas muy estrechas pueden necesitar zoom para distinguir puntos.
2. F02 Tokio → W03 Los Ángeles debe cruzar el Pacífico en dos tramos visibles. Comprueba también longitudes +179° y −179° en ambos sentidos, extremos justo en 180° y puntos coincidentes.
3. Prueba **F02 → Asignar a Facility → W02**. Debe desaparecer el arco F01–W02 y aparecer F02–W02. Mueve W02 y verifica que sigue vinculado a F02. **Descartar cambios** recupera los seis registros.
4. Activa **Calor · Transacciones**. En siete días se cuentan 1.550 transacciones. Solo Red A suma 650 y solo Red B suma 900. Cambia a 30 días con ambas redes para ver 7.000. En siete días y mínimo 500 quedan W02 y W03 con 1.430. Cuando se cambie a concentración con mínimo 0, Sídney aporta un punto aunque no tuviera movimientos.
5. Añade W04 → W03 y comprueba que la ruta inversa se distingue, que un duplicado se rechaza y que la pertenencia se mantiene. Filtra por Red A y vuelve a Todos. La ruta debe reaparecer.
6. En la integración posterior permite filtrar por país sin perder las relaciones con instalaciones externas. La vista global debe permanecer accesible aunque el resultado esté vacío. En producción, ofrece edición numérica por teclado y filtros por país, región y empresa autorizada. El ejemplo incorpora selector por código y nombre, sin aplicar filtros geográficos.

**Si se requiere conectar con un arrastre continuo**, dibuja un asa independiente junto al nodo de origen. En `pointerdown` sobre el asa captura el puntero con `setPointerCapture` y recuerda si `dragPan` estaba activo. Durante `pointermove` convierte `clientX/Y` a píxeles relativos al lienzo con `getBoundingClientRect()` y usa `map.unproject` para la previsualización. En `pointerup` consulta `queryRenderedFeatures` con esos píxeles y el filtro de destino del ejemplo. Al capturar el puntero, `event.target` seguirá señalando el asa. Finaliza solo con un destino válido y único. En salida, Escape, `pointercancel`, pérdida de captura o foco, limpia la línea, suelta la captura, restaura el estado anterior del mapa y evita procesar el clic residual. Usa `touch-action: none` solo en el asa. Si se prefiere arrastrar la capa WebGL directamente, véase el [ejemplo oficial de punto arrastrable](https://maplibre.org/maplibre-gl-js/docs/examples/create-a-draggable-point/).

## 5. Integración y trampas que conviene anticipar

### Cómo extenderlo sin consultar el código de Rainmapper

| Función de Rainmapper | Funcionamiento y aplicación sugerida en M3 |
|---|---|
| Selector rápido y ajustes | Botones de mapa, métrica y periodo para cambios inmediatos. Reserva el panel de ajustes para valores predeterminados, visibilidad, fuentes, radio, intensidad y transparencia. Guarda preferencias de dispositivo por usuario y ámbito, separadas de los registros del ERP. |
| Periodos e histórico | En lluvias hay 1, 7, 14, 21, 30, 60 y 90 días. El modo histórico permite trabajar con otra fecha. Para M3 indica fecha final, zona horaria, unidad y última actualización. Compara periodos equivalentes y deja visible el estado de carga. |
| Métrica, tamaño, color y leyenda | En las estaciones, radio y color se leen de propiedades. Para M3, selector de operaciones, unidades, pedidos o importe. Elige una unidad por vista y aclara moneda y conversiones. Conserva una leyenda discreta para tipos y otra continua para actividad. Ofrece un valor numérico además del color. |
| Mapa de calor y campo IDW | Rainmapper admite calor según configuración y regula intensidad, radio, opacidad y curva de peso. IDW estima un campo entre estaciones ponderando por distancia, con corrección de altitud opcional. Para operaciones discretas usa puntos y agregados. IDW podría inventar actividad en zonas sin instalaciones. |
| Ficha, vista previa y pulsación prolongada | Rainmapper abre detalles al pulsar y ofrece vista previa al pasar el ratón a partir del zoom configurado. La pulsación larga permite consultar terreno y la estación lluviosa próxima. En M3 muestra código, Facility, almacén principal, dirección, actividad, conexiones y fecha de datos. Cancela el gesto si empieza un desplazamiento y ofrece alternativa de teclado. |
| Lista, solapamientos y geometría | En setales hay lista, búsqueda, selección, áreas, microáreas, edición de polígonos y círculos con TerraDraw. Para M3 podría haber zonas de reparto, polígonos de servicio o radios de cobertura. Modelarlos en una fuente distinta de las fronteras. Hacer que lista y mapa apunten al mismo ID. |
| Observaciones y borradores | La pantalla de observación admite abrir sin punto previo, buscar, proponer ubicación y confirmar. Aplica la misma secuencia a un Warehouse sin coordenadas. El pin de búsqueda y el registro editable deben poder cancelarse por separado. |
| Medición y perfil | En Rainmapper se pueden añadir, mover y deshacer puntos y consultar el perfil del terreno. Para M3 permite comparar distancias geográficas. Un tiempo de conducción o una ruta de transporte necesitan otro servicio y su propia atribución. |
| Relieve y 2D/3D | Se prepara una fuente `raster-dem` Terrarium y se activa con `map.setTerrain({source: id, exaggeration: factor})`. Se desactiva con `map.setTerrain(null)`. Mantén por defecto la red mundial en 2D. Para vista oblicua habría que permitir inclinación, revisar el DEM y verificar la CSP. |
| Modos y permisos | El visor carga herramientas de histórico, predicción, observaciones, medición y setales como módulos. En M3 separa lectura, edición de ubicaciones, edición de vínculos e informes. La autorización se comprueba en el backend para cada acción. |
| Calidad, ayuda y créditos | Rainmapper indica fuentes atrasadas, pendientes o inaccesibles, coordenadas en revisión, leyenda, créditos y ayuda. En M3 muestra recuentos de registros cargados, visibles, sin posición, fuera de proyección y sin actividad conocida. Mantén ayuda y acciones traducibles, con formatos de fecha y número locales. |

### Filtros en capas grandes

Fragmento opcional para una fuente que ya contiene todos los elementos autorizados. Añade `dataset` a cada punto y `fromDataset`, `toDataset` a cada enlace. Conserva cualquier filtro previo al combinar expresiones. El ejemplo del ZIP aplica el predicado en memoria y actualiza las colecciones.

```js
const activeIds = ['literal', Array.from(enabled)]
const accepts = key => ['in', ['get', key], activeIds]
map.setFilter('points', accepts('dataset'))
map.setFilter('membership', ['all', ['==', ['get', 'preview'], false],
  accepts('fromDataset'), accepts('toDataset')])
map.setFilter('warehouse-routes', ['all', accepts('fromDataset'), accepts('toDataset')])
map.setFilter('heat', accepts('dataset'))
```

Antes de alternar conjuntos, decide si son orígenes complementarios, escenarios excluyentes o familias de objetos. Si dos escenarios contienen la misma instalación, no sumes las transacciones dos veces. Si el mismo código pertenece a dos compañías, mantén identidades distintas. Los marcadores HTML quedan fuera de `setFilter` y deben ocultarse de forma explícita.

### Búsqueda mundial de ciudades y direcciones, opcional

El ejemplo entregado resuelve sin consultas externas los seis registros, los países y las coordenadas. Para cualquier otra localidad, Rainmapper consulta [Photon](https://github.com/komoot/photon) con datos de OpenStreetMap. En M3 separa el campo de búsqueda interna de la acción explícita «Buscar lugar en línea». Solicita autorización del proveedor y del administrador antes de activarla. Con la CSP de este ejemplo el acceso externo está bloqueado.

En el visor de lluvias se envían hasta 8 resultados, centro aproximado para priorizar cercanía, una espera mínima de 1 s entre solicitudes, caché en memoria de 50 claves, contador de segundos y timeout de 60 s. Para cobertura mundial omite la preferencia geográfica por defecto. Añádela si se elige «Cerca de la vista». No añadas un filtro fijo de España. En resultados homónimos muestra localidad, región y país y deja elegir.

Ejemplo opcional de petición, para incorporar únicamente si se aprueba el servicio y el origen en `connect-src`. Un proveedor interno compatible puede reemplazar la URL. El llamante debe proporcionar un campo dedicado a lugares públicos, cancelar al cerrar el panel y evitar enviar códigos internos, nombres privados, coordenadas o direcciones de clientes.

```js
let pendingPlace = null
async function findPublicPlace(place) {
  pendingPlace?.abort()
  const controller = new AbortController()
  pendingPlace = controller
  const started = performance.now()
  const status = el('searchState')
  let timedOut = false
  const tick = () => {
    status.textContent = 'Buscando lugares online… (' +
      Math.floor((performance.now() - started) / 1000) + ' s)'
  }
  tick()
  const interval = setInterval(tick, 1000)
  controller.signal.addEventListener('abort', () => clearInterval(interval), { once: true })
  const timer = setTimeout(() => { timedOut = true; controller.abort() }, 60000)
  try {
    const params = new URLSearchParams({ q: place.trim(), limit: '8' })
    const response = await fetch('https://photon.komoot.io/api/?' + params,
      { signal: controller.signal, credentials: 'omit', referrerPolicy: 'no-referrer' })
    if (!response.ok) throw Error('HTTP ' + response.status)
    const data = await response.json()
    if (pendingPlace !== controller || controller.signal.aborted) return
    const results = data.features.filter(f => f.geometry?.type === 'Point' &&
      inView(f.geometry.coordinates)).map(f => {
      const p = f.properties
      const label = [...new Set([p.name, p.city, p.state, p.country].filter(Boolean))].join(' · ')
      return { label, xy: f.geometry.coordinates, zoom: 10 }
    }).filter(r => r.label)
    if (results.length) showResults(results)
    else status.textContent = 'Sin resultados del proveedor.'
  } catch {
    if (pendingPlace === controller && (timedOut || !controller.signal.aborted))
      status.textContent = timedOut ? 'Tiempo de espera agotado (60 s).' : 'Error del proveedor.'
  } finally {
    clearInterval(interval)
    clearTimeout(timer)
    if (pendingPlace === controller) pendingPlace = null
  }
}
```

Al integrar el fragmento, llama a `pendingPlace?.abort()` al iniciar búsqueda local, cambiar dataset o cerrar, y limpia la referencia. Añade caché y control de frecuencia en el adaptador según las condiciones del proveedor. Conserva la atribución de Photon y OpenStreetMap. Para nombres en múltiples idiomas mantén el valor original y normaliza solo las claves de búsqueda.

### Comprobaciones antes de conectar M3

1. **Lectura**. Si se usa Odin, comprobar [M3 H5 SDK y MIService](https://github.com/infor-cloud/m3-h5-sdk) y la [referencia del SDK](https://infor-cloud.github.io/m3-h5-sdk/). Identificar en el entorno programas y transacciones MI disponibles, claves, paginación, permisos y fuente de coordenadas. Si solo hay direcciones, acordar cómo resolverlas y dónde persistir posiciones verificadas. No presuponer nombres de API ni escritura de coordenadas en los maestros.
2. **Borrador y guardado**. Conservar instantánea original y cambios por ID. Mostrar el valor anterior y el propuesto. Al confirmar, revalidar contexto, permisos, versión del registro y restricciones de negocio. Si se carece de una operación admitida, presentar el cambio como propuesta. Tras guardar, releer los registros afectados y conservar por separado los fallos parciales. Si cambia la empresa o división, invalidar peticiones antiguas y resolver el borrador antes de cambiar de contexto.
3. **Rendimiento**. El ejemplo recalcula seis puntos. Con muchos almacenes usa capas para el conjunto estable y una fuente pequeña para el punto activo, sus conexiones y la línea provisional. Oculta los originales durante la edición. Indexa enlaces por nodo, agrupa repintados con `requestAnimationFrame` y evita llamadas MI durante el gesto.
4. **Cambios de estilo**. `setStyle` puede eliminar fuentes y capas propias. Reinstálalas tras `style.load` comprobando `getSource` y `getLayer`, y repinta con el borrador actual. Registra los manejadores una sola vez. Si solo alternas fondos ya presentes, cambia `visibility`. Para desmontar manualmente, quita primero las capas y luego la fuente. Llama a `map.remove()` al cerrar el componente.
5. **Interacción**. `e.point` son píxeles del mapa y `e.lngLat` son coordenadas. Una consulta puede devolver la misma entidad en varias teselas. Deduplica por clave y permite elegir en la lista si hay solapamiento. Conserva el encuadre al editar. Usa `textContent` o `Popup.setDOMContent` para textos de M3.
6. **Búsqueda**. Busca primero por códigos y nombres ya disponibles. Las coordenadas pegadas en decimal o grados, minutos y segundos se pueden interpretar localmente, como en Rainmapper. Distingue el formato que escribe el usuario del orden GeoJSON. Deja la geocodificación externa de direcciones fuera del flujo hasta que exista un proveedor autorizado.

## 6. Referencias verificadas en Rainmapper

Sirven para trazabilidad. Todo lo necesario para entender el patrón está arriba. Las rutas corresponden a la revisión indicada al inicio.

| Archivo y líneas | Patrón observado |
|---|---|
| `rainmapper_core/viewers/maplibre-viewer/index.html` 9 y 418 | CSS y JS 4.7.1 desde unpkg. |
| `rainmapper-app/app/mushroom_known_sites_ui.py` 179–183 y `rainmapper-app/app/web_server.py` 539–542 | CSS y JS 5.24.0 desde unpkg y `@watergis/maplibre-gl-terradraw@1.0.1` desde jsDelivr. Para puntos y conexiones basta MapLibre. |
| `rainmapper_core/viewers/maplibre-viewer/app.js` 98–290 y 1367–1388 | Estilo en objeto o URL, Satellite+, híbrido, topográfico, Liberty, constructor y ajuste al tamaño. |
| Mismo `app.js` 2893–2924, 3991–4083 y 4885 en adelante | Datos por periodo, `authFetch`, control de respuestas tardías, `FeatureCollection` de estaciones, tamaño y color por propiedades, cambio de fondo y clic delegado. |
| Mismo `app.js` 12–66, 2440–2490, 2762–2794, 2824–2837, 2926–2964 y 4813–4824 | Periodos, visibilidad, peso por métrica, selección por fuente, calor y relieve. |
| Mismo `app.js` 4107–4280 y `index.html` 83–125 y 152–231 | Controles, ayuda, consulta local decimal/DMS y Photon con cancelación y caché. |
| `rainmapper-app/app/known-sites.js` 59–60 y 171 | Zoom, escala y orientación norte. |
| `rainmapper-app/app/known-sites.js` 37–58, 103–145 y 217–239 | Estilos, controles arrastrables de centro y radio, aislamiento de TerraDraw, capas de selección y borrador, detección de geometrías bajo el cursor. |
| `rainmapper-app/app/observation-map-workspace.js` 63 y 150–178 | Vista inicial sin inventar ubicación, punto candidato, confirmación y cancelación. |
| `rainmapper_core/viewers/prediction-map/prediction-bootstrap.js` 310–324 y `measurement-mode.js` 79–104 y 124–194 en esa carpeta | Marcador arrastrable, polilínea y tramo provisional, repintado y retirada de manejadores. Es el patrón más cercano a conectar nodos. |
| `rainmapper_core/viewers/prediction-map/measurement-terrain.js` 13–55 | Interpolación esférica y continuidad al pasar de +180° a −180°. |

**Primer hito recomendado para Claude**. Validar en el marco real un mapa mundial con dos instalaciones y cuatro almacenes ficticios y sin escritura en M3. Comprobar que se puede seleccionar, mover, reasignar en borrador y descartar sin peticiones de escritura. Después conectar la lectura de M3 y confirmar con el responsable funcional qué relaciones se pueden modificar, quién puede hacerlo y cómo se resuelven los almacenes principales.
