# Contexto activo — actualización del 02/01/2027

Leer con [codex-start-here.md](codex-start-here.md) y [todo.md](todo.md).

**[HA 0.2.354](reports/release-ha-0.2.354-2027-01-02.md)** verificada en GHCR.
Pendiente de instalación por Carlos y de probar en Safari que Gestionar zonas
conocidas conserva el borrador y la foto en la misma pestaña. Al volver, la
microárea debe aparecer en el selector y en el mapa. Para asignarla hay que
seleccionarla y guardar la observación.

De [HA 0.2.353](reports/release-ha-0.2.353-2027-01-02.md) queda comprobar en Safari el mapa abierto
desde Observaciones tras guardar un área o asignar una microárea. Ocultar el
progreso permite que el guardado continúe. La consulta de altitud y suelo
sigue siendo síncrona.

De [HA 0.2.352](reports/release-ha-0.2.352-2027-01-01.md) queda probar el GPS en el iPhone desde el
icono de inicio y Safari. El registro permite consultar las capturas propias.
El permiso de setales es independiente, incluso con acceso general. Revisar
`maplibre_observations_mobile_enabled` para ver la capa en móvil. Gestionar
usuarios y revisar observaciones a través de Ingress. Sigue pendiente asociar
observaciones históricas con cuentas confirmadas. El worker queda fuera.

El asistente se deja en pausa por decisión de Carlos tras las pruebas de
[0.2.349](reports/release-ha-0.2.349-2027-01-01.md). La ficha es independiente de Qwen.

## Última instalación documentada

Carlos confirmó la instalación de [HA 0.2.347](reports/release-ha-0.2.347-2026-12-31.md).
En el iPhone funcionaron la consulta a Qwen, el micrófono y la ubicación en Safari.
La ubicación desde el icono de inicio sigue pendiente de diagnóstico.

## Antecedentes del 29/12

Rainmapper HA 0.2.346 se instaló en la Raspberry Pi 4 el 29/12.
El worker privado M1 Personal 1.1.10 conservó sus dos destinos y se verificó
la autenticación con ambos. [Publicación y pruebas locales](reports/release-ha-0.2.346-2026-12-29.md).

- [Mapa en HA real](reports/mapa-ha-0.2.346.md). En reposo, el tráfico del
  worker hacia la Pi bajó de 36 a 12 conexiones por minuto. Tras consultar
  un punto y dejar la ficha abierta volvió a 12. Tras un error puntual, el
  worker recuperó la conexión en unos dos segundos.
- [Ciclo programado de las 23:50](reports/ciclo-ha-0.2.346.md). Terminó con
  código 0 en 9 min 2 s. El worker recogió el precálculo en 1 s. Se verificaron
  la activación de la revisión 1008 y la limpieza. El mínimo observado de
  memoria disponible en la Pi fue de 1.494,6 MiB.
- Queda medir los GET de estado del visor y probar la ejecución con Local
  elegido expresamente en HA real. Estas medidas de tráfico solo cubren el
  tramo entre el worker y la Pi.

Se conservan los [60 segundos de inactividad de los lectores locales de 0.2.344](reports/release-ha-0.2.344-2026-12-29.md).
El plazo de 120 segundos de 0.2.345 controla el sondeo del worker en el mapa.
«Selección y comparación» mantiene su actualización automática. Revisar su
utilidad con el usuario antes de cambiarla.

## Mapa de observaciones — publicado en 0.2.343 el 09/12

Implementado el mapa ampliado, buscador de lugares/coordenadas y aplicación
conjunta al borrador de coordenadas, microárea y GIS/DEM. Confirmar y asignar una
microárea mantienen abierto el mapa; cerrar vuelve al formulario. Crear, editar
y duplicar usan el mismo espacio. Las acciones de geometría guardan el setal sin
guardar ni descartar el borrador de observación.

HA local reconstruido, paridad de archivos comprobada y flujo validado en
navegador, escritorio y móvil. Consulta GIS real del punto de la captura correcta.
Mapa permite abrir una observación con coordenadas vacías,
encuadra la microárea o los setales y activa la elección de punto sin inventar
coordenadas. Smoke final de release sobre todo el código: **2.195 tests, 55
omitidos**, exit 0 (Python: **101,707 s**). Tras el bump se reconstruyó HA local,
se verificaron siete archivos efectivos y se repitió el recorrido de navegador,
incluido el clic real desde una observación vacía.
Publicado por petición expresa del usuario («pues publicamos, no?»).
La publicación del 09/12 no incluía instalar la actualización en HA real ni en el worker.
[Resultado, límites y pruebas](reports/observation-map-local-2026-12-09.md).
[Recibo de publicación](reports/release-ha-0.2.343-2026-12-09.md).

