# TODO — revisión 02/01/2027

Arranque: [codex-start-here](codex-start-here.md) y [active-context](active-context.md).
Las prioridades ordenan posibles próximos encargos; **no autorizan ejecutarlos**.
Los datos y medidas antiguos son evidencia fechada, que se revalida al retomar.
[Contexto y TODO anteriores](reports/session-context-before-close-2026-11-07.md).

## Registro en el mapa

- [x] Publicar la primera ficha de [HA 0.2.350](reports/release-ha-0.2.350-2027-01-01.md).
- [x] Publicar [HA 0.2.351](reports/release-ha-0.2.351-2027-01-01.md) con selector cerrado, datos GPS y previsualización del archivo.
- [x] Publicar [HA 0.2.352](reports/release-ha-0.2.352-2027-01-01.md) con Mis observaciones, permiso independiente para setales y traducciones en el mapa y la app. Probar dos cuentas homónimas, incluida la consulta directa de fotos y detalles.
- [x] Publicar [HA 0.2.353](reports/release-ha-0.2.353-2027-01-02.md) con progreso y confirmación de guardado desde el mapa de una observación.
- [x] Publicar [HA 0.2.354](reports/release-ha-0.2.354-2027-01-02.md) con Setales en la misma pestaña y las zonas actualizadas al volver.
- [ ] Probar en Safari que al volver de Setales se conservan los cambios y la foto, y que la nueva microárea aparece en el mapa y el selector.
- [ ] Comprobar en Safari que al guardar un área reaparece el mapa y que al asignar una microárea se puede volver a la observación actualizada.
- [ ] Probar GPS del móvil desde el icono de inicio y Safari con la misma cuenta en el iPhone.
- [ ] Revisar con Carlos las correspondencias históricas entre observadores y cuentas antes de vincular registros.
- [ ] Instalar desde HA y comprobar los permisos con las cuentas de campo.
- [ ] Cronometrar la [captura rápida](map-assistant/captura-rapida.md) y probar fotos y modo avión en iOS.

## Asistente del mapa · en pausa

- [x] Validar localmente y publicar [HA 0.2.347](reports/release-ha-0.2.347-2026-12-31.md).
- [x] Instalar 0.2.347, vincular el Mac y comprobar Qwen, micrófono y ubicación en Safari.
- [x] Validar localmente y publicar [HA 0.2.348](reports/release-ha-0.2.348-2026-12-31.md).
- [x] Publicar [HA 0.2.349](reports/release-ha-0.2.349-2027-01-01.md).
- [ ] Diagnosticar el permiso de ubicación desde el icono de la pantalla de inicio en iOS.

## P1 · Caché de modelos de selección histórica

- [x] Revisar opciones e implementar en el worktree retención de dos historias
  privadas como máximo (última completada y preparación actual), reanudación,
  diagnóstico del rechazo y presupuesto de modelos de 128 MiB, configurable a
  64 MiB. El usuario permite ampliar el presupuesto cuando sea necesario.
  Medición: 2.083 modelos / 63,9444 MiB acumulados; la última comparación usa
  1.617 / 46,7075 MiB. Dos conjuntos disjuntos de ese tamaño sumarían 93,415 MiB.
  Los 128 MiB están incluidos en los 256 MiB de `units.sqlite`;
  `comparison.sqlite` mantiene aparte 96 MiB. La retención se aplica en el trabajo.
- [x] Reconstruir e instalar worker 1.1.7 con autorización del usuario: paridad,
  smoke (2.204 pruebas, 55 omitidas) y 24 pruebas dentro de la imagen OK.
  Salud y conexión autenticada con HA real verificadas; no requiere actualizar HA.
- [x] Verificar selección/comparación lanzada por el usuario desde HA real:
  `worker_job_DWG-34L9MVocwiv-` completado en 127 s; HA `ready`, revisión activa
  igual a deseada y K=4 preparado. Retención aplicada: dos historias, 1.866
  modelos / 57,1160 MiB. Codex sólo consultó el resultado. HA local rechaza la
  credencial adicional conservada; integración operativa local no comprobada.
  [Diagnóstico del 09/12](reports/history-fit-cache-review-2026-12-09.md).

## Plan · Alta rápida desde el mapa de lluvias

- [x] Escribir el [plan de captura de campo](mushrooms/field-observation-capture-plan-es.md).
- [ ] Implementar el alta con foto, datos mínimos y estado pendiente de revisión;
  completar ubicación desde foto, dispositivo o mapa, sin exigir microárea.
  La cola sin cobertura queda fuera de la primera versión. No implementado ni
  autorizado para publicación por el mero hecho de registrar este plan.

## P1 · Renovación de la clave AEMET

