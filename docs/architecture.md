# Architecture

Revisión general del 18/09/2026 contra código HA 0.2.312 / worker 1.1.3;
ampliación acotada del 22/09 para diagnóstico paginado, consenso y memoria
incluidos en HA 0.2.319 / worker local 1.1.5. No implica reauditoría del resto.
[Fuentes y límites de la auditoría](reports/documentation-audit-2026-09-18.md).
El estado desplegado y las pruebas históricas se consultan en [contexto activo](active-context.md).
Ampliación acotada del 07/11/2026: protección común de coordenadas, revisión
administrativa y catálogo AEMET de 0.2.341. No implica reauditoría del resto.

## Workspace real

La ruta de trabajo valida es `/Users/carlosginebrosa/Developer/RainmapperHA`. La copia antigua en iCloud/Mobile Documents no debe usarse para desarrollo, validacion ni commits porque puede estar desfasada.

Un único checkout raíz en `inicial`, upstream `origin/inicial`. El asistente
LLM/MCP se conserva en `feature/local-llm`, sin integrarse en este árbol ni en
la imagen HA. [Mapa de ramas y datos conservados](repository-branches.md).

## Resumen tecnico
RainmapperHA es una aplicacion Python empaquetada en Docker y Home Assistant. El core descarga y normaliza datos meteorologicos en CSV y admite histórico particionado Parquet. Incluye Predictor por áreas y predicción por coordenadas con ejecutores local y worker. Una segunda capa genera GeoJSON para visores modernos y, si se activa legado publico, mapas HTML clasicos con Bokeh. La app de Home Assistant anade webUI, schedule interno, MapLibre protegido, publicacion legacy opcional a `/config/www` e integracion con ingress/sidebar.

La arquitectura actual no separa completamente dominio, infraestructura y UI: todavia hay scripts grandes, aunque la duplicidad fisica entre raiz y `rainmapper-app/app` ya fue retirada. Aun asi, el flujo esta estabilizado y funciona como pipeline de ficheros.

## Stack tecnologico
- Lenguaje: Python 3.11, JavaScript estatico, HTML, CSS, shell.
- Runtime Python: `python:3.11-slim` en Docker.
- Gestor de paquetes Python: `pip` con `requirements.txt`.
- Sistema de build: Dockerfile y Docker Compose.
- Librerias Python principales: pandas, numpy, requests, BeautifulSoup, lxml, googlemaps, bokeh, pytz, Pillow.
- Librerias UI: Leaflet 1.9.4 via CDN, MapLibre GL JS 4.7.1 via CDN.
- Librerias de estado JS: no detectadas.
- Librerias de routing JS: no detectadas.
- Librerias de validacion: pendiente de confirmar; no se ha detectado framework dedicado.
- Librerias HTTP/API: `requests`, `rainmapper_core.sources.sodapy_local`, `googlemaps`.
- Librerias de testing: `unittest` de la libreria estandar en `tests/`; no se ha detectado `pytest`.
- Persistencia: CSV/JSON y objetos direccionados por contenido son las fuentes
  autoritativas. SQLite se usa como artefacto regenerable del
  precálculo semanal del Predictor, activado bajo
  `/media/rainmapper/results/predictor-precompute` tras migración explícita
  (ruta legacy `predictor_precompute` sin marcador) para excluirlo del backup de
  `/share`. El nuevo mapa añade índices SQLite locales para consultas espaciales
  y ráster por ventanas usados por los ejecutores HA/worker. La investigación WU
  local guarda revisiones autoritativas en SQLite; no es una caché prescindible.
- Despliegue: GitHub como repositorio de app HA y GHCR como registry de imagenes preconstruidas; Home Assistant descarga `ghcr.io/cginebrosa/rainmapperha:<version>` cuando existe la imagen publicada.

## Estructura de carpetas
- `rainmapper-app/`: paquete de Home Assistant.
- `rainmapper-app/app/`: codigo especifico de Home Assistant que entra en la imagen HA (`web_server.py`, `mushroom_catalogs_ui.py`, `mushroom_profiles_ui.py`, `mushroom_gis_mappings_ui.py`, `mushroom_known_sites_ui.py`, `mushroom_workers_ui.py`). El core, store/validador de setas y visores se copian desde las rutas canonicas de raiz durante el build.
- `rainmapper-local/`: runtime Docker local y scripts especificos de pruebas locales.
- `rainmapper-local/docker-compose.yml`: compose local con el servicio historico `rainmapper` y el servicio `rainmapper-ha-ui`, que levanta la WebUI HA contra `docker-data/` para pruebas locales sin tocar Home Assistant y comparte la red privada de computo local.
- `rainmapper-worker/`: imagen/servicio de cálculo del worker externo; no
  contiene GIS/DEM propios ni la WebUI administrativa de HA. Su servidor de
  estado monta el Explorador de modelos de solo lectura en `/models`.
- `rainmapper-local/docker-compose.worker.yml`: despliegue del worker (portable, se ejecuta siempre en la máquina local que hace de worker, sea de laboratorio o el real emparejado con HA vía `--rainmapper-url`) con el volumen persistente `rainmapper-worker-data`.
- `rainmapper_core/viewers/leaflet-viewer/`: fuente canonica del visor Leaflet.
- `rainmapper_core/viewers/maplibre-viewer/`: fuente canonica del visor MapLibre.
- `scripts/`: utilidades versionadas de desarrollo; contiene `smoke-test.sh`, `docker-offline-functional-test.sh`, `backup-data.sh`, `build-push-ha-image.sh`, `check-history.py`, `compare-tomap-builder.sh`, `aemet-backfill-30-days.py`, `reconstruct-mushroom-gis-mappings.py`, `reconstruct-mushroom-observation-context.py`, `build-mushroom-observation-features-v0.py`, `build-mushroom-learned-model-v0.py`, `build-mushroom-profile-v0-candidate.py`, `audit-mushroom-profile-v0-source.py` y `validate-mushroom-data.py`.
- `local_update.sh`: wrapper compatible de raiz hacia `rainmapper-local/local_update.sh`; runner local solo update, util para refrescar descargas actuales e incrementales sin reconstruir `Tomap` ni publicar visores.
- `rainmapper_core/sources/meteoclimatic_local/`: cliente local Meteoclimatic.
- `rainmapper_core/sources/sodapy_local/`: copia local/adaptada de Socrata client.
- `rainmapper_core/sources/wunderground/`: parser/scraper Wunderground.
- `rainmapper_core/create_aemet.py`: cliente/normalizador AEMET OpenData.
- `rainmapper_core/config/`: configuracion Python compartida (`const`, `config`, `config_wunderground`) usada por Docker local y HA.
- `Data/`: CSV historicos locales, ignorados por Git.
- `Tomap/`: CSV intermedios para mapas, ignorados por Git.
- `Plots/`: HTML Bokeh generados, ignorados por Git.
- `docker-data/`: volumenes locales Docker, ignorados por Git.
- `docker-media/rainmapper/geography/`: geografía operativa completa de HA local.
- `geography-sources/`: originales, expansión y preparaciones anteriores,
  datos excluidos de Git/Docker y notas de procedencia conservadas en Git. Los ejecutores consumen publicaciones
  activadas mediante configuración/manifiestos, no las carpetas de fuentes.
- `local-apps/wunderground/code/`: visor local WU;
  no empaquetado en HA. Revisiones y caché en SQLite bajo `local-apps/wunderground/data/`.
- `local-apps/gbif/code/`: código del visor local; snapshots y fotografías en
  `local-apps/gbif/data/`, excluidos de Git y Docker. Guía e informes en `local-apps/gbif/docs/`.
- `docs/`: documentacion de continuidad.

## Mapa de predicción: lectores residentes y motor compartido

[Especificación central](mushrooms/prediction-map-specification-es.md).
`mushroom_prediction_map_ui.py` sirve `/protected/prediction-map/index.html`
combinando MapLibre compartido y `rainmapper_core/viewers/prediction-map/`.
`PointExecutor` y `QueryBroker` ejecutan consultas locales; `mushroom_map_worker.py`
y `mushroom_map_runtime.py` implementan ejecución remota/publicación de entradas.
No hay un segundo motor científico JavaScript.

`EcologyReader` recarga perfiles/catálogos/mappings y separa clasificación
territorial de `daily_season_phases`: suelo/pH, hosts/hábitat y altitud determinan
compatibilidad; la fecha determina temporada. La lista de descartes incluye el
complemento de las elegibles del día, también fuera de temporada. El suelo no
identificado se muestra como tal; exigirlo depende de la regla de cada ficha.
`PointModelRuntime` y `mushroom_map_prediction` consumen evidencia por especie
con datos del punto. No fusionan fichas de Rovelló ni convierten un resultado
nulo en cero. La UI expresa IFF, no probabilidad de presencia.

El cliente prefiere worker y reintenta una vez en local si el envío recibe 503
`worker_busy` o `executor_unavailable` (`prediction-mode.js`). No cambia la
preferencia persistida y no reenvía una consulta ya aceptada. «Local» designa el
servidor que sirve el mapa. `QueryBroker._local_loop` comprueba los lectores
al inicializarse y los cierra tras 60 segundos sin consultas locales, contados
desde el final de la comprobación o de la última consulta. Los sondeos del
worker no prolongan el plazo. La siguiente consulta abre solo los lectores
que necesita. Si falla la preparación inicial, se liberan los lectores y se
registra el error sin reintentar automáticamente.

Geografía pesada y modelos son datos persistentes distribuidos fuera de la
imagen; configuración explícita y manifiestos determinan lo activo. La integración
GEODE/MFE nacional y la agregación SoilGrids para áreas siguen siendo trabajo
separado de la lectura puntual. No deducir cobertura completa del mapa visible.

## Política territorial compartida y geografía preparada (0.2.330)

Ampliación acotada del 28/09/2026, sin reauditar el resto de esta arquitectura.
`mushroom_territorial_context.resolve_context` aplica prioridades por campo a
IDs aceptados: árboles MFE25→MVC50, bosque MVC50→Cobertes, sustrato
MVC50→geología. Registra contradicciones explícitas; no clasifica por nombres.
`mushroom_territorial_reader.TerritorialSession` comparte lector/catálogo durante
reconstrucción; microáreas resuelven por muestra antes de agregar. Recuperación
puntual y mapa consumen la misma política. Evidencia revisada queda preservada.

MVC50 preparado es SQLite/RTree con geometrías exactas y atributos mínimos;
consulta acotada, no lectura completa del original por punto. La configuración
geográfica y manifiestos seleccionan capas; las prioridades semánticas están en
código. `prepare-mvc50-point-index.py` prepara fuera de HA;
`register-mvc50-map-index.py` registra la publicación y su puntero
`geography/CURRENT.json`. `prepare-territorial-dataset.py` activa metadatos
`territorial-context.json` y `geography-dataset.json` referenciando assets existentes.
Transporte/caché por contenido reutilizados, sin segundo circuito de GIS ni
copias por observación. Originales todavía necesarios para inventario de mapeos.
[Contrato, fuentes, límites y procedimiento](mushrooms/territorial-source-policy-es.md).

## Observaciones y trazabilidad del ajuste (0.2.329–0.2.330)