## Alta desde el mapa y revisión del fallo histórico — 09/12

Plan escrito, todavía sin implementar: [alta rápida de observaciones desde el
mapa de lluvias](mushrooms/field-observation-capture-plan-es.md). Foto, especie,
ubicación, fecha y observador; pendientes de revisión, microárea opcional y
GIS/DEM sin bloquear el registro. Coordenadas obligatorias al guardar.

Diagnóstico inicial mediante el SMB ya montado de HA real y consultas de solo lectura al
worker: las observaciones recientes están guardadas (603 entradas en total).
El aviso v0 mantiene siete especies pendientes por `observations_changed`.
La selección histórica `worker_job_nxCtwuB4FHcZfZG_` falló con
`history_fit_cache_budget`; la caché del coordinador real contiene 2.083 modelos,
63,9444 MiB de payload frente a 64 MiB, con unos 57 KiB libres. El precálculo
`worker_job_CBTOxPLniq5w`, revisión 845, terminó correctamente. Aviso v0, selección
histórica y precálculo son estados distintos. No se borraron cachés ni se lanzaron
trabajos operativos.

A petición posterior del usuario se revisaron las opciones y se preparó la
corrección en el worktree: máximo dos historias privadas (última completada y
preparación actual; al terminar, las dos últimas completadas), diario de unidades
para reanudar, retirada conjunta de referencias/modelos y errores con motivo y
tamaños. Última historia comprobada: **1.617 modelos / 46,7075 MiB**; las tres
últimas comparten modelos. Hay 17,2368 MiB de modelos fuera de ese conjunto.
Presupuesto nuevo **128 MiB**, opcionalmente 64 mediante
`RAINMAPPER_HISTORY_FIT_CACHE_MIB`, incluido dentro del techo de **256 MiB de
`units.sqlite`**, sin cambios. `comparison.sqlite` conserva aparte 96 MiB:
352 MiB entre los dos archivos principales por coordinador, no un límite global
del volumen del worker.
Justificación: coexistir con un reemplazo disjunto del tamaño actual exige
93,415 MiB; es margen de transición, no una medición de la próxima ejecución.
Worker **1.1.7 reconstruido e instalado el 09/12**, autorizado por el usuario.
Paridad de los siete archivos afectados verificada en la imagen y en el contenedor
final. Smoke OK: 2.204 pruebas, 55 omitidas; 24 pruebas dirigidas dentro de la
imagen nueva OK.
Contrato incorporado al [diseño del worker](mushrooms/mushroom-v0-external-worker-design-es.md#85-caché-de-selección-histórica--09122026),
al diseño multicoordinador y a `decisions.md`; no sólo al informe de diagnóstico.
Alcance de despliegue aclarado: **sólo worker**, sin necesidad de actualizar HA
para esta corrección. El runner admite el procedimiento v2 anterior `a8b31f5b…0421`,
comprobado en HA local efectivo; prueba dirigida de compatibilidad OK (1,853 s).
Worker saludable y autenticación con HA real comprobada. URLs, credenciales,
identidad, volumen y recursos conservados. HA local rechaza la credencial
adicional conservada; no se ha reemparejado. La compatibilidad con su procedimiento
está probada con fixtures dentro de la imagen, no mediante un trabajo operativo
recibido por HA local. El usuario lanzó desde HA real
`worker_job_DWG-34L9MVocwiv-`: **complete**, 100 %, sin error, de 03:30:24 a
03:32:31 CET (127 s; cálculo comunicado 124 s). Estado persistido HA **ready**,
revisión activa igual a deseada `6623a360…66d1`, K=4 preparado y ninguno pendiente.
Retención inicial: 466 modelos retirados / 17,2368 MiB liberados; resultado final:
dos historias, **1.866 modelos / 57,1160 MiB**, bajo el límite de 128 MiB.
No se lanzaron trabajos desde Codex. La retención se aplica durante la selección,
no al reiniciar; los archivos SQLite conservan páginas libres reutilizables.
[Evidencia, límites y propuesta de corrección](reports/history-fit-cache-review-2026-12-09.md).

## Estado operativo y evidencia

- **Nueva clave AEMET del Mac, comprobada el 09/12/2026:** leída como literal
  de `AEMET_API_KEY` en `~/.zshrc:5`, sin mostrarla ni ejecutar el archivo.
  Consulta autenticada a `https://opendata.aemet.es/opendata/api/observacion/convencional/todas`:
  **HTTP 200, `estado: 200` y URL de datos presente**, en 0,29 s.
  No se descargó el payload meteorológico ni se ejecutó el runner.
  El JWT declara emisión el **09/12/2026 a las 02:33:15** y vencimiento el
  **19/03/2027 a las 02:33:15**, Europe/Madrid. La API aceptó esta clave durante
  la prueba; las fechas se obtuvieron decodificando sus campos `iat` y `exp`.
  A petición del usuario, después se recreó exclusivamente
  `rainmapper-local-rainmapper-ha-ui-1` con esa clave y la misma imagen, sin build.
  Se comprobaron montajes, puertos, redes y todas las demás variables sin cambios.
  La variable efectiva `RAINMAPPER_AEMET_API_KEY` del proceso `web_server.py`
  coincide con la nueva clave: consulta desde el contenedor con **HTTP 200 y
  `estado: 200` en 0,34 s**; interfaz local también HTTP 200. No se lanzó el
  runner ni se tocó el worker. Recibo sin secretos en
  `local/evidence/aemet-key-20261209/local-container-verification.json`.
  El usuario confirma el 09/12 que **también ha actualizado la clave en HA real**;
  no se ha inspeccionado ni probado remotamente. [TODO](todo.md) actualizado:
  renovación actual completada y próxima renovación preventiva **antes del
  09/03/2027**. La consulta del 08/12 siguiente es evidencia histórica de la
  clave anterior.
- **Consulta AEMET del 08/12/2026:** el campo `exp` de la clave API guardada
  en `AEMET_API_KEY` del contenedor local
  `rainmapper-local-rainmapper-ha-ui-1` era `1801881497`: **06/02/2027 a las
  03:38:17, Europe/Madrid**. Fuente: lectura de configuración con `docker inspect`
  y decodificación local del JWT, sin mostrar la clave. No se verificaron la
  firma, una posible revocación ni la credencial utilizada por HA real.
  El JWT declara emisión (`iat`) el **29/10/2026 a las 03:38:17**; el contenedor
  inspeccionado antes de la reconstrucción local se creó el **07/11/2026 a las
  23:04:46**, ambas horas de Madrid
  (`docker inspect`, campo `Created`). La clave consta en su configuración
  desde esa creación; no se ha determinado cuándo se guardó por primera vez
  en el entorno local. La reconstrucción del 08/12 conservó la misma clave.
  El calendario preventivo inicial era **antes del 29/01/2027**,
  siguiendo los tres meses indicados en la
  [FAQ oficial de AEMET](https://opendata.aemet.es/centrodedescargas/faqs),
  consultada el 08/12. Sustituido en el TODO tras la renovación del 09/12.
- **HA real 0.2.343** según confirmación del usuario el 26/12. Se verificó
  en GHCR que `latest` y `0.2.343` comparten índice. Tras la limpieza del
  26/12 quedan diez entradas de `0.2.343` y `0.2.342` (versión anterior).
  El 26/12 se renovó la sesión de Docker Desktop para GHCR en el Mac.
  Se verificaron los tres tags en modo anónimo y con la sesión renovada.
  [Inventario y verificaciones](reports/ghcr-cleanup-2026-12-26.md).
- **Publicación comprobada el 09/12: `0.2.343` y `latest`**, amd64/arm64, digest
  `sha256:889ae3e5fd55410fca50d21eb764fcf3a519abd92fb8d3051a820a20e5634b98`.
  Smoke final: 2.195 tests, 55 omitidos, exit 0; batería Python en 101,707 s.
  Imagen local reconstruida tras el bump y navegador correcto en observaciones.
  Rama principal **`inicial`**, destino `origin/inicial`; LLM separado.
  [Informe y recibo de release](reports/release-ha-0.2.343-2026-12-09.md).
- HA local: `rainmapper-local-rainmapper-ha-ui-1`,
  [panel](http://127.0.0.1:8101/) y
  [setales](http://127.0.0.1:8101/mushrooms/known-sites).
  Reconstruida y recreada el **09/12** con el mapa de observaciones del worktree,
  conservando montajes y entorno. Imagen
  `sha256:fca8eea202e9f6dfa210ec5e0fae50622bcf4d540c156bfaa22114a71e2559ad`.
  Siete archivos efectivos coinciden con el worktree probado en navegador.
  Metadatos de versión 0.2.343; la etiqueta visible continúa siendo `local-ha-ui`.
- Configuración local guardada: `max_threads: 1`, agenda desactivada
  (`rainmapper-local/options.local-ha-ui.json`). HA real usa 1 según el usuario;
  el **default para nuevas instalaciones** de `rainmapper-app/config.yaml` sigue
  siendo 3. No cambiar ni confundir esos tres ámbitos.
- Antecedentes de M1 Personal con el worker 1.1.7. El **23/12**
  `docker inspect` mostró que el worker y HA local habían salido con código 255
  el 12/12 a las 19:58 CET. La causa de la parada queda sin confirmar.
  Entonces la política de reinicio era `no`. A las 01:56 CET se
  arrancó sólo el contenedor existente con `docker start rainmapper-worker`.
  Se verificaron los dos destinos persistidos antes y después, sin cambios.
  `docker logs` registró `heartbeat_restored` para el primario
  `http://100.111.77.48:8100`. El adicional `http://rainmapper-ha-ui:8100`
  seguía detenido entonces. El 29/12 se renovó su credencial local.
  `GET http://127.0.0.1:8110/health` mostró el precálculo en `lanes.background`.
  HA confirmó el fin de `worker_job_IoyIS7jahqEs` (`finish_acknowledged: true`).
  La tabla `metadata` de `predictor_precompute/active.sqlite3` confirmó la
  cobertura del 23 al 29/12 y el estado `complete`. No se encoló otro trabajo.
  El **27/12** se verificó `always` en el contenedor tras el ajuste manual
  del usuario. El Compose operativo también declara `restart: always` para
  futuras recreaciones, con o sin el mapa. [Arranque en Docker Desktop](../README_DOCKER.md#automatic-worker-startup-on-macos).
  El contenedor MCP separado se observó detenido el 08/12; no se modificó.
  HA local usa el compose base, sin extensión MCP. Antes de cualquier operación
  futura del worker, leer y conservar sus coordinadores persistidos.

## Qué está resuelto

- Protección común de ubicaciones para las cuatro fuentes: un salto **>1 km**
  conserva la referencia y abre excepción sin abortar descarga/archivo. Sólo
  metadata original que regrese al margen permite autocuración; un CSV cacheado
  o pendiente corregido no acredita recuperación. Un traslado estable exige
  aceptación administrativa, aplicada al comienzo del siguiente runner.
- Revisión desde MapLibre: borde ámbar, buscador/lista por fuente, ambas posiciones
  con marcadores precisos y aceptación con revisión de propuesta. Botón junto
  al título sin otra fila; botón/lista ocultos hasta 640 px. Resumen agrupado
  al final del log. [Contrato](weather-coordinate-protection-es.md).
- AEMET conserva ubicación y otros sensores aunque falte lluvia horaria. Una
  consulta conjunta al inventario **oficial OpenData**, sólo cuando faltan
  ubicaciones, completa el catálogo persistido. No repite esas completaciones
  si siguen válidas. El mensaje «22 locations completed; 0 unresolved» describía
  fichas completadas, no 22 estaciones necesariamente nuevas ni llamadas Google.
- Continúa el refresco AEMET de los últimos 30 días en cada runner: diarios
  oficiales publicados sustituyen valores provisionales horarios, incluso días
  completos y correcciones a la baja. Se actualiza el histórico Parquet. No hay
  scraper AEMET ni una espera artificial de seis horas.
- Corregidas regresiones observadas: tipos geográficos mezclados en Parquet,
  comparación texto/número y redondeo de coordenadas Meteoclimatic que repetían
  enriquecimientos Google; concatenación Wunderground y fecha ausente GeoJSON.
  Las pruebas recorren agregación, catálogo, captura, archivo y segunda pasada.

## Validación del cierre meteorológico (07/11)

Smoke del código funcional final: **2.194 tests, 55 omitidos, exit 0**. Runner
local del usuario **22:48:34–22:51:25**, **2 min 51 s**, exit 0, cuatro fuentes
`OK`, siete GeoJSON y sin avisos de Pandas. AEMET: 12,767 s, ninguna consulta
necesaria al inventario, 891 fichas de catálogo; las 17 ubicaciones investigadas
coincidían en CSV, Parquet activo y mapa, sin excepciones AEMET.
Tras el bump mecánico, imagen local reconstruida/recreada y 15 archivos efectivos
comprobados. El cierre del 07/11 fue documental; el cambio local del 08/12 se
describe a continuación.
[Mediciones, regresiones y límites](reports/weather-coordinates-local-2026-11-04.md).

## Buscador de setales: coordenadas locales (08/12)

- `coordinateQuery`, en `rainmapper-app/app/known-sites.js`, conserva todos los
  formatos decimales previos y añade grados/minutos/segundos con N/S y E/W/O,
  comillas normales/tipográficas y validación de minutos, segundos y límites.
  Coordenadas válidas e inválidas se resuelven localmente; Photon queda para
  nombres de lugares. Antes, DMS pasaba a Photon como texto.
- Probado en el navegador sobre HA local reconstruida: centrado decimal/DMS,
  marcador único, cero llamadas Photon para coordenadas, error local sin mover
  el mapa y búsqueda de nombres conservada. Geometrías de setales sin cambios.
- Paridad de `known-sites.js` entre worktree y contenedor comprobada; el worker
  no requiere cambios. No se publicaron imágenes ni se modificó HA real.
  Smoke del estado DMS **anterior al ajuste posterior de espera Photon**:
  **2.194 pruebas, 55 omitidas, exit 0**; batería Python en
  135,241 s. La primera pasada tuvo siete errores por restricciones del sandbox;
  la repetición con permisos adecuados pasó. Evidencia conservada en `local/evidence/`,
  temporales propios retirados.
  [Alcance y evidencia](reports/known-sites-coordinates-local-2026-12-08.md).

## Photon: latencia y espera de un minuto (08/12)

- Comprobado fuera de Rainmapper: DNS/TLS correctos y portada HTTP 200; varias
  consultas API agotaron 12 s y una de `can carreras`, 35 s sin respuesta. El
  usuario obtuvo GeoJSON válido en Safari, con demora superior a 20 s. No se
  concluye una caída completa ni se conoce la causa de la latencia del servicio.
- El navegador de setales cancelaba a los 20,001 s; ambos mapas tenían el mismo
  límite de 20 s en código. A petición del usuario, ahora esperan **60 s** y
  distinguen timeout de otros errores con textos ES/CA/EN.
- Validación proporcional posterior: 34 casos de coordenadas, cuatro tests de
  navegación y seis escenarios de navegador sobre HA local reconstruida. Ambos
  mapas aceptan una respuesta a los 30 s simulados, cancelan a los 60 s y muestran
  el mensaje correspondiente; reloj acelerado, sin llamadas Photon en esta prueba.
  Cinco archivos efectivos coinciden con el worktree. No se repitió el smoke.
  [Diagnóstico y resultado](reports/photon-search-local-2026-12-08.md).
- El usuario confirmó una búsqueda local completada en unos 50 s y respuesta
  inmediata al repetir el lugar. Verificada la caché en memoria de ambos mapas,
  limitada a 50 consultas y dependiente del centro aproximado; no se ha auditado
  una caché interna de Photon.
- Ampliación posterior: contador `0 s`, `1 s`… durante la espera, con reinicio por
  búsqueda y retirada al completar/cancelar. El usuario detectó que las coordenadas
  de lluvias aún iban a Photon: ahora ese mapa también resuelve decimales/DMS
  localmente, incluido `41°24'58.8"N 1°17'42.1"E`.
- Validación de esta última imagen: 35 casos por parser (70 en total) y navegador
  en ambos mapas; contador con tiempo real, cancelación, reemplazo, caché y
  centrado/error de coordenadas sin red. Respuesta tardía, timeout y error de red
  siguen pasando con respuestas simuladas. Cinco archivos efectivos en paridad;
  pruebas dirigidas, sin repetir el smoke completo. Evidencia:
  `local/evidence/photon-progress-20261208.w9dvntzu/`.
- Comprobación externa posterior a los 51 s comunicados para `DOSRIUS`:
  HTTP 200 directo en 52,595 s (TLS listo en 0,167 s); con parámetros de proximidad,
  30,215 s. `can carreras`: 52,037–53,633 s. La demora se reproduce fuera de
  Rainmapper antes del primer byte; causa interna de Photon no confirmada.
  [Mediciones y límites](reports/photon-search-local-2026-12-08.md#medición-externa-de-dosrius-0812).

## Próximos pasos y riesgos

1. **Si se retoma Wunderground:** contrastar lecturas y fallos con datos actuales
   antes de cambiar código. El último runner local conservaba 106 respuestas
   antiguas, 102 recuperaciones por otra compresión y fallos de `IBAG57`,
   `IFUENT4` e `IMONTF44`. `OK` global no significa actualidad de cada estación.
   La muestra directa anterior confirmó retraso/ausencia en la propia API;
   no prueba su causa ni una incidencia global. [Evidencia](reports/wunderground-api-check-2026-11-07.md).
2. **Roda de Ter** (`ESCAT0800000008510E`): última excepción local comprobada;
   aceptada 41.99/2.32, recibida 49.99/2.32 (889,561 km). Conservar la aceptada
   hasta recuperación original o decisión del usuario. No aceptar el traslado
   por persistencia, ni trasladar este estado local a HA real sin comprobarlo.
3. Meteocat/XEMA: el usuario prefirió esperar ante el retraso observado. Si se
   retoma, consultar API y ventanas efectivas; no se acredita aquí una incidencia
   actual de Socrata ni se amplía configuración automáticamente.
4. **[Asistente del mapa](map-assistant/README.md)** en `feature/map-assistant`.
   [Prototipo local](map-assistant/prototype.md) con Qwen4, Whisper, zonas ficticias
   y GPS simulado en pruebas. Sin entrenamiento. El permiso de asistente se
   gestiona por usuario. El [MCP personal](map-assistant/mcp.md) es independiente.
   Se conservan los pilotos sin fusionar `feature/local-llm`. Faltan teléfonos,
   canal de HA al Mac y lectura del Predictor en el visor. En Llama Chat se
   probaron observaciones en HA real, visión en el Mac y las dos API nuevas
   solo en la imagen local. Ver [evidencia](map-assistant/evidence.md).
   [Tareas y aceptación](map-assistant/tasks.md).
5. Otros bloques aplazados están en TODO: evidencia de utilidad de predicciones,
   trabajo huérfano al perder worker, pruebas GIS/GBIF y auditoría de disco.
   Selección/comparación A/B/C/D, K configurable y especies configurables ya
   están implementadas: no reiniciar el diseño antiguo del 04/10.

## Rutas y precauciones para continuar

- El 30/12 la raíz de trabajo estaba en `feature/map-assistant` y los cambios
  del asistente se guardaron en `421d8567`. Se usó la carpeta auxiliar
  `RainmapperHA-rpi4` para publicar en `inicial`. Comprobar `git worktree list`
  antes de cambiar de rama.
  [Ramas y carpetas](repository-branches.md).
- Los dos snapshots de observaciones están **autorizados y versionados**:
  `mushroom-data/mushroom_observations.json` (441) y
  `mushroom_observations.json` (520). No fusionarlos ni tratarlos como basura.
  Modelos, credenciales, runtime y datos ignorados se conservan.
- Meteorología local: `docker-data/Data/`. Resolver el histórico mediante
  `weather_history_dataset.resolve_weather_generation` y
  `Data/weather-history/CURRENT.json`. El catálogo raíz legacy
  `Data/weather_stations_catalog.parquet` puede estar desfasado. CSV vivo,
  histórico particionado y GeoJSON publicado son capas distintas; el visor
  consume GeoJSON, no el CSV. No deducir cobertura histórica del contador vivo.
- Código relevante: `weather_coordinates.py`, `weather_history_capture.py`,
  `weather_history_writer.py`, `weather_history_archive.py`, `create_aemet.py`,
  `aemet_station_inventory.py`, `rainmapper.py`, `geojson.py` bajo
  `rainmapper_core/`; UI en `viewers/maplibre-viewer/`, servidor en
  `rainmapper-app/app/web_server.py`. Contratos: `rainmapper-app/DOCS.md` y
  [histórico particionado](weather-history-partitioned-implementation-spec-es.md).
- No SSH ni cambios HA real sin encargo específico. El usuario lanza runners,
  entrenamiento y precálculo. No alterar destino del worker. Pruebas pagadas
  Google acotadas a pocas estaciones, nunca un enriquecimiento masivo diagnóstico.
- Borrar sólo temporales propios identificados al acabar; no barrer `tmp/` ni
  datos/evidencia preservados. No ejecutar la antigua reparación
  `tmp/meteocat-repair-20260926/deploy_csv_decimal_fix.py` sobre datos nuevos.

El contexto acumulado y el TODO anteriores quedan en el
[archivo de este cierre](reports/session-context-before-close-2026-11-07.md).
Son evidencia histórica, no instrucciones vigentes. Sólo abrir anexos según
la siguiente tarea; leer este relevo no autoriza ejecutar los pendientes.