- [x] **Renovación realizada el 09/12/2026:** nueva clave guardada en
  `AEMET_API_KEY` del Mac y aplicada al contenedor de HA local mediante
  recreación, conservando imagen, datos y el resto del entorno. AEMET devuelve
  HTTP 200 y `estado: 200` tanto con la clave del Mac como con la efectiva del
  proceso de la aplicación local. El usuario confirma que también ha actualizado
  la clave en HA real; no se ha inspeccionado ni probado remotamente ese entorno.
- [ ] **Próxima renovación antes del 09/03/2027:** solicitar una nueva clave,
  actualizar `aemet_api_key` en HA real y `AEMET_API_KEY` en el Mac/HA local,
  recrear el contenedor local, comprobar el acceso y registrar la nueva caducidad
  sin guardar la clave en Git. Se conserva el criterio preventivo de tres meses
  desde la emisión usado para la tarea anterior. El JWT de la clave comprobada
  en Mac/HA local declara emisión el **09/12/2026 a las 02:33:15** y vencimiento
  el **19/03/2027 a las 02:33:15, hora de Madrid** (100 días).
  [Evidencia y alcance de las comprobaciones](active-context.md).

## Completado · Meteorología, coordenadas y HA 0.2.341

- [x] Refresco AEMET de 30 días por OpenData: diarios oficiales sobre provisionales,
  aunque el día ya parezca completo; incorporación al histórico particionado.
- [x] Clave pública Wunderground descubierta en memoria por runner, con otras
  estaciones como alternativa; API y respaldo HTML por estación, reintentos de
  compresión conservados. No implica que el proveedor entregue datos recientes.
- [x] Protección común de coordenadas >1 km, recuperación con metadata original,
  conservación hasta aceptación humana, resumen final y revisión desde el mapa.
- [x] Conservar metadata AEMET sin lluvia y completar sólo ubicaciones ausentes
  con inventario oficial; reutilizar catálogo y enriquecimientos posteriores.
- [x] Corregir tipos Parquet, comparación/redondeo Meteoclimatic, unión Wunderground
  y fecha ausente GeoJSON; pruebas del recorrido completo y segunda ejecución.
- [x] Validación local aceptada: runner 2 min 51 s, exit 0; smoke 2.194 tests,
  55 omitidos. Imagen local reconstruida y código efectivo comprobado.
- [x] Publicar 0.2.341, verificar GHCR multi-arch y registrar confirmación del
  usuario de instalación y funcionamiento en HA real. No hay instalación de
  0.2.339/340 pendiente como requisito de continuidad.
- [x] Dejar un único checkout raíz en `inicial`; conservar LLM separado en
  `feature/local-llm`. Versionar ambos snapshots autorizados de observaciones.
- [x] Documentar la confirmación real y cerrar continuidad sin cambiar código.

[Release y límites](reports/release-ha-0.2.341-2026-11-07.md),
[contrato de coordenadas](weather-coordinate-protection-es.md) y
[organización de ramas](repository-branches.md).

## P1 · Seguimiento meteorológico, sólo si se retoma

- [ ] **Wunderground:** comprobar actualidad y estaciones fallidas con nuevas
  respuestas API/logs. Última evidencia local: 106 respuestas antiguas, fallos
  `IBAG57`, `IFUENT4`, `IMONTF44`; `OK` global no acredita todas las estaciones.
  La muestra del 07/11 confirma respuesta antigua/ausente de la API, sin causa
  global demostrada. No rehacer el scraper ni cambiar ventanas por suposición.
- [ ] **Roda de Ter:** revisar si la fuente sigue proponiendo 49.99/2.32 frente
  a la referencia 41.99/2.32. Mantenerla hasta recuperación válida o aceptación
  explícita; nunca adoptar el traslado automáticamente por estabilidad.
- [ ] **Meteocat/XEMA:** espera acordada ante retraso de publicación. Si persiste
  y el usuario lo retoma, comprobar API y ventana efectiva antes de ampliarla;
  no hay diagnóstico actual de una incidencia Socrata en este cierre.
- [ ] Si vuelve un error de archivo/catálogo, reproducir con pocas estaciones
  desde el proveedor hasta Parquet y una segunda lectura del CSV. Conservar
  precisión y mediciones; limitar Google real y medir duración del recorrido.

## Asistente del mapa · especificación activa