La ficha del mapa enlaza una consulta histórica completa con contexto de
observación. La consulta abarca todas las especies y resalta la observada.
`mushroom_training_observations.py` mantiene trazabilidad indexada SQLite por
modelo e ID; `mushroom_map_model_runtime.py` la consulta para el modelo seleccionado
en cada día. Se transporta el índice con los artefactos, no listas completas por
predicción. Ausencia de trazabilidad no equivale a observación excluida.
El ajuste operativo final y el protocolo de evaluación no cambian por añadirla.
[Implementación y pruebas](reports/observation-prediction-check-local-2026-09-27.md).

## Diagnóstico paginado del mapa (0.2.319)

El contrato puntual acepta `applicability_page={day,offset}` sólo para una especie.
No añade un endpoint: reutiliza `/queries`, autorización, cola y ejecutor elegido.
`PointModelRuntime` resuelve su semana y consulta el candidato del día;
`compare_prepared` transmite el offset a `predict_bundle_many`. La respuesta
opcional incluye como máximo 32 filas compactas de variable/valor/mínimo/máximo.

`prediction-mode.js` la solicita al abrir el aviso y pagina mediante Cargar más;
verifica fecha/zona/procedencia y muestra fallos sin mezclar generaciones. La lista
con scroll conserva contador. El camino normal conserva tres ejemplos y límites
anteriores; no lleva vectores completos ni persiste diagnósticos. El cálculo del
IFF y la selección no se sustituyen por el detalle. Límites y validación en
`mushroom_prediction_map.py`; pruebas de invariancia y paginación en runtime.

## Consenso reversible de recomendaciones (0.2.318)

`mushroom_recommendation_policy.py` aplica política separada de las generaciones:
legacy/shadow/prudent, `consensus_v1`, capacidad worker `recommendation_consensus_v1`.
Los consumidores del Predictor y del mapa mantienen ganador/IFF y guardan una
decisión compacta con dos alternativas semanales, sus probabilidades y estados;
las features de alternativas no se transportan. La política afecta identidades de
servicio/resultados, no el entrenamiento. UI en Modelos de predicción; configuración
persistida junto a suspensiones y conservada al promover modelos.

El consenso actúa ante recomendación favorable e IFF ≥60 para Ou/Edulis/Pinícola.
Reservas por datos ausentes cuentan familias evaluadas, nunca las no ejecutadas;
la UI distingue desacuerdo, comparación no disponible y modo sólo comparación.
Reglas, evidencia y límites de generalización en `docs/decisions.md` (22/09).

## Memoria de recepción y validación de precálculo (0.2.318)

`web_server.py` recibe `precompute-artifact` mediante `iter_artifact_request_body`,
con autorización previa y bloques de hasta 1 MiB hacia temporal. Conserva soporte
Content-Length/chunked, límites, SHA y activación atómica. El validador compartido
`mushroom_predictor_precompute._validate_published_rows` procesa una respuesta
compartida y sus alias cada vez, liberándola antes de la siguiente; conserva las
claves mínimas para validación relacional. Worker reutiliza este mismo código.
No se modifica el formato SQLite ni se sustituye integridad por aumento de límites.

La menor memoria medida en procesos de diagnóstico no equivale al consumo completo
del servidor: cachés y RSS residual se investigan por separado. Evidencia histórica
en `docs/reports/ha-memory-precompute-2026-09-22.md`; estado en active-context.

## Estado hídrico compartido y metadatos de modelos (0.2.315)

`rainmapper_core/mushroom_water_physics.py` es el núcleo de ET₀ y extracción
regulada en una capa 0–30 cm, contrato `regulated_pm_single_layer_v1`.
`mushroom_map_water_physics.py` reexporta por compatibilidad, no duplica ecuaciones.
`mushroom_soil_water_state.py` integra capacidad SoilGrids, calentamiento y
variables; `mushroom_ml_weather_workspace.py` y `mushroom_ml_area_weather_runtime.py`
lo usan en entrenamiento e inferencia/precálculo. `mushroom_map_hydrology.py`
adapta al punto y añade la comparación visual con el depósito simple anterior.
HA y worker empaquetan el mismo núcleo. No hay dependencia de Copernicus/ICGC
para calcular; sus datos sólo forman parte de auditorías.

Se simula por microárea antes de agregar al área. Hasta 365 días de historia,
con al menos 90 días completos y convergencia inicial; recortar una gráfica no
reinicia el depósito. El balance climático P−ET₀ se mantiene separado de ΔS.
Cambiar contrato exige reconstruir/reentrenar datos y pesos físicos. Precálculo
1.7 y publicación runtime 1.3 invalidan semánticas antiguas; migrar revisión de
una solicitud o hiperparámetros no equivale a aceptar resultados antiguos.
[Fórmulas, entradas, límites y consumidores](mushrooms/SMI/adoption-2026-09-20/README.md).

`mushroom_model_labels.py` comparte nombres y descriptores entre capas de
presentación. Un observador opcional de `compare_prepared` obtiene las columnas
del artefacto ya cargado; `PointModelRuntime` asocia el descriptor al ganador
diario real. El protocolo del mapa deduplica `model_labels`/`model_details` y
referencia índices por fecha. UI ES/CA/EN presenta SMI y balance directo por
separado, sin recalcular modelos ni transportar columnas completas.

`mushroom_ml_policy_store.py` separa reglas en `mushroom_ml_prediction_policy.json`
y deja referencia en el registro de generaciones. `load_registry` resuelve
reglas vivas; snapshots/runtime transportan política efectiva sellada. Cambiar
reglas invalida caché/publicación; promoción no las sobrescribe. Exportación e
importación desde Workers sólo contienen reglas y requieren validar revisión.
[Contrato y migración](mushrooms/model-suspensions-es.md).

## Rutas de media y compatibilidad

`rainmapper_core/media_layout.py:organized` valida `.media-layout-v1.json` y
rechaza journals incompletos. `mushroom_paths.py` usa el layout organizado solo
con ese marcador; respeta overrides explícitos y mantiene las rutas legacy en
su ausencia. `scripts/manage-media-layout.py` es una operación offline explícita:
instalar/arrancar HA no la ejecuta.

| Datos | Ruta bajo `/media/rainmapper`, con marcador |
| --- | --- |
| Geografía compartida | `geography/` |
| Modelos/archivo | `results/models/`, `results/model-archive/` |
| Artefactos | `results/artifacts/` |
| Precálculo | `results/predictor-precompute/` |
| Transferencia worker | `transfers/worker/` |
| TAR runtime | `cache/predictor-runtime-archives/` |

JSON privados de perfiles, observaciones, catálogo y mappings continúan en
`/share/rainmapper/mushroom-data`. El Dockerfile copia defaults explícitos y una
semilla vacía de observaciones, no el archivo personal del checkout.
[Procedimiento y migración realizada](mushrooms/ha-media-organization-proposal-es.md).

## Punto de entrada de la aplicacion
Hay varios entry points segun entorno:

- Docker local: `rainmapper-local/Dockerfile` ejecuta `/app/run.sh`, copiado desde `rainmapper-local/run.sh`. La raiz conserva wrappers de compatibilidad.
- Home Assistant: `rainmapper-app/Dockerfile` ejecuta `/run.sh`.
- Core de datos: `python -m rainmapper_core.rainmapper` como entrypoint canonico; implementacion en `rainmapper_core/rainmapper.py`.
- Paquete compartido de core: `rainmapper_core/`.
- Configuracion Python compartida: `rainmapper_core/config/`, sin wrappers raiz.
- Upsert de historicos incrementales: `rainmapper_core/incremental_upsert.py`.
- Reconstruccion Tomap sin descarga: `rainmapper_core/tomap.py` como entrypoint canonico ejecutable con `python -m rainmapper_core.tomap`.
- Mapas Bokeh: `python -m rainmapper_core.bokeh_maps` como entrypoint canonico; implementacion en `rainmapper_core/bokeh_maps.py`.
- GeoJSON: `rainmapper_core/geojson.py` como entrypoint canonico ejecutable con `python -m rainmapper_core.geojson`.
- WebUI HA: `rainmapper-app/app/web_server.py`.
- UI de computo: `rainmapper-app/app/mushroom_workers_ui.py`.
- Worker externo local: `./mushroom_worker_start.sh` y
  `./mushroom_worker_stop.sh`; servicio Python en
  `scripts/run-mushroom-worker-service.py`.
- Pipeline compartido de reconstruccion: CLI
  `scripts/run-mushroom-rebuild-pipeline.py` sobre
  `rainmapper_core/mushroom_rebuild_pipeline.py`.
- Flujo setas v0: wrappers raiz `mushroom_gis_mappings_rebuild.sh`, `mushroom_observation_context_rebuild.sh`, `mushroom_observation_features_v0_build.sh` y `mushroom_learned_model_v0_build.sh`.
- Leaflet: `rainmapper_core/viewers/leaflet-viewer/index.html` y `app.js`, desde la ruta canonica.
- MapLibre: `rainmapper_core/viewers/maplibre-viewer/index.html` y `app.js`, desde la ruta canonica.

## Flujo principal
1. Se arrancan Docker local o app HA.
2. El wrapper prepara rutas y variables de entorno.
3. En HA, `serve` arranca `web_server.py`.
4. El usuario pulsa `Run update`, `Generate maps` o `Run all`, o el schedule dispara una accion.
5. `python -m rainmapper_core.rainmapper` descarga datos y actualiza CSV historicos/incrementales.
6. `python -m rainmapper_core.tomap` reconstruye CSV `Tomap` para los periodos acumulados desde historicos incrementales sin descargar datos nuevos, delegando en `rainmapper_core/tomap.py`.
7. En `MODE=maps`, `MODE=all` y `Generate maps`, `python -m rainmapper_core.tomap` reconstruye `Tomap` antes de generar salidas publicables.
8. Si `publish_to_www=true`, `python -m rainmapper_core.bokeh_maps` genera HTML Bokeh en `Plots`.
9. `python -m rainmapper_core.geojson` genera GeoJSON desde `Tomap` delegando en `rainmapper_core/geojson.py`.
10. `web_server.py` deja GeoJSON en `PublicData` y sirve MapLibre protegido; solo publica HTML/visores legacy en `/config/www` si `publish_to_www=true`.
11. Home Assistant debe usar como visor operativo `/protected/maplibre/index.html` y datos `/protected/maplibre/data/*`. Bokeh, Leaflet publico y visores publicos antiguos son legado opcional bajo `/local/...` cuando `publish_to_www=true`.
12. Si `backfill_months_enabled=true`, el wrapper de ejecucion divide la
    actualizacion en ventanas mensuales, hace backup previo de incrementales,
    aplica pausas configurables entre ventanas y reutiliza los procesos de
    fuente existentes pasando rangos convertidos a `days_init/days_end` o, en
    Wunderground, fechas locales exactas para evitar solapes por UTC.

## Componentes, modulos o capas principales

### Core de descarga y datos
- Ruta: `rainmapper_core/rainmapper.py`; entrypoint `python -m rainmapper_core.rainmapper`.
- Responsabilidad: descarga Meteocat, Meteoclimatic, Wunderground y AEMET opcional; actualiza historicos; escribe estado por fuente; metricas Wunderground.
- Dependencias: pandas, requests, BeautifulSoup, googlemaps y helpers de fuente en `rainmapper_core/sources/`.
- Relacion: alimenta `rainmapper_core.bokeh_maps` y `rainmapper_core.geojson`. Desde `0.2.71`, registra en `Data/source_status.json` el resultado de cada fuente y puede continuar con incrementales previos si una fuente falla completamente. El estado por fuente incluye duraciones reales medidas con temporizadores locales; no usar los logs `start_count/end_count` como metrica fiable cuando hay paralelismo porque comparten un temporizador global. Wunderground usa la API JSON `history/daily` como fuente primaria y el scraper HTML como fallback. La API admite modos mensual y semanal mutuamente excluyentes; cuando una consulta incluye hoy, el cliente compara por timestamp variantes CDN separadas por `Accept-Encoding` y conserva exclusivamente la respuesta mas reciente.

