# Contexto activo — actualización del 09/12/2026

Leer con [codex-start-here.md](codex-start-here.md); [todo.md](todo.md) sólo para
ampliar pendientes. Última publicación comprobada: **HA 0.2.343**, del 09/12,
con el mapa de observaciones ampliado y apertura sin coordenadas previas.
Incluye las búsquedas de coordenadas y espera Photon de 60 s de 0.2.342.
**Instalación en HA real pendiente**, a cargo del usuario.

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
No se ha actualizado HA real ni el worker.
[Resultado, límites y pruebas](reports/observation-map-local-2026-12-09.md).
[Recibo de publicación](reports/release-ha-0.2.343-2026-12-09.md).

## Estado operativo y evidencia

- **Consulta AEMET del 08/12/2026:** el campo `exp` de la clave API guardada
  en `AEMET_API_KEY` del contenedor local
  `rainmapper-local-rainmapper-ha-ui-1` es `1801881497`: **06/02/2027 a las
  03:38:17, Europe/Madrid**. Fuente: lectura de configuración con `docker inspect`
  y decodificación local del JWT, sin mostrar la clave. No se verificaron la
  firma, una posible revocación ni la credencial utilizada por HA real.
  El JWT declara emisión (`iat`) el **29/10/2026 a las 03:38:17**; el contenedor
  inspeccionado antes de la reconstrucción local se creó el **07/11/2026 a las
  23:04:46**, ambas horas de Madrid
  (`docker inspect`, campo `Created`). La clave consta en su configuración
  desde esa creación; no se ha determinado cuándo se guardó por primera vez
  en el entorno local. La reconstrucción del 08/12 conservó la misma clave.
  Renovación pendiente anotada en [TODO](todo.md) **antes del 29/01/2027**,
  siguiendo los tres meses indicados en la
  [FAQ oficial de AEMET](https://opendata.aemet.es/centrodedescargas/faqs),
  consultada el 08/12. Confirmar la caducidad de la clave de HA real antes de
  aplicar allí el mismo calendario.
- **Última instalación HA confirmada: 0.2.341**, indicada por el usuario el 07/11:
  «ya esta instalada y ha funcionado». No se inspeccionó remotamente HA real
  ni se recibió su log completo; los tiempos y recuentos siguientes son locales.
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
- Worker `rainmapper-worker:1.1.6` ejecutándose y saludable; el contenedor MCP
  separado se observó detenido en `docker ps -a` el 08/12. Ninguno se reinició
  ni modificó.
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
4. **LLM local aparcado** en `feature/local-llm` (`c20d3c6d`), base HA 0.2.338,
   conservado localmente, sin push. No fusionarlo para obtener los arreglos
   meteorológicos. Reconciliar y validar sólo cuando se retome expresamente.
5. Otros bloques aplazados están en TODO: evidencia de utilidad de predicciones,
   trabajo huérfano al perder worker, pruebas GIS/GBIF y auditoría de disco.
   Selección/comparación A/B/C/D, K configurable y especies configurables ya
   están implementadas: no reiniciar el diseño antiguo del 04/10.

## Rutas y precauciones para continuar

- Un único checkout: `/Users/carlosginebrosa/Developer/RainmapperHA` en `inicial`.
  No recrear worktrees permanentes ni mezclar LLM. [Mapa](repository-branches.md).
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