- [ ] Verificar el límite de 5 GiB de Docker Desktop del Mac en el siguiente
  ciclo normal. Registrar `memory.peak`, `memory.events` y memoria disponible
  de la máquina virtual. Revisar el margen antes de un entrenamiento completo
  por el [pico previo de 6,86 GiB](reports/worker-evaluation-memory-2026-09-27.md#L127).
  [Validación de la integración](map-assistant/evidence.md#integración-con-ha-02346-en-el-mac--30122026).
- [x] Conservar trabajo en `feature/local-llm` (`c20d3c6d`), sin worktree adicional
  y sin integrarlo en `inicial` ni en la imagen HA.
- [x] Definir [requisitos, diseño y plan](map-assistant/README.md) con Qwen
  original y documentar las [pruebas locales de capacidades](map-assistant/evidence.md).
- [x] T01–T02. Revisar la rama anterior y probar el [diálogo simulado en
  el mapa](map-assistant/prototype.md). Modelos y entorno de voz fuera de Git y HA.
- [ ] [T03–T04](map-assistant/tasks.md). Verificar por HTTPS la ubicación,
  el dictado y la lectura en teléfonos reales, en navegador y vista integrada.
- [ ] [T05–T09](map-assistant/tasks.md). Validar permisos por turno, el canal
  con el Mac, las aclaraciones de destino y la lectura de predicciones publicadas.
  El [MCP de lectura](map-assistant/mcp.md) y el mapa conservan sesiones separadas.
- [ ] Revisar y aceptar la imagen HA local antes de publicar las dos lecturas
  de meteorología y Predictor. Verificar después permisos, vigencia de la
  publicación y comparación con el Predictor desde el chat personal.

## P1 · Evidencia de utilidad de predicciones, pendiente científico

- [x] Estudios de umbrales y selección cerrados, con resultados conservados.
  [Selección e índice](agents/prediction-model-selection/resultados-2026-10-04.md#indice-utilidad-oportunidades)
  y [umbrales](agents/prediction-thresholds/resultados-2026-10-03.md).
- [x] El diseño posterior ya implementa evaluación actualizable A/B/C/D y comparación
  con Habitual, `I_k = 100 × (TP − k × FP) / P` (`P`: todos los favorables reales),
  K configurable (default 4), selección de especies y preparación reutilizable.
  El mapa usa la última preparación compatible; guardar ajustes no lanza trabajo.
  [Contrato vigente](mushrooms/prediction-map-specification-es.md).
- [ ] Revisar cantidad/frecuencia útil de consejos, mínimo de utilidad, soporte
  independiente, incertidumbre y estabilidad por campaña. K configurable no
  significa coste científico óptimo demostrado ni aceptación de cualquier ganador.
- [ ] Mantener la preferencia por precisión favorable con recomendaciones útiles:
  nueve aciertos/un error frente a 30/diez exige `k > 7/3` en aquel ejemplo;
  no impone 90% mínimo ni fija un K óptimo universal.
- [ ] Diseñar confirmación prospectiva sólo mediante nuevo encargo: predicciones
  fechadas antes de visitas, negativos explícitos y episodios independientes.
  No repetir estudios cerrados ni presentar datos ya usados como validación nueva.

La tabla histórica k=2/3/4 y el TODO original se conservan en el archivo del cierre.
No lanzar entrenamiento, precálculo, nuevas investigaciones ni agentes al leerlo.

## Aplazado · Disco del Mac (03/10)

Auditoría detenida por decisión del usuario; conservar lo pendiente sin retomarlo.

- [x] Auditar repo, datos de apps y temporales; primero en lectura y después
  únicamente las limpiezas autorizadas indicadas abajo.
  [Desglose y límites](reports/mac-disk-audit-2026-10-03.md).
- [x] Limpieza autorizada: 247 carpetas de pruebas y 61 archivos de sesiones
  archivadas retirados; aumento observado del espacio libre de unos 20,76 GB.
- [ ] Resolver fallo de `codex delete` de una sesión archivada restante (524 MB);
  archivo e índice conservados. Instaladores pendientes son actualizaciones
  preparadas, con DMG de Docker montados: no eliminados.
- [x] Explicar los 262 GB aparentes de WhatsApp: clones APFS verificados,
  2,443 GB contando cada flujo una vez, cerca de los 2,31 GB indicados por la app.
- [x] Conciliar Finder/contenedor: 305,36 GB usados de System+Data frente a
  ~329,08 GB del contenedor con auxiliares; no era diferencia GB/GiB.
  Disponible 179,82 GB ya incluye 14,5 GB purgables.
- [ ] **Pendiente aplazado:** atribuir ~35,8 GB restantes dentro de los 305,36 GB de
  Finder (~269,6 GB inventariados, orientativos). Downloads, Trash, Fotos,
  MobileSync y otros directorios bloqueados incluso fuera del sandbox. Resolver
  acceso macOS o pedir tamaños; no repetir barridos de clones ya comprobados.
- [ ] Decidir tratamiento de instaladores tras revalidar actualizaciones/montajes.
  No borrar contenido montado ni detener Docker/worker para limpiar sin acuerdo.
- [ ] Lightroom y auditorías antiguas sólo si se acuerdan por separado.
  Buildx se acotó durante la release del 07/11; no autoriza otra limpieza general.
  Fuentes, geografía operativa y volumen worker se conservan. No desinstalar
  WhatsApp ni equiparar tamaño aparente a espacio recuperable.

## UI · Círculos de setales (03/10)

- [x] Traducciones ES/CA/EN, edición por centro/radio y corrección de coordenadas
  GBIF de 16 decimales. Pruebas locales completas y confirmación del usuario.
  Publicado en **HA 0.2.331**, con los ajustes geográficos locales ya validados.
  [Release, alcance y comprobaciones](reports/release-ha-0.2.331-2026-10-03.md).
- [x] HA 0.2.331 instalada y funcionando, confirmado por el usuario.

## P2 · Geografía preparada y expansión territorial

- [x] **Retirada `-todelete` completada** (03/10), autorizada por el usuario:
  eliminadas sólo las dos carpetas antiguas del Mac. Espacio libre
  94,44 → 116,27 GB (**+21,83 GB**). Fuentes y geografía operativa intactas.
  Share/media de HA real sin `todelete`; ninguna eliminación remota.
  [Revisión, autorización y mediciones](reports/geography-todelete-review-2026-10-03.md).
- [x] **Organización local de geografía operativa y fuentes**: local/worker
  validados, código publicado en 0.2.331 e instalación real confirmada.
  [Plan, pasos e incidencias](mushrooms/geography-local-organization-plan-es.md).
- [ ] Recorridos funcionales generales restantes del usuario: asignación de
  observaciones, recuperación geográfica en setales e importación GBIF.
  Edición circular local y funcionamiento de HA 0.2.331 confirmados.
- [ ] Otros posibles archivos sobrantes de HA: la auditoría del 28/09 no encontró
  una gran copia retirable; históricos candidatos sumaban 4,02 MB. No borrar ni
  archivar sin revisión y acuerdo específicos.
  [Auditoría HA](reports/ha-geography-files-audit-2026-09-28.md).
- [ ] Medir disco y latencia por capa de `mushroom-map-GIS`: separar originales,
  duplicados, índices y rasters efectivamente consultados. El tamaño en disco no
  equivale al volumen leído por punto.
- [ ] Extender el patrón MVC50 preparado a España/Francia cuando corresponda:
  atributos mínimos, índices espaciales, deduplicación por contenido y paquetes
  incrementales. Para DEM, evaluar teselas/compresión/resolución conservando la
  precisión necesaria de altitud y pendiente. Sin borrar originales antes de
  auditar consumidores y demostrar equivalencia.
- [x] Unificar recuperación de microáreas y reconstrucción con las fuentes
  preparadas del mapa. Prioridad por punto antes de agregar muestras del polígono;
  dataset científico de referencias a archivos existentes, caché compartida.
  Validación dirigida en ambas imágenes y ciclo operativo local completado y
  auditado: 517 reconstrucciones, 792 ajustes y precálculo activo.
- [ ] Antes de retirar originales, adaptar/auditar el inventario de valores GIS
  para mantenimiento de mapeos; la migración operativa no autoriza borrarlos.

## Entregado y cerrado · HA 0.2.330 (28/09)

- [x] Coherencia territorial entre mapa, recuperación, microáreas y reconstrucción;
  ciclo local aceptado y release publicada. [Evidencia](reports/release-ha-0.2.330-preparation-2026-09-28.md).
- [x] Instalación en HA real confirmada por el usuario; incluye las mejoras de
  observaciones/GBIF de 0.2.326–0.2.329. No quedan instalaciones intermedias pendientes.
- [x] Registrar MVC50 y activar metadatos científicos en real: generación
  `local-mvc50-20260928`, 14 referencias; sin nuevas copias ni hashes de GIS
  durante la activación. Originales conservados.
- [x] Usuario confirma entrenamiento y precálculo reales terminados al cierre.
  No se ha reauditado este último ciclo ni se reutilizan sus cifras locales como reales.
- [x] Comprobar predicción para todas las especies, observada enmarcada;
  trazabilidad por ID, altitud, bocadillo, foto y Cómo llegar entregados.
- [x] Campins: dos puntos contrastados contra recuperación HA real; Qv3 queda
  no determinado y POa silíceo según mapping vigente. Usuario acepta conservarlo.
  No hay una corrección pendiente ni se añade clasificación Qv3 por vecinos.
- [x] Discusión de entrenamiento cerrada: conservar evaluación previa y ajuste
  final con filas elegibles; no implementar interruptor ni nuevo reparto.
- [ ] Prueba específica de ficha/enlace en móvil: no hay confirmación explícita
  de ese caso. Sólo retomar si el usuario lo necesita; no bloquea esta release.

## Completado · Memoria del worker, IDW y diagnóstico de curvas

- [x] Reconstruir el worker con reutilización de entradas V2–V6; 122 archivos
  en paridad y 25 pruebas correctas dentro de la imagen. Coordinadores e identidad
  conservados. [Alcance y medición](reports/worker-evaluation-memory-2026-09-27.md).
- [x] Ciclo del usuario verificado el 27/09: multiversión 10:04, 792/792 ajustes;
  precálculo 9:39, revisión 261 activa y SHA idéntico HA/worker. Sin OOM/reinicios,
  pico cgroup 6,86 GiB desde arranque; timeouts recuperados. No confundir esta
  medida con el −57 % del ensayo aislado de carga V6. Optimización general pendiente.
- [x] Reexaminar rovelló/Els Ports: ahora RF–V3/IFF 37. Curva plana explicada
  por entradas al corte y baja sensibilidad al horizonte (0/200 árboles cambian).
  No acredita que la reparación resuelva todas las asociaciones aprendidas.
  [Caso anterior](reports/rovello-els-ports-dry-prediction-2026-09-26.md).
- [x] Piloto local de calidad espacial de lluvia: no acredita mejora global.
  Mantener IDW operativo; ampliaciones sólo si se retoma expresamente.
  [Resultados y límites](../local-apps/rainfall-qc/README.md).

## Publicado · Modo histórico desde HA 0.2.320

- [x] Calendario y fecha común; modelos actuales, meteorología hasta D−1.
- [x] Permiso por usuario false por defecto, también admin.
- [x] Local/worker con fallback y progreso; lectura espacial y cobertura reutilizada.
- [x] Reconstrucción/paridad 220/125; smoke, navegador y medida real acotada.
- [x] Usuario activa permiso y confirma primera carga visual en HA local.
- [x] Fichas sin modal general y arreglo de coordenadas históricas ausentes.
- [x] Circuito HTTP/navegador real con 141 estaciones, worker/local, ficha y caché.
- [ ] Si se prioriza rendimiento remoto: desglosar 48,3 s de espera completa frente
  a 0,33 s del lector en la prueba; no atribuir toda la espera al cálculo de GeoJSON.
- [x] Usuario acepta el calendario y solicita publicar HA 0.2.320.
- [x] Candidata local 0.2.320 y worker 1.1.6 reconstruidos; paridad y smoke final OK.
- [x] Usuario lanza reconstrucción/base/multiversión; 792/792 ajustes, tres
  resultados verificados, lote nuevo instalado y limpieza completa auditados.
- [x] Precálculo local del usuario revisión 74 recibido/activo; identidad, SHA,
  recuentos y limpieza terminal verificados contra la generación nueva.
- [x] Publicación 0.2.320/latest, digest común y AMD64/ARM64 verificados.
- [x] Instalación antigua superada: HA 0.2.330 confirmada por el usuario.
- [ ] Confirmar el permiso histórico del usuario que vaya a probarlo en real;
  instalar una versión no acredita que se haya habilitado desde Usuarios.
  [Release y circuito completo](reports/release-ha-0.2.320-2026-09-22.md).
  [Evidencia y tiempos](reports/historical-map-local-2026-09-22.md).

## Verificación pendiente · Detalle de variables publicado desde HA 0.2.319

- [x] Corregir lista parcial de variables con detalle paginado, scroll y contador.
- [x] Reconstruir HA local y worker; comprobar paridad 217/117 y conservar destinos.
- [x] Usuario prueba local y confirma que funciona. Smoke 1.725 pruebas/52 skips OK.
- [x] Publicar 0.2.319/latest, mismo digest y amd64/arm64; push `dda52e8`.
  [Informe y excepción autorizada](reports/release-ha-0.2.319-2026-09-22.md).
- [x] Instalación confirmada por el usuario y versión 0.2.319 comprobada por SMB
  LAN en estado/registro de arranque. [Evidencia](reports/ha-0.2.319-smb-2026-09-22.md).
- [ ] Probar en la versión vigente de HA real el detalle completo en ambos
  ejecutores: no se persiste y SMB no basta; pendiente consulta viva del mapa.
  No reconstruir worker por rutina.
- [ ] Ante fallo, consultar logs/códigos y procedencia de datos. No repetir
  entrenamiento ni precálculo como diagnóstico.

## P1 · Memoria y tiempos en Raspberry Pi 4 (4 GB)

- [ ] **Revisar el minuto de inactividad de los lectores del mapa** (29/12/2026).
  Mantener de momento los 60 s de `LOCAL_READER_IDLE_SECONDS` en el coordinador.
  Medir en la RPi4 cuánto tarda la primera consulta local tras el cierre frente a
  otra con los lectores activos. Separar histórico meteorológico y predicción,
  incluir la selección explícita de Local con el worker ocupado y medir RAM disponible,
  zswap y frecuencia de reaperturas antes de ajustar el plazo. Objetivo del host
  en reposo ≤ 60 %. [Ensayo local y límites](reports/rpi4-lectores-2026-12-29.md).
- [x] **Reducir los avisos repetidos del worker en el laboratorio** (29/12/2026).
  El candidato 1.1.8 omite el sondeo durante la espera y agrupa avisos por
  coordinador. En una hora simulada de fallo continuo se pasó de 3.600 a 12
  avisos. [Pruebas, límites y mediciones](reports/rpi4-worker-y-memoria-2026-12-29.md).
- [x] Validar en laboratorio el reposo del mapa, la espera acotada del visor,
  la selección explícita de Local, la planificación en un hilo, la frecuencia
  de comprobación de ficheros y la concurrencia con el worker 1.1.9.
  [Circuito y mediciones](mushrooms/mushroom-worker-multicoordinator-design-es.md).
- [x] Verificar el ciclo operativo local autorizado el 29/12 con M1 Personal
  1.1.9. Revisión semanal 1008 activa, K=2 y K=4 preparados y ambos trabajos
  completados. [Resultados y fuentes](mushrooms/mushroom-worker-multicoordinator-design-es.md#ciclo-operativo-local-del-29122026).
- [x] Publicar [HA 0.2.345](reports/release-ha-0.2.345-2026-12-29.md) en GHCR
  tras la aceptación local y verificar ambos destinos del worker 1.1.9 del Mac.
- [x] Comprobar la instalación de 0.2.345, el regreso a 36 conexiones por
  minuto en reposo y una consulta en Olvan con Worker en 4,54 s.
- [x] Publicar [HA 0.2.346](reports/release-ha-0.2.346-2026-12-29.md) y
  actualizar el worker privado del Mac a 1.1.10. Con el coordinador nuevo
  se midieron 12 conexiones por minuto en reposo en el laboratorio.
- [x] Verificar en la Pi la instalación de 0.2.346, la primera consulta con
  Worker y la vuelta al reposo con la ficha abierta. Se pasó de 36 a 12
  conexiones por minuto en reposo. [Medición del mapa](reports/mapa-ha-0.2.346.md).
- [x] Verificar el [ciclo de las 23:50 del 29/12](reports/ciclo-ha-0.2.346.md)
  en HA real. Código 0, revisión 1008 activa y limpieza confirmada. Se
  registraron memoria y temperatura durante el ciclo y la recuperación
  al minuto y a los diez minutos.
- [ ] En HA real, contar los GET de estado del visor y probar el cálculo
  con Local elegido expresamente. La medición TCP del worker excluye el
  tráfico del navegador.
- [ ] Tras actualizar Core, volver a medir RAM, intercambio, latencia, presión de
  memoria y E/S antes del run y tras las entregas del worker. Aislar el coste de
  planificar histórico y áreas en HA y compararlo con la medición local.
  Contrastar las lecturas y recuperaciones de páginas de InfluxDB antes de
  cambiar su configuración. [Ensayo local](reports/rpi4-worker-y-memoria-2026-12-29.md).
- [ ] **Revisar con Carlos «Selección y comparación» en el mapa antes de cambiar
  su actualización automática** (29/12/2026). Abrir la ficha de una especie y
  explicar con un ejemplo qué aporta cada alternativa frente a Habitual, qué
  significa la coincidencia entre A/B/C/D y cómo K penaliza los falsos favorables.
  Con K=4 había 450 visitas comparables de 462 entre cinco especies.
  [Criterios del mapa](mushrooms/prediction-map-specification-es.md#comparación-común-de-habitual-y-abcd--acuerdo-06102026).
  - Al solicitar el precálculo se revisa el histórico. Puede encolarse un trabajo
    si cambia la revisión o falta una K. En la Pi hubo 10 precálculos y una
    comparación hasta las 20:10. La de las 18:36 se explica por el cambio de
    código de Rainmapper 0.2.343 a 0.2.344. En el Mac se conservó K=4 y se
    calculó K=2 porque un dispositivo la tenía guardada aun con la opción apagada.
  - Medir en la Pi la comprobación sin trabajo nuevo. En el Mac tardó 0,51 s
    con 30,45 MiB de lectura lógica y 4 KiB atribuidos al almacenamiento.
    Revisar `mushroom_competing_required_ks` y `request_mushroom_competing_history`
    en [web_server.py](../rainmapper-app/app/web_server.py#L13774) y contrastar
    los trabajos con `prediction-competing-control.json` y `mushroom_worker_jobs.json`.
  - **Valorar la actualización manual** con «Comprobar y actualizar» en Workers
    fuera del ciclo meteorológico. Antes de decidir, comprobar quién la usa,
    cómo se indica en el mapa la fecha del resultado y cuándo conviene renovarlo.
    Preservar la predicción habitual y el acceso a A/B/C/D.
- [ ] **Trabajo huérfano tras perder el worker** (27/09/2026, aplazado por el
  usuario): HA mantiene `running` y un contador creciente después de caducar
  la comunicación; caso confirmado con OOM del worker al 46 %. Mostrar pérdida
  de comunicación y hora del último progreso, distinguir desconexión transitoria
  de terminación confirmada y resolver el estado sin relanzamientos automáticos
  ni duplicar trabajos. Requiere cambio futuro de HA, separado de la corrección
  local de reutilización de entradas V2–V6.
- [ ] **Duración creciente del precálculo automático** (26/09/2026, aplazado):
  el usuario observa un aumento aproximado de 9 a 11 minutos en las últimas
  ejecuciones. Contrastar registros persistidos por fase (preparación, cálculo,
  transferencia, validación y activación), número de áreas/microáreas, modelos,
  cobertura meteorológica y tamaño del resultado. El crecimiento de setales es
  una hipótesis, no una causa confirmada. Comparar alcance y condiciones antes
  de concluir regresión; no lanzar precálculos ni entrenamientos para investigarlo
  sin autorización del usuario. Retomar más adelante, no durante el trabajo activo.
- [x] Identificar y reproducir acumulación de respuestas al validar precálculo.
- [x] Validación secuencial y recepción HTTP por bloques publicadas en 0.2.318,
  conservando límites/SHA/activación atómica. Mac: pico 825→304 MiB, 16,00→15,66 s
  sobre la misma copia. [Evidencia y límites](reports/ha-memory-precompute-2026-09-22.md).
- [x] Auditar circuito local del usuario: 792 ajustes correctos, revisión 73
  recibida/activa. Intento previo falló por huella obsoleta antes de calcular.
- [ ] Medir mejora en HA real con registros después de trabajos del usuario;
  separar proceso, contenedor, caché de archivos y fases. No está medida en RPi.
- [ ] Investigar consumo inicial/cachés y retención residual sin asumir fuga.
- [ ] Si persiste lentitud, comparar mismo alcance/datos/modelos y fases. Las
  comparaciones históricas disponibles no son un A/B que demuestre regresión.

## P1 · Fiabilidad y recomendaciones comprensibles

- [x] Comparación de cinco especies con modelos del lote real nuevo: Ou, Aereus,
  deliciosus, Edulis y Pinícola. [Auditoría](reports/model-selection-robustness-2026-09-21.md).
- [x] Descartar filtro global 130 errores evitados/156 aciertos perdidos.
- [x] Implementar/publicar política reversible legacy/shadow/prudent; dos familias
  fijas para Ou/Edulis/Pinícola cuando hay recomendación favorable e IFF ≥60.
  IFF intacto, reservas por datos ausentes y perfiles/IFF alternativos visibles.
- [x] Presentación compacta: conclusión coloreada bajo temporada y un único Detalle.
- [x] Revisar Querigut en snapshot real: 99 no respaldado por consenso general;
  exclusiones por lluvia/estado hídrico, imputación y límites de evidencia.
  [Informe](reports/querigut-predictor-2026-09-21.md).
- [ ] Medir el balance real de errores evitados/aciertos perdidos y cobertura de
  alternativas; no extrapolar la retrospectiva selectiva 39/10 al selector por área.
- [ ] Confirmar modo de HA real antes de interpretar avisos. El último estado local
  documentado era shadow; revalidarlo si se utiliza.
  No activar ni ampliar a deliciosus/aereus sin decisión explícita.
- [ ] Incorporar sólo GBIF revisado/aprobado por el usuario antes de nueva evaluación.
- [ ] Auditar tres falsos positivos del 18/09 (Vallcebre ×2, Bellver/Riu), recuperando
  fecha/esfuerzo y modelo/generación. [Puntos](mushrooms/SMI/adoption-2026-09-20/field-feedback.md).
  No atribuir al SMI ni convertir visitas incompletas en negativos automáticos.
- [ ] Antes de reactivar suspendidos, revisar trazas de lluvia, independencia
  por observación, calibración y respuesta temporal. Conservar las siete reglas.
- [ ] Mantener SMI regulado + PM + una capa e IDW; simple sólo visual. Nuevas
  cantidades absolutas o retirada de la curva simple requieren tarea expresa.

## P2 · Operación y recursos, al retomar ese bloque

- [ ] Indicador ocupado: acordar semántica de carriles/coordinadores; usuario
  apunta a background por coordinador. No modificar planificación como arreglo UI.
- [ ] CLI por asociación y otras optimizaciones de transporte/hash/escritura;
  recepción de precálculo por bloques ya está hecha, no repetir ese diseño.
- [ ] Catálogo compacto de calidad específico del mapa si el crecimiento lo
  justifica. El fallo quality_read_limit ya se corrigió sin elevar los 64 MiB.
- [ ] Paridad meteorológica: Data y PublicData son capas diferentes. Comprobar
  generación del GeoJSON y fuente de histórico antes de culpar a IDW/predicción.
- [x] Caché Buildx acotada por el script de release 0.2.341 a 8 GiB; informó
  4,753 GB liberados. No borra versiones GHCR remotas ni resuelve la auditoría
  general de disco aplazada. [Recibo](reports/release-ha-0.2.341-2026-11-07.md).
- [ ] Validación geográfica independiente/AMD64 antes de retirar originales.
- [ ] Si se retoman Barcelona/Erinya, revalidar ubicación y estado antes de actuar.
  El [informe de septiembre](reports/weather-coordinate-conflict-2026-09-13.json)
  es histórico: su permiso de traslado automático dentro de España quedó
  reemplazado por la protección común de 1 km de 0.2.341.
- [ ] Runner externo/AWS/servidor doméstico y Python 3.14 quedan como futuros.
- [x] Releases anteriores GIS/DEM/SMI/suspensiones y visores WU/GBIF separados:
  historial en archivo, no quedan instalaciones antiguas como tareas actuales.

## Pendientes del usuario y aplazamientos explícitos

- [ ] **Setales:** auditar observaciones que no encajen en el área/microárea
  asignada, como siguiente bloque independiente de la importación GBIF.
- [ ] **Nombres GBIF:** resolver municipio/topónimo más cercano con una fuente
  verificada; el nombre actual derivado del snapshot no acredita proximidad.
  Conservar IDs estables y permitir editar nombres sin perder asociaciones.
- [ ] **WU · backfill:** impedir offsets mensuales futuros antes de lanzar el
  trabajo; revalidar el caso y evidencia en `tmp/backfill-future-20260924/`.
  No repetir descargas ni alterar el CSV para investigar este pendiente.

- [ ] **GBIF · previsualización de setales** (aplazado por el usuario, 25/09/2026):
  sustituir el esquema de contornos del plan de importación por un mapa con fondo
  cartográfico, leyenda de áreas/microáreas, zoom y selección de cada zona.
  Debe permitir distinguir los límites y examinar zonas alejadas entre sí sin que
  queden reducidas a puntos al encuadrar todo el lote. Mantener la interfaz actual
  hasta retomar expresamente esta mejora.
- [ ] **GBIF:** revisión manual Pendiente/Dudosa/Aceptada/Rechazada; esperar lote
  aprobado antes de importar, entrenar o generar setales. Conservar revisión
  del navegador/JSON y fotografías. [Guía](../local-apps/gbif/docs/guide.md).
- [ ] **WU:** revisar calidad y aprobar candidatas antes de altas/backfill.
  143 nuevas/12 priorizadas fueron recuentos históricos, no estado actual;
  consultar `local-apps/wunderground/data/research.sqlite3`. [Uso](station-research-es.md).
- [ ] **GIS aplazado:** 343 pendientes de la tanda de 488 (331 sin investigación
  específica suficiente, 12 con limitación documentada, no irresolubles).
  Revalidar cola/hashes/fuentes al retomar; 567 aceptados previos no son revisión
  nueva. Conservar `tmp/soil-review-after-0.2.307/`.
  [Método](mushrooms/gis-soil-review-method-es.md), [informe](gis-review-2026-09-16.md).
- [ ] Consumo efectivo de mappings subidos en HA real/worker: paridad almacenada
  histórica no basta; comprobar sin regenerar modelos ni copiar por rutina.

## Producto y ciencia conservados — no ejecutar automáticamente

- [ ] Arbolado vecino: criterio/radio/distancia/procedencia; el vecino pH no lo sustituye.
- [ ] Vinosus y otras fichas: evidencia específica, sin restaurar rangos ni vetos globales.
- [ ] Regresión Safari/iPhone de gestos, estilos y modos; buscador ya aceptado,
  no equivale a validar toda la UI. No exponer administración local a Wi-Fi.
- [ ] GEODE/MFE nacional, esquemas regionales e índices; Francia ecología/geología
  y normalización forestal. DEM/SoilGrids no acreditan cobertura ecológica.
- [ ] Integración geográfica general SoilGrids por áreas, deltas y recursos,
  diferenciada del cálculo hídrico por microárea ya implementado. Separar cambios
  de presentación, almacenamiento y variables; preservar contratos/anotaciones.
- [ ] Revisar rangos provisionales con evidencia: no generalizar aereus a pH 7,5
  ni derivar pH desde litología. Verificar lectores si se amplían grupos de reglas.
- [ ] Superficie coloreada por zona visible: ampliación separada, no calcular
  todos los puntos del territorio por inferencia de la consulta puntual.
- [ ] Aplicabilidad multiespecie (Rovelló/Els Ports/07-09), sin tolerancia global;
  distinguir modelo ausente de modelo vetado.
- [ ] Catálogo de especies por área y evaluador hold-out persistido para Historial;
  distinguir entrenamiento pendiente, precálculo pendiente y corrupción.
- [ ] Auditar Llanega negra/Marçot/Múrgola negra cuando hold-outs tengan ambas clases.
- [ ] Microáreas francesas y Meteo-France frente a WU: bloque separado.