Wunderground obtiene la clave publica de la pagina de una estacion una vez por
ejecucion y la comparte en memoria antes de lanzar los hilos. El respaldo HTML
solicita el sitio antiguo con `wu_prefer_legacy=true`, sin navegador. La clave
fija anterior queda retirada. Limites, errores y override local en
[Clave dinamica y respaldo HTML](../rainmapper-app/DOCS.md#clave-dinamica-y-respaldo-html).

### Autocuración oficial de huecos

El refresco diario reciente AEMET es independiente: `create_aemet.run_update`
invoca `aemet_recovery.recover`, que reutiliza el cliente OpenData existente para
reconsultar los últimos 30 días en dos bloques de hasta 15. Los campos oficiales
no vacíos tienen prioridad sobre los horarios provisionales, incluso en días
completos y correcciones a la baja. El estado conserva lo confirmado ante fallos,
sin omitir consultas posteriores. Se ejecuta también desde web/scheduler al ser
parte del descargador. Detalles y convención 07–07 UTC en
[AEMET OpenData](../rainmapper-app/DOCS.md#provisionales-horarios-y-diarios-oficiales).
Si falla la consulta diaria pero funciona la horaria, AEMET queda en `PARTIAL`
(código 2, datos utilizables); fechas aún no publicadas no degradan la fuente.

Desde 0.2.341, las horarias AEMET sin precipitación conservan coordenadas y otros
sensores; lluvia ausente no equivale a cero ni borra mediciones previas. El módulo
`aemet_station_inventory.py` completa sólo estaciones/posiciones ausentes mediante
el inventario oficial OpenData: una consulta conjunta de índice y datos, con
30 s de plazo, 512 KiB de datos y 1.200 estaciones como límites. Valida las
posiciones con la protección común y persiste por el catálogo habitual
`estacions_aemet.csv`. No reemplaza coordenadas válidas por las menos precisas del
inventario; una segunda ejecución reutiliza lo completado. Las pendientes se
reintentan en el siguiente runner. No añade scraping ni consultas por estación.

- Rutas: `rainmapper_core/weather_official_maintenance.py`,
  `rainmapper_core/weather_official_repair_state.py`,
  `rainmapper_core/weather_official_backfill.py` y
  `scripts/repair-official-weather-history.py`.
- Responsabilidad: detectar días completos ausentes de AEMET/Meteocat fuera
  del solape ordinario, persistir una cola durable y reparar primero el
  histórico particionado y después el CSV vivo.
- Contrato: bloques máximos de 15 días, backoff 1/2/4/7, máximo un bloque por
  fuente y runner, cierre automático al recuperarse. El estado degradado es
  batch y no bloqueante.
- Integración de la cola histórica: `run.sh` la invoca desde el flujo batch.
  El flujo web/scheduler no invoca ese mantenimiento; su refresco reciente de
  AEMET usa el descargador descrito arriba. El estado de despliegue debe comprobarse
  en el contenedor efectivo, no inferirse de este documento.

### Protección común y revisión administrativa de coordenadas (0.2.341)

- `weather_coordinates.py` identifica por fuente/código y conserva la última
  ubicación aceptada ante un salto >1 km; una excepción no aborta el archivado.
  Las envolventes geográficas protegen las altas sin referencia, pero estar
  dentro de ellas no autoriza trasladar una estación conocida.
- Los cuatro adaptadores llaman a `protect_frame(..., fresh=True)` sólo con
  metadata original. Datos cacheados o pendientes usan `fresh=False`: no curan
  excepciones. El writer aplica también la defensa a pendientes anteriores.
  Tipos geográficos numéricos y precisión se conservan hasta CSV/Parquet;
  municipio/provincia/comarca admiten texto y ausencias.
- `Data/weather-coordinate-state.json` persiste excepciones, aceptaciones en
  transición y auditoría acotada, con bloqueo y sustitución atómica. Los manifests
  guardan políticas deduplicadas por hash y referencias por lote para que el
  cierre/replay aplique exactamente la corrección del archivo ya confirmado.
- `web_server.py` ofrece consulta/aceptación sólo a administradores, con revisión
  de propuesta y cuerpo máximo de 2 KiB. El siguiente runner activa la aprobación
  y la reconcilia con el catálogo persistido. El bloque final del log agrupa por
  fuente las excepciones, antigüedad y recuperaciones/aceptaciones.
- GeoJSON publica una marca mínima y mantiene la geometría aceptada. MapLibre
  muestra borde ámbar, lista buscable y ambas posiciones con marcadores precisos;
  la propuesta se consulta por API administrativa. Botón/lista ocultos hasta
  640 px. No se modifica el visor histórico ni el mapa de predicción por este cambio.

[Contrato, límites, endpoints y compatibilidad TXT](weather-coordinate-protection-es.md).

### Backfill mensual administrativo
- Rutas: `rainmapper_core/rainmapper.py` y wrappers `run.sh` de HA/local.
- Responsabilidad: reconstruir historicos por ventanas de meses sin obligar al
  administrador a calcular manualmente `days_init/days_end`.
- Opciones: `backfill_months_enabled`, `months_init`, `months_end`,
  `months_interval` y `backfill_pause_seconds`. `backfill_station_filter` puede
  acotar las estaciones Wunderground usadas durante esta operacion, pero no es
  exclusivo del backfill.
- Contrato: al activar backfill se hace backup de incrementales antes del
  primer lanzamiento; cada ventana se ejecuta como un update normal acotado;
  las pausas entre ventanas aparecen en `Current step`.
- Diferencia Wunderground: en modo mensual recibe fechas locales exactas para
  evitar solapes. En modo normal por dias conserva la relectura historica del
  mes anterior cuando el rango cruza mes, porque refresca datos cerrados tarde.
- Filtro Wunderground: `backfill_station_filter` usa
  `wunderground::id1,id2` y se aplica a cualquier update de esa fuente, incluso
  con `backfill_months_enabled=false`. Debe quedar vacio tras una ejecucion
  dirigida. Las demas fuentes no implementan todavía este filtro.

### Upsert incremental
- Ruta: `rainmapper_core/incremental_upsert.py`, sin wrapper raiz.
- Responsabilidad: combinar descargas actuales con historicos `Data/*_incremental.csv` sin crear duplicados por `Codi Estació` + `Data Local`.
- Regla: la fila nueva manda para valores no nulos; si la descarga nueva trae `NaN`, se conserva el valor antiguo no nulo para no perder campos complementarios como temperatura/humedad de Meteocat.
- Relacion: usado por `rainmapper_core.rainmapper` en Meteocat, Meteoclimatic y Wunderground antes de reescribir los CSV incrementales.

### Configuracion Python compartida
- Ruta: `rainmapper_core/config/`, sin wrappers raiz.
- Responsabilidad: defaults de ejecucion, rutas runtime, flags de fuentes y configuracion del parser Wunderground.
- Relacion: `rainmapper_core/rainmapper.py`, `rainmapper_core.bokeh_maps`, `rainmapper_core.tomap` y helpers Wunderground importan ya desde `rainmapper_core.config`.

### Generador Bokeh
- Ruta: `rainmapper_core/bokeh_maps.py`; entrypoint `python -m rainmapper_core.bokeh_maps`.
- Responsabilidad: leer `Tomap` y generar HTML Bokeh en `Plots`.
- Dependencias: Bokeh, pandas, Google Maps key.
- Relacion: salida legacy generada/publicada solo cuando `publish_to_www=true`.

### Reconstructor Tomap
- Ruta: `rainmapper_core/tomap.py`, sin wrappers raiz/HA; ejecutable con `python -m rainmapper_core.tomap`.
- Responsabilidad: leer historicos `Data/*_incremental.csv` y reconstruir `Tomap/*.csv` y `LastXX_rains.csv` sin ejecutar descargas.
- Dependencias: pandas, pathlib, constantes locales.
- Relacion: `run.sh`, `rainmapper-app/run.sh` y `Generate maps` de la webUI lo ejecutan antes de `python -m rainmapper_core.bokeh_maps` y `python -m rainmapper_core.geojson`. Es la ruta activa de generacion `Tomap`; el bloque ejecutable inline y los helpers legacy de `Rainmapper.py` ya fueron retirados. Los Tomap de periodo agregan lluvia, temperatura/humedad max/min, viento medio, racha y direccion media circular cuando esas columnas existen en los incrementales. `LastXX_rains.csv` expone detalle diario con lluvia, temperatura, humedad y viento para popups.

### Conversor GeoJSON
- Ruta: `rainmapper_core/geojson.py`, sin wrappers raiz/HA; ejecutable con `python -m rainmapper_core.geojson`.
- Responsabilidad: convertir CSV `Tomap` a GeoJSON por periodo, inferir `Source`, aplicar `ignore_stations_tomap.txt` y escribir metadata de generacion.
- Dependencias: pandas, json, pathlib.
- Relacion: produce datos para MapLibre protegido y, si `publish_to_www=true`, para Leaflet legacy.

### WebUI HA
- Rutas: `rainmapper-app/app/web_server.py`, `rainmapper-app/app/mushroom_catalogs_ui.py`, `rainmapper-app/app/mushroom_profiles_ui.py`, `rainmapper-app/app/mushroom_gis_mappings_ui.py`, `rainmapper-app/app/mushroom_known_sites_ui.py` y `rainmapper-app/app/mushroom_workers_ui.py`.
- Responsabilidad: servidor HTTP, webUI, acciones, schedule, publicacion, logs, status, enable/disable estaciones, rutas protegidas de MapLibre y pantallas server-rendered de mantenimiento de setas.
- Dependencias: stdlib HTTP, subprocess, threading, json, pathlib.
- Relacion: `web_server.py` orquesta rutas, POST, persistencia, validacion y publicacion; los modulos `mushroom_*_ui.py` concentran render server-side de pantallas grandes para evitar que `web_server.py` siga creciendo. En HA se mantiene `ingress_port: 8099` para la webUI y tambien se publica `8099/tcp` como puerto de app para que Cloudflared pueda apuntar a `http://<HA_IP>:8099` sin usar `/local`. La ruta protegida `/protected/maplibre/index.html` se sirve con `Cache-Control: no-store` y reescribe los query strings de assets a la version runtime para evitar JS/CSS obsoletos tras updates HA.

### Observabilidad runtime y pestaña Diagnostics

- Productor: `rainmapper_core/runtime_diagnostics.py`, usado por el runner, sus
  procesos hijos y el Predictor mediante operaciones correlacionadas.
- Persistencia: caja negra acotada bajo
  `/share/rainmapper/diagnostics/`. `runtime_metrics.jsonl` conserva detalle de
  vida corta; `runtime_summary.jsonl` es la autoridad compacta para evolución y
  comparaciones antiguas; `runtime_anomalies.jsonl`, `runtime_state.json` y
  `failed_operations/` cubren incidentes y recuperación tras reinicio.
- Lectura: `web_server.py` expone estado mínimo dentro del fragmento normal y
  carga el histórico solo desde `/api/diagnostics/history?period=...` al abrir
  Diagnostics. El polling de cinco segundos no incorpora series ni fases.
- Presentación: SVG nativo para evolución temporal/por versión, tabla A/B y
  Gantt generado en cliente sobre un eje de tiempo transcurrido compartido por
  A/B. Cada fuente y sus subfases forman un grupo plegable; el detalle textual
  usa un acordeón independiente por fuente. No se añade una librería de gráficas
  ni una base de datos de métricas.
- Instrumentación de fuentes: `rainmapper_core/rainmapper.py` conserva las
  duraciones agregadas y, desde el esquema diagnóstico `2.2`, registra inicio y
  final UTC de las fases reales de AEMET, Meteoclimatic, Meteocat y
  Wunderground. Los intervalos completos se incorporan al resumen compacto de
  cada fuente para sobrevivir a la rotación del detalle.
- Compatibilidad: los diagnósticos `2.1` no se migran ni se eliminan. El payload
  declara capacidades por ejecución; la UI mantiene sus métricas y los muestra
  como detalle limitado, mientras `2.2` habilita el Gantt multifuente completo.
- Semántica: Runner y Predictor se separan siempre. Las cargas se subdividen por
  acción del Runner o por vista y condición fría/caliente del Predictor. Las
  cinco versiones más recientes exponen media, mínimo, máximo y muestras; las
  ventanas temporales son 7/30/90 días o toda la retención compacta.
- Especificación operativa canónica: `docs/runtime-diagnostics.md`.

### Reconciliación de almacenamiento ML y worker

- Orquestador: `rainmapper_core/mushroom_storage_reconciler.py`.
- Política de modelos: `rainmapper_core/mushroom_ml_storage_reconciler.py`.
- Responsabilidad: inventariar y planificar de forma referencial la retención de
  bundles, resultados y staging del worker, payloads completos del Predictor,
  generaciones, batches, candidatos legacy, historial de promoción y
  benchmarks. La aplicación reutiliza el mismo plan y valida identidad antes de
  eliminar; los symlinks o identidades dudosas producen error, no poda.
- Seguridad: `dry-run` es el modo ordinario. En HA el gate
  `ml_storage_reconciliation_apply` está desactivado por defecto y requiere una
  habilitación explícita posterior a la revisión del informe.
- Almacenamiento: la caché TAR del Predictor es regenerable y se resuelve en
  `/media/rainmapper/cache/predictor-runtime-archives` (layout migrado;
  `runtime-cache` en legacy), fuera de
  `/share/rainmapper` y de sus backups. El laboratorio monta el equivalente en
  `docker-media/rainmapper`.
- Ciclo de vida ML: el mantenimiento completo autopromociona conjuntamente las
  generaciones de las versiones seleccionadas; un benchmark se compacta a
  evidencia no instalable. No hay ya una capa operativa pública de candidatos
  o rollback derivada de benchmarks.

### Rebase de generaciones del histórico meteorológico

- CLI: `python -m rainmapper_core.weather_history_rebase --data-dir <Data>`.
- Implementación: `rainmapper_core/weather_history_rebase.py` delega en
  `weather_history_writer.rebase_current_generation_as_root`.
- Responsabilidad: publicar un nuevo manifiesto raíz y actualizar `CURRENT.json`
  para que una entrega compacta sea autosuficiente cuando no incluye todos sus
  manifiestos predecesores. Reutiliza los objetos activos existentes y verifica
  su identidad; no duplica las particiones Parquet.
- Uso: reparación/migración administrativa excepcional. El runner ordinario
  sigue creando generaciones hijas y archivando/podando conforme al contrato
  particionado.

### Wrapper HA
- Ruta: `rainmapper-app/run.sh`.
- Responsabilidad: leer opciones HA, crear persistencia, symlinks, exportar variables, arrancar modo.
- Dependencias: shell, Python para leer JSON de opciones.
- Relacion: entrypoint del contenedor HA. En local/HA, las opciones pueden
  poblar claves como Google Maps o AEMET; en local tambien puede heredarlas del
  entorno cuando el JSON de opciones no trae valor, sin guardar secretos en el
  repo.

### Wrapper Docker local
- Ruta: `rainmapper-local/run.sh`; `run.sh` en raiz es un wrapper compatible.
- Responsabilidad: ejecutar Rainmapper localmente en Docker y mapear variables cortas/largas.
- Dependencias: shell, Python para calculo schedule.
- Relacion: entorno seguro de pruebas en Mac. En `maps/all`, ejecuta `python -m rainmapper_core.geojson` y, si corresponde por configuracion legacy, `python -m rainmapper_core.bokeh_maps`, dejando GeoJSON actualizado en `docker-data/PublicData` para los visores locales.

### Runner local completo
- Ruta: `rainmapper-local/local_all.sh`; `local_all.sh` en raiz es un wrapper compatible.
- Responsabilidad: automatizar la secuencia de prueba local: `docker compose build rainmapper`, `docker compose run --rm -e MODE=all rainmapper` y servidor HTTP local para abrir visores.
- Dependencias: Docker Compose y `python3`.
- Relacion: acceso rapido a `http://127.0.0.1:8080/rainmapper_core/viewers/maplibre-viewer/` y `http://127.0.0.1:8080/rainmapper_core/viewers/leaflet-viewer/` tras regenerar datos locales.

### WebUI HA local
- Ruta: `rainmapper-local/docker-compose.yml`, servicio `rainmapper-ha-ui`.
- Responsabilidad: levantar la WebUI de Home Assistant en local usando `rainmapper-app/Dockerfile` y montando `docker-data/` como `/share/rainmapper`.
- Puerto local: `http://127.0.0.1:8101`.
- Relacion: permite cargar observaciones reales/historicas de setas, importar EXIF y probar flujos de mantenimiento sin escribir en la instalacion HA real. Usa `rainmapper-local/options.local-ha-ui.json` como opciones de add-on y `tmp/mushroom-lab/runtime/config-www` como `/config/www`; esa ruta de `tmp/` es runtime local, no fuente operativa del modelo v0.
- Ejecutor de laboratorio: este compose activa exclusivamente
  `RAINMAPPER_LOCAL_HA_COMPUTE_ENABLED=true`. La página `Workers y trabajos`
  ofrece entonces `Home Assistant local`, que usa la CPU del host mediante el
  contenedor HA y no necesita registrar otro worker. La imagen HA mantiene esta
  capacidad cerrada por defecto, por lo que el despliegue real sigue siendo
  coordinador y deriva el cálculo al worker M1.
- Estado verificado 2026-07-13: `rainmapper-ha-ui` esta reconstruido y en
  ejecucion en `127.0.0.1:8101`. Los datos locales siguen preservados en
  `docker-data/`.

### Coordinador y worker externo de setas

> El worker admite varias asociaciones aisladas con coordinadores y un límite
> local configurable. Conserva dos carriles globales de cálculo —trabajo
> principal y precálculo— y no multiplica la concurrencia por coordinador. El
> diseño vinculante y la administración CLI todavía pendiente están en
> `docs/mushrooms/mushroom-worker-multicoordinator-design-es.md`.

El mapa puntual comparte desde el 14/09/2026 la reserva del canal
online/foreground con los trabajos principales. Su transporte efímero no crea
un tercer carril: puede convivir con background, pero no ejecutar simultáneamente
otro trabajo foreground. La reserva abarca reclamación y ejecución y se libera
también al fallar. Un heartbeat `busy` distingue presencia de capacidad de
aceptar una consulta. Está integrado en el código empaquetado de HA y worker;
la evidencia de cada publicación y despliegue está en `active-context.md`.

- Alcance actual: plataforma operativa tanto en laboratorio como en HA real.
  La reconstrucción calcula un único `OperationalTrainingScope` después de
  agregar episodios y aplicar los gates científicos. Ese alcance se sella en un
  plan serializable y local, HA y worker consumen la misma decisión sin volver
  a descubrir especies. La especificación vinculante está en
  `docs/mushrooms/mushroom-operational-training-scope-unification-spec-es.md`;
  las versiones instaladas y publicadas se mantienen en
  `docs/active-context.md` para no congelarlas en este mapa arquitectónico.
- Coordinador: `web_server.py` conserva autoridad sobre pairing, registro,
  heartbeats, jobs/claims, snapshots, datasets, candidatos y promocion;
  `mushroom_workers_ui.py` renderiza la pagina humana `Workers y trabajos`.
- Servicio remoto: `rainmapper-worker/` y
  `rainmapper_core/mushroom_worker_service.py`; inicia conexiones outbound y no
  necesita acceso directo a Docker ni a las rutas vivas de HA.
- Explorador de modelos: `rainmapper_core/mushroom_model_explorer.py` es una
  aplicación HTTP pequeña y aislable, montada en `/models` por el servidor de
  estado del worker. Descubre los runtimes activos y navega sus catálogos sin
  abrir bundles; solo el artefacto solicitado se carga mediante el loader
  verificado, sin caché compartida. Expone estructura, entradas, rangos,
  coeficientes o importancias cuando el estimador los proporciona. No modifica
  modelos, runtimes, catálogos ni asociaciones y todavía no está enlazada desde
  HA.
- Aislamiento multicoordinador: identidad común del worker, pero URL,
  credencial, heartbeat, claim y runtime lógico independientes por asociación.
  El coordinador principal conserva la raíz de runtime histórica y los demás
  usan `predictor-runtime/coordinators/<coordinator_id>/`. Cada árbol tiene su
  propio puntero `current`; los ficheros idénticos se enlazan desde
  `predictor-runtime/objects/`, un almacén compartido por SHA-256. La
  sincronización del almacén se serializa para que dos jobs concurrentes no
  materialicen ni eliminen el mismo objeto simultáneamente.
- Comunicación del worker: control, cancelación y progreso usan telemetría
  desacoplada y coalescida para que una petición lenta no bloquee el cálculo.
  La entrega final conserva reintento recuperable e idempotencia ante cortes
  transitorios de la conexión con el coordinador.
- Presencia y reconciliación: el worker emite heartbeat cada 5 s y HA aplica un
  margen de 15 s antes de declararlo desconectado. El handler del heartbeat
  registra presencia, estado y limpieza, pero no construye planes científicos.
  Un precálculo pendiente se materializa fuera de esa petición mediante una
  única tarea por `(worker_id, revision, artifact_id)`; los heartbeats
  posteriores solo observan su resultado.
- Estado: identidad/configuracion/token, cache GIS, inputs y resultados viven
  en el volumen `rainmapper-worker-data`; la imagen sigue siendo portable y no
  incorpora datos pesados ni secretos.
- Registros del contenedor: el Compose del worker configura `json-file` con
  rotación de tres archivos de 10 MB. La suficiencia por trabajo sigue pendiente
  de medición; alcance, mantenimiento y evidencia están en
  [Diagnósticos: registros Docker del worker](runtime-diagnostics.md#registros-docker-del-worker-rotación-y-alcance).
- Contratos: `InputManifest 0.1`, `JobSpec 0.1` y `ResultManifest 0.1`; todos
  los paths, tamanos y hashes se validan en ambos extremos.
- Los contratos ML tienen genealogía independiente de las versiones de HA y
  worker. Su registro canónico está en
  `docs/mushrooms/mushroom-ml-contract-versions-es.md`. La promoción valida no
  solo hashes sino también los identificadores de contrato altitude V2.
- Biology V3/V4 se construye en módulos independientes. V2, V3, V4 y las
  familias por ventana V5w/V6w forman parte de la generación operativa
  instalada cuando su plan las selecciona; V4 es la versión preferida actual,
  sin limitar las consultas multiversión.
  `mushroom_weather_idw.py` materializa series diarias IDW por microárea para
  lluvia, Tmin/Tmax y RHmin/RHmax usando las cuatro fuentes; la temperatura se
  corrige a altitud DEM antes de ponderar. Las series largas se cachean y se
  cortan en ventanas exactas para benchmark y futuros datasets. Además,
  `mushroom_ml_biology_v3.py` canonicaliza observaciones/episodios y agrega la
  lluvia diaria del área como media de los IDW de todas sus microáreas
  configuradas (`area_daily_mean_microarea_idw_duplicate_zero_v2`). El centroide calculado del
  área no es entrada meteorológica. Ninguno de estos contratos sustituye
  altitude V2 hasta superar benchmark y promoción explícita.
- `mushroom_ml_biology_v4.py`, `mushroom_climatic_water_balance.py` y
  `mushroom_soil_water_state.py` extienden el dataset con memoria meteorológica,
  balance y estado hídrico experimental. SoilGrids se descarga/cachea por
  extensión GIS común y sus agregados se materializan en `known_sites`; no se
  consulta la red durante una predicción.
- `mushroom_ml_version_registry.py` y `mushroom_ml_input_identity.py` separan
  versión, generación, estado y compatibilidad. Las versiones se preservan y
  la identidad nueva es semántica por área; los bundles legacy conservan la
  validación estricta por hash bruto.
- `mushroom_ml_biology_v3_evaluation.py` compara cualquier número de versiones
  sobre filas y particiones idénticas. `lag_event` ajusta un modelo por
  especie+contrato+estimador; los horizontes 1..7 filtran las probabilidades
  del mismo hold-out y nunca provocan reentrenamiento.
- El GIS de elevación usa una cadena determinista: DEM ICGC Catalunya 5 m,
  MDE oficial de Andorra 5 m, IGN MDT25 de Puertomingalvo y RGE ALTI Francia
  5 m. Cada fuente actúa como fallback ante ausencia/`NoData` de las anteriores.
  El derivado andorrano operativo está en metros y con EPSG:27563 embebido; el
  francés usa EPSG:2154. Ambos se manifiestan con el resto del dataset GIS y el
  worker reutiliza por SHA-256 los objetos que no cambian.
  Las raíces operativas son `docker-media/rainmapper/geography/` en el Mac,
  `/media/rainmapper/geography/` en HA y `geography/` en el volumen del worker.
  Incluyen todos los originales que todavía necesitan los lectores. Las rutas
  antiguas del resolver se conservan por compatibilidad con otras instalaciones;
  `geography-sources/` y los archivos `-todelete` nunca son fallbacks automáticos.
- Meteorologia transportada: el histórico canónico es una generación
  transaccional particionada por fuente/año. El snapshot manifiesta sus objetos
  inmutables y el worker reutiliza por hash las particiones sin cambios. Los CSV
  vivos de 180 fechas son colas de ingestión/recuperación, no el histórico ML.
- Pipeline de actualización: reconstrucción, ML v0 y entrenamiento de las
  versiones instaladas seleccionadas V2/V3/V4/V5w/V6w son jobs enlazados. Cada
  ejecución deriva sus entradas del snapshot fresco; los snapshots bajo
  `docker-data/audits/` son evidencia de laboratorio, no dependencias runtime.
  Tras reconstruir las features, la agregación y los gates producen una sola
  vez el `OperationalTrainingScope`; ML v0, preparación, tuning, hold-out,
  fits, métricas, verificación y promoción consumen su plan sellado. Las rutas
  pueden transportar los datos de forma distinta, pero no recalculan el
  conjunto científico admitido.
- Benchmark científico: `job_purpose=benchmark` conserva la preparación
  V2–V6, pero entrena únicamente los perfiles compatibles seleccionados en la
  acción manual. La selección queda en job, plan, manifiesto e informe. HA
  verifica y archiva el batch en `ml_models/benchmarks/`; no actualiza
  `runtime-batch.json`, no libera la caché Predictor y no inicia promoción.
- Informes de benchmark: `mushroom_ml_benchmark_reports.py` persiste en cada
  batch `benchmark-report.json` y `holdout-predictions.jsonl`. El primero liga
  snapshot, selección, plan, métricas, fallos y duración por fit; el segundo
  conserva la evidencia hold-out filtrada. La UI descubre el historial desde
  el archivo, ofrece `Ver comparación` y no agrega especies ni declara ganador.
  El transporte externo exige `ml_benchmark_report_v1` y verifica ambos hashes.
- Trazabilidad multiversión: el batch instalado conserva
  `training-input-manifest.json`, referenciado por hash desde su manifiesto. El
  fichero identifica observaciones, catálogos, GIS e histórico usados sin copiar
  datos brutos ni rutas privadas. `mushroom_ml_training_freshness.py` compara esa
  identidad con las entradas vivas y clasifica la generación como `current`,
  `stale`, `unknown` o `invalid` para el aviso del Predictor.
- Promoción de versión científica: un informe que cubre todos los perfiles
  `operational_eligible` de una versión puede iniciar un nuevo entrenamiento
  operativo sobre entradas vivas. El resultado se archiva en
  `ml_models/candidates/` y no modifica runtime. Una segunda acción humana crea
  un journal bajo `ml_models/promotion-history/`, verifica frescura, completitud,
  hashes y carga de bundles, instala el batch y cambia conjuntamente
  `runtime-batch.json` y `active_operational_target`. Rollback restaura las
  copias exactas anteriores. La unidad activa es la versión completa; Predictor
  enumera todos sus perfiles y contratos.
- Runtime Predictor remoto: los modelos producidos por el propio worker se
  conservan transitoriamente por SHA-256 y se enlazan a la caché de runtime; no
  se descargan de nuevo desde HA. Cada coordinador activa su propio runtime
  lógico, mientras que los objetos iguales se comparten físicamente por hash.
  Los hashes ausentes viajan en un único tar verificado, con fallback compatible
  al transporte por fichero.
- Handoff entre jobs: el worker conserva inputs inmutables sellados en objetos
  direccionados por contenido y entrega receipts verificables a HA. Un job
  enlazado puede reutilizarlos localmente; si identidad, alcance o integridad no
  coinciden, vuelve al transporte canónico desde HA. La cadena real del
  2026-08-28 mostró `Reusing sealed local inputs`, por lo que esta optimización
  funcionó. Una ejecución posterior completó reconstrucción, ML v0,
  entrenamiento V2–V6 y promoción con el mismo alcance sellado.
- Publicación: el worker solo produce candidatos. Reconstrucción, ML v0 y V2
  son tres jobs enlazados e independientes para diagnóstico. La UI no ofrece y
  el backend no acepta la promoción completa hasta que los tres terminan. HA
  mantiene el resultado V2 verificado en staging y solo lo instala dentro de
  una promoción de la generación lógica. Si esta falla antes de completarse,
  elimina el batch instalado, restaura el descriptor runtime y revierte los
  artefactos; los pendientes solo se limpian tras éxito completo. No se
  promocionan ni mezclan candidatos parciales o benchmarks.
- Ejecución HA local: `mushroom_local_full_update.py` usa los mismos contratos,
  verificadores y scripts científicos que el worker y encadena el cálculo
  dentro del contenedor HA, sin crear un worker local. Ejecuta el mismo scope y
  plan sellados que recibiría el worker; solo cambia el transporte. El gate de
  entorno solo se declara en
  `rainmapper-local/docker-compose.yml`; no existe fallback silencioso desde un
  worker desconectado.
- Datos semiestaticos: HA/Rainmapper es la fuente autoritativa de GIS/DEM. El
  worker los descarga a staging solo si falta/cambia su fingerprint y activa
  la version validada en el volumen; las ejecuciones siguientes reutilizan la
  cache.
- Retencion: el JSON de jobs conserva estado, hashes y resultados resumidos. Los
  bundles de entrada son temporales: se conservan solo durante ejecucion y hasta
  decidir sobre candidatos terminados; se eliminan al fallar/cancelar, completar
  una prueba de transporte o promocionar. Antes de cada nuevo lanzamiento, un
  preflight reconcilia restos antiguos y muestra cantidades/errores en el aviso
  de la UI. No depende del arranque del add-on.
- Retencion coordinada: la cola conserva 50 tombstones y la UI los carga todos
  en una tabla con scroll de 10 filas visibles. Los resultados promovidos se
  eliminan con receipt validado; los dos backups mas recientes se conservan. El
  worker borra su job tras el acuse de finalizacion y confirma la operacion por
  heartbeat; GIS/DEM permanece como cache compartida.
- Compatibilidad: HA y worker tienen secuencias de version independientes. La
  compatibilidad operativa se negocia por capacidades del heartbeat, actualmente
  `rebuild_v0`, `weather_parquet_v1`, `terminal_job_cleanup_v1` y
  `predictor_v1`, `predictor_multiversion_v2` y `predictor_precompute_v1`, no
  comparando versiones.
- Seguridad operacional: pairing de un uso, Bearer por worker, lease/token por
  claim, bloqueo de trabajos solapados, cancelacion cooperativa/forzada y
  rechazo de resultados stale. El ejecutor HA local es una capacidad de
  laboratorio opt-in, no un fallback de producción ni una segunda identidad de
  worker.
- Predictor remoto: el diseño vinculante vive en
  `docs/mushrooms/mushroom-remote-predictor-design-es.md`. El motor ya reside en
  `rainmapper_core`; HA conserva UI, selección y diagnóstico, mientras un
  worker con `predictor_v1` actúa únicamente como ejecutor. Auto usa estadísticas
  comparables guardadas en HA y Manual permite elegir entre ejecutores aptos.
  La política se resuelve en el servidor mediante dos capacidades independientes:
  selección manual y permiso de cálculo en HA. En el panel privado actual ambas
  son constantes internas con valor `True`; todavía no se aplica una regla por
  rol porque esa entrada no tiene identidad Rainmapper. La integración pública
  futura podrá derivarlas del rol o del usuario (previsiblemente Admin con ambas
  capacidades y el resto en Auto, worker-only).
  El panel abre selección y espera en un modal. El worker publica únicamente
  transiciones duraderas de inicio/final; la ETA intermedia es una animación del
  navegador basada en tiempos comparables y no forma parte del protocolo. El
  resultado final aporta el diagnóstico autoritativo.
  HA conserva además, bajo la retención Predictor existente, resultados
  externalizados aptos para reutilización exacta. La clave incluye worker,
  petición normalizada y fingerprint del runtime; antes del render se verifican
  tamaño, SHA-256 y petición embebida. Un miss o fallo de integridad crea el job
  remoto normal. La UI expone tiempo total, cálculo y si el resultado fue
  reutilizado.
  Una integración futura desde MapLibre reutilizará este gateway y nunca
  conectará el navegador directamente con un worker. Para usuarios normales
  será automática y worker-only: si no hay capacidad disponible no habrá
  fallback silencioso a HA/RPi4. Antes de exponerla a varios usuarios deberán
  existir límites de concurrencia, rate limiting y caché compartida.

- Precálculo semanal del Predictor: el contrato, escritor, lector y validación
  viven en `rainmapper_core/mushroom_predictor_precompute.py`; coordinación y
  publicación se reparten entre `mushroom_predictor_precompute_control.py`,
  el coordinador HA y `mushroom_worker_service.py`. El worker calcula bloques
  reutilizables por versión para
  siete días; no materializa el producto cartesiano de selecciones
  multiversión. HA verifica identidad, cobertura, integridad y tamaño antes de
  sustituir atómicamente el SQLite activo en `/media`.
  Las consultas cubiertas se componen localmente desde SQLite y no necesitan
  worker; un miss conserva el selector explícito de ejecutor y nunca cae
  silenciosamente sobre la RPi4. La navegación no solicita reconstrucciones:
  por ahora el precálculo se lanza manualmente o de forma asíncrona al acabar el
  runner meteorológico.
  La opción `predictor_weekly_model_selection` incorpora una política alternativa
  en la identidad del artefacto: una familia común por especie/área, máxima
  cobertura de aplicabilidad y evidencia agregada como desempate. El worker debe
  anunciar `predictor_weekly_model_selection_v2`. La política
  `weekly_lag_event_v2` admite solo familias de retardo completas h1--h7, con
  corte común en el día anterior a la emisión. Un veto diario abstiene sin
  cambiar de familia. Sin familia completa se conserva el fallback diario
  explícito. Los SQLite `weekly_aggregate` anteriores se leen como
  desactualizados, con aviso de la regla temporal antigua. La implementación
  y su validación local previa al precálculo están en
  `docs/mushrooms/mushroom-predictor-weekly-precompute-spec-es.md`.

### Flujo de setas v0
- Rutas principales:
  - `rainmapper_core/mushroom_observation_context.py`
  - `rainmapper_core/mushroom_observation_features.py`
  - `rainmapper_core/mushroom_learned_model.py`
  - `rainmapper_core/mushroom_paths.py`
  - `scripts/reconstruct-mushroom-observation-context.py`
  - `scripts/build-mushroom-observation-features-v0.py`
  - `scripts/build-mushroom-learned-model-v0.py`
- Wrappers raiz:
  - `mushroom_observation_context_rebuild.sh`
  - `mushroom_observation_features_v0_build.sh`
  - `mushroom_learned_model_v0_build.sh`
- Responsabilidad: reconstruir contexto GIS/DEM/meteorologico de observaciones locales, unir features v0 y generar una salida aprendida descriptiva por especie.
- Contrato de rutas: `mushroom_paths.py` centraliza defaults (`mushroom-data/` o `/app/mushroom-data/`) y toda la copia operativa de setas bajo `/share/rainmapper/mushroom-data/`. En Docker local, `docker-data/` representa `/share/rainmapper`. `tmp/mushroom-lab/` queda reservado para pruebas locales explicitas, no para artefactos estables del modelo v0.
- Flujo reproducible: primero `./mushroom_observation_context_rebuild.sh`, despues `./mushroom_observation_features_v0_build.sh`, despues `./mushroom_learned_model_v0_build.sh`.
- Salidas locales principales: `docker-data/mushroom-data/mushroom_gis_observation_reconstruction.json`, `docker-data/mushroom-data/mushroom_observations_weather_features.json`, `docker-data/mushroom-data/mushroom_observation_features_v0.json`, `docker-data/mushroom-data/mushroom_model_v0.json`, `docker-data/mushroom-data/mushroom_model_v0_state.json` y reportes bajo `docker-data/mushroom-data/reports/`.
- Media operativa: las fotos reducidas de observaciones se guardan bajo
  `docker-data/mushroom-data/media/observation-photos/<year>/<nombre-original>`
  en local y bajo `/share/rainmapper/mushroom-data/media/observation-photos/`
  en HA. Son datos persistentes ignorados por Git y deben copiarse junto con
  `mushroom_observations.json` cuando se quiera replicar el estado local en HA.
- Relacion con perfiles: no modifica `mushroom-data/mushroom_profiles.json`. La WebUI muestra la evidencia para revision humana y futura promocion manual.
- Areas conocidas: `rainmapper_core/mushroom_known_sites.py` mantiene el store
  privado `mushroom_known_sites.json`; `/mushrooms/known-sites` edita la
  jerarquia area/microarea, geometria poligonal, contexto derivado y ciclo de
  vida. Las observaciones referencian opcionalmente `micro_area_id`; el
  `area_id` se resuelve desde el store y no se duplica.
- Mapas micologicos internos: observaciones, evidencia, preview EXIF y setales
  reutilizan un nucleo MapLibre server-rendered con areas/microareas visibles,
  seleccion, dibujo/edicion TerraDraw, terreno 3D y altitud DEM. El contexto de
  llamada controla acciones y retorno; Google Maps queda como enlace externo.
- Media de observaciones: el contrato UI actual admite una imagen por
  observacion. La persistencia valida sustitucion, referencias compartidas y
  borrado defensivo del fichero. Las eliminaciones definitivas registran antes
  una intención persistente en
  `maintenance/observation_media_cleanup_queue.json`; la cola vuelve a contar
  referencias activas y archivadas, borra solo al llegar a cero y conserva los
  fallos para reintento en el siguiente arranque o acción de mantenimiento.
  Archivar/restaurar actualiza ambos JSON con rollback y prioriza una posible
  duplicación recuperable frente a perder una observación.
- WebUI: `Workers y trabajos` es la entrada unica visible para reconstruir. El
  aviso de modelo desactualizado y las antiguas acciones de Observaciones
  navegan alli con el alcance preseleccionado; HA conserva su launcher local y
  el laboratorio puede seleccionar un worker compatible.
- Diferencia con `mushroom_gis_mappings_rebuild.sh`: ese wrapper reconstruye candidatos de mappings para capas GIS, no reconstruye observaciones ni modelos por especie.

### Runner local solo mapas
- Ruta: `rainmapper-local/local_maps.sh`; `local_maps.sh` en raiz es un wrapper compatible.
- Responsabilidad: automatizar la secuencia de prueba local sin descargar datos nuevos: `docker compose build rainmapper`, `docker compose run --rm -e MODE=maps rainmapper` y servidor HTTP local para abrir visores.
- Dependencias: Docker Compose y `python3`.
- Relacion: permite iterar rapido cambios de Leaflet/MapLibre. Desde la extraccion conservadora de `rainmapper_core.tomap`, `MODE=maps` reconstruye `Tomap` desde `docker-data/Data` antes de generar Bokeh/GeoJSON; si no hay lecturas para el dia actual, el periodo de 1 dia puede quedar vacio aunque existan `Tomap` anteriores.

### Comparador Tomap
- Ruta: `scripts/compare-tomap-builder.sh`.
- Responsabilidad: reconstruir `Tomap` en un directorio temporal con `python -m rainmapper_core.tomap` y compararlo con `docker-data/Tomap`.
- Relacion: sirve para validar que el builder reproduce los `Tomap` actuales sin sobrescribirlos; despues de retirar el bloque inline de `Rainmapper.py`, ya no compara contra una generacion legacy nueva.

### Empaquetado HA sin copia de core
- Ruta: `rainmapper-app/Dockerfile`, `scripts/build-push-ha-image.sh` y checks de empaquetado en `scripts/smoke-test.sh`.
- Responsabilidad: construir la imagen HA desde la raiz del repositorio,
  copiando `rainmapper_core/`, validadores, wrappers, configuracion, módulos HA
  y solo los defaults micológicos públicos necesarios. No se copia el árbol
  completo `mushroom-data/`: una instalación nueva recibe una plantilla de
  observaciones vacía y los datos vivos permanecen en `/share/rainmapper`.
- Relacion: `rainmapper-app/app` queda reservado para codigo especifico de HA; el smoke test falla si vuelven a aparecer copias de core no permitidas en esa carpeta.

### Leaflet viewer
- Ruta canonica: `rainmapper_core/viewers/leaflet-viewer/`.
- En HA se publica directamente desde `/app/rainmapper_core/viewers/leaflet-viewer`.
- Responsabilidad: visor web movil basado en Leaflet y GeoJSON.
- Dependencias: Leaflet CDN, tiles raster.
- Relacion: publicado a `/local/rainmapper-leaflet`.

### MapLibre viewer
- Ruta canonica: `rainmapper_core/viewers/maplibre-viewer/`.
- En HA se publica directamente desde `/app/rainmapper_core/viewers/maplibre-viewer`.
- Responsabilidad: visor web principal con mapas vectoriales/raster, filtros cliente de estaciones, terreno 3D opcional y overlays calculados en cliente.
- Dependencias: MapLibre GL JS CDN, Esri raster Hybrid/Satellite, OpenTopoMap raster, OpenFreeMap y DEM externo Terrarium/Mapzen para terreno 3D, consultas puntuales de altitud y correccion DEM del IDW de temperatura.
- Relacion: los assets estáticos solo se publican en `/local/rainmapper-maplibre` con `publish_to_www=true`, pero la ruta operativa recomendada en HA es `/protected/maplibre/index.html`; los GeoJSON se sirven por `/protected/maplibre/data/*` con autenticacion ligera. Satellite+ es la capa inicial recomendada; combina imagen Esri con orientacion vectorial OpenFreeMap. Desde `0.2.58`, Settings permite elegir mapa base, filtrar por lluvia minima y filtrar por fuente de estacion. Desde `0.2.71`, el filtro `Source` muestra badges de estado por fuente si existe `data/source_status.json`; en escritorio, la ficha de estacion tambien aparece por hover desde el umbral global `maplibre_hover_zoom` de HA, por defecto `6.0` y configurable con decimales, sin cambiar el comportamiento tactil de movil. En `0.2.81` la UI se moderniza con cabecera clara, controles flotantes, selector inferior de periodo, leyenda vertical dinamica y popups claros; el popup de estacion se mantiene/refresca al cambiar de periodo si la estacion sigue visible tras filtros. Los popups de estacion muestran resumen de lluvia, temperatura, humedad y viento del periodo, y un historial diario compacto cuando el GeoJSON incluye esos campos. El visor incluye un boton de orientacion norte que solo resetea el `bearing`. Los defaults globales del heatmap para dispositivos sin settings guardados se leen de HA (`maplibre_heatmap_weight_curve`, `maplibre_heatmap_opacity`, `maplibre_heatmap_radius`, `maplibre_heatmap_intensity`) y despues cada dispositivo puede sobrescribirlos en `devices.json` al guardar Settings. El terreno 3D se activa desde Settings, esta apagado por defecto y se reaplica al cambiar de estilo porque `setStyle` reemplaza las fuentes del mapa. Una pulsacion larga sobre el mapa consulta altitud DEM leyendo directamente el tile Terrarium externo y decodificando el pixel RGB, no mediante `queryTerrainElevation`; el disparador usa eventos MapLibre y `contextmenu` para funcionar tanto en local como servido desde HA.
- Popup de punto: una pulsacion larga muestra altitud DEM, valores IDW
  puntuales de lluvia, temperatura normal, temperatura corregida por DEM,
  humedad y viento/racha, y despues la estacion con lluvia mas cercana. Estos
  valores se calculan bajo demanda con los parametros IDW actuales y no
  dependen de la metrica seleccionada en el overlay visible.

### Buscador compartido de lugares

`renderPlaceSearch` en `maplibre-viewer/app.js` consulta Photon desde el navegador
tras Buscar/Intro, con 8 resultados, timeout 20 s, separación 1 s y caché de
50 respuestas en memoria. No hay autocomplete ni proxy HA. Crea un POI al elegir
un resultado y lo retira al enviar otra búsqueda válida. Campo 16 px, ayuda
y créditos en ES/CA/EN; no lanza predicciones.

### MapLibre client-computed overlays
- Ruta principal: `rainmapper_core/viewers/maplibre-viewer/app.js`.
- Responsabilidad: calcular en el navegador capas derivadas del GeoJSON ya cargado, sin anadir carga de calculo a la Raspberry Pi.
- Patron actual: la capa `IDW` usa los puntos visibles del periodo activo y calcula un GeoJSON `fill` para el viewport actual. El calculo se ejecuta en cliente, se refresca con debounce al terminar movimientos/zoom, y se limita al canvas visible mediante `map.unproject()`.
- Contrato de datos: los valores no numericos o ausentes se excluyen; lluvia cero es un valor valido para el promedio solo cerca de lluvia real, pero no crea area visible por si sola; temperaturas negativas son validas. El viento se trata temporalmente como escalar.
- Configuracion: los settings por dispositivo guardan activacion, opacidad, radio, calidad, suavizado y correccion de altitud. Los valores tecnicos viven en `rainmapper-app/config.yaml`: radios en km, radio maximo, tamano de celda por calidad, potencia IDW y gradiente termico.
- Correccion DEM: la correccion de altitud del IDW solo se aplica a metricas de temperatura. El navegador descarga tiles Terrarium/Mapzen acotados al viewport, decodifica la altitud DEM por celda y corrige cada estacion hacia esa altitud con el gradiente configurado. Si la metrica no es temperatura, no se muestra estado ni se aplica correccion. Si la correccion esta activada pero el DEM no puede cargarse o excede los limites conservadores de celdas/tiles, el visor vuelve al IDW normal y muestra el badge rojo `IDW sin DEM`; cuando la correccion DEM se usa, muestra el badge verde `IDW DEM`. Esta descarga/correccion ocurre en el navegador y no anade trabajo a la Raspberry Pi.
- Render: `IDW` se inserta como source/layer GeoJSON propios (`estimated-field`, `station-estimated-field`) y se mueve por encima de `station-circles` para que su opacidad sea real. Heatmap e IDW son modos visuales incompatibles.
- Refresco y rendimiento: `updateEstimatedFieldLayer()` centraliza el refresco. Mantiene una clave de calculo con periodo, revision de datos, metrica, escala, viewport, canvas, fuentes activas y parametros IDW; si la clave no cambia reutiliza el GeoJSON anterior y solo reaplica source/layer/opacidad. Mientras el estilo MapLibre no esta listo, solo permite un `idle` pendiente para no acumular callbacks. Los cambios que alteran datos filtrados llaman a `invalidateEstimatedFieldData()`.
- Reutilizacion futura: una capa calculada en cliente para el predictor de floradas de setas deberia seguir este mismo patron: permiso explicito, settings por dispositivo, parametros tecnicos en `config.yaml`, calculo limitado al viewport, cache por clave de calculo, debounce de eventos de mapa y separacion clara entre datos base observados y capa derivada.

## Modelo de datos

Con histórico particionado, la fuente activa se resuelve con
`weather_history_dataset.resolve_weather_generation(Data)`:
`Data/weather-history/CURRENT.json` → manifiesto inmutable → catálogo y particiones.
El archivo raíz legacy `Data/weather_stations_catalog.parquet` puede no representar
esa generación. Los CSV vivos tienen su ventana operativa y no prueban por sí
solos el alcance del histórico. Tomap/GeoJSON son productos derivados; MapLibre
consume GeoJSON, no el CSV. [Contrato de archivo](weather-history-partitioned-implementation-spec-es.md).

Persistencia CSV y productos derivados:

- Ventana incremental viva en `Data/*_incremental.csv`; histórico completo en
  las particiones cuando está habilitado ese modo.
- Identidad logica de una fila incremental: `Codi Estació` + `Data Local`. Debe existir como maximo una fila por fuente/estacion/dia; `rainmapper_core.incremental_upsert` aplica esta regla.
- Listados/metadata de estaciones en `Data/estacions_*.csv`.
- CSV preparados para mapas en `Tomap/01_Tomap_Last_day.csv`, `02_Tomap_Last_week.csv`, etc.
- Ultimos registros en `Tomap/LastXX_rains.csv`; por defecto `Last30_rains.csv`, configurable con `RAINMAPPER_LAST_RAINS_HISTORY` o la opcion HA `last_rains_history`.
- Metricas Wunderground en `Data/metricas_wunderground.csv`.
- Estado de fuentes en `Data/source_status.json`, con entradas para Meteoclimatic, Meteocat, Wunderground y AEMET. Estados actuales: `OK`, `DISABLED`, `STALE`, `NOK` y `PENDING`. `STALE` indica que la fuente fallo pero se reutilizo incremental previo. El payload puede incluir `duration_seconds`, `started_at`, `finished_at`, `rows`, `total_rows`, `updated_rows`, `stations` y `timings`; `rows` es alias compatible de `total_rows`, mientras `updated_rows` cuenta las filas aportadas por el lote archivado. Los subtiempos actuales se usan especialmente para Meteocat.
- GeoJSON generados en `PublicData/*.geojson`. MapLibre protegido los consume desde `/protected/maplibre/data/*` para exigir login. Leaflet recibe copia publica en `/local/rainmapper-leaflet/data` solo cuando `publish_to_www=true`.

Campos relevantes detectados o usados:

- `Codi Estació` / codigo de estacion.
- `Source` en GeoJSON, inferido por `rainmapper_core.geojson` desde el codigo de estacion: `AEMET:` para AEMET, `ES...` con longitud minima 15 para Meteoclimatic, `I...` para Wunderground, codigos de longitud 2 para Meteocat, resto `Unknown` con aviso en stdout.
- `Latitud`, `Longitud`.
- lluvia acumulada por periodo.
- municipio/provincia/altitud.
- temperatura/humedad max/min de periodo cuando existe en incrementales (`max_temp_celsius`, `min_temp_celsius`, `max_humidity_percent`, `min_humidity_percent`).
- viento normalizado opcional en km/h y grados (`wind_avg_kmh`, `wind_min_kmh`, `wind_max_kmh`, `wind_gust_kmh`, `wind_direction_deg`, `wind_gust_direction_deg`, `wind_observation_count`, `wind_source_height_m`). Los datos vacios significan "no disponible", no calma ni direccion norte.
- historico diario para popup (`Data_Pluja_XX`, `Pluja_Diaria_XX`, `Temp_Max_XX`, `Temp_Min_XX`, `Hum_Max_XX`, `Hum_Min_XX`, `Wind_Avg_XX`, `Wind_Dir_XX`, `Wind_Gust_XX`, `Wind_Gust_Dir_XX`, `Wind_Max_XX`, `Wind_Min_XX`, `Wind_Obs_XX`). La configuracion por defecto genera hasta 30 registros, `last_rains_history` permite cambiarlo en HA, y los visores detectan dinamicamente cuantos hay en el GeoJSON.

Schemas completos: pendiente de confirmar en detalle leyendo todos los CSV y funciones pandas.

## Gestion de estado

### Autenticacion ligera MapLibre
- Usuarios manuales en `/share/rainmapper/users.json`, con `username`, `name`, `email`, `password`, `role`, `enabled`, `max_devices`, `must_change_password`, `can_use_heatmap`, `can_use_layer_metrics` y `can_use_estimated_field`. `username` es el identificador de login; `name` es el nombre de la persona; `email` es contacto.
- En HA, `run.sh` crea `users.json` desde `/app/users.example.json` si no existe `users.json`; no sobrescribe usuarios existentes.
- `users.json` es el unico formato de usuarios soportado; no hay formato alternativo ni ruta de migracion.
- Dispositivos y sesiones en `/share/rainmapper/devices.json`, generado por la app como JSON vacio si no existe.
- Cada entrada de `/share/rainmapper/devices.json` puede incluir `settings` del visor MapLibre para ese `device_id`. Los campos saneados por el backend en `rainmapper-app/app/web_server.py` son `period`, `min_rain_mm`, `map_style`, `language`, `last_rains_history`, `station_sources`, `terrain_enabled`, `terrain_exaggeration`, `layer_metric`, `heatmap_enabled`, `heatmap_opacity`, `heatmap_radius_scale`, `heatmap_intensity_scale`, `heatmap_weight_curve`, `estimated_field_enabled`, `estimated_field_opacity`, `estimated_field_radius`, `estimated_field_quality`, `estimated_field_smoothing`, `estimated_field_altitude_correction` y `map_view`. El backend solo permite leer/escribir esos settings para el dispositivo autenticado mediante `/auth/device-settings` y sanea los valores antes de persistirlos.
- Roles soportados: `free`, `basic`, `pro` y `admin`.
- Limites por defecto: `free=1`, `basic=2`, `pro=3`, `admin=0`; `0` significa dispositivos ilimitados. `max_devices` puede sobrescribir el limite por usuario.
- `can_use_heatmap` autoriza el boton `Heatmap` y la pestana/seccion `Heatmap` en Settings; `can_use_layer_metrics` autoriza el boton rapido de metrica/capa y el selector `Layer metric`; `can_use_estimated_field` autoriza el boton `IDW` y la pestana/seccion `IDW` en Settings. Si faltan en usuarios existentes, se aplican defaults compatibles: usuarios `admin` con permisos activos y resto de roles sin ellos. Al crear usuarios `admin`, la WebUI activa estos permisos por defecto.
- Limitacion consciente: estos permisos estan embebidos ahora en cada usuario porque solo hay pocas funcionalidades protegidas. Al existir ya tres flags (`can_use_heatmap`, `can_use_layer_metrics`, `can_use_estimated_field`), revisar la arquitectura hacia perfiles/tipos de usuario con permisos declarados en un JSON separado, manteniendo `users.json` para identidad y overrides opcionales por usuario antes de seguir anadiendo permisos independientes.
- El visor guarda `device_id` y token de sesion en `localStorage`, y envia `Authorization: Bearer ...` + `X-Rainmapper-Device` al pedir GeoJSON.
- Si se borran datos del navegador, un usuario con limite de dispositivos puede quedar bloqueado porque se genera un nuevo `device_id`; se resuelve limpiando/deshabilitando un registro anterior en `devices.json`.
- La WebUI HA incluye una pagina `Users`, pensada para acceso por Ingress/Home Assistant, para crear usuarios, borrar usuarios, activar/desactivar acceso, cambiar rol/max_devices, cambiar permisos MapLibre de heatmap/metrica, establecer nuevas contrasenas, forzar cambio de contrasena y borrar dispositivos individuales o todos los de un usuario. `Delete user` borra tambien todos sus dispositivos asociados. `Set password` guarda una contrasena definida por el administrador y borra los dispositivos del usuario. `Reset password` marca `must_change_password=true`, borra dispositivos y obliga al usuario a elegir una contrasena distinta tras autenticarse con la actual.
- Esta autenticacion ligera aplica al servidor HA. El visor Docker local sigue siendo estatico para pruebas y lee `docker-data/PublicData`. Los tests de backend viven en `tests/test_web_server_auth.py`; cubren usuarios JSON, limites por dispositivo, admin ilimitado y funciones de gestion.

- Estado persistente principal: CSV en filesystem.
- Estado runtime webUI: diccionario global `RUN_STATE` en `web_server.py`.
- Estado por fuente: `Data/source_status.json`, leido por `web_server.py` para mostrar tarjetas de estado, exit code, filas y duraciones por fuente. MapLibre protegido lo sirve desde rutas protegidas de datos; si se publican visores legacy con `publish_to_www=true`, tambien se copia a sus directorios `data/`.
- Estado de logs: `/share/rainmapper/last_run.log` se reescribe por ejecucion.
- Estado de estaciones desactivadas: comentarios en `stations.txt` con marcadores `rainmapper-disabled`.
- Estado de estaciones ignoradas en mapas nuevos: `ignore_stations_tomap.txt`.
- Estado UI de visores: JavaScript en cliente mantiene periodo, capa y vista actual.

## Routing o navegacion
WebUI HA (`web_server.py`):

- `GET /`: pagina principal.
- `GET /settings`: pagina intermedia con enlaces a configuracion de la app HA; usa Supervisor self-info y rutas fallback.
- `GET /file/<html>`: sirve mapas HTML locales.
- `POST`: acciones run/update/maps/all y enable/disable de grupos de estaciones.
- La portada muestra `RAINMAPPER_APP_VERSION` en el panel de estado. El enlace operativo principal a MapLibre usa `/protected/maplibre/index.html?v=<RAINMAPPER_APP_VERSION>`; los enlaces `/local/...` solo aplican a salidas legacy cuando `publish_to_www=true`. Los `index.html` de Leaflet/MapLibre tambien deben mantener sus referencias internas `style.css`, `config.js` y `app.js` con el mismo cache-buster de version; `scripts/smoke-test.sh` lo valida desde `0.2.65`.

Home Assistant sirve:

- `/protected/maplibre/index.html`: visor operativo recomendado, servido por `web_server.py`.
- `/protected/maplibre/data/*`: GeoJSON y estado para MapLibre protegido.
- `/local/Plots/...`: Bokeh HTML solo si `publish_to_www=true`.
- `/local/rainmapper-leaflet/index.html`: Leaflet legacy solo si `publish_to_www=true`.
- `http://<HA_IP>:8099/protected/maplibre/index.html`: entrada protegida MapLibre servida por `web_server.py`; Cloudflared debe apuntar el hostname externo al servicio `http://<HA_IP>:8099`.
- OpenTopoMap y Esri: tiles raster usados por Leaflet y MapLibre.
- Terrarium/Mapzen DEM externo: fuente `raster-dem` opcional para terrain 3D en MapLibre. No se empaqueta dentro de Docker ni se publica desde `/config/www`.

No incluir secretos en codigo ni documentacion.

## Configuracion
- `requirements.txt`: dependencias Python raiz.
- `rainmapper-local/Dockerfile`: Docker local.
- `rainmapper-local/docker-compose.yml`: Docker local con volumenes. La raiz mantiene `docker-compose.yml` como include de compatibilidad.
- `rainmapper-app/Dockerfile`: Docker HA app; se debe construir con la raiz del repo como contexto.
- `rainmapper-app/config.yaml`: metadata y schema HA.
- Meteocat/Socrata: timeout y reintentos configurables mediante `meteocat_request_timeout` y `meteocat_max_attempts` en HA, o `RAINMAPPER_METEOCAT_REQUEST_TIMEOUT`/`RAINMAPPER_METEOCAT_MAX_ATTEMPTS` en Docker local.
- `repository.yaml`: metadata repositorio HA.
- `.gitignore`: excluye datos, caches, venv, tests locales y scripts antiguos.
- `.dockerignore`: excluye datos locales, caches y material no necesario para imagenes Docker.
- `rainmapper_core/config/const.py`: defaults compartidos. Calcula rutas runtime desde la raiz del entorno.

No detectado: `package.json`, `pyproject.toml`, Makefile, ESLint, Prettier, pytest config.

## Testing
Hay un smoke test versionado en `scripts/smoke-test.sh`, tests funcionales offline con `unittest` en `tests/` y una prueba Docker offline versionada en `scripts/docker-offline-functional-test.sh`.

Validaciones existentes/recomendadas:

```bash
./scripts/smoke-test.sh
./scripts/docker-offline-functional-test.sh
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m unittest tests.test_web_server_auth
.venv/bin/python -m py_compile rainmapper_core/rainmapper.py rainmapper_core/bokeh_maps.py rainmapper_core/geojson.py rainmapper_core/mushroom_known_sites.py rainmapper-app/app/web_server.py rainmapper-app/app/mushroom_catalogs_ui.py rainmapper-app/app/mushroom_profiles_ui.py rainmapper-app/app/mushroom_gis_mappings_ui.py rainmapper-app/app/mushroom_known_sites_ui.py rainmapper-app/app/mushroom_workers_ui.py
node --check rainmapper_core/viewers/leaflet-viewer/app.js
node --check rainmapper_core/viewers/maplibre-viewer/app.js
docker compose build rainmapper
docker compose run --rm -e MODE=help rainmapper
docker build -f rainmapper-app/Dockerfile -t rainmapperha-ha:test .
git diff --check
```

Cobertura: el smoke test valida sintaxis Python/JS/shell, ejecuta `unittest`, conversion GeoJSON minima con `ignore_stations_tomap.txt`, reconstruccion con poco historico para columnas `Last*_rains`, versionado HA, empaquetado HA sin copias de core y whitespace de Git. Los tests en `tests/` cubren fixtures funcionales de conversion Tomap -> GeoJSON, estaciones ignoradas, coordenadas invalidas, columnas obligatorias, `rainmapper_core.tomap`, un pipeline offline integrado `upsert -> Tomap -> GeoJSON`. `scripts/docker-offline-functional-test.sh` anade una validacion mas pesada con Docker real, pero sigue sin red y sin tocar `docker-data`: construye la imagen local, monta datos temporales y valida `Tomap`/GeoJSON generados dentro del contenedor. `rainmapper-app/Dockerfile` copia el core directamente desde la raiz del repositorio; ya no hay copia fisica de `rainmapper_core/` en `rainmapper-app/app`. `scripts/check-history.py` valida historicos CSV de forma basica. Las pruebas funcionales completas de HA/movil siguen siendo principalmente manuales.

## Build y despliegue
Docker local:

```bash
docker compose build rainmapper
docker compose run --rm rainmapper
```

`MODE=maps` y `MODE=all` generan GeoJSON local en `docker-data/PublicData`; Bokeh y visores publicos legacy se generan/publican solo si `publish_to_www=true`.

Home Assistant:

- El repo se anadio como repositorio de apps/add-ons en HA cuando era publico. Desde el 2026-06-22 se decidio mantener el repo GitHub `cginebrosa/RainmapperHA` privado para no exponer codigo ni logica de descarga, abriendolo solo en ventanas operativas para que HA detecte updates. Tras validar `0.2.137` en HA, auditoria final del 2026-06-25: repo privado (`private=true`, `visibility=private`, rama `inicial`).
- HA detecta `repository.yaml` y `rainmapper-app/config.yaml`.
- Desde `0.2.57`, `rainmapper-app/config.yaml` define `image: ghcr.io/cginebrosa/rainmapperha`, por lo que HA debe descargar la imagen versionada en vez de construirla localmente.
- Desde `0.2.60`, el flujo normal publica la imagen multi-arch `amd64`/`arm64` desde el Mac con `scripts/build-push-ha-image.sh`. Flujo: reconstruir/validar local, obtener aceptación, bump, publicar/verificar imagen, cerrar documentación y hacer un único commit/push. Ver `docs/release-flow.md`.
- `scripts/build-push-ha-image.sh` publica dos tags: `<version>` y `latest`. Home Assistant instala la etiqueta versionada que corresponde a `config.yaml`; `latest` queda solo como conveniencia operativa.
- El script limpia etiquetas locales antiguas de `ghcr.io/cginebrosa/rainmapperha` despues de un push correcto y conserva por defecto una versión local más `latest`; limita la caché reclamable Buildx a 8 GiB.
- El paquete remoto GHCR debe seguir accesible para Home Assistant si no se configura autenticacion de registry en HA. Las verificaciones remotas de cada release se registran en `docs/reports/ha-release-*.json`; no constituyen un inventario remoto permanente.
- Operación manual separada, solo con autorización: limpiar las versiones remotas antiguas del paquete GHCR, conservando la ultima version validada, `latest`, el rollback inmediato y las entradas auxiliares sin tag asociadas a los pushes multi-arch/attestations que se conserven. Esto evita acumular basura en GitHub Packages sin romper pulls de HA. No borrar la version que declare `rainmapper-app/config.yaml` ni sus entradas auxiliares multi-arch mientras HA pueda necesitar instalarla o reinstalarla.
- `.github/workflows/build-rainmapper-app.yml` queda como fallback manual (`workflow_dispatch`), no como publicacion automatica en cada push.
- Los updates se distribuyen con commit de version en GitHub e imagen GHCR publicada/verificada. Si HA necesita detectar metadata desde el repo privado, abrir el repo temporalmente, usar `Check for updates`/`Update` en HA y volver a privado tras validar.

## Convenciones de codigo
- Scripts Python monoliticos con constantes globales y funciones procedurales.
- Configuracion por variables de entorno y argumentos CLI.
- Persistencia por CSV y directorios fijos.
- WebUI construida con HTML generado en Python.
- JS de visores sin bundler ni framework.
- Logs operativos principales y webUI HA en ingles; README/DOCS de la app HA siguen en espanol por decision operativa actual.
- Scripts de mantenimiento/desarrollo (`.py`, `.sh` u otros) deben incluir documentacion interna en ingles: cabecera de proposito y comentarios breves antes de bloques o funciones no obvias. No hace falta comentar cada linea, pero el flujo debe poder entenderse sin depender del historial del chat.
- Errores Wunderground se clasifican por patrones en logs.
- Cambios de core deben hacerse en `rainmapper_core/`; no reintroducir copias fisicas en `rainmapper-app/app`.

## Riesgos arquitectonicos
- Persisten entrypoints/wrappers shell de compatibilidad en raiz, pero la duplicidad fisica de core entre raiz y app HA fue retirada; no reintroducirla.
- Acoplamiento fuerte a nombres/rutas CSV.
- Scraper Wunderground fragil ante cambios HTML o estaciones desaparecidas.
- Proteccion automatica de historicos limitada: existen `scripts/check-history.py`, `scripts/backup-data.sh` y smoke checks, pero no una suite funcional completa de regresion historica.
- `web_server.py` concentra demasiadas responsabilidades.
- Gestion de version dispersa entre `config.yaml`, `CHANGELOG.md`, assets y Dockerfile.
- La regeneración multiversión vuelve a ajustar todas las versiones habilitadas;
  su coste aumenta con el registro. No introducir un atajo parcial que mezcle
  identidades de entrenamiento.
- Los batches legacy sin `training-input-manifest.json` no permiten demostrar
  vigencia y deben clasificarse como `unknown`, nunca como actuales por defecto.
- API keys de mapas cliente son visibles en navegador si se usan tiles externos con token.
- MapLibre protegido es el visor principal recomendado. Bokeh, Leaflet publico y visores publicos antiguos quedan como legacy opcional bajo `publish_to_www`; no asumir que existen en `/config/www` ni en `/local`.
- La configuracion Cloudflare real no esta versionada. Estado operativo conocido desde 2026-06-22: HTTP redirige a HTTPS, HSTS esta activo con `includeSubDomains`, `rainmap.nomentero.com` sirve la ruta protegida y los subdominios fallback externos `leaflet.nomentero.com`/`maplibre.nomentero.com` quedan protegidos con Cloudflare Access.
