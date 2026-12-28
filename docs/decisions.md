# Decisions

## 2026-12-28 — [VIGENTE][MAPA] Asistente local por voz y texto

El usuario quiere consultar Rainmapper desde el mapa de lluvias. Se abandona
el entrenamiento de Qwen para este asistente. Los pilotos se conservan como
evidencia. La selección y el entrenamiento de modelos científicos siguen su
circuito habitual. La propuesta de narrador del worker tiene otro alcance.

El Mac interpreta la petición con Qwen4 original. Rainmapper conserva el
contexto, valida cada cambio y resuelve lugares, permisos y predicciones ya
preparadas. La [batería de campo](map-assistant/evidence.md) dio 87/100
turnos correctos al admitir Markdown, pero solo 5/100 respetaron el formato
estricto. Las seis aclaraciones de una palabra con pregunta previa acertaron.
Probar un esquema cerrado y validar la salida antes de aplicar acciones.

El [primer hito](map-assistant/tasks.md) incluye Android, teclado, micrófono,
posición voluntaria y lectura en voz alta. El servidor evaluado anuncia texto.
Tratar transcripción y síntesis por separado. La visión se probó con proyector
en un proceso aislado y queda pendiente de justificar su coste y uso en campo.
Revisar el [diseño](map-assistant/design.md) con mediciones de privacidad,
calidad, tiempo y recursos en dispositivos reales y HA local. Se mantiene la
separación de la rama experimental.

## 2026-12-09 — [VIGENTE][WORKER] Retención histórica y presupuesto medido

El usuario acepta corregir la retención y permite ampliar los 64 MiB cuando sea
necesario. Se elige retener dos historias privadas como máximo: última completada
y preparación actual; al terminar, las dos últimas completadas. Se conserva el
avance anotado al reanudar la misma revisión. Los modelos compartidos sólo se
retiran cuando no pertenecen a ninguna historia conservada; no se toca evidencia
publicada en HA ni se borran las bases completas.

El presupuesto de modelos comprimidos pasa a **128 MiB**, configurable a 64.
Está **incluido** en el techo de **256 MiB de `units.sqlite`**. La base separada
`comparison.sqlite` mantiene 96 MiB: hasta 352 MiB entre los dos archivos
principales por coordinador, sin contar diarios y otros datos. No es RAM reservada
ni el límite de todo el volumen. Se mantienen los límites individuales y el error
ante desbordamiento, ahora con motivo y tamaños; no hay expansión cartesiana.

Medición: la última historia usa 1.617 ajustes / 46,7075 MiB frente a 2.083 /
63,9444 MiB acumulados. Dos conjuntos disjuntos de tamaño similar necesitarían
93,415 MiB; esta estimación justifica margen de transición, no garantiza el próximo
trabajo. Aumentar sin retención sólo aplaza el fallo; 256 MiB de modelos no se
justifican. Revisar el diseño por bloques si el conjunto imprescindible supera
el presupuesto, conservando los límites de HA y la equivalencia científica.

Actualización autorizada e instalada en el worker 1.1.7 el 09/12: paridad de código,
smoke y pruebas dirigidas dentro de la imagen OK. Se conservan destinos y
credenciales; HA no requiere actualización. El usuario lanzó selección/comparación:
terminó correctamente, HA `ready`, dos historias y 1.866 modelos / 57,1160 MiB.
Codex no lanzó trabajos operativos. El check del
coordinador real pasa; el adicional local rechaza su credencial conservada.
[Contrato de diseño](mushrooms/mushroom-v0-external-worker-design-es.md#85-caché-de-selección-histórica--09122026),
[mediciones, opciones y pruebas](reports/history-fit-cache-review-2026-12-09.md).

## 2026-11-07 — [VIGENTE][CONTINUIDAD] Cierre meteorológico y evidencia por entorno

Arranque sólo con `codex-start-here.md` y `active-context.md`; TODO opcional.
Sustituir el contexto acumulado por estado operativo, límites y siguientes pasos;
[archivo del contexto y TODO anteriores](reports/session-context-before-close-2026-11-07.md).
HA 0.2.341 está instalada y funciona **según confirmación del usuario**; no hubo
inspección remota independiente ni log completo de ese runner real. Las medidas
locales no acreditan tiempos/actualidad de cada fuente en HA real. No reabrir
instalaciones antiguas ni repetir pruebas/operaciones por cerrar documentación.
[Recibo de release](reports/release-ha-0.2.341-2026-11-07.md).

## 2026-11-07 — [VIGENTE][REPOSITORIO] Una raíz en inicial; LLM separado

La raíz habitual contiene `inicial`, upstream `origin/inicial`. `origin` es el
remoto y la antigua `main` no es la rama de publicación. El trabajo LLM/MCP se
conserva en `feature/local-llm`, sin integrar en la principal; un único checkout,
sin worktrees permanentes adicionales. Nuevas ramas para tareas largas cuando
se acuerden; reconciliar la base del LLM al retomarlo, no fusionarlo para obtener
correcciones meteorológicas ya presentes en `inicial`.

El usuario autorizó versionar **ambos** snapshots de observaciones, sin fusionar:
`mushroom-data/mushroom_observations.json` y `mushroom_observations.json`.
Reemplaza las instrucciones antiguas de este relevo que los excluían del commit.
No autoriza publicar credenciales/modelos ni usar esos snapshots como defaults
HA. Se preservan datos/runtime ignorados. [Detalle y huellas](repository-branches.md).

## 2026-11-07 — [VIGENTE][AEMET] Metadata sin lluvia e inventario sólo para ausencias

No descartar una observación con estación/fecha válidas por carecer de lluvia:
conservar coordenadas y otros sensores; ausencia no equivale a cero ni debe
borrar mediciones ya conocidas. Para estaciones sin ubicación, usar el inventario
**oficial OpenData**, en una consulta conjunta acotada y con la protección común.
Persistir el resultado en el catálogo normal; no repetir la completación si ya
existe una posición válida ni degradarla a coordenadas de menor precisión.
Las ubicaciones aún sin resolver se reintentan en el siguiente runner.

La altitud puede venir de AEMET; Google mantiene su enriquecimiento habitual
cuando faltan metadatos. No confundir completar fichas con dar altas físicas ni
con el número de llamadas Google. Pruebas reales pagadas sólo de pocas estaciones,
con segunda pasada que compruebe reutilización; nunca cientos de consultas como
prueba de una conversión de tipos. La validación debe recorrer agregación,
catálogo persistido, captura y archivo, conservando precisión y mediciones.
[Contrato AEMET](../rainmapper-app/DOCS.md#estaciones-sin-precipitación-y-catálogo-de-ubicaciones)
y [pruebas](reports/weather-coordinates-local-2026-11-04.md).

## 2026-10-29 — [VIGENTE][AEMET] Diario oficial sobre provisional en cada runner

Los días recientes se fabrican con horarias mientras faltan diarios publicados.
Cada runner refresca por API OpenData los últimos 30 días, también los que ya
parecen completos; los campos oficiales disponibles prevalecen, incluidas
correcciones a la baja, y se incorporan al histórico particionado. No limitar
este refresco a huecos incompletos: es distinto del backfill histórico fuera de
ventana. Se descarta scraping AEMET y una espera artificial de seis horas.
[Contrato y límites](../rainmapper-app/DOCS.md#provisionales-horarios-y-diarios-oficiales).

## 2026-10-29 — [VIGENTE][WUNDERGROUND] Clave en memoria y respaldo por estación

Descubrir la clave pública desde páginas de estaciones una vez por runner,
probando otras si la primera no aporta clave; compartirla en memoria sin
persistirla en `config.yaml`. Un fallo de observaciones usa respaldo HTML para
esa estación; la siguiente vuelve a intentar la API. Conservar reintentos
`gzip`, `identity`, `deflate` y selección de la respuesta más reciente.
Un `OK` global no garantiza actualidad en todas las estaciones. Los resultados
antiguos/HTTP 204 comprobados el 07/11 son evidencia de esa muestra, no diagnóstico
de una incidencia global del proveedor ni motivo para rehacer el scraper.
[Contrato](../rainmapper-app/DOCS.md#clave-dinamica-y-respaldo-html) y
[consulta directa](reports/wunderground-api-check-2026-11-07.md).

## 2026-11-07 — [VIGENTE][OPERACIÓN] Paridad de configuración sin elevar concurrencia

El usuario confirmó `max_threads: 1` en HA real; local se ajustó a 1 para reproducir
ese runner. El default de nuevas instalaciones sigue en 3: no cambiarlo en este
cierre ni tomar una recomendación histórica como prueba de configuración efectiva.
La prueba operativa comparable requiere misma imagen/código y revisar opciones.
La RPi4 tiene recursos compartidos; normalizar y reutilizar antes de aumentar
hilos, límites o llamadas externas. El usuario lanza los trabajos operativos.

## 2026-11-07 — [VIGENTE][PREDICCIÓN] Conservar los acuerdos posteriores a la propuesta del 04/10

La fórmula `I_k = 100 × (TP − k × FP) / P`, con todos los favorables reales en
`P`, ya forma parte de la selección/comparación implementada. K configurable,
default 4, no acredita un coste óptimo universal. La referencia del mapa usa
la última preparación compatible; el IFF sigue la fecha/meteorología consultadas.
Las especies son configurables y guardar preferencias no dispara cálculos.
Es una consolidación documental de los acuerdos 05–11/10, no un cambio científico
ni una autorización para nuevos trabajos. Siguen abiertos soporte independiente,
mínimos de utilidad y frecuencia útil; preservar las reglas y resultados de
los estudios cerrados. [Especificación vigente](mushrooms/prediction-map-specification-es.md).

## 2026-10-06 — [VIGENTE][PREDICCIÓN] Comparar Habitual y A/B/C/D en visitas comunes

**Aclaración posterior expresa:** selección y comparación deben prepararse en
el mismo trabajo histórico, compartiendo los datos/ajustes. El mapa sólo consume
los resultados; queda retirado el disparo al consultar un punto con K pendiente.
El runner mantiene la actualización por cambios de entradas y el botón de
Workers es la vía explícita, también para preparar una K personal nueva desde
probabilidades guardadas. Guardar ajustes tampoco inicia trabajo histórico.

Usuario aprueba añadir una evaluación histórica común detrás de Competing
selection, incluyendo expresamente Habitual y su Iₖ. Se conservan A 12 meses,
B 24 semanal, C 24 diario y D todo el histórico, ordenadas por mayor Iₖ; Habitual
mantiene su regla nativa y el IFF principal. El Iₖ de selección de cada ventana
queda separado del Iₖ de comparación de las cinco reglas sobre las mismas visitas.
Cada visita pesa uno, sus horizontes 1/7; se reproducen semanas completas con
evidencia anterior, exclusión de episodio y separación temporal. Se destaca en
verde el máximo común, incluidos empates, sin atribuir superioridad demostrada.

El worker prepara semanas históricas privadas reutilizables; cambiar sólo K
repite elecciones y contadores, sin ajustar modelos. HA recibe el resumen acotado.
Comparación retrospectiva con contexto de áreas y familias/política actuales,
no reproducción exacta de instalaciones históricas ni validación del punto pulsado.
No se fija todavía un mínimo de utilidad/evidencia ni se amplía a otras especies.
Proceso, límites y validación en la [especificación](mushrooms/prediction-map-specification-es.md).
No autoriza release ni lanzamiento desde Codex de trabajos operativos.

## 2026-10-05 — [VIGENTE][PREDICCIÓN] Evaluación histórica actualizable en worker

Usuario aprueba documentar e implementar un trabajo propio en Workers y trabajos
para actualizar la selección A/B/C/D con observaciones nuevas/corregidas. El
precálculo comprueba revisiones y solicita actualización sólo si cambian las
entradas pertinentes, sin bloquearse ni duplicar tareas. Cambiar K sólo ordena
estadísticas; gana el mayor I_k. Default desactivado/K=4 y override por dispositivo.
No basta con congelar el estudio D ni con resumir sólo el hold-out instalado.
La validación histórica debe excluir los casos del ajuste que los evalúa y
conservar procedencia y compatibilidad con las familias candidatas. Reutilizar
lo compatible y preparar sólo lo invalidado; no promover ajustes de validación.
La duración del nuevo trabajo todavía no se ha medido. Usuario aprueba ventanas
móviles incluyendo el año actual: A 12 meses, B/C 24 meses y D todo el histórico
anterior a la consulta (B semanal, C diario). D se confirma expresamente. Estas
ventanas difieren de los años naturales completos del estudio. Alcance, límites
y aceptación local: [especificación](mushrooms/prediction-map-specification-es.md).
No se autoriza release, cambio de coordinador ni repetición del estudio cerrado.

## 2026-10-04 — [REEMPLAZADA][CONTINUIDAD] Estudios cerrados y revisión de utilidad aplazada

Relevo operativo sustituido por el cierre 07/11/2026; la conservación de estudios
y la distinción entre evidencia local y real siguen vigentes. Texto histórico:

Arrancar sólo con `codex-start-here.md` y `active-context.md`; `todo.md` opcional.
El usuario pidió guardar la discusión de utilidad para revisarla después y cerrar
la sesión. Conservar lo completado y las propuestas pendientes, sin lanzar otro
agente ni repetir investigaciones por leer TODO. El contexto anterior se archiva
en [el snapshot 04/10](reports/session-context-before-close-2026-10-04.md).

El estado operativo sigue siendo la última confirmación del usuario: HA 0.2.331
instalada y funcionando. Este cierre no realiza una comprobación viva de HA,
worker ni montajes. No autoriza entrenamiento, precálculo, release, limpieza,
SSH, cambios de coordinador ni commit/push. Progreso breve aproximadamente cada
minuto y revalidación proporcional a la siguiente tarea expresamente elegida.
El mapa general y la arquitectura no cambiaron durante este cierre documental.

## 2026-10-04 — [VIGENTE][INVESTIGACIÓN] Separar experimentos, operación y confirmación

Las investigaciones autorizadas de umbrales y selección están completadas.
La carpeta inicial `docs/agents/prediction/` se renombró a
`docs/agents/prediction-thresholds/`; la segunda es
`docs/agents/prediction-model-selection/`. Cada una conserva método, reglas,
estado y ejemplo de lanzamiento. Reabrir o lanzar otra investigación exige otro
encargo; los lanzadores son ejemplos, no órdenes activas de continuidad.

En selección, A usa ranking Y−1, B añade Y−2 y C usa el catálogo B con selección
diaria, conservando los modelos finales. Las letras del estudio de umbrales
representan otro contraste. Los 116 casos externos y sus 812 emisiones por
variante no son 812 visitas independientes: cada observación pesa uno en total
entre siete horizontes. Los 68 casos objetivo anteriores a 2024 se utilizaron
para desarrollo; no se omitieron del trabajo.

Se conserva la decisión del 27/09: evaluación previa y ajuste operativo final
con todas las filas elegibles. El antiguo 30% no es una reserva independiente
frente a ese ajuste. Los repartos experimentales excluyen sus casos externos del
ajuste correspondiente, pero reutilizar los años que orientaron las hipótesis
no los convierte en una confirmación independiente intacta. No cambiar el
entrenamiento instalado ni usar sus propias filas como examen final.

Aclaraciones expresas del usuario: GBIF `normal` cuenta como favorable igual que
cualquier otro `normal`, sin excluir ni penalizar por origen. El entrenamiento
real del 28/09 explica el desfase respecto a las últimas observaciones descargadas;
no lanzar trabajos para «corregir» esas fechas. Conservar originales y datos privados.

Los cierres registran 11 pruebas en el primer estudio y 35 en el segundo, además
de tres catálogos reproducidos, 812 controles y 19.514 comparaciones B/C. Son
evidencias históricas, no pruebas operativas repetidas en este cierre. El límite
de 120 minutos era un techo, no una estimación de tiempo restante; el usuario
autorizó 8 GiB por proceso, sin ampliar por ello otros límites ni HA real.
Fuentes: [informe de umbrales](agents/prediction-thresholds/resultados-2026-10-03.md),
[informe de selección](agents/prediction-model-selection/resultados-2026-10-04.md)
y sus `closure.json` privados. Ediciones explicativas posteriores tienen
enmiendas separadas; no reescribir sellos originales ni resultados para acomodarlas.

## 2026-10-04 — [VIGENTE][PREDICCIÓN] Priorizar precisión favorable con utilidad suficiente

El usuario prefiere 10 recomendaciones favorables con nueve aciertos a 40 con
30, siempre que se emita una cantidad razonable de consejos. No convertir este
ejemplo en una precisión mínima obligatoria del 90% ni en un coste exacto.
Penalizar más los falsos favorables no equivale a aceptar abstenerse siempre.

En informes, mostrar cantidades y denominadores junto al porcentaje. Distinguir
precisión `TP/(TP+FP)`, detección `TP/P`, frecuencia favorable `(TP+FP)/N` y
cobertura total de consejos favorables o desfavorables. `P` son favorables
reales y `N` todos los casos; los recuentos decimales provienen del promedio
entre horizontes. La abstención no se presenta como un acierto desfavorable.

El filtro original de nominación lo fijó el agente; no era la relación de costes
acordada con el usuario. Conservar ese criterio cerrado y reconocer sus límites:
que B/C no lo superen no demuestra que A sea óptima. Caesarea B mejora precisión
con pocos errores; C recupera más oportunidades. Son señales exploratorias,
no una promoción operativa ni una confirmación suficiente para sustituir modelos.
La coherencia entre selección semanal y veto posterior merece una hipótesis
separada si se autoriza, sin añadir retrospectivamente otra variante al estudio.

## 2026-10-04 — [REEMPLAZADA][UTILIDAD] Índice por oportunidades y costes pendientes de acuerdo

La propuesta pasó a implementación en los acuerdos posteriores del 05–11/10:
fórmula adoptada y K configurable con default 4. No siguen pendientes de diseñar.
Los límites científicos, mínimo de utilidad y soporte independiente permanecen
abiertos. Se conserva la propuesta original para no perder sus alternativas:

Propuesta para discutir: `I_k = 100 × (TP − k × FP) / P`, con `P` = todos los
favorables reales, incluidos los no detectados. Son puntos por cada 100
oportunidades, no porcentajes de acierto; k=2/3/4 son ejemplos, ninguno aprobado.
La tabla original está en el [TODO archivado](reports/session-context-before-close-2026-11-07.md#snapshot-de-todomd) y la derivación y límites en
[el informe](agents/prediction-model-selection/resultados-2026-10-04.md#indice-utilidad-oportunidades).

Máximo 100 al detectar todos los positivos sin falsos favorables; el índice no
distingue aciertos desfavorables de abstenciones en negativos. Abstenerse siempre
da 0 cuando `P > 0`; `P = 0` es NE. Puede bajar de −100. Para saldo positivo,
con consejos favorables, precisión mayor que `k/(1+k)`: 2/3, 75% u 80% para
k=2, 3 o 4. Son consecuencias matemáticas, no umbrales operativos aceptados.

Sobre los mismos casos, la preferencia del usuario exige `9 − k > 30 − 10k`,
es decir, `k > 7/3`. k=2 la invierte; k=3/4 la respetan, sin determinar el peso
definitivo. El índice pondera oportunidades y errores, pero no garantiza cantidad
absoluta suficiente ni evidencia independiente: un acierto sobre una oportunidad
puede dar 100 sin demostrar fiabilidad.

Quedan pendientes fórmula definitiva, coste, mínimo `I_k`, cantidad/frecuencia
útil, soporte de observaciones/episodios, incertidumbre y estabilidad por campaña.
No escoger el coste para hacer ganar una alternativa ni presentar esta propuesta
posterior al análisis como regla predeclarada. No se calcularon intervalos para
este nuevo índice. Fijar requisitos antes de otra evaluación y prever confirmación
con predicciones fechadas antes de visitas registradas independientemente del consejo.

## 2026-10-04 — [REEMPLAZADA][UTILIDAD] Denominador inicial de todos los casos

La primera propuesta de conversación era `100 × (TP − k × FP) / N`, beneficio
por caso evaluado. Se sustituyó en la discusión por dividir entre favorables
reales `P`, para distinguir pocas recomendaciones cuando había pocas oportunidades
de pocas recomendaciones cuando había muchas. Ninguna fórmula se implementó.
Dividir entre los consejos favorables `TP+FP` se descartó para este objetivo:
sería una transformación de la precisión que perdería la detección de oportunidades.
El ejemplo de mínimo 5 con el denominador anterior no queda aprobado ni trasladado
a la nueva escala. Cambiar N por P no reordena A/B/C dentro de la misma especie.

## 2026-10-04 — [VIGENTE][DISCO] Auditoría detenida, sin conciliación nueva

El usuario decidió dejar la auditoría después de recuperar espacio. No retomar
los ~35,8 GB pendientes, barrer temporales ni repetir WhatsApp/geografía/release
por iniciativa propia. Había preferido medir desde Terminal con permiso macOS
y comunicó 2,6 GB para Fotos; es un dato del usuario, no una medición nueva ni
una conciliación física del resto. No restarlo sin comprobar ámbitos y solapamientos.
Se conserva la autorización previa y el error de retirada de la sesión Codex
pendiente, pero las limpiezas quedan aplazadas. Fuentes, originales, archivos
privados, instaladores y montajes se conservan. [Pendientes](todo.md).

## 2026-10-03 — [REEMPLAZADA][CONTINUIDAD] Cierre compacto y auditoría de disco como tarea abierta

Sustituida por el cierre del 04/10: se mantienen las reglas de lectura y protección,
pero el disco ya no es la tarea activa. La siguiente revisión está guardada en TODO.

Arrancar sólo con `codex-start-here.md` y `active-context.md`; TODO opcional.
Contexto sustituido archivado, sin eliminar decisiones científicas. HA 0.2.331
instalada/funcionando según usuario; release, pruebas locales y publicación ya
cerradas. Una auditoría de disco o este cierre no autoriza procesos operativos,
releases ni cambios del coordinador. Informar brevemente aproximadamente cada
minuto y limitar lecturas/revalidación a la siguiente tarea. Un snapshot no
acredita que un servicio siga libre ni que un permiso/instalador siga igual.

## 2026-10-03 — [VIGENTE][GIS] Operativa completa, fuentes conservadas y antiguos retirados

Definición expresa del usuario: operativa es todo lo necesario para funcionar,
incluidos originales todavía consultados. Raíces: `docker-media/rainmapper/geography`
local, `/media/rainmapper/geography` real y `geography/` del volumen worker.
`geography-sources/` separa originales/descargas, expansión y preparaciones/ensayos;
no es fallback operativo. El worker mantiene su persistencia y caché por contenido.

Tras validación local/worker, aceptación de 0.2.331 y revisión final, el usuario
autoriza retirar las dos raíces Mac `mushroom-GIS-todelete` y
`mushroom-map-GIS-todelete`. Retirada realizada: 5.891 archivos con destino
conservado, +21,83 GB libres observados. No recrear antiguos, borrar fuentes ni
retirar originales operativos por extensión o tamaño. HA real ya usa la raíz
correcta; no se hizo migración ni borrado remoto. El alcance autorizado no cubre
otras limpiezas. [Plan](mushrooms/geography-local-organization-plan-es.md),
[retirada y evidencia](reports/geography-todelete-review-2026-10-03.md).

## 2026-10-03 — [VIGENTE][UI] Los círculos se editan por centro/radio y conservan geometría

HA 0.2.331 incluye controles ES/CA/EN según idioma del dispositivo; círculos
reconocidos TerraDraw y WGS84/AEQD GBIF se editan por centro/radio, sin presentar
miles de vértices como único modo. Se conserva GeoJSON y precisión original al
abrir/descartar/no modificar; polígonos alterados no se fuerzan a círculo.
Se admite precisión GBIF de 16 decimales, causa del rechazo de Riudarenes.
Aceptación local expresa y publicación cerradas. No migración masiva de geometrías.
[Validación y release](reports/release-ha-0.2.331-2026-10-03.md).

## 2026-10-03 — [VIGENTE][DISCO] Autorización concreta de limpieza, no borrado general

Usuario no necesita las conversaciones archivadas de Codex y acepta su pérdida.
Usar CLI nativa para entradas registradas; retirar huérfanos sólo verificando
que no están indexados. Se retiraron 61/62 archivos y 247 directorios temporales
de pruebas de navegador comprobados inactivos. Pérdida aceptada de transcripciones,
perfiles, capturas y logs de esas pruebas; no tocar sesiones activas ni datos
privados Rainmapper. No editar SQLite a mano ni ejecutar VACUUM por inferencia.
El incremento observado del libre para ambas limpiezas fue 20,76 GB; incluye ya
los 0,60 GB de navegador y puede estar afectado por actividad concurrente.

Queda autorizada la retirada de una sesión archivada de 524 MB, pero la CLI falla;
se conserva archivo e índice hasta resolverlo. Los instaladores no se retiraron:
eran versiones posteriores preparadas y DMG de Docker montados. Revalidar uso y
resolver actualización antes de concretar retirada. No se autoriza parar Docker,
worker o HA por limpiar. Lightroom, fuentes, auditorías, Buildx y WhatsApp no
forman parte de estos borrados. La posibilidad de desinstalar WhatsApp planteada
por el usuario no es una orden ejecutada ni una autorización general para sus datos.
[Alcance, recibos y límites](reports/mac-disk-audit-2026-10-03.md).

Actualización 04/10: el usuario detuvo la auditoría. Esta autorización delimitada
se conserva, pero no habilita retomar limpiezas durante la revisión de predicciones.

## 2026-10-03 — [VIGENTE][DISCO] Conciliar ámbito, clones e intervalos antes de sumar

Hardlinks se cuentan una vez por inodo; clones APFS requieren metadatos de flujo
compartido. `du` por carpeta no acredita espacio exclusivo ni ahorro al borrar.
WhatsApp: 263,08 GB sumados, 2,443 GB contando cada clone-id una vez; aplicación
2,31 GB. Chrome: 42,87 → 5,274 GB por el mismo criterio. No son hardlinks y no
se promete recuperación igual al tamaño deduplicado: puede haber compartición
externa. No se leyeron conversaciones ni contenidos multimedia.

Finder 305,36 GB usados corresponde a System+Data (~305,37 GB); contenedor APFS
completo ~329,08 GB añade volúmenes auxiliares/metadatos. Sus 179,82 GB disponibles
incluyen 14,5 GB purgables (~165,3 GB libres físicos). No sumar purgables otra vez.
Docker.raw ya contiene volumen worker, imágenes y Buildx; no sumarlos además.
Para comparar partidas usar el mismo ámbito, unidades e instante y declarar
accesos denegados. La API usada y sus definiciones Apple están en el informe.

## 2026-10-03 — [REEMPLAZADA][DISCO] Interpretaciones iniciales de tamaños

Descartada la hipótesis GB/GiB para los 305 frente a 329: la captura contiene
bytes explícitos y `diskutil` confirma ámbitos distintos. Descartado interpretar
los ~262 GB de WhatsApp como vídeos físicos exclusivos. La tabla inicial de
221,6 GB era parcial e incluía volúmenes auxiliares; no permite deducir por sí
sola el espacio no atribuido frente a Finder. Prevalece el balance corregido del
informe, no las cifras iniciales archivadas.

## 2026-10-03 — [DUDA][DISCO] Atribución física pendiente y error de borrado Codex

Dentro del ámbito Finder, ~269,6 GB atribuidos y ~35,8 GB pendientes son una
aproximación, no conciliación física exacta: faltan carpetas protegidas, hay
redondeos y posibles clones entre categorías. El acceso elevado también falla
para Downloads, Trash, Fotos, MobileSync y otros directorios protegidos. No se
conoce su tamaño ni se les atribuye automáticamente el resto. Resolver acceso
macOS o recibir tamaños del usuario antes de cerrar; no eludir privacidad.

Actualización 04/10: el usuario comunicó 2,6 GB para Fotos y prefirió Terminal;
después detuvo la auditoría. No se rehízo el balance ni se resolvieron los demás
accesos. La duda persiste como pendiente aplazado, no como siguiente acción.

Causa de `codex delete` fallido para `01a073a6-7e39-77e2-8585-e5ab8cfcc5f0`
desconocida; conservar estado consistente hasta diagnosticar. Tampoco se conoce
la causa de tantos clones WhatsApp ni la distribución exacta de la caída histórica
de libre 145–150 →115 GB: las medidas posteriores no reconstruyen aquel instante.


## 2026-09-28 — [VIGENTE][GIS] Política territorial común por campo y dataset preparado

Desde HA 0.2.330, mapa, recuperación GIS/DEM, microáreas por muestreo y
reconstrucción resuelven con `territorial_sources_v1`. Árboles MFE25→MVC50;
bosque MVC50→Cobertes 2024; sustrato MVC50 `LLVA_Subst`→geología 1:50.000;
litología geológica. Se pasa a la alternativa cuando el campo no tiene valores
aceptados, no sólo cuando falta el polígono. No deducir suelo por palabras del
bosque ni convertir pH en litología. Contradicciones explícitas se conservan
como conflictos; evidencia revisada no se sobrescribe automáticamente.

MVC50 noviembre 2019 preparado en SQLite/RTree, geometrías exactas y tres
atributos: 116.468 entidades, 479.780.864 bytes frente a 884.213.441 bytes de
componentes originales necesarios. Un lector por reconstrucción, prioridad por
muestra antes de agregar microáreas. Dataset científico de 14 referencias a
assets existentes; reutilización por SHA del transporte/caché actuales. No
replicar GIS por trabajo/modelo ni transportar el original para estos lectores.

Registro real y activación terminados; instalación, entrenamiento y precálculo
reales confirmados por el usuario al cierre. Metadatos activados sin copiar ni
hashear otra vez assets ya verificados. No retirar el original hasta auditar/
adaptar el inventario de mapeos que aún lo necesita. La misma política no garantiza
que toda coordenada tenga clasificación ni que cartografía de distintas fechas
represente el estado histórico del terreno.

Fuentes: `mushroom_territorial_context.py`, `mushroom_territorial_reader.py`,
`mushroom_geography_portable.py`; [contrato, límites y validación](mushrooms/territorial-source-policy-es.md),
[release y activación](reports/release-ha-0.2.330-preparation-2026-09-28.md).
Reemplaza la divergencia operativa de fuentes entre recuperación y mapa, no los
mapeos aceptados ni la evidencia de campo guardada.

## 2026-09-28 — [VIGENTE][GIS] Qv3 no se convierte a silíceo por proximidad

Usuario acepta «pues así se queda» tras contrastar Campins. Respuestas reales del
endpoint `/api/mushrooms/observation-gis-preview` con `location_lat/location_lon`:

- 41.72509, 2.47462: MVC50 `Indiferent`, geología Qv3, sin sustrato determinado.
- 41.72471, 2.47513: mismo MVC50, geología POa, mapping vigente silíceo.
- Capas disponibles en ambos puntos; la clasificación ausente no es un hueco
  de cobertura. Evidencia: `docker-data/territorial-validation/campins-*-point.json`.

La [leyenda oficial ICGC 1:50.000, abril 2025, p. 7](https://datacloud.ide.cat/especificacions/geologia-territorial-50000-geologic-v3r0-20250430-llegenda.pdf)
describe Qv3 como un abanico aluvial de gravas/bloques y matriz arenosoarcillosa,
sin fijar su composición silícea o carbonatada. [Guardiola et al., 2020, p. 10](https://publicacions.iec.cat/repository/pdf/00000300/00000081.pdf#page=8)
documenta afloramientos carbonatados entre Can Bruguera y Can Tomàs, Campins,
dentro de un entorno ácido. No prueba composición calcárea en el punto del usuario;
sí impide usar el entorno como garantía suficiente de homogeneidad.

No se modifican mapeos. Revisar sólo si aparece evidencia específica de composición
del depósito/suelo; no clasificar automáticamente por alcornoques o vecinos.

## 2026-09-27 — [VIGENTE][ML] Conservar evaluación previa y ajuste operativo final

Tras la discusión, el usuario decide mantener el entrenamiento existente. No se
implementa el interruptor propuesto para omitir el ajuste final, ni un nuevo
reparto persistente, ni una obligación de lanzar benchmarks manuales.

La evaluación previa con filas excluidas del ajuste estima el rendimiento de ese
procedimiento bajo su partición; el ajuste operativo final utiliza todas las filas
elegibles. La evaluación previa no desaparece por ese ajuste, pero tampoco es una
evaluación independiente del artefacto final sobre las mismas observaciones.
Los aciertos al consultar observaciones usadas para el ajuste final no demuestran
generalización; no confundir IFF con tasa de acierto. Elegir entre candidatos por
sus resultados de evaluación puede introducir optimismo en la nota del ganador,
aunque esas filas no ajusten directamente sus pesos. No se cambió aquí el diseño
para resolver esa limitación ni se afirma que el conjunto actual sea un examen
final independiente de toda selección.

La consulta de trazabilidad por modelo/día verifica IDs realmente registrados,
no pertenencia a la especie. SQLite evita cargar listas JSON completas por
consulta. El estado «NO» exige trazabilidad completa y ausencia del ID; ausencia de índice
antiguo o de modelo son estados distintos de NO. El reentrenamiento genera nueva
trazabilidad. Fuentes: `mushroom_training_observations.py`,
`mushroom_map_model_runtime.py`; [validación](reports/observation-prediction-check-local-2026-09-27.md).

## 2026-09-27 — [VIGENTE][UI] Comprobar predicción y ficha de observación compactas

Comprobar predicción usa coordenadas/fecha de la observación y predicción histórica
completa: siete días, meteorología, SMI y terreno. Desde 0.2.330 consulta todas las
especies y enmarca la observada; trazabilidad asociada al modelo/día de esa especie.
El mapa conserva su fecha global. Bloque de observación: especie, fecha, abundancia,
«Usada para entrenar: SÍ» verde / «NO» rojo; sin la explicación larga. Mantener
estados honestos sin modelo/sin trazabilidad, no convertirlos a NO.

Ficha anclada como bocadillo, altitud entre Fecha y Área, etiqueta Incertidumbre,
0 como «0 m» sin explicación de compatibilidad en el visor. Bosque abreviado,
interlineado compacto, miniatura ampliable en la misma ficha y Cómo llegar a
Google Maps (`/maps/dir/?api=1&destination=lat,lon`). Sin origen ni transporte
impuestos; no círculo ni texto personalizado de marcador. La tabla de observaciones
aprovecha la altura del panel, manteniendo paginación. Casillas GBIF acotadas;
notas DEM copiadas a microáreas nuevas sin migración automática de existentes.
[Archivo de implementación y pruebas](reports/session-context-before-close-2026-09-28.md).

## 2026-09-27 — [VIGENTE][DATOS] Mantener IDW y reutilizar entradas del worker

Piloto local de consenso espacial de lluvia sin mejora global acreditada: mantener
IDW operativo sin descartar/reducir estaciones automáticamente. No confundir con
el consenso de recomendaciones. [Reglas y métricas](../local-apps/rainfall-qc/README.md).

V2–V6 reutilizan una entrada por contrato durante evaluación y la liberan al
terminar sus consumidores; no caché permanente, ni recorte de 365 días/SMI.
El ajuste final separado puede volver a leerla: no afirmar una lectura para todo
el pipeline. Medición aislada de carga V6 3,99→1,71 GiB, no pico integral.
[Medición y ciclo posterior](reports/worker-evaluation-memory-2026-09-27.md).

## 2026-09-28 — [DUDA][RECURSOS] Pendientes sin causa general demostrada

Siguen pendientes el estado de HA tras pérdida del worker, desglose del tiempo
creciente de precálculo, memoria real en RPi y optimización de otros GIS/DEM.
El tamaño de volumen/disco no equivale a datos leídos por consulta. No atribuir
sin medidas el tiempo a nuevas áreas ni diagnosticar fuga/OOM vigente por un
incidente antiguo. Primero registros existentes; no lanzar ciclos ni repetir
hashes completos para un cierre documental. [Prioridades](todo.md).


## 2026-09-22 — [VIGENTE][DIAGNÓSTICO] Variables completas bajo demanda, no en cada predicción

HA 0.2.319 añade `applicability_page` opcional, una especie/día y offset múltiplo
de 32 (0–4095). La inferencia diagnóstica limita columnas a 4096 y nombres a 128
caracteres; cada fila es `[feature, value, training_min, training_max]`, máximo
32 filas. Página sintética máxima comprobada <8 KiB. Mantener límites ordinarios
y tres ejemplos en la respuesta habitual; no llenar cada semana/modelo con
vectores completos ni subir límites para resolver la presentación.

Abrir el aviso carga el detalle; scroll, contador y Cargar más permiten llegar a
todas las variables. Validar especie/día/offset/recuentos y valores finitos en
contrato; cliente comprueba además fechas, zona horaria, revisión de modelo,
generación meteorológica y hash de suelo. Si cambian, pedir nueva consulta; ante
fallo, avisar de lista parcial y permitir reintento. No mezclar generaciones.

El diagnóstico vuelve a resolver la semana de una especie y evalúa sólo el modelo
seleccionado del día para la página. No persiste features ni cambia IFF; sí tiene
coste adicional al abrir. Alternativa descartada: sólo scroll CSS, insuficiente
porque el backend enviaba tres ejemplos de las 33 variables contadas.
Fuentes: `mushroom_prediction_map.py`, `mushroom_map_model_runtime.py`,
`mushroom_ml_runtime_inference.py` y `viewers/prediction-map/prediction-mode.js`.
[Validación y publicación](reports/release-ha-0.2.319-2026-09-22.md).

## 2026-09-22 — [VIGENTE][RECOMENDACIONES] Consenso selectivo, reversible y separado del IFF

Implementado desde 0.2.318 en `mushroom_recommendation_policy.py` y consumidores.
Parámetro `recommendation_policy={mode,rule_version}` en política persistida,
regla `consensus_v1`, modos `legacy`/`shadow`/`prudent`; sin configuración,
legacy. UI: Workers y trabajos → Modelos de predicción. Cambiarlo invalida
identidad de resultados/servicio, no exige reentrenar ni lanza trabajos.
Capacidad remota `recommendation_consensus_v1`; promoción conserva política.

Ámbito: Amanita caesarea, Boletus edulis y B. pinophilus. Sólo ante recomendación
previa favorable e IFF ≥60, comparar las dos siguientes familias distintas en
ranking semanal sellado después del ganador; fijas toda la semana, no cambiarlas
según el voto diario. Aplicar exige ambas disponibles/admisibles y ambas ≥60;
si discrepan o faltan, abstenerse. Sólo comparar registra decisión sin retirarla.
Conservar IFF y ganador; no promediar, suavizar ni reemplazar el modelo. Ausencia
de alternativas es comparación no disponible, no desacuerdo. Aereus/deliciosus
conservan avisos pero quedan fuera del veto adicional.

Reservas: contar familias efectivamente evaluadas descartadas por datos y cuántas
estaban antes del ganador; no contar las no ejecutadas ni sumar causas solapadas.
Suspensión, fuera de dominio y calidad son causas distintas. Un resultado antiguo
sin desglose no acredita cero descartes. Presentación: conclusión bajo temporada,
verde si acuerdo, roja si desacuerdo, ámbar sin alternativas; Detalle abre modelos,
IFF y perfil técnico directamente, sin otro desplegable ni separadores redundantes.

Motivo: usuario prefiere abstenerse ante errores pero exige evitar más errores que
aciertos perdidos. Retrospectiva selectiva: 39 errores evitados/10 aciertos perdidos,
359/408 recomendaciones conservadas (248 aciertos/111 errores); h1: 7/1. Reutiliza
135 observaciones a siete plazos, no son salidas independientes. Ámbito elegido
tras inspeccionar resultados; alternativas correlacionadas. La implementación
elige alternativas tras cobertura/aplicabilidad, por lo que esa cifra NO demuestra
el balance del selector completo por área ni beneficio futuro. Validar con datos
nuevos y comparar modos antes de ampliar/activar por rutina.
[Propuesta, alternativas y límites](reports/recommendation-consensus-proposal-2026-09-21.md),
[informe de implementación histórico](reports/recommendation-consensus-implementation-2026-09-22.md).

## 2026-09-22 — [REEMPLAZADA][RECOMENDACIONES] Filtro global de fiabilidad inicial

Usuario rechazó la propuesta que evitaba 130 errores pero perdía 156 aciertos.
No implementar Wilson/3 grupos como regla global aceptada. La dirección vigente
es el consenso selectivo reversible anterior; no exigir abstención de especies
enteras ni declarar V6 superior por suavidad. Los ensayos de sensibilidad de cinco
especies son diagnósticos, no incertidumbres medidas ni validación independiente.

## 2026-09-22 — [DUDA][CALIDAD] Querigut, sensibilidad y generalización

El snapshot real examinado reproducía deliciosus 98,7779→90,1498 con Elastic Net
V5w60d; décimo por calidad, elegido por cobertura. Nueve familias mejor clasificadas
fallaban requisitos de datos: lluvia 71/90 días frente a mínimo 81, más ausencia
hídrica en V3 físico; hueco 29/06–17/07 y sólo 65 días consecutivos frente a 90
requeridos. V5/V6 imputan ausencias. Retención SoilGrids estaba disponible; suelo/
host GIS desconocidos son otra cuestión. En las 33 familias examinadas no había
columnas de host, tipo de suelo ni pH. No generalizar esto a cualquier futuro perfil.

No hubo consenso general sobre 99, pero alternativas V6 más moderadas no superaban
su evidencia histórica. Salidas forzadas de modelos vetados no son votos válidos.
No sustituir ganador por intuición, interpretar IFF como probabilidad garantizada
ni atribuir toda la diferencia espacial a humedad sin aislar entradas. Revalidar
con artefactos vigentes cuando se retome; el consenso actual no cubre deliciosus.
[Informe del snapshot](reports/querigut-predictor-2026-09-21.md).

## 2026-09-22 — [VIGENTE][MEMORIA] Validación secuencial y recepción por bloques

Desde 0.2.318, `_validate_published_rows` procesa una respuesta compartida cada
vez y retiene sólo claves/solicitudes necesarias para comprobar relaciones.
`precompute-artifact` autentica/autoriza y recibe mediante iterador de bloques
hasta 1 MiB, tanto Content-Length como chunked; temporal, tamaño/SHA y activación
atómica se conservan. Worker ya enviaba por bloques y comparte el validador.
No elevar límites, forzar GC como solución ni eliminar comprobaciones de integridad.

Benchmark histórico sobre la misma copia Mac: pico 825,14→304,09 MiB,
16,00→15,66 s. No acredita consumo total/latencia de RPi ni ausencia de fuga.
Consumo inicial, cachés y retención residual quedan [DUDA], pendientes de medidas
reales por fases después de trabajos iniciados por el usuario, sin regenerar
artefactos para diagnosticar. [Informe](reports/ha-memory-precompute-2026-09-22.md).

## 2026-09-22 — [VIGENTE][ERRORES] Calidad acotada y fallos visibles del mapa

Corrección 0.2.317: verificar SHA del catálogo entero y dejar de analizar la cola
por áreas que el mapa no usa al completar evidencia por especie. Límite existente
64 MiB, no 64 KB, conservado. No sustituye validación completa del productor.
Fallo técnico abre modal con causa traducida, ejecutor, código acotado y referencia;
no exponer traceback/rutas privadas ni confundirlo con sin modelo/fuera de dominio.
Un catálogo compacto específico del mapa sigue siendo posible mejora futura.

## 2026-09-22 — [VIGENTE][DATOS] Histórico y mapa generado son capas distintas

Copiar `Data/` no actualiza `PublicData/`, de donde procede el GeoJSON de estaciones
con su resumen/historial. La predicción puntual lee el histórico meteorológico
mediante su lector, no ese GeoJSON. Paridad de un CSV o un mapa no demuestra
paridad del conjunto de datos, configuración, generaciones ni modelos. Identificar
el consumidor y generación antes de sincronizar o atribuir diferencias al IDW.

## 2026-09-22 — [VIGENTE][RELEASE] Excepción cerrada y exclusiva de HA 0.2.319

Ambos contenedores reconstruidos y comprobados, usuario acepta detalle local y
smoke 1.725 pruebas/52 skips correcto. Autoriza expresamente «Sí, publicar con la
validación actual» sin repetir entrenamiento/precálculo tras ampliar el contrato
diagnóstico. Publicación completada y push `dda52e8`; en el cierre inicial la
instalación seguía en curso. Después, usuario y registros SMB confirman 0.2.319;
el detalle funcional en real sigue pendiente. Excepción consumida por esta release, NO regla
para próximas sesiones. Continúan AGENTS.md/release-flow y reserva del usuario
sobre lanzamiento de entrenamientos y precálculos. Cierre sólo documental.

## 2026-09-20 — [VIGENTE][SMI] Referencia compartida regulada + PM + una capa

El usuario acepta extracción regulada + Penman–Monteith + una capa 0–30 cm
para entrenamiento, precálculo y mapa. Contrato `regulated_pm_single_layer_v1`.
Se prioriza cálculo propio creíble con meteorología IDW; Copernicus/ICGC sirven
para contraste, no como dependencia operativa. El simple queda sólo como curva
visual de referencia, pendiente de retirada explícita.

Justificación: 22 estaciones examinadas; factorial de ocho combinaciones con
18 estaciones comunes, mediana de correlación 0,667 frente a 0,640/0,624/0,615
para las otras reguladas. Auditoría de cantidades: 1.206 cambios diarios,
68 recargas y 27 secados; residuos absolutos medianos 1,034/3,252/1,692 L/m²
respectivamente. Son medidas condicionadas de variación, **no precisión de litros
restantes**. La alternativa elegida no gana toda métrica; no se adopta el
multicapa ensayado sólo por su mayor complejidad. [SMI-07 y enlaces a protocolos,
alternativas y resultados](mushrooms/SMI/adoption-2026-09-20/README.md).

Semántica conservada:

- Capa única C derivada de SoilGrids Q0.50: suma de `(wv0033−wv1500) × espesor_m`
  en 0–5/5–15/15–30 cm. Tierra fina, sin corrección por piedras. SMI=100×S/C;
  litros disponibles=S en L/m², distintos del agua volumétrica total de sondas.
- Extracción: evaporación proporcional a S/C y transpiración con
  `Ks=min(1,S/((1−p)C))`, p=0,5; reparto 50/50, integración analítica diaria.
  Lluvia al inicio, exceso drena antes de extraer. ΔS=P−extracción−drenaje.
- Balance climático permanece P−ET₀. No se presenta como ΔS.
- PM de referencia, radiación estimada k=0,16; viento observado admisible a 2 m
  o 2 m/s estimados; Hargreaves explícito si PM no calculable. Sin temperatura
  no se inventa ET₀ cero. No modela dosel, sombras, orientación, raíces profundas,
  nieve, interceptación o escorrentía; no se certifica ET real del bosque.
- Hasta 365 días previos, ≥90 completos y convergencia seco/lleno
  ≤max(1 mm,1%C). Huecos reinician incertidumbre. Ventana del gráfico/predictiva
  no reinicia la reserva. Por área se calcula microárea antes de agregar.
- Un módulo `mushroom_water_physics.py`; adaptadores comunes para mapa,
  `mushroom_soil_water_state.py`, entrenamiento e inferencia/precálculo.
  No duplicar ecuaciones para worker o JavaScript.

Revisar la decisión ante evidencia nueva que mida errores útiles y con entrada
IDW comparable, sin convertir una mejora de correlación en calibración absoluta.
Aceptación funcional: cadena local de 714 ajustes y precálculo activado,
1690 tests/48 omitidos. [Validación](mushrooms/SMI/adoption-2026-09-20/validation.md).

## 2026-09-20 — [REEMPLAZADA][SMI] Depósito simple operativo y PM sólo visual

La etapa inicial mantenía el cálculo antiguo para ML y el regulado/PM como
comparación del mapa. Sustituida por el contrato compartido anterior en 0.2.315.
Sus experimentos permanecen históricos reproducibles; no reinterpretar métricas
anteriores con código nuevo. El simple sigue visible, sin ser SMI operativo.

## 2026-09-20 — [VIGENTE][CONTRATOS] Migrar sin mezclar semánticas hídricas

Reconstruir entradas y reentrenar pesos físicos antes de precalcular. Versionar
contratos/identidades: precálculo 1.7, publicación runtime 1.3 y contrato hídrico
explícito. `mushroom_ml_tuning_catalog.py` conserva sólo hiperparámetros y
procedencia verificados del contrato anterior, no pesos ni scores antiguos.
`_desired_revision_for_advance` admite la revisión de identidades 1.0–1.6 para
crear la siguiente solicitud actual; el lector estricto sigue rechazando
artefactos incompatibles. Regresión de solicitud 68→69 y activación real local
verificadas. No sustituir este control por cambiar un número en datos antiguos.

## 2026-09-20 — [VIGENTE][UI] Modelo elegido y entradas observadas en el artefacto

Mostrar modelo antes del IFF, actualizado por fecha; ayuda independiente ES/CA/EN
con algoritmo, SMI, balance directo, otras entradas y ventana. Extraer metadatos
de las columnas del artefacto ya abierto mediante observador de comparación;
deduplicar etiquetas/descriptores por especie. No recargar modelos ni transportar
columnas completas. No inferir uso de SMI por nombre del estimador ni atribuir un
modelo rechazado a una abstención. Sin IFF, sin modelo y cero permanecen distintos.
Fuentes: `mushroom_model_labels.py`, `mushroom_map_model_runtime.py`,
`mushroom_prediction_map.py` y `viewers/prediction-map/`.

## 2026-09-20 — [VIGENTE][POLÍTICA] Suspensiones independientes de generaciones

Desde 0.2.315, `mushroom_ml_policy_store.py` conserva reglas en JSON hermano del
registro, referenciado y validado. Migración escribe reglas antes de referencia;
referencia ausente/inválida falla sin reactivar modelos. Exportar/importar sólo
reglas, no copiar registros de generaciones para sincronizar entornos. Los
snapshots transportan reglas efectivas selladas; una revisión distinta invalida
runtime/precálculo. Suspensiones no borran modelos ni impiden entrenarlos.
Panel cerrado inicialmente. [Contrato](mushrooms/model-suspensions-es.md).

## 2026-09-20 — [DUDA][WORKER] Indicador ocupado por carril y coordinador

El usuario cuestiona que una cancelación local mantenga ocupados ambos paneles;
luego confirmó recuperación a espera. Su interpretación es que «ocupado» cuenta
background por coordinador. No se ha acordado ni implementado una nueva semántica.
La propuesta previa «cualquier carril ocupado» no debe asumirse aceptada. Separar
capacidad global de ejecución, cola/trabajo de cada asociación y retardo de
heartbeat/refresco al investigar; no modificar planificación como arreglo visual.

## 2026-09-20 — [VIGENTE][RELEASE Y CONTINUIDAD] 0.2.315 y aceptación local

Publicación y push `6bbd0e8` completados tras circuito local íntegro; GHCR
versión/latest y ambas arquitecturas verificados. [Informe](reports/ha-release-0.2.315.json).
Usuario confirma instalación («Hecho»), no equivale a verificar nuevos resultados
remotos. El precálculo lo lanza el usuario; no relanzar cálculos para el cierre.
Reutilizar servicios existentes, conservar coordinadores, no crear workers ni
imágenes auxiliares. SMB/API para archivos/consulta autorizados; SSH requiere
petición expresa. Cierre sólo documental: estado en active-context, historia
archivada, pendientes priorizados; futuras sesiones arrancan con dos documentos.

## 2026-09-17 — [VIGENTE][GIS] Paridad de archivos almacenados, alcance limitado

Comparados byte a byte el mapping local y el de HA real vía SMB LAN: idénticos,
256.816 bytes, SHA-256 `054a92665b10e4d7d54801eced3657998eeab731fc31cb17b2d7d67fbc9c7f20`.
No es necesario volver a copiar el mapping. Esta comprobación no acredita su
consumo efectivo por HA real/worker ni revalida el JSON de auditoría. No se ha
escrito en HA real ni reanudado la revisión GIS.
[Evidencia y rutas](reports/gis-mapping-ha-parity-2026-09-17.json).

## 2026-09-17 — [VIGENTE][RELEASE] HA 0.2.309

Publicada a petición expresa del usuario, con los cambios adicionales de mensaje
de validación y descartes por temporada pedidos durante la preparación.
Tags `0.2.309` y `latest`, digest
`sha256:fd181c978e48f503c18ee4a0fd1d78e88114bc1e2d18a2c413a02a1bb0c6b4b9`,
plataformas AMD64/ARM64 verificadas y proceso de publicación terminado con 0.
Código e informe enviados a `origin/inicial` en commit `0ce6de3`. El usuario
anunció que iba a instalar 0.2.309, pero su finalización no está confirmada.
HA real no se instala automáticamente. [Evidencia](reports/ha-release-0.2.309.json).

- Candidata instalada en HA local y worker privado 1.1.3: 200/107 archivos
  idénticos al worktree, destinos persistidos intactos. Consulta de dos puntos
  en ambos modos con resultados iguales salvo medidas e identificador.
- Smoke final: 1.615 tests, 48 omitidos, correcto. Chrome verifica suelos
  conocidos/desconocidos, motivos simultáneos, temporada y cambio de fecha.
- El listado de descartes incluye toda especie no elegible para el día
  seleccionado; conserva motivos de pH, hospedadores, altitud, suelo y falta
  de información, y añade fuera de temporada/temporada desconocida. Una especie
  territorialmente compatible ya no desaparece al quedar fuera de temporada.
- «Suelo no determinado» es presentación general, no un nuevo requisito:
  el usuario confirma que controla la exigencia de suelo desde cada ficha.
- La referencia sigue siendo obligatoria al activar/modificar una regla de
  suelo/pH; el error ahora identifica campo, ubicación y límite de longitud.
- Sin entrenamiento, reconstrucción de datos ni precálculo operativos por
  rutina. La validación del cambio de inferencia usa artefactos persistidos;
  no se presenta como una nueva validación científica de los modelos.
- Se versionan herramientas/documentación GBIF; snapshots, media, revisiones
  personales y `mushroom_observations.json` del usuario quedan fuera del commit.
  La revisión GIS general y la revisión manual GBIF siguen pendientes.

## 2026-09-17 — [VIGENTE][ML, HA 0.2.309] Aplicabilidad por magnitud y aviso de extrapolación

Por petición explícita del usuario, se retira el veto por porcentaje de columnas
fuera de rango. Se conserva el existente ≥3 desviaciones respecto a la media
para columnas ya fuera de su mínimo/máximo; una salida de una variable constante
también veta y la lluvia mantiene su excepción de solo aviso. El resto de
salidas se clasifica `caution` y el mapa muestra aviso/desplegable. No se altera
el resultado bruto ni la evidencia por especie; permitir un candidato antes
vetado sí puede cambiar el ganador. No se declara calibración científica de
esta política ni de los resultados en puntos sin observaciones etiquetadas.

Reemplaza la cláusula del veto 5 % de la decisión del 23/08, conservando sus
contratos separados de selección, fiabilidad y consenso. Alternativa descartada:
elevar ese porcentaje trasladaría el salto sin considerar la magnitud.
Instalado posteriormente el 17/09 por petición expresa en HA local y worker,
con paridad de código y consultas local/worker comprobadas. Publicado en HA
0.2.309; instalación en HA real pendiente. Sin entrenamiento/precálculo.
[Fórmula, evidencia, cifras y límites](reports/iff-applicability-2026-09-17.md).

## 2026-09-16 — [VIGENTE][GIS] Investigación por código y pausa explícita

El usuario aplaza la revisión restante y pide un TODO enlazado a un método breve.
Tanda de 488: 145 aceptados, 343 pendientes; 12 con investigación específica y
limitación documentada, 331 sin investigación específica suficiente. Los 12 no
se consideran imposibles de resolver. Las otras 567 clasificaciones aceptadas
anteriores no se presentan como nuevamente investigadas.

Aceptar requiere fuente primaria aplicable a unidad/formación/facies y ámbito,
con motivo, URL, localizador y huella. Consultar una leyenda o mencionar una
memoria genérica no demuestra revisión científica completa. Material aceptado
con suelo vacío tampoco significa suelo validado. Mantener pendientes los casos
sin sustento; no inventar clasificaciones para rellenar la UI.

[Método](mushrooms/gis-soil-review-method-es.md) y
[informe con alcance y verificación](gis-review-2026-09-16.md).
La revisión queda detenida por decisión del usuario, no por estar finalizada.

## 2026-09-16 — [VIGENTE][GIS] Conservar fuentes y admitir componentes mixtos justificados

Mantener identificadores de fuente, códigos y contratos existentes. GIS-mappings
es la correspondencia aceptada; no renombrar `geology_50000` para resolver solo
la presentación del mapa. Los últimos archivos preservan las 1.336 identidades;
477 reglas agrupadas no significan 477 códigos. Agrupar solo metadatos idénticos
sin elevar el límite de 512 ni perder entradas; verificar ambos lectores.

Silíceo y calcáreo pueden coexistir cuando la evidencia lo justifique. Son
componentes posibles del sustrato cartografiado, no garantías sobre cada horizonte.
No inferir textura arenosa de arenisca, ni pH, drenaje, humus o descalcificación
superficial de una roca. Las exclusiones explícitas de las fichas conservan su
función. El usuario acordó no generar admisión condicionada únicamente por el
componente calcáreo cuando también hay componente silíceo compatible; no quitar
avisos debidos a otras condiciones ni eliminar exclusiones.

Esta decisión sustituye la congelación de reglas del 14/09 en cuanto impedía
la revisión bibliográfica y el tratamiento posterior de mezclas. Se conserva
la prohibición de inventar vetos globales y alterar fichas sin justificación.

## 2026-09-16 — [VIGENTE][UI] IFF, tres idiomas y espacio vertical

Mantener IFF en ES/CA/EN, expresar el valor como `IFF:x/100`, sin llamarlo
probabilidad. Rangos acordados: 0–19 desfavorable; 20–39 poco favorable;
40–59 moderadamente favorable; 60–79 favorable; 80–94 muy favorable;
95–100 óptima, con traducciones correspondientes. El tooltip explica favorabilidad
relativa: 100 representa condiciones óptimas según el modelo, sin garantizar
fructificación. También debe estar disponible sin IFF calculado.

Aplicar colores de rojo a verde al valor, descripción y máximo; conservar textos
para no depender solo del color. Compactar sin perder legibilidad: descripción
bajo el IFF junto al nombre científico, temporada con su grafía más oscura seguida
de separador y máximo, fechas DD/MM/AA y día de la semana cuando quepa.
`null` es ausencia de cálculo, diferente de cero. Las estadísticas de validación
pueden seguir siendo porcentajes cuando realmente sean métricas estadísticas.

El ajuste de dos puntos en el Predictor está en HA local después de 0.2.307;
no declararlo publicado por estar en el worktree. No cambia modelos ni exige
entrenamiento para su presentación.

## 2026-09-16 — [VIGENTE][WORKER] Un worker y preferencia con fallback

Usar el worker existente; no crear otro para pruebas ni cambiar destinos sin
permiso expreso para el destino concreto. Worker es la preferencia por defecto;
el usuario puede elegir Local. Ante indisponibilidad del worker, el mapa debe
poder recurrir automáticamente a Local sin sobrescribir la preferencia guardada.
Esto reemplaza la prohibición anterior de fallback del 14/09; no autoriza reintentos
duplicados indiscriminados ni cambiar reparto de entrenamiento/precálculo.

Conservar sincronización privada por asociación y reutilización de meteorología,
modelos y geografía sin volver a transferirlos en cada clic. No extrapolar tiempos
del M1 a RPi4. La renovación de mappings del mapa no es una orden de reentrenar
ni reescribe automáticamente artefactos precalculados del Predictor.

## 2026-09-16 — [VIGENTE][OPERACIÓN] Evidencia compacta y limpieza acotada

El usuario autorizó limpieza de GHCR, Docker local y copias de entrega obsoletas,
**no borrar los JSON instalados en HA real**. Conservar auditorías GIS referenciadas:
son justificaciones, no backups. Mantener scripts/fuentes necesarios para retomar,
sin recrear paquetes voluminosos de rollback no solicitados. Python 3.11-slim se
conserva; migración a 3.14 aplazada hasta estabilizar la aplicación.

Los estados «pendiente de instalar 0.2.304» y las entregas 0.2.306/0.2.307
como copias locales recuperables son **OBSOLETOS** tras instalación comunicada
y limpieza. Las medidas de espacio e informes de release son evidencia fechada,
no inventarios actuales automáticos.

## 2026-09-16 — [DUDA][HA REAL] Consumo efectivo de la última subida GIS

El usuario confirma instalación de HA 0.2.307 y subida posterior de los dos JSON.
No se ha comprobado remotamente el SHA/consumo de esta última subida. HA local sí
se comprobó con los últimos mappings y ambos lectores. No afirmar paridad remota,
ni regenerar modelos o precálculo para disipar esta duda: comprobar versiones y
artefactos efectivos mediante lectura acotada cuando se solicite.

## 2026-09-14 - [REEMPLAZADA][MAPA][CACHÉ] Reutilizar datos del worker durante la predicción

- El usuario exige minimizar transporte RPi4–worker: meteorología recibida para
  precálculo y fichas existentes se reutilizan si siguen siendo las versiones
  aprobadas por HA. No descargar todo de nuevo por consulta.
- Integrar el mapa con el runtime/caché existente, mediante referencias compactas
  y sincronización solo de archivos/particiones cambiados o ausentes. Un cambio
  de ficha no debe volver a transferir meteorología/modelos iguales. No construir
  manifiestos grandes, hashes o TARs en HA en cada clic.
- Mantener versiones coherentes, autorización por asociación y generaciones en
  uso. La RPi4 coordina; sin fallback automático de cálculo pesado.
- La base de reutilización tiene cuatro pruebas dirigidas verificadas. La
  integración del mapa sigue pendiente: los montajes locales no validan este
  transporte. [Diseño y aceptación](mushrooms/prediction-map-local-worker-setup-es.md#sincronización-privada-y-caché-requisito-acordado-integración-pendiente).

## 2026-09-14 - [REEMPLAZADA][MAPA][OPERACIÓN] Worker existente, alcance nacional y RPi4

- Usuario aplaza revisión visual a fondo y árboles vecinos al TODO; autoriza
  volumen/configuración y comparación HA local–worker. Prefiere usar el worker
  existente. Sus dos asociaciones se conservan exactamente; canal del mapa activo
  solo en la asociación ya existente con HA local.
- En RPi4, cálculo mediante worker en principio, sin fallback local. HA local
  sirve para comprobar paridad. Tiempos en el mismo Mac no deciden dónde ejecutar
  en producción ni representan rendimiento de Raspberry.
- Alcance nacional confirmado. No reducir a Catalunya para ahorrar volumen.
  Los 14,54 GB instalados son dependencias de lectores actuales: GEODE y MFE del
  resto del país están descargados, pero falta integrarlos y completar el paquete.
- Volumen público por enlaces duros y montajes de solo lectura, sin duplicar
  14,54 GB en el Mac. Privados separados por coordinador; sin datos/credenciales
  dentro de la imagen o del paquete público. No promoción de semillas.
- Paridad de cálculo actual, cancelación, indisponibilidad y hashes comprobados
  en HA local/worker ARM64. Sin entrenamiento, precálculo ni release HA real.
  [Instalación y límites](mushrooms/prediction-map-local-worker-setup-es.md).

## 2026-09-14 - [VIGENTE][MAPA][UI] Suelo antes del arbolado y descartes legibles

- Cabecera Terreno: mostrar primero las etiquetas de suelo recibidas en
  `mapped_context.soil_tendencies`, después árboles/hábitats. Conservar mezclas,
  traducciones y procedencia; no derivar otra categoría desde el pH.
- Desplegable de descartadas/desconocidas: nombre en línea propia y cada motivo
  debajo, con separación entre especies y ajuste al ancho móvil.
- Cambio de presentación en `prediction-mode.js`/`.css`, sin alterar reglas,
  modelos, datos o autenticación. Chrome escritorio/móvil correcto, con aserciones
  de orden, posición de motivos y ausencia de desbordamiento en
  `tests/prediction_map_browser_check.mjs`.

## 2026-09-14 - [REEMPLAZADA][MAPA][SUELO] Conservar reglas; descartada restricción adicional

- El usuario contrastó la propuesta «restringir por tipo de suelo y confirmar por
  pH» y la descartó porque excluiría sitios conocidos de aereus. Instrucción final:
  **dejar suelo/pH como está**. Conservar las reglas locales, excepciones acotadas,
  admisiones condicionadas y rangos; no convertir esa propuesta en nuevos vetos.
- Contraste puntual con lectores actuales: La Selva/L’Aleixar silíceos con medias
  fuera de 6,8 e intervalos solapados; Olvan/Merlès unidad POmlg con componente
  calcáreo y arenoso, pH 6,3/6,7. Exigir silíceo como tipo excluyente descartaría
  también estos últimos setales comunicados. Sin inferir descalcificación.
- No se editaron reglas ni fichas durante el contraste. Continúan aplicados el
  filtro estacional v6 y las etiquetas principal/secundaria, pedidos por separado.

## 2026-09-14 - [VIGENTE][MAPA] Fuera de temporada oculto; fase en filas visibles

- Corrección expresa del usuario: fuera de temporada no debe salir. Sustituye
  la decisión anterior de mantener toda especie territorialmente compatible en
  la lista durante todo el año. El nivel territorial interno sigue independiente.
- Meses originales de la ficha: principal/secundaria permiten aparecer e inferir;
  fuera de temporada o sin meses resueltos no permiten aparecer. Las filas visibles
  muestran «Temporada principal» o «Temporada secundaria», actualizadas con la fecha.
- Cálculo y UI consumen `daily_season_phases`. Clasificador único compartido con
  Predictor en `mushroom_phenology.py`, sin reglas estacionales nuevas ni cambios
  de meses. Una semana que cruza temporada solo invoca modelos en días admitidos.
- V6: 106 pruebas, Chrome y API Cercs correctos. Marçot fuera; fredolic secundario
  según su ficha, sin modelo. Datos locales conservados por hash respecto a v5.
- [Evidencia](reports/prediction-map-season-visibility-2026-09-14.json).

## 2026-09-14 - [VIGENTE][GIS] Descalcificación presente en descripciones GEODE

- OpenLandMap instalado aporta pH e incertidumbre; no variable descalcificación.
- ICGC local: búsqueda en descripción/protolito sin menciones explícitas descalc/
  decalc/descarbonat; nódulos disueltos de Orst y derivados describen roca.
- GEODE sí: unidad 247, Z1000, «Fm. Oviedo: calizas, a veces descalcificadas, y
  margas». Servicio oficial y copia local coinciden (OBJECTID 16027/16028).
- Es una condición descrita de la unidad, no un dato medido o homogéneo de suelo
  superficial por coordenada. No activado como equivalencia universal ni inferido
  desde pH. [Consulta y procedencia](reports/prediction-map-gis-decalcification-2026-09-14.json).

## 2026-09-14 - [VIGENTE][MAPA] Dos niveles y descarte antes de inferencia

- El usuario distingue especies posibles **por el lugar** (suelo y pH conjuntos,
  hospedadores/hábitat y altitud) de condiciones para **fructificar en la fecha**.
  Fenología, humedad y temperatura corresponden al predictor existente.
- El estado territorial interno no cambia por mes; desde la decisión posterior
  v6, la lista visible sí excluye días fuera de temporada. Conservar las
  ventanas estacionales en las fichas para el segundo nivel, no borrarlas.
- Filtrar antes de preparar/invocar predicción: incompatibles sin cálculo,
  compatibles con modelo calculan, compatibles sin modelo al final con null.
  Falta de datos implica abstención, no compatibilidad ni cero ficticio.
  Sin candidatas, salida temprana; cero llamadas para descartadas verificadas.
- **Implementado en v5 local:** `status` territorial y proyección diaria constante;
  fenología conservada para `resolve_species_week`. El lector geográfico prepara
  contexto hídrico solo tras seleccionar candidatas; el ejecutor salta el proceso
  del modelo si no hay ninguna. Runtime sin candidatas retorna antes de `_refresh`;
  ninguna candidata con evidencia de modelo, sin preparación meteorológica.
- UI única Terreno, selección del mapa por especie y predictor por área intactos.
  Sin nuevos pesos, modelos, entrenamiento, precálculo o publicación HA.

## 2026-09-14 - [VIGENTE][MAPA][SUELO] Primeras cuatro reglas conjuntas v5

- Solo `ecology.soil_filter` de aereus, edulis, pinophilus y cibarius locales:
  preferencias silíceas no exhaustivas, exclusiones vacías, caliza+pH admitido
  condicionada; composición no resuelta implica desconocido, no ausencia biológica.
- Aereus conserva 3,5–6,8 y excepción OpenLandMap con intervalo solapado,
  silíceo y sin carbonatos/yeso que bloqueen el rescate. Las otras tres comparan
  la media estrictamente. Mezclas conservadas; no deducir descalcificación.
- `conditional_soil_ids` añade aviso al coincidir y estar el pH en rango;
  `require_soil_context` exige información, sin imponer un tipo concreto de roca.
  `admission` separa admisión ordinaria/condicionada; no es probabilidad ni peso.
- Sin cambios de fenología, hosts, altitudes, rangos, afinidades ni metadatos del
  usuario; comparación estructural de los perfiles. Catálogo/mappings conservan
  hashes ICGC. No semillas, observaciones, backups ni URLs de coordinador editados.
- 67 pruebas dirigidas; 369 de regresión (12 omitidas), Chrome, nueve puntos con
  dos fechas y API de La Vansa. Reglas provisionales; validación científica pendiente.
- [Semántica, alternativas y procedencia](mushrooms/prediction-map-substrate-species-review-es.md#reglas-locales-conjuntas-v5)
  y [evidencia y huellas](reports/prediction-map-two-levels-2026-09-14.json).

## 2026-09-14 - [REEMPLAZADA][MAPA] Época dentro de la compatibilidad territorial

- Queda reemplazada la propuesta de conservar época/meses en el primer filtro.
  Los diagnósticos antiguos `outside_season`, como Vallcebre/latitabundus en
  septiembre, describen el código anterior y no el comportamiento objetivo.
- El cambio no altera las reglas temporales del Predictor ni garantiza que una
  especie compatible disponga de un cálculo para cualquier fecha.

## 2026-09-14 - [VIGENTE][MAPA][SUELO] Revisión ICGC y ensayo local de aereus

- Alcance autorizado: primero las 1.055 unidades ICGC descargadas; GEODE después.
  Revisión aplicada localmente: 1.046 códigos con materiales en 192 reglas y
  14 materiales nuevos. Nueve sin equivalencia segura. Mezclas y originales
  conservados; no inferir composición de un depósito ni pH de su roca.
- Autoridad en los tres JSON de `docker-data/mushroom-data/`, con backups y
  revisión detallada. No semillas, reglas por código en Python ni promoción HA.
- Se conserva aereus en 3,5–6,8; ampliar globalmente máximo a 7,5 fue rechazado.
  Ensayo v4: silíceo y solapamiento del intervalo pueden admitir media superior
  con aviso. Carbonatos/yeso bloquean ese rescate; no excluyen universalmente
  cuando el pH sí encaja. `excluded_soil_ids` sigue vacío.
- Matriz de las 21 fichas documentada; en aquel incremento las otras veinte
  quedaron sin nuevos filtros. El bloque v5 posterior añade tres reglas locales.
  Las preferencias no son listas exhaustivas ni exclusiones automáticas.
- [Aplicación, hashes y validación](reports/prediction-map-icgc-substrates-2026-09-14.json).

## 2026-09-14 - [VIGENTE][MAPA][CIENCIA] Cruzar suelo y pH sin equiparar roca y horizonte

- Separar composición geológica y reacción del suelo. La literatura respalda
  el efecto conjunto del ambiente y el hospedador, no que un único factor mande
  siempre. El suelo no sustituye un hospedador necesario.
- Agua infiltrada puede lavar carbonatos y producir un horizonte descalcificado
  sobre roca calcárea. Un pH estimado ácido es indicio, no confirmación de ese
  proceso. Lluvia reciente y presencia comunicada no son mediciones del suelo.
- Edulis local contempla suelo descalcificado. No aplicar veto geológico
  universal ni inferir que sus floradas allí sean siempre pequeñas. No hacer
  equivaler «no listado como preferido» a «biológicamente imposible».
- Próximo diseño: requisitos, preferencias, tolerancias y exclusiones revisados
  por ficha; casos contradictorios explícitos, sin porcentajes correctores
  inventados. Ácido derivado del pH no cuenta como segunda evidencia independiente.
- [Fuentes primarias, propuesta y casos](mushrooms/prediction-map-ecological-factors-literature-es.md).

## 2026-09-14 - [DUDA][MAPA] Descalcificación puntual y traslado de árboles vecinos

- La Vansa `PPcm` tiene componente calcáreo cartografiado y media estimada 6,3;
  no consta medición que resuelva carbonatos del horizonte superficial. Pendiente
  concretar tratamiento por especie de posibles descalcificados; no hay veto
  aprobado para edulis/pinophilus/cibarius basado únicamente en esa unidad.
- El usuario solicita árboles vecinos donde falten. En 41.22012, 1.06989 MFE
  registra «No arbolado»; vecino con información a 52,09 m. Recuperación forestal
  vecina aún no implementada; criterio/radio/procedencia pendientes. El vecino de
  pH hasta 1 km no autoriza a usar ese radio para árboles.

## 2026-09-13 - [VIGENTE][MAPA] Selección por especie aunque el punto esté en un área conocida

- El usuario confirma el reparto acordado: Predictor conserva probabilidad y
  evidencia de área; el mapa selecciona por especie y calcula con las entradas
  propias del punto. Estar dentro de un área no cambia esa selección.
- Rechazada la propuesta posterior al diagnóstico de Olvan de incorporar
  evidencia territorial al mapa. No implementar ese ajuste ni buscar igualdad
  numérica con el Predictor de áreas. El código actual ya aplica esta decisión.
- Se conservan la política semanal, modelos y abstención existentes. Los valores
  de Olvan con evidencia de área fueron una prueba diagnóstica, no un cambio
  operativo ni una decisión aprobada.
- [Comparación tras actualizar precálculo](reports/prediction-map-olvan-after-precompute-2026-09-13.json).

## 2026-09-13 - [VIGENTE][MAPA] Especies separadas y motor conectado

- Última decisión del usuario: Rovelló por especie, cada una con su propio
  porcentaje cuando exista. Sustituye la agrupación derivada anterior: no crear
  dataset conjunto ni fusionar observaciones. Mantener salmonicolor/quieticolor
  como ficha existente conjunta. Mostrar nombres diferenciados desde metadatos
  locales, sin deducir IDs por nombres comunes ni codificar especies en Python.
- Compatibles con cálculo por probabilidad descendente del día seleccionado;
  sin cálculo al final, «Sin probabilidad calculada». Cero calculado es cero,
  ausencia de modelo o abstención es null. Modelo y evidencia de un ID nunca
  habilitan otro. No atribuir falta de modelo a pocas observaciones sin prueba.
- Motor Python existente conectado en preview y en el ejecutor compartido, con
  entradas del punto y selección sellada por especie. Continuidad/fallback y
  vetos vigentes conservados; sin reutilizar contexto de un área vecina.
  La transferencia del modelo a puntos nuevos aún requiere validación de campo.
- Contrato/broker/UI admiten modo prediction con especie/punto/fechas y
  compatibilidad comprobados. Proyección acotada de calidad, sin arrays por
  área ni artefactos grandes en el payload del visor. No se fabrica evidencia.
- Confirmada causa de tres huecos aparentes MFE: geometría inválida en un
  candidato. Reparación en memoria solo si conserva área y validez, con límites
  de tamaño/caché y abstención si no es reparable. No cambiar originales,
  reconstruir índices ni inferir árboles de etiquetas genéricas.
- Sin modificar reglas de hospedadores: Macrolepiota admite hábitat según su
  ficha saprófita; edulis exige hospedador identificado. En Fogars 41.77528,
  2.46480 el lector corregido identifica haya y edulis vuelve a ser compatible.
- Activación solo preview, pruebas dirigidas y navegador; imágenes/worker/HA
  no desplegados. Comparación de rendimiento y aceptación operativa posteriores.
- [Implementación y evidencia](reports/prediction-map-engine-integration-2026-09-13.json).

## 2026-09-13 - [VIGENTE][MAPA][PH] OpenLandMap local y filtro por media

- Descargar pH para España, con islas secundarias; conservar SoilGrids para comparar.
  Nueve recortes completados en `mushroom-map-GIS/openlandmap-ph/spain-v20250204/`.
- Selección de especies con media OpenLandMap y los 21 rangos locales existentes.
  Esta decisión sustituye la abstención por solapamiento de incertidumbre en preview;
  la falta de media sigue siendo desconocida. Hospedadores y altitud se conservan.
- Mostrar media/mínimo/máximo de ambas fuentes; profundidad en Terreno, no cabecera.
  Los extremos son cuantiles de incertidumbre, no mínimos/máximos medidos del lugar.
- Si falta la media, usar el píxel válido más cercano y mostrar distancia. Radio
  operativo de 1.000 m configurable en manifiesto; fuera de él no extrapolar.
- Activado solo en preview, sin desplegar HA. No se adopta Sporas como verdad de
  campo ni se eliminan datos de SoilGrids. Retención hídrica permanece en SoilGrids.
- [Implementación y pruebas](reports/prediction-map-openlandmap-ph-implementation-2026-09-13.json).


## 2026-09-13 - [VIGENTE][MAPA][PH] Aplicar los 21 rangos y revisar con setales

- El usuario acepta todos los rangos provisionales como filtros, incluidos los
  diez AMPLIO. Sustituye la recomendación anterior de dejarlos solo informativos.
- Aplicados a las 21 fichas locales, con backup y procedencia por ficha. Números
  editables en JSON; sin reglas por especie hardcoded ni modificación de semillas.
- Conservar abstención ante pH ausente, hospedadores y altitudes. La regla de
  solapamiento queda sustituida en preview por la decisión OpenLandMap anterior.
  Revisar discrepancias con setales conocidos conforme se aporten, sin bloquear
  por ello la siguiente implementación de Rovelló y el motor compartido.
- [Tabla y método](mushrooms/prediction-map-species-ph-proposal-es.md),
  [registro de aplicación y validación](reports/prediction-map-species-ph-application-2026-09-13.json).

## 2026-09-13 - [REEMPLAZADA][MAPA][PH] Preparación de rangos provisionales, sin aplicación

- El usuario solicita preparar y documentar los rangos de pH que faltaban.
  Se entrega tabla/JSON de las 21 fichas, con números, confianza, procedencia y
  uso propuesto. Esta petición prepara una propuesta revisable; no se han
  modificado perfiles ni dado por aceptados todos sus extremos.
- Las aproximaciones de clases químicas locales se identifican expresamente.
  No convertir litología, textura, humus o un óptimo micelial en tolerancias del
  suelo. Once ventanas candidatas para filtro provisional; diez coberturas
  amplias solo de contexto, sin veto recomendado.
- Trufa: la guía CTFC recoge 7,1–8,85 en truferas naturales; propuesta 7,1–8,9,
  separada del rango recomendado de cultivo. Fuente y método/profundidad
  disponibles o desconocidos quedan registrados.
- Se conserva la abstención por solapamiento de SoilGrids, no comparación solo
  con la mediana. Merlès fue reproducido en copia temporal con edulis/pinophilus
  desconocidos, sin inferir ausencia. Hospedadores y altitud siguen como revisión
  independiente, no se corrigen ajustando pH al resultado deseado.
- [Tabla, método y siguiente aplicación](mushrooms/prediction-map-species-ph-proposal-es.md).
  [JSON y cuatro comprobaciones aisladas](reports/prediction-map-species-ph-proposal-2026-09-13.json).

## 2026-11-04 - [VIGENTE][METEO] Protección común y traslado revisado por administrador

- Para todas las fuentes, conservar la última ubicación aceptada ante un salto
  superior a 1 km, registrar una excepción y continuar la descarga/archivo.
  Estar dentro de España aproximada ya no autoriza un traslado automático.
- Retirar la excepción sólo cuando metadata original del proveedor vuelva al
  margen aceptado; cachés y pendientes corregidos no son prueba de recuperación.
- Una ubicación nueva estable fuera del margen requiere aceptación explícita
  del administrador. Revisarla desde el mapa y aplicar la decisión al comienzo
  del siguiente runner, con revisión de propuesta y auditoría.
- Resumen final agrupado por fuente, con antigüedad y ambas posiciones; marca
  mínima en GeoJSON y borde ámbar, conservando la geometría aceptada.
- Implementación validada primero en local e incluida en 0.2.341; instalación
  y funcionamiento real confirmados por el usuario el 07/11, sin inspección
  remota independiente. [Contrato y límites](weather-coordinate-protection-es.md),
  [evidencia local](reports/weather-coordinates-local-2026-11-04.md) y
  [release](reports/release-ha-0.2.341-2026-11-07.md).
- Botón de revisión junto al título, sin otra línea; botón/lista ocultos hasta
  640 px por decisión del usuario. Las coordenadas propuestas se señalan con
  una punta anclada al punto exacto; no se difunden en el GeoJSON público.

## 2026-09-13 - [REEMPLAZADA][METEO] Correcciones de coordenadas con destino en España aproximada

Sustituida el 04/11 por protección común de 1 km y aceptación administrativa,
también dentro de España. Lo siguiente documenta el criterio anterior:

- Decisión final explícita: admitir cualquier salto cuyo destino esté dentro
  de la zona aproximada de España, incluidas Baleares y Canarias, también si
  el origen estaba dentro. Reemplaza la propuesta fuera→dentro, aceptada y luego
  corregida por el usuario. Sigue primando la fecha de metadata más reciente.
- Envolventes editables en `rainmapper_core/weather_coordinate_policy.json`,
  sustituibles mediante `Data/weather_coordinate_policy.json`; no fronteras
  administrativas exactas. Registrar los saltos admitidos en el manifiesto.
  Mantener el bloqueo habitual de saltos grandes con destino fuera de la zona.
- Barcelona `ESCAT0800000008011B` reparada en local y HA real a partir del CSV
  confirmado: `41.38,2.16,14m`. Nuevos catálogos, backups pequeños y una sola fila
  modificada en cada entorno. Conservar particiones, receipts y observaciones.
  Erinya `ESCAT2500000025515B` se deja como está hasta que la fuente la corrija.
- Validación: 36 pruebas writer/dataset; comparación de ambos catálogos, hashes,
  particiones, receipts y registros pendientes de Barcelona. No runner operativo,
  entrenamiento, precálculo ni publicación. La política automática sigue solo
  en código local. [Evidencia](reports/weather-coordinate-conflict-2026-09-13.json).

## 2026-09-13 - [VIGENTE][MAPA][TERRENO] Hábitats sin árboles, mezclas y datos editables

- El usuario acepta expresamente candidatas por prado/ribera revisado aunque
  no haya árboles, si la ficha admite ese hábitat. Reemplaza la abstención global
  anterior por falta de hosts; los hospedadores concretos siguen siendo requisitos
  para las especies que los necesitan. Sin hosts ni hábitat: abstención, no 0 %.
- Presentación única **Terreno**: altitud, pH, etiquetas de árboles y hábitats;
  el usuario no tiene que manejar la separación interna de catálogos. Mantener
  IDs distintos internamente evita que «prado» se convierta en pino/roble.
- Las mezclas conservan todos los materiales traducidos y la unión sin duplicados
  de tendencias de suelo revisadas. Son posibilidades del material parental,
  no mediciones del suelo ni pH; no activar vetos, humedad o drenaje inferidos.
- Catálogo y equivalencias permanecen editables: `mushroom_reference_catalogs.json`
  define vocabulario; `mushroom_gis_mappings.json` traduce códigos por fuente,
  edición y campo. Nada de equivalencias científicas incrustadas en Python.
- `exact_value_mapping_groups` almacena una lista de códigos por combinación
  idéntica, sin duplicar targets. 77 reglas para 787 códigos; cinco filas legacy
  conservadas. Máximo 512 reglas y 2.048 referencias acotadas antes de indexar,
  2 MiB/JSON. Revisión extensa fuera del contrato operativo.
- ForestReader y EcologyReader comprueban la misma huella de catálogo; una
  edición intermedia produce `unavailable`, sin usar IDs de semántica obsoleta.
- Evidencia: 74 pruebas Python y Chrome, cuatro puntos reales y POST de preview.
  [Informe](reports/prediction-map-mappings-2026-09-13.json). No motor, jobs o HA.

## 2026-09-13 - [REEMPLAZADA EN PARTE][MAPA][ECOLOGÍA] Hospedadores y abstención

La regla global sin hosts queda reemplazada por la decisión Terreno anterior;
la jerarquía y la exigencia de un hospedador compatible cuando se requiere siguen vigentes.

- Sin hospedador compatible identificado, no incluir la especie que lo requiere.
  Sin ningún host identificado en el punto, ninguna candidata en esta fase,
  incluso si la carencia procede de un hueco cartográfico. Es abstención, no
  ausencia física demostrada ni probabilidad 0 %. Caso del usuario: Avià.
- Padre de **género** ↔ especie admitido en ambos sentidos según el catálogo.
  Ficha pino negro acepta GIS pino negro/pinos, pero no pino rojo. Ficha pinos
  acepta cualquier especie del género. No equiparar hermanos específicos ni
  géneros distintos por familia. Mismo criterio para todas las fichas.
- Basta una alternativa positiva de la ficha; una relación genérica adicional
  amplía admisión. No inferir árboles desde afinidades del hongo o una etiqueta
  genérica de bosque. Conservar IDs/procedencia originales.
- Implementado en `EcologyReader` y preview; 42 pruebas dirigidas + Chrome en
  el incremento. [Diseño](mushrooms/prediction-map-specification-es.md),
  [evidencia](reports/prediction-map-ecology-2026-09-13.json).

## 2026-09-13 - [VIGENTE][MAPA][PERFILES] Ventanas amplias y pH mantenible

- Aplicar por ficha ventanas amplias de meses/asociaciones/altitud/pH utilizables
  de la revisión: unión de alternativas, menor mínimo/mayor máximo documentados.
  Los desconocidos/placeholders no se vuelven ceros ni se inventan óptimos.
- Orientación no es requisito de ninguna especie ahora. Conservar valores y
  pesos existentes; revisar ventanas/orientaciones si los resultados lo requieren.
- `ecology.ph_min/ph_max` en JSON y mantenimiento, V0/Enriched. Vacíos si no hay
  cifras de suelo utilizables; no inferirlos del catálogo genérico o de cultivo.
  Inicialmente ambos null; la decisión posterior aplica 21 rangos provisionales. Un campo vacío sigue sin vetar por pH.
- Filtro actual con pH informado: intervalo superficial contenido admite la
  dimensión, disjunto queda fuera y solapado/incompleto permanece desconocido.
  Es tratamiento operativo revisable, no tolerancia universal demostrada.
- Revisión bibliográfica y segunda pasada ya realizadas; no consultar PDFs,
  webs o LLM por clic. Fichas/catálogos/mappings locales son reglas mantenibles.
- [Revisión y decisiones](mushrooms/prediction-map-species-literature-review-es.md),
  [aplicación/backups](reports/prediction-map-species-windows-2026-09-13.json).

## 2026-09-13 - [REEMPLAZADA][MAPA][ROVELLÓ] Agrupación derivada preservando observaciones

Sustituida por la decisión posterior de filas por especie, al inicio del documento.

- No separar salmonicolor/quieticolor; mantener ficha/ID conjuntos y ventanas amplias.
- Agrupar para el objetivo predictivo Rovelló: deliciosus, sanguifluus, vinosus,
  salmonicolor/quieticolor. Mantener fichas y observaciones originales; derivar
  dataset con miembros versionados y trazabilidad de IDs para futura separación.
- Una curva conjunta si al menos una ficha completa es compatible. No mezclar
  requisitos de diferentes fichas, fusionar observaciones, sumar porcentajes o
  renombrar un modelo entrenado solo con deliciosus como si fuera conjunto.
- Implementación/entrenamiento pendientes; esta decisión no autoriza lanzar jobs.
  Fuente: revisión de especies §8.2 y especificación central.

## 2026-09-13 - [VIGENTE][MAPA][EJECUCIÓN] Motor común y orden de implementación

- Completar terreno/traducciones y compatibilidad antes de probabilidades reales.
  Después integrar el motor existente en servidor local/HA, validarlo y comparar
  el mismo cálculo con worker incluyendo transporte. No duplicar Python.
- Selector Servidor local/Worker; «local» no es navegador. No ejecutar inferencia
  científica en navegador; su IDW de visualización sigue siendo independiente.
- Punto con entradas propias aun dentro de área conocida. Reutilizar selección
  semanal `weekly_lag_event_v2`, familia `lag_event` h1–h7, corte común, veto diario
  sin cambio de familia y fallback existente. Igualdad con inputs/artefactos/
  evidencia iguales, no con el área si las entradas difieren.
- Esto sustituye la exigencia inicial de worker exclusivo para el **nuevo mapa**;
  no modifica por sí solo decisiones del Predictor público existente.
- No adelantar comparación de rendimiento usando tiempos geográficos; no priorizar
  AWS/servidores futuros o migración general SoilGrids sobre este desarrollo.

## 2026-09-13 - [VIGENTE][MAPA][DATOS/UI] Autoridad local y estado de preview

- Catálogo/fichas/mappings en `docker-data/mushroom-data/` son autoridad de trabajo;
  promover al repo/HA explícitamente más adelante. Preservar entradas del usuario.
- Preview sin autenticación real, sin usuarios ficticios en `devices.json`.
  Ajustes de prueba temporales; al integrar, mismo guardado de dispositivo que
  General/IDW/Heatmap. No añadir infraestructura de autenticación para la prueba.
- Cabecera con municipio/coordenadas, altitud/pH y arbolado a ancho completo;
  detalles desplegables. Hasta siete días predictivos; 60 observados visibles,
  motor puede usar más. Sin previsión meteorológica; viento de estación opcional.
- La rama `ecology` presenta candidatas y «Predicción pendiente», no los ejemplos
  que aún conserva el contrato demo. No presentar compatibilidad como porcentaje.
- Huecos forestales aceptados; vegetación/ecología/geología francesa aplazadas.
  Municipio ausente no bloquea por sí solo; ausencia de hosts sí impide candidatas.

## 2026-09-13 - [REEMPLAZADA][MAPA] Repetir revisión antes de avanzar y prioridad SoilGrids

Las indicaciones históricas de «revisar todas las fichas antes de implementar»,
«pH aún sin controles», «ampliar cobertura forestal primero» o «migrar SoilGrids
como P0» no son el punto de continuación. La revisión y ventanas ya se aplicaron;
los huecos se aceptaron. Continúan mappings nuevos, grupo Rovelló y motor local.
La migración SoilGrids conserva su diseño y pruebas pendientes, con menor prioridad.

## 2026-09-13 - [DUDA][MAPA] Validaciones aún abiertas

- Aplicabilidad/evidencia del modelo en puntos nuevos, contrato real y agrupación
  predictiva no están cerrados por disponer de lecturas o candidatas.
- Comprobar coherencia de instantánea de catálogo entre lectores si se edita
  durante una consulta. Completar mappings de hábitat para no ectomicorrícicas.
- Cifras pH ausentes siguen vacías hasta contar con fuente utilizable. Revisión
  futura de ventanas/orientaciones y métricas completas HA/worker pendientes.
- La preview no acredita integración Docker ni aceptación para HA real.

## 2026-09-12 - [VIGENTE][MAPA][DATOS] Municipios locales y exportación portable del worker

- El usuario prefiere descargar términos municipales para resolver pertenencia
  del punto, en lugar de depender de Google. No sustituir municipio por población
  o estación cercana.
- Acepta código/lectores en la imagen y cartografía e índices preparados en
  volumen persistente, con generaciones independientes y conservación al
  actualizar/recrear el contenedor. No reconstruir mapas desde HA real.
- La exportación a otro equipo debe incluir imagen, datos del volumen,
  manifiesto e instalador/restauración del montaje. Una imagen sola no basta.
  Exigir prueba en destino limpio y compatibilidad de arquitectura; separar
  cartografía de credenciales/artefactos privados y conservar coordinadores.
- Implementación de la distribución/exportación pendiente. No se han cambiado
  montajes ni destinos actuales. [Especificación central](mushrooms/prediction-map-specification-es.md#6-cartografía-copias-locales-y-lectores).

## 2026-09-12 - [VIGENTE][MAPA] Inicio técnico y prototipo local separado

- El usuario pide documentar lo acordado y comenzar el trabajo técnico. Se
  inicia el prototipo con respuestas simuladas identificado en la fase B.
- Ruta nueva `/protected/prediction-map/index.html`, misma plantilla y recursos
  meteorológicos; adaptador y módulo opcional separados. Los archivos del visor
  original no se modifican. Diana/dardo debajo de IDW, modal y popup anclado;
  clic y hover sobre estaciones conservan su función meteorológica.
- API administrativa acotada y contrato inicial `prediction_map_point_v1`.
  `demo` entrega ejemplos; `queries` devuelve 503 sin crear trabajos hasta
  integrar el servicio geográfico. `can_use_prediction_map` queda reservado;
  no se cambian usuarios reales ni se permite acceso no administrador.
- Validación dirigida y navegador aislado; sin cambios de HA, servicios, datos,
  cachés GIS ni destinos del worker. La petición no autoriza publicación.
- Estado técnico vigente y evidencia en la
  [especificación central, §5.1 y §9.1](mushrooms/prediction-map-specification-es.md#51-primera-entrega-técnica-local-visor-y-contrato-de-demostración).
  Las notas «sin implementación» inferiores describen sus revisiones previas.

## 2026-09-12 - [VIGENTE][MAPA][UI] Botón debajo de IDW y propuesta de diana con dardo

- Posición acordada: inmediatamente debajo de IDW en la columna derecha de la
  ruta nueva, antes del control de norte. No reordenar los demás controles ni
  modificar la ruta meteorológica actual.
- El usuario prefiere una diana con un dardo. Sustituye la propuesta de seta;
  dibujo final pendiente de prototipo, con SVG monocromo y estilo de los botones
  existentes. Hacer visible el dardo para distinguirlo de los círculos del heatmap.
- Texto de ayuda «Modo predicción» y estado activo identificable. Si IDW está
  oculto, conservar la posición lógica sin hueco y sin ligar ambos permisos.
- [Especificación](mushrooms/prediction-map-specification-es.md#3-un-visor-compartido-y-dos-rutas-iniciales).

## 2026-09-12 - [VIGENTE][MAPA][UI] Conservar clic y hover meteorológicos de estaciones

- El usuario cambia la decisión: en modo predicción, clic sobre estación abre
  el popup meteorológico como ahora; el hover también conserva su popup actual.
  No solicitar predicción ni mostrar modal de cálculo por esas interacciones.
- El clic fuera de estaciones inicia la consulta predictiva; la interacción de
  estación tiene prioridad para evitar dos acciones sobre el mismo evento.
- Se conserva acceso inicial solo para administradores y permiso individual
  preparado para una fase posterior. No cambia el comportamiento de la ruta actual.
- Sustituye la decisión anterior de interpretar el clic de estación como
  predicción. [Especificación vigente](mushrooms/prediction-map-specification-es.md#3-un-visor-compartido-y-dos-rutas-iniciales).
  Solo documentación, sin cambios ejecutables.

## 2026-09-12 - [REEMPLAZADA][MAPA][PERMISOS] Clic de estación y acceso inicial

El acuerdo de clic queda sustituido por la decisión superior; el acceso inicial
solo para administradores se mantiene. Lo siguiente conserva el acuerdo anterior.

- El usuario acepta que, con modo predicción activo, tocar una estación consulte
  el punto sin abrir también el popup meteorológico. Una sola solicitud sigue
  el recorrido modal de espera → popup predictivo.
- Acepta acceso inicial solo para administradores durante las pruebas, preparando
  permiso individual para otros usuarios posteriormente. Aplicar autorización
  también en API/caché; preparar el permiso no habilita todavía a no administradores.
- Al desactivar el modo se recuperan los clics meteorológicos de la ruta nueva;
  la ruta meteorológica actual conserva exactamente su comportamiento.
- Acuerdos incorporados a la [especificación central](mushrooms/prediction-map-specification-es.md#3-un-visor-compartido-y-dos-rutas-iniciales).
  Sin implementación ni cambio de permisos de usuarios reales en esta revisión.

## 2026-09-12 - [VIGENTE][MAPA][UI] Modal visible durante el cálculo

- El usuario pide que al tocar un punto aparezca un modal en pantalla con
  «Calculando predicción…» mientras se obtiene el resultado. Al terminar se
  cierra y el informe aparece en el popup anclado al punto.
- Es una espera transitoria de la ruta nueva, no otro contenedor del resultado.
  Propuesta: cancelación accesible, estados de cola/error, sin porcentajes falsos,
  duplicados o respuestas tardías que reabran el popup. No recargar el mapa.
- [Flujo y aceptación](mushrooms/prediction-map-specification-es.md#4-experiencia-de-consulta-e-informe).
  Documentado, sin implementación.

## 2026-09-12 - [VIGENTE][MAPA][UI] Resultado en popup anclado, estilo Rainmapper

- El usuario precisa que el resultado debe ser un popup que apunte al punto
  tocado, como los popups actuales de Rainmapper. Reemplaza la propuesta de
  panel lateral fijo y ficha inferior móvil; Sporas sigue siendo referencia
  del contenido, no del contenedor o estilo.
- Reutilizar el mecanismo MapLibre existente, con adaptaciones limitadas al
  módulo predictivo de la ruta nueva; no modificar estilos globales, handlers
  o comportamiento del mapa meteorológico actual.
- Propuesta de contenido plegable y tamaño acotado para que curvas, especies y
  meteorología quepan sin ocupar una franja fija. Anclaje, bordes y móvil deben
  validarse en el prototipo. [Especificación](mushrooms/prediction-map-specification-es.md#42-popup-por-especies-anclado-al-punto).

## 2026-09-12 - [VIGENTE][MAPA][UI] Panel inspirado en Sporas y alcance semanal

- El usuario elige un panel similar al de Sporas. Se revisaron su captura y el
  texto del panel abierto en Safari, sin cambiar cuenta ni setales. Organización
  propuesta: lugar/terreno, curvas y lista por especies, meteorología histórica
  y explicación; detalle en la [especificación central](mushrooms/prediction-map-specification-es.md#41-referencia-inspeccionada-y-adaptación-acordada).
- Aclaración posterior: esa referencia afecta al contenido; la presentación
  acordada es un popup anclado con el estilo actual de Rainmapper, no panel lateral.
- Predicción inicial de hasta una semana. Se omite previsión meteorológica por
  ahora; viento se muestra si hay una serie utilizable y se omite si no la hay.
  Los quince días y controles de pronóstico de Sporas no definen nuestro alcance.
- Reutilizar el visor MapLibre y sus funciones, añadiendo el modo predictivo en
  la ruta nueva. El mapa meteorológico actual mantiene su comportamiento.
  Integrar cartografía significa conectar datos científicos al worker, no rehacer
  el mapa visual. Panel y contratos sin implementar; propuesta de detalle en §4.

## 2026-09-12 - [VIGENTE][MAPA][UI] Botón derecho y consulta por especies

- El usuario concreta la interacción inicial: el mismo visor meteorológico
  MapLibre, con la función añadida de predicción y un botón en la derecha,
  junto a las opciones de la aplicación, para entrar en modo predicción.
- En ese modo, tocar un punto muestra la predicción por especies de esa zona.
  El recorrido básico no requiere seleccionar antes una especie/fecha ni abrir
  otro visor. Terreno y meteorología sirven de contexto al resultado principal.
- Se mantienen dos rutas y permisos: el botón nuevo se habilita en la ruta
  nueva; la ruta meteorológica actual conserva exactamente su comportamiento.
- [Especificación central](mushrooms/prediction-map-specification-es.md#4-experiencia-de-consulta-e-informe).
  Diseño funcional acordado, sin código implementado; panel, valores iniciales,
  filtros, detalle de eventos y contratos todavía por concretar.

## 2026-09-11 - [VIGENTE][MAPA][DOCS] Especificación central del Mapa de predicción

- Por indicación del usuario, el diseño tiene una referencia principal:
  [prediction-map-specification-es.md](mushrooms/prediction-map-specification-es.md).
  Debe explicar el producto completo: objetivo, alcance, visor y permisos,
  componentes, datos/lectores, HA–worker, aplicación actual, pruebas y fases.
- Reparto de cálculo, lector SoilGrids y viabilidad quedan como anexos de detalle;
  adquisición/cobertura son evidencia y el seguimiento registra ejecución.
  Conservar esos documentos y sus fuentes; no mantener diseños alternativos.
- Actualizar las decisiones primero en la especificación y sincronizar anexos.
  Distinguir acordado, propuesto y pendiente; documentación no implica código
  implementado, datos instalados, pruebas ejecutadas ni autorización de despliegue.

## 2026-09-11 - [VIGENTE][MAPA][MAPLIBRE] Dos rutas y un único visor modular

- Por indicación del usuario, reutilizar el mismo visor meteorológico: una
  plantilla, núcleo y recursos comunes, sin copiar `app.js` ni mantener dos
  implementaciones. La predicción es un módulo/capa opcional del mismo mapa.
- Conservar inicialmente la URL meteorológica actual con predicción deshabilitada;
  ofrecer una ruta nueva con esa capacidad disponible según permiso del usuario
  e interruptor. Comprobar permisos también en la API y al entregar caché.
- El mapa actual debe conservar exactamente controles, interacciones y
  comportamiento. Las funciones nuevas se habilitan solo en la ruta nueva;
  activarlas en la actual requiere otra decisión expresa del usuario. Una
  diferencia funcional en la ruta actual se considera una regresión a corregir.
- El módulo apagado no añade carga predictiva ni intercepta interacciones;
  desactivarlo detiene sondeo y desvincula solicitudes sin borrar datos.
- HA sirve y coordina; el navegador representa; el worker calcula con mapas
  locales. La ruta nueva podrá converger con la actual habilitando la capacidad,
  sin reescribir el visor ni sustituir el Predictor actual.
- La separación de rutas no elimina riesgos del código común: exigir regresión
  meteorológica, permisos y ciclo de activación en ambas configuraciones.
- [Diseño y pruebas](mushrooms/mushroom-map-compute-data-placement-es.md#dos-rutas-iniciales-y-una-sola-implementación).
  Dirección de diseño acordada; prototipo, integración y publicación pendientes.
  Esta decisión no autoriza migraciones, trabajos ni despliegues.

## 2026-09-11 - [REEMPLAZADA][MAPA][WORKER] Réplicas de mapas y ejecución exclusiva remota

**Reemplazada parcialmente el 13/09:** el nuevo mapa permite servidor local/HA
por elección explícita. Se conservan réplicas locales por ejecutor y preparación
pesada remota; la exigencia de worker exclusivo inferior es histórica.

- Por indicación del usuario, la RPi4 atiende edición acotada y coordinación;
  los workers deben tener localmente los GIS/DEM/SoilGrids necesarios para
  preparar datos, entrenar/precalcular y servir el nuevo mapa por coordenadas.
- El nuevo mapa calcula a demanda en worker; no habrá precálculo de todos los
  puntos de España ni fallback pesado automático a HA. Reutilizar contextos
  válidos no elimina la necesidad de mapas locales para preparar los pendientes.
- Compartir datos significa misma edición y contratos, con copia por máquina
  ejecutora, sin duplicación por job/modelo/especie. Trasladar la autocura pesada
  previa al snapshot al worker; HA valida resultados candidatos y conflictos.
- Reemplaza la propuesta de lector SoilGrids exclusivo de HA. Conserva índices,
  ventanas, límites e integridad fuera de las consultas. La matriz incluye
  edición de observaciones, altitud de fotos, previsualización GIS y herramientas
  de correspondencias, además de entrenamiento, precálculo y mapa.
- Diseño y fases en [reparto HA–worker](mushrooms/mushroom-map-compute-data-placement-es.md).
  Contratos, réplicas e integración sin implementar. No autoriza transferencias,
  trabajos, cambios de URLs, borrados o publicación de HA.

## 2026-09-11 - [VIGENTE][MAPA] Mapa de predicción como desarrollo complementario

- Nombre acordado: **Mapa de predicción**. **Predictor** sigue designando la
  herramienta actual. Alcance inicial Catalunya y preparación de datos españoles.
- Reutilizar fuentes, contextos y modelos donde sean compatibles, sin sustituir
  la selección ni los contratos operativos actuales por esta investigación.
- Separar descripción del terreno, compatibilidad ecológica y probabilidad.
  La evidencia global de especie es la propuesta para seleccionar candidatos
  geográficos; necesita evaluación en lugares nuevos, no acredita por sí sola
  porcentajes de probabilidad en cualquier coordenada.
- Literatura existente como base de hábitat y temporada, diferenciando reglas
  configuradas de estacionalidad aprendida. Horizonte inicial propuesto: siete
  días; quince días con previsión meteorológica requiere contrato y evaluación.
- Referencia: `mushrooms/mushroom-map-point-prediction-feasibility-es.md`.

## 2026-09-11 - [VIGENTE][GIS] Fuentes locales separadas y geología sin dependencia online

- Adquisiciones en `mushroom-map-GIS/`, separadas de `mushroom-GIS`, con README
  junto a cada fuente/descarga. Excluidas de Git y del contexto Docker.
  Scripts y manifiestos locales también quedan excluidos: pendiente decidir su
  conservación/distribución al integrar, sin confundirlos con código versionado.
- Geología descargada para consulta local. Usar ICGC 1:50.000 donde cubra en
  Catalunya y GEODE como fuente española restante, con procedencia explícita.
  No sustituir huecos por el polígono más cercano ni depender de peticiones web
  al pulsar el mapa. Índice GEODE pendiente; no afirmar integración terminada.
- Originales conservados y límites documentados: ausencia GEODE Catalánides,
  una geometría vacía y diccionarios MFE25 variables. `MFE_42` identificado como
  Castilla-La Mancha y carpeta renombrada; nombres internos preservados.
- Referencias: `mushrooms/mushroom-map-gis-downloads-es.md` y
  `mushrooms/mushroom-prediction-map-progress-es.md`.

## 2026-09-11 - [REEMPLAZADA][SOILGRIDS] Propuesta inicial ampliada con textura y carbono

El dimensionado inicial de 99 combinaciones no es el alcance de descarga
aprobado. Lo sustituye retención más pH (63). No se concluye que textura o
carbono carezcan de interés científico; se evita añadir volumen y complejidad
sin una necesidad demostrada para estos dos módulos.

## 2026-09-11 - [VIGENTE][SOILGRIDS] Base compartida mínima y cobertura aceptada

- Conservar las 54 combinaciones de retención que requiere el lector actual;
  añadir nueve de pH superficial (tres profundidades y tres cuantiles).
  Textura/carbono/materia orgánica quedan fuera del alcance nacional inicial.
- Una base local compartida para ambos módulos, evitando dos descargas
  permanentes. Secuencia acordada: descargar, validar, cambiar controladamente
  el lector/referencias, conservar backup temporal y solo después revisar la
  retirada de lo antiguo. La copia de transición no es duplicación permanente.
- El usuario acepta el 2,43 % sin cobertura completa en la auditoría nacional.
  No rellenar ni interpretar ausencias como pH cero. Conservar cobertura parcial;
  controles de pH no permiten generalizar NoData a cualquier cero de retención.
- La migración debe cubrir creación/cambio de áreas y microáreas además de
  consultas del mapa. Preservar contextos actuales antes de retirar referencias.
- Referencias: `mushrooms/mushroom-prediction-map-soilgrids-plan-es.md` y
  `mushrooms/mushroom-prediction-map-soilgrids-coverage-es.md`.

## 2026-09-11 - [VIGENTE][RECURSOS] Lecturas SoilGrids acotadas para RPi4

- Consulta por índice y ventana de las propiedades necesarias; sin escanear el
  país, recalcular hashes completos o lanzar un proceso por capa en cada clic.
- Validación de integridad al incorporar/actualizar la edición; caché acotada
  y reutilización por celda/edición, sin multiplicar grandes datos por día,
  especie o trabajo. Diagnóstico nacional fuera del contrato operativo mínimo.
- El conjunto descargado ocupa 795,5 MB y ningún TIFF supera 4,14 MB. Los
  bloques de 256×256 permiten diseñar lecturas pequeñas, pero no acreditan por
  sí solos consumo total ni latencia aceptable: **RPi4 aún no medida**.
- Validación local proporcional antes de migrar o desplegar; elegir límites
  y dependencias compatibles con HA. GDAL Python del Mac se usó para auditoría,
  no se añadió como dependencia del runtime.

## 2026-09-11 - [DUDA][MAPA] Resoluciones, edición y plazo de rollback pendientes

- Tamaño útil de zona meteorológica IDW pendiente de auditar la red. Terreno
  detallado no equivale a meteorología medida a metros. No se confirmó que
  Sporas use teselas grandes ni su algoritmo interno.
- Retención previa reutilizada junto a nuevas adquisiciones: no se ha
  certificado que todo corresponda a una edición científica homogénea.
- Los 30 días de backup son una propuesta, no un plazo aceptado ni autorización
  para borrado automático. Concretar al preparar la migración.
- Formato del índice, dependencias y presupuesto medible del lector no elegidos.

## 2026-09-11 - [VIGENTE][RELEASE] Referencia de código 0.2.303; no nueva release por GIS

- HEAD y remoto verificados al cierre:
  `fce06dd24507a17071755763cb24fb7da1a4ce85`, release `0.2.303`.
- Publicación, smoke y reconstrucción del worker privado `1.1.1` constan en
  `reports/session-context-before-close-2026-09-11.md`; son evidencia histórica.
  No se revalidaron GHCR ni instalación actual de HA real en el cierre GIS.
- No cambiar el contador de días secos tras las auditorías. No inferir nuevas
  autorizaciones de release, entrenamiento o precálculo del cierre documental.

## 2026-09-11 - [REEMPLAZADA][RELEASE] HA 0.2.302 como última publicación

Sustituida por `0.2.303` como release publicada. Las decisiones funcionales
incluidas se mantienen salvo modificación explícita. Los resultados siguientes
son históricos; la instalación `0.2.302` se comprobó después mediante diagnóstico
persistido, según el archivo de contexto del 11/09.

- Publicación autorizada por el usuario tras aceptar la UI local y cerrar la
  auditoría del contador con la decisión de conservarlo sin cambios.
- Tags GHCR `0.2.302` y `latest` verificados con el mismo índice
  `sha256:cb6b54e9b32727521567ccaedb18dcdaf509a9be6ed710acb0d43a42da058e4e`;
  plataformas `linux/amd64` y `linux/arm64`. Script de publicación terminado
  con código 0. La instalación se confirmó posteriormente mediante diagnóstico
  persistido (evidencia histórica, no comprobación del cierre).
- Incluye continuidad semanal opcional lag h1–h7 con corte común y fallback
  diario auditado; meteorología observada y presentación compacta; intervalo
  mensual Wunderground corregido y contadores de filas totales/actualizadas.
- Smoke completo: 1.384 tests correctos en 57,548 s. Comparación del código
  efectivo: 144 Python de HA y 76 del worker, sin diferencias. Precálculo
  persistido completo: 553 celdas, 61 parejas con familia semanal constante,
  seis con fallback diario y doce sin miembros fuera de temporada.
- Sin entrenamiento ni precálculo nuevo. Worker local conserva `1.1.1`,
  anuncia capacidad semanal v2 y mantiene ambas URL y huellas de configuración.
  No se publica worker en GHCR. Observaciones del usuario excluidas del commit.
- La opción semanal está desactivada por defecto. Su activación requiere un
  worker que anuncie `predictor_weekly_model_selection_v2`.

## 2026-09-11 - [VIGENTE][PREDICTOR] Meteorología observada desde los datos guardados

- El usuario aprueba mostrar el periodo meteorológico y la suma de lluvia del
  resultado seleccionado, con desplegable «Meteorología observada»: barras de
  lluvia y curvas de temperatura/humedad mínimas y máximas, según los datos que
  realmente conserva cada versión. La última lluvia positiva se muestra solo
  cuando existe detalle diario; no se confunde con un evento de al menos 5 mm.
- Versiones con acumulados muestran sus periodos y estadísticas disponibles,
  sin reconstruir días ficticios. Los huecos no equivalen a cero y cortan las
  curvas. No se consulta el tiempo actual del mapa ni se añade viento externo.
- Se mantiene abierto/cerrado al cambiar de fecha mediante `sessionStorage`.
  El registro de listeners pertenece a cada raíz documental, no a `window`:
  las tarjetas semanales sustituyen el documento con `document.open/write`.
  Se verificó el controlador real con tres clics sucesivos, conservando el
  estado elegido y la interacción del gráfico; una navegación completa de
  navegador no sustituye esa prueba.
  Se eliminan la leyenda verde/gris/rayado, la instrucción de tocar/señalar y
  la línea «Última lluvia de al menos 5 mm» de la tarjeta, según las correcciones
  expresas del usuario. Los valores aparecen al interactuar con el gráfico.
- Es solo presentación: no modifica modelos, probabilidades, precálculo ni
  contrato de transporte. Se validaron 341 tests, interacción/navegación en
  Chrome móvil y los 469 resultados persistidos de cinco versiones.
- El usuario ya lanzó el precálculo: revisión 54 activa, política
  `weekly_lag_event_v2`, 553 celdas y 469 miembros del 11 al 17 de septiembre.
  Codex no lanzó trabajos. La auditoría y publicación se completaron después
  en las releases registradas; este punto no queda como pendiente activo.

## 2026-09-11 - [VIGENTE][PREDICTOR] Semana de retardo h1--h7 con corte común; el usuario lanza el precálculo

- El precálculo local confirmó que una única familia puede mantenerse durante
  la semana, pero también que una familia `fixed_gap_7d` aplica a cada fecha su
  propio corte `fecha - 7`.
- En `boletus_aereus/olvan`, el 13 de septiembre corta el día 6 e ignora los
  56,1 mm del día 9, mientras el 16 de septiembre corta el día 9 y sí los ve.
  No falta meteorología: es la semántica correcta del contrato fijo, pero no
  sirve como ancla temporal de una semana emitida de una vez.
- La corrección aceptada e implementada restringe el agregado semanal a una familia
  `lag_event`, mantener versión/perfil/estimador y usar horizontes h1--h7 sobre
  el mismo último día meteorológico completo. `fixed h7` seguirá disponible en
  selección diaria y detalle técnico.
- No se autoriza retargetear `fixed h7` con datos recientes: equivaldría a
  cambiar su contrato de entrenamiento.
- Se conserva la decisión vigente de `daily_fallback` auditado si no existe
  familia común. La aclaración del usuario del 11 de septiembre descarta
  reabrirla como requisito de esta corrección: no se propone abstención semanal
  completa. El fallback diario puede usar `fixed h7` con su corte original,
  pero debe identificarse como excepción sin continuidad ni corte común.
- Revisión de solo lectura del 11 de septiembre: el catálogo sellado local de
  `operational_20260909T184116Z` contiene tres familias `lag_event` comunes para
  Aereus/Olvan, V6w de 30/60/90 días con `smooth_shared_logistic_v1`. Los tres
  artefactos existen y el manifiesto declara h1--h7. Este caso no necesita
  fallback. El plan detallado fue aceptado; pasan 521 pruebas y seis regresiones
  adicionales dentro de cada contenedor reconstruido.
- Se usa política `weekly_lag_event_v2` y capacidad de worker
  `predictor_weekly_model_selection_v2`. El artefacto semanal anterior se
  conserva y se muestra desactualizado con aviso específico; no satisface la
  identidad nueva. Los artefactos diarios conservan su identidad.
- El usuario autoriza implementación, pruebas y reconstrucción de HA local y
  worker, pero ordena detenerse justo antes de lanzar el precálculo: lo lanzará
  él. La validación del nuevo SQLite y cualquier release siguen pendientes.
  No entrenar ni publicar por esta autorización.
- El diagnóstico y la propuesta completa están en
  `docs/mushrooms/mushroom-predictor-weekly-precompute-spec-es.md`.

## 2026-09-10 - [VIGENTE][PREDICTOR] La continuidad semanal es opcional, prioriza cobertura y no cambia de familia ante un veto

- `predictor_weekly_model_selection=false` conserva selección independiente por
  día. Con `true`, cada pareja especie--área usa una familia común durante los
  siete días.
- La selección maximiza primero los días que superan aplicabilidad y desempata
  con evidencia fiable agregada. No optimiza la probabilidad predicha ni cuenta
  simplemente victorias diarias.
- Un veto posterior produce abstención en ese día sin saltar a otra familia.
  Si no existe familia común, la implementación actual usa `daily_fallback` y
  lo deja auditado sin abortar el resto del precálculo.
- La política forma parte de la identidad del SQLite. Cambiarla no requiere
  entrenamiento, pero sí otro precálculo. El worker debe anunciar
  `predictor_weekly_model_selection_v1`.
- Esta decisión está implementada y validada en HA local/worker, pero continúa
  sólo en el worktree posterior a `0.2.301`. La corrección temporal y la
  evolución de capacidad del 11 de septiembre están descritas en la decisión
  anterior; requieren un nuevo precálculo antes de aceptar una release.

## 2026-09-10 - [VIGENTE][WUNDERGROUND] Modos mensual/semanal separados y defensa frente a variantes CDN antiguas

- Los modos API mensual y semanal son mutuamente excluyentes. El mensual es el
  predeterminado; el semanal conserva hoy y los seis días naturales anteriores.
  Un backfill administrativo con fechas explícitas prevalece sobre ambos.
- La semántica mensual acordada es día 1--hoy y, durante los días 1--7, también
  el mes anterior completo. Esta última corrección está en el worktree y aún no
  forma parte de HA real `0.2.301`.
- Cuando el intervalo incluye hoy, el cliente detecta antigüedad mediante el
  timestamp real de observación, prueba variantes de `Accept-Encoding` y guarda
  sólo la respuesta más reciente. Si todas son antiguas, lo registra; el
  scraper HTML permanece como fallback final.
- El orden de `gzip`, `identity` y `deflate` es configurable mediante una
  permutación cerrada validada al guardar y al arrancar. No se declara un
  encoding permanentemente correcto: Weather.com puede cambiar qué variante
  de caché está fresca.

## 2026-09-10 - [VIGENTE][OBSERVABILIDAD] Total y actualización son contadores distintos; los precálculos recientes comparten límite ligero

- `total_rows` representa las filas conservadas tras archivar y `updated_rows`
  las filas aportadas por el lote pendiente. `rows` se mantiene como alias
  compatible del total.
- Los contadores ya calculados por el archivador se publican en
  `source_status.json`; el panel no debe volver a recorrer los CSV para
  obtenerlos.
- Al activar un precálculo nuevo no se eliminan de `Trabajos recientes` todos
  los automáticos terminales anteriores. Comparten la retención ligera global
  de 50 trabajos; la retención de SQLite y otros artefactos pesados es otra
  política.
- La retención ligera está publicada en `0.2.301`; las dos columnas de filas
  están implementadas y probadas en local, pendientes de release.

## 2026-09-09 - [VIGENTE][GIS] RGE ALTI Francia es el cuarto fallback DEM y el worker reutiliza el dataset por contenido

- La cadena operativa es Catalunya 5 m, Andorra 5 m, IGN MDT25 de
  Puertomingalvo y RGE ALTI Francia 5 m. La primera muestra válida decide.
- El TIFF francés definitivo usa EPSG:2154 y SHA-256
  `3e86d6c2ee4e3677dd895de369045b8f49c02a23902771692177b7a60256860f`.
  HA local obtuvo muestras válidas de altitud, pendiente y orientación en las
  microáreas francesas probadas.
- El snapshot incluye el DEM francés sólo si existe. Al cambiar la generación,
  el worker enlaza objetos GIS idénticos por SHA-256 y descarga únicamente los
  ausentes; una nueva identidad lógica no implica duplicar físicamente todos
  los ficheros.
- Infoclimat no se incorpora como fuente nueva inicial porque su cobertura útil
  en Font-Romeu--Quérigut no justifica otra integración. Meteo-France queda como
  diseño pendiente de decidir frente a la cobertura Wunderground existente.

## 2026-09-10 - [VIGENTE][RELEASE] HA 0.2.301 publicada e instalada

- HA `0.2.301` reemplaza a `0.2.300` y `0.2.298`. Los tags GHCR `0.2.301` y
  `latest` comparten el índice
  `sha256:bd89eb8635827e1f0403505bc06a6d9ce02e5797348e7ab44a9b88e73badc8ba`
  con manifests `linux/amd64` y `linux/arm64`.
- Añade el orden configurable de variantes de caché Wunderground y conserva el
  historial ligero de precálculos automáticos anteriores.
- El panel y el log de HA real mostraron `0.2.301`; el usuario confirmó runner,
  entrenamiento y precálculo posteriores correctos.
- El worker sigue una secuencia independiente y permanece en `1.1.1`; no se
  publica mediante GHCR.
- Los cambios posteriores de selección semanal, contadores de filas y rango
  mensual están sólo en el worktree/local y no forman parte de esta release.

## 2026-09-08 - [REEMPLAZADA][RELEASE] HA 0.2.298 y alta automática de especies

- GHCR `0.2.298` y `latest` comparten el índice
  `sha256:0c0bb47d532146c9cfed16f02de277c27c917207a5765c032c44b9933e0f2785`
  con manifests `linux/amd64` y `linux/arm64`. Esta decisión reemplaza como
  release vigente la 0.2.297.
- Cuando una especie entra por primera vez, V2--V4 y V6 reciben las
  configuraciones declaradas ya vigentes. Las 12 combinaciones V5 eligen con la
  partición de entrenamiento y registran el fallback conservador si la
  selección interna no es posible.
- El catálogo de tuning resultante forma parte del batch operativo, se verifica
  durante el transporte y se reutiliza. Los huecos parciales de una especie ya
  conocida y las formas nuevas de versión/perfil/estimador no se rellenan de
  forma implícita: fallan cerradas y requieren una decisión explícita.
- El circuito local terminó con 714/714 ajustes, nueve especies y precálculo
  activo de 462 miembros. El smoke de release pasó 1.335 pruebas.
- La release fue reemplazada por `0.2.300` y después `0.2.301`; la decisión de
  alta automática y persistencia del catálogo de tuning continúa vigente.

## 2026-09-08 - [REEMPLAZADA][RELEASE] HA 0.2.297 y worker local 1.1.0

- La release fuente está en `inicial`, commit
  `6055dabc72a2ac7837a297f27cf905251d8fe2ae`. GHCR `0.2.297` y `latest`
  comparten el índice
  `sha256:07d3eb86efcfc2e6ba2ed02193c19d1503efba021a6256c95b858d71e24fcbfe`
  con manifests `linux/amd64` y `linux/arm64`.
- HA local se reconstruyó y recreó desde ese HEAD. La imagen y el contenedor
  declaran 0.2.297, la UI responde y las huellas de cinco ficheros ejecutables
  centrales coinciden con el workspace.
- El worker se versiona independientemente como `1.1.0`, permanece como imagen
  privada local y no se publica en GHCR. Conserva sus dos coordinadores y el
  runtime lógico aislado por asociación.
- No se ha verificado en este cierre qué versión ejecuta HA real. Instalar y
  comprobar 0.2.297 sigue siendo una acción posterior del usuario.
- Esta decisión reemplaza como release vigente la 0.2.296 del 7 de septiembre.

## 2026-09-08 - [VIGENTE][PREDICTOR] Una candidata hold-out constante no puede participar en selección ni precálculo

- La degeneración se determina por `split_id`, especie y candidata exacta
  —versión, perfil, contrato, horizonte y estimador—, no por el nombre de la
  familia algorítmica ni por la existencia de coeficientes visibles.
- Con al menos dos predicciones hold-out y rango máximo menos mínimo
  `<= 0,000001`, la evaluación queda marcada como constante. La selección
  sellada excluye esa candidata para toda la especie y el selector operativo
  vuelve a comprobar el veto como defensa.
- Random Forest, KNN y otros modelos sin coeficiente global siguen siendo aptos
  si sus predicciones varían. Un vector de coeficientes cero es una señal para
  inspeccionar, no el criterio operativo universal.
- La regla se calcula durante entrenamiento y se consume durante precálculo; no
  añade análisis ni latencia a la consulta. Activarla exige reentrenamiento y un
  precálculo nuevo, ya completados para la generación actual.
- La auditoría de la generación promovida encontró cero constantes entre las
  280 selecciones selladas y cero entre los 420 miembros precalculados.

## 2026-09-08 - [VIGENTE][ARQUITECTURA][MODELOS] El Explorador es una aplicación de solo lectura alojada en el worker

- El Explorador vive en `rainmapper_core/mushroom_model_explorer.py` y se monta
  en `/models` dentro del servidor HTTP del worker. También conserva un
  entrypoint autónomo para poder separarlo en otro proceso si fuera necesario.
- La navegación por runtime, batch, especie, versión, contrato, perfil y
  algoritmo solo lee catálogo y manifiestos. El bundle elegido se carga, con
  SHA-256 verificado y sin caché compartida, únicamente después de solicitar la
  inspección.
- La UI muestra la estructura que realmente expone el estimador: coeficientes,
  importancias o ausencia de peso global, además de rangos y configuración. No
  inventa dirección para algoritmos que no la proporcionan ni presenta pesos
  como causalidad.
- No existe todavía integración ni enlace desde HA; esa posible entrada queda
  separada de la aplicación inspectora.

## 2026-09-08 - [VIGENTE][ARQUITECTURA][INTEGRIDAD] Optimizar transferencias sin retirar validación semántica ni promoción atómica

- El objetivo es reducir lecturas, buffers y escrituras en la Raspberry Pi 4,
  calculando tamaño y SHA-256 mientras se transmite o recibe cuando el protocolo
  lo permita.
- Deben mantenerse autenticación y autorización previas, límites, fichero
  temporal, identidad del job/artefacto, validación semántica, reintentos
  idempotentes y `os.replace`. El hash prueba identidad de bytes; no sustituye
  esquema, cardinalidad, contexto ni propiedad del job.
- HA -> worker ya hashea mientras descarga. Worker -> HA todavía contiene
  cuerpos completos en memoria y al menos un rehash evitable en la publicación
  del SQLite. Los bundles multiversión también materializan buffers y hacen
  `fsync` por miembro.
- Antes de implementar se medirán en HA real lectura de red, hash/escritura,
  `fsync`, validación y promoción. El coste dominante de los cientos de `fsync`
  es una duda pendiente, no una conclusión.
- No se acepta una caché ingenua basada solo en tamaño y `mtime`. La propuesta y
  pruebas de fallo requeridas están en
  `docs/mushrooms/mushroom-worker-streaming-integrity-performance-handoff-es.md`.

## 2026-09-07 - [DUDA][PREDICTOR] Revisar el bloqueo por aplicabilidad y mostrar la probabilidad vetada

- El caso de control es Rovelló / Els Ports / 2026-09-07, inspeccionado en el
  SQLite activo del worker. LR-V3 `h1` existe y calcula `0,000016`
  (`0,0016 %`), pero la selección termina en abstención.
- La aplicabilidad bloquea dos de 27 variables: humedad máxima de 8--14 días
  `88,062 %` frente al mínimo aprendido `89,001 %` (`4,451` desviaciones) y
  temperatura máxima de 7 días `33,151 °C` frente al máximo aprendido
  `30,933 °C` (`3,015` desviaciones).
- Se considera dudoso que una diferencia absoluta inferior a un punto de
  humedad pueda vetar por sí sola. La temperatura por encima de 30 °C y más de
  dos grados fuera del rango sí puede representar una extrapolación material.
  Esta apreciación no modifica todavía ninguna regla.
- La probabilidad extremadamente baja hace que el veto no cambie la decisión
  práctica del caso, pero ocultarla impide entender qué calculó el modelo. Se
  evaluará mostrarla con una marca inequívoca de `abstención`, sin usarla como
  recomendación, color operativo ni ranking.
- Antes de cambiar el bloqueo se exige una auditoría multiespecie que separe
  tolerancia absoluta, desviación normalizada, naturaleza de la variable y
  dirección de la extrapolación. No se aprueba ampliar límites globales.
- La UI debe diferenciar `modelo no disponible` de `modelo disponible pero
  rechazado por aplicabilidad`; el texto actual mezcla ambos motivos.

## 2026-09-07 - [VIGENTE][WORKER] Cada coordinador conserva su runtime lógico y comparte objetos por contenido

- Una instalación multicoordinador no puede alternar un único puntero de
  runtime entre coordinadores. Cada asociación mantiene su propio árbol lógico
  y su propio `current`.
- Para no duplicar en disco los mismos modelos, meteorología y catálogos, todos
  los árboles reutilizan un almacén físico común direccionado por SHA-256. La
  sincronización está serializada y solo elimina objetos que ya no tienen
  referencias.
- Por compatibilidad, el coordinador principal conserva la raíz histórica de
  runtime; los coordinadores adicionales usan
  `predictor-runtime/coordinators/<coordinator_id>/`. El almacén compartido es
  `predictor-runtime/objects/`.
- La implementación y sus pruebas están en el worktree y en la imagen privada
  local `1.1.0`, commit `6055dab`. El circuito completo con ambos coordinadores
  quedó validado; solo continúa pendiente la administración CLI por
  `coordinator_id`.
- Ninguna operación sobre caché o versión autoriza a cambiar IP, URL, hostname,
  token o asociación de un coordinador.

## 2026-09-07 - [REEMPLAZADA][RELEASE] HA 0.2.296 publicada e instalada

- HA `0.2.296` está en `inicial` mediante el commit `52d7d3e`. Los tags GHCR
  `0.2.296` y `latest` comparten el digest
  `sha256:877f1b369daed6f6cffdcbf1e512ef572d318244077988eb5016e1f4c9d30919`
  y contienen manifests `linux/amd64` y `linux/arm64`.
- Conserva como fallback explícitamente desactualizado el último precálculo
  autocontenido mientras se sustituye el runtime; la fecha de inicio del SQLite
  no lo invalida si hoy sigue dentro de su cobertura y las identidades son
  compatibles.
- Las vistas del Predictor leen respuestas selladas e indexadas sin recomponer
  miembros ni repetir validaciones profundas por consulta. `Consultar fecha`
  sigue mostrando el detalle de versiones porque allí contiene información.
- Evita volver a encolar una petición de precálculo que ya fue publicada aunque
  su job histórico se haya compactado.
- El usuario confirmó la instalación real, la finalización del precálculo y la
  disponibilidad de predicciones. HA local fue reconstruida con la misma
  versión.
- Reemplazada el 8 de septiembre por HA 0.2.297.

## 2026-09-06 - [REEMPLAZADA][RELEASE] HA 0.2.293 publicada y worker privado 1.0.39

- HA `0.2.292` se construyó y publicó antes de implementar el KNN suavizado y
  el formato `>99 %`/`<1 %`. No se instalará como si contuviera esos cambios.
- HA `0.2.293` se publicó después de materializar y auditar en local el
  entrenamiento y el precálculo. Los tags `0.2.293` y `latest` comparten el
  digest `sha256:3dce0e5cecec99645f89313925d93cf6ff594711a383fa413d13ba276bc57e03`
  y contienen manifests `linux/amd64` y `linux/arm64`.
- El worker privado local se reconstruyó como `1.0.39`, incluyendo el módulo
  `mushroom_ml_probability_calibration.py`. Quedó healthy e idle con imagen
  `sha256:55849222b054c6cc66d29541d3f5a678001c86e1c86134f3f59fb2f1e9316ef0`,
  conservando volumen, identidad, emparejamiento y cachés.
- El cierre incluye un único commit y push Git selectivos de la release,
  excluyendo `mushroom-data/mushroom_observations.json`. No se instaló HA real.

## 2026-09-06 - [VIGENTE][PREDICTOR] El KNN suavizado sustituye al KNN crudo en nuevos entrenamientos

- La salida operativa de KNN aplica `(7p + 1) / 9`. La decisión se apoya en
  evaluación fuera de muestra agrupada: Brier `0,1618 → 0,1554`, ECE
  `0,1310 → 0,0821`, log-loss `2,1054 → 0,4863` y ROC-AUC sin cambios.
- `knn_distance_beta_smoothed_v2` es el único KNN de la lista activa. No se
  mantienen dos variantes compitiendo ni se requiere otra comparación para
  adoptarlo. `knn_distance_v1` se conserva solo para leer y auditar generaciones
  históricas.
- La transformación forma parte de la clase serializada y se usa igual en
  entrenamiento, hold-out e inferencia. Cambiar el identificador evita atribuir
  semántica nueva a artefactos históricos con el mismo nombre.
- El registro empaquetado sustituye el ID en V2, V3 y V4. Al sembrar una
  instalación existente se refrescan definiciones, pero se preservan estados y
  generaciones instaladas.
- La UI muestra `>99 %` o `<1 %` cuando el redondeo produciría una certeza
  predictiva. Los porcentajes observados, por ejemplo `100 % (13/13)`, siguen
  siendo exactos porque describen un recuento, no una probabilidad futura.
- La implementación no queda activa en una generación hasta reconstruir HA y
  reentrenar. Después se requiere un precálculo nuevo. Esta decisión no autoriza
  por sí sola build, entrenamiento, precálculo ni release.

## 2026-09-06 - [VIGENTE][PREDICTOR] Fallback sellado y timing desconocido no forman una ventana biológica

- Se mantiene el fallback sellado por aplicabilidad: si el primer candidato
  estadísticamente fiable está fuera de dominio, se usa el siguiente candidato
  aplicable de la misma cadena; si no hay ninguno, se abstiene.
- Una desviación exclusivamente de precipitación se muestra como advertencia y
  no veta por sí sola. Los demás motivos de aplicabilidad conservan su función.
- En Rovelló, los cuatro límites de retardo a cero son placeholders y el payload
  declara `fruiting_timing=unknown`. La antigua UI los interpretaba erróneamente
  como una ventana real. La ausencia actual del texto es correcta y no es una
  pérdida de datos del precálculo.
- No se rellenarán esos límites con cifras ad hoc ni de Sporas.io. Una futura
  indicación «activa/terminando» deberá llamarse tendencia predictiva, derivarse
  de las probabilidades aprendidas del horizonte y mantenerse diagnóstica bajo
  `MOD_0001`.

## 2026-09-05 - [REEMPLAZADA][PREDICTOR] Fallback sellado por aplicabilidad y ventana solo diagnóstica

- La selección de entrenamiento publica, además del ganador, la cadena completa
  de candidatos estadísticamente elegibles en su orden de fiabilidad. Si las
  features actuales dejan fuera de dominio al ganador, el runtime usa el primer
  candidato posterior aplicable; nunca el de mayor probabilidad puntual.
- La trazabilidad distingue candidato preferido y efectivo, posición del
  fallback, razones de rechazo y evidencia del modelo efectivamente usado. Si
  toda la cadena falla, se mantiene la abstención.
- Este fallback no cambia el ámbito de evidencia: una selección
  `species_fallback` sigue siendo global de esa especie y la probabilidad se
  calcula con las features del área consultada. No existe fallback entre
  especies.
- La ventana de fructificación tras lluvia vuelve a mostrarse como diagnóstico
  orientativo. Compara los días desde el episodio de al menos 5 mm con los
  intervalos configurados para la especie; no es una feature aprendida y, bajo
  `MOD_0001`, no modifica probabilidad, veredicto, color, ranking ni
  aplicabilidad.
- Los catálogos ya instalados, que solo contienen el ganador, conservan el
  comportamiento anterior. Activar la cadena requiere un entrenamiento y un
  precálculo nuevos; esta decisión no los autoriza por sí misma.
- Reemplazada por la decisión del 2026-09-06: el fallback continúa vigente,
  pero no se muestra una ventana cuando sus límites son placeholders y el
  timing es desconocido.

## 2026-09-05 - [VIGENTE][PREDICTOR] No cambiar todavía la racha seca a 1 mm

- La prueba controlada D0/D1/D2 no demuestra una mejora estable al tratar como
  seco todo día con menos de 1 mm. Esa definición es intuitivamente más robusta
  frente a trazas, pero mejora unas combinaciones y empeora otras.
- Las cantidades inferiores a 1 mm se conservan siempre en lluvia continua,
  acumulados y estado hídrico. La duda afecta solo al contador binario de días
  secos.
- Para un contrato futuro, la hipótesis preferida es probar la ausencia del
  contador explícito y dejar que los modelos aprendan la sequedad desde las
  variables continuas. Se repetirá frente a D0 y D1 cuando entren nuevos grupos
  independientes; no se modifican ahora V2--V6.

## 2026-09-04 - [VIGENTE][PREDICTOR][MOD_0001] La ecología queda como diagnóstico y no como veto

- Las reglas deterministas de ventana tras lluvia, temperatura y compatibilidad
  ecológica dejan de modificar el dictamen, el color o la probabilidad aprendida
  por el modelo. Esto se aplica de forma transversal a todas las versiones y
  vistas, no únicamente al caso que originó la revisión.
- Los cálculos y metadatos no se eliminan: permanecen disponibles para auditoría
  y para una posible reintroducción basada en evidencia. Los puntos de código y
  pruebas se localizan buscando `MOD_0001`.
- El motivo es que Rainmapper ya limita sus predicciones a combinaciones
  especie/área confirmadas y pretende aprender de las observaciones la relación
  temporal con lluvia, temperatura y demás variables. Un veto externo no es
  defendible hasta demostrar que corrige errores fuera de muestra y no duplica
  o contradice la señal aprendida.
- Reintroducir una regla requerirá definición auditable, ablaciones con los
  mismos grupos hold-out y validación prospectiva. La especificación vinculada
  es `docs/mushrooms/mushroom-predictor-reliability-selection-spec-es.md`.

## 2026-09-04 - [DUDA][PREDICTOR] Señal hídrica antecedente

- «Lluvia de activación» no se adopta como concepto causal. Se usará
  provisionalmente «señal hídrica antecedente» hasta definir periodo, fuente,
  acumulación, umbrales, cobertura, incertidumbre y transformación.
- Sporas.io sirve para descubrir preguntas y contrastar la presentación, pero
  no es ground truth. Sus ejemplos observados no permiten reconstruir de forma
  independiente algunos acumulados, altitudes ni probabilidades a partir de las
  estaciones visibles y la documentación pública.
- Las divergencias entre sistemas tampoco validan ni refutan por sí solas a
  Rainmapper. El caso Rovelló/Riu de Cerdanya —100 % con fallback global de
  especie frente a 9,5 % externo— queda como caso centinela para auditar
  features efectivas, extrapolación, saturación y calibración.
- La investigación y sus condiciones de salida están documentadas en
  `docs/mushrooms/literature/sporas_especies_informe_rainmapper.md` y en la
  especificación del selector fiable.
- La duda sobre calibración extrema de KNN quedó resuelta por la decisión del
  2026-09-06; continúa abierta únicamente la definición de señal hídrica
  antecedente.

## 2026-09-04 - [VIGENTE][PREDICTOR] Área y especie compiten con la misma métrica

- El selector calcula primero el mejor candidato elegible de área y el mejor
  candidato elegible global de especie, y compara entre ambos el mismo límite
  inferior de Wilson al 95 %. La especie sustituye al área solo si su límite es
  estrictamente mayor; un empate conserva el candidato territorial.
- Se elimina la antigua prioridad incondicional del área. Ser territorial no
  añade una bonificación ni justifica retener evidencia conservadora inferior.
  Si ninguno es elegible, se mantiene la abstención.
- El contrato de selección pasa de `1.1` a `1.2`, por lo que un catálogo anterior
  no puede reutilizarse silenciosamente: hace falta un entrenamiento nuevo y,
  después, un precálculo nuevo.
- La UI distingue `Acierto observado` del `Límite conservador (95 %)`. El segundo
  es el suelo estadístico usado para seleccionar, no una probabilidad de la
  predicción ni un porcentaje observado adicional.

## 2026-09-02 - [VIGENTE][PREDICTOR] La selección fiable se sella durante entrenamiento

- Cada combinación operativa de especie/área resolverá un único candidato
  completo —versión, perfil/ventana, familia temporal, horizonte y estimador— a
  partir de la evidencia hold-out producida por el entrenamiento.
- La selección se calcula una vez, se publica dentro de
  `quality-catalog.json` y se activa atómicamente con los modelos que
  referencia. El precálculo semanal la consume sin reevaluar ni ordenar
  candidatos, y la UI se limita a mostrar la probabilidad elegida y su
  trazabilidad.
- La evidencia insuficiente de un área permite únicamente el fallback sellado
  de la misma especie; si tampoco existe un candidato global elegible, el
  sistema se abstiene. No habrá fallback entre especies ni selección por el
  mayor porcentaje aislado.
- La selección reutiliza las probabilidades hold-out ya calculadas: no ajusta
  modelos, no ejecuta inferencias adicionales y no explora combinaciones. Un
  nuevo precálculo conserva los candidatos mientras no cambie la publicación
  científica del entrenamiento.
- El objetivo principal es acertar de forma demostrada cuando el candidato
  recomienda salir. Cada observación se compara individualmente con su
  predicción y Wilson al 95 % sobre esas recomendaciones es el criterio
  conservador principal. Retirar `validation_group_id` completos mide
  sensibilidad, pero no cambia métricas, gates ni ranking. Las sumas actuales de
  varios `evaluated_count` no son soporte científico. La mejora estricta de
  Brier frente a prevalencia es el control objetivo de utilidad; ROC-AUC,
  recall, cobertura y calibración quedan como diagnóstico o desempates.
- El split autoritativo es `fruiting_groups_14d`. No habrá mínimos manuales de
  observaciones, recomendaciones de salida o recall: Wilson penaliza de forma
  continua la evidencia pequeña y se reajusta al crecer el corpus. Siguen siendo
  obligatorias las condiciones matemáticas y estructurales: población
  comparable, ambas clases, al menos una recomendación favorable,
  probabilidades válidas y Brier mejor que prevalencia. La especificación es
  `docs/mushrooms/mushroom-predictor-reliability-selection-spec-es.md`.
- La granularidad territorial termina en `area_id`; no se seleccionan candidatos
  por microárea. `observation_id` identifica el resultado puntuado y
  `validation_group_id` se usa como bloque de dependencia, no como una etiqueta
  binaria agregada.
- Los splits son contratos de validación incompatibles y nunca se acumulan. La
  auditoría del batch local demostró que el catálogo `1.1` instalado los mezcla.
  El productor queda corregido para incluir `split_id` en la clave y cada
  entrada, rechazar filas sin split y resolver lookups explícitos. Los contratos
  distintos permanecen disponibles solo para diagnóstico; el catálogo instalado
  no cambia sin un nuevo entrenamiento.

## 2026-09-02 - [VIGENTE][PREDICTOR] Un cambio incompatible del esquema de publicación exige reentrenamiento

- El último precálculo completo solo se reutiliza cuando su contrato y la
  publicación runtime son compatibles con el lector instalado. La continuidad
  frente a cambios de fingerprint no equivale a compatibilidad automática
  entre esquemas.
- HA `0.2.291` exige publicación runtime `1.2`; el runtime real montado seguía
  en `1.1`. Aunque `active.sqlite3` era completo y el lector podía encontrar la
  petición, `render_mushroom_predictor` rechazaba primero el manifiesto antiguo
  y no llegaba al lookup. No era un fallo del traslado `/share` → `/media`.
- Se mantiene deliberadamente la política estricta. Ante un cambio de esquema,
  el orden operativo es: reentrenamiento completo, publicación del runtime
  nuevo y precálculo semanal posterior. El schedule cada tres horas puede
  realizar el último paso una vez reactivado.
- No se añade compatibilidad `1.1` → `1.2` por ahora. Sí queda pendiente que la
  UI distinga `runtime requiere reentrenamiento` de `no existe precálculo`, para
  no inducir a ejecutar las tareas en el orden equivocado.

## 2026-09-02 - [VIGENTE][PREDICTOR] Historial en HA se sustituirá por evaluación persistida del entrenamiento

- El SQLite semanal precalcula únicamente `recommender`, `week` y `query`.
  `history` queda fuera; como HA real no ejecuta inferencia en línea, el
  Historial retrospectivo actual no está disponible allí y un precálculo
  semanal nuevo no lo solucionará.
- La sustitución leerá `quality-catalog.json` del batch instalado y mostrará
  cada candidato de forma indivisible por snapshot, split, especie, versión,
  perfil/ventana, familia temporal, horizonte y estimador. No agregará matrices
  de candidatos distintos.
- Las cinco cifras visibles serán casos probados, favorables acertados,
  favorables encontrados, desfavorables acertados y desfavorables encontrados,
  con porcentaje y fracción. Soporte, comparabilidad, abstención, Brier,
  ROC-AUC y evidencia impedirán elegir ganadores triviales o incomparables.
- El evaluador podrá ordenar según distintos objetivos informativos, pero la
  selección operativa se sella durante entrenamiento según la decisión y la
  especificación posteriores. Esa selección no es el puntero global de UI
  `preferred_version_id` y no debe reutilizarlo silenciosamente.
- Las fichas hold-out y la lista retrospectiva actuales no son comparables:
  las primeras agregan ganadores operativos y la segunda combina predicciones
  sobre otra población. La lista no será fuente del ranking futuro.

## 2026-09-02 - [VIGENTE][RELEASE] HA 0.2.291 y worker privado 1.0.37

- HA `0.2.291` y `latest` se publicaron con el mismo índice OCI
  `sha256:59264468522dfeb46e6e9530636b1904e51ec851449d12c7d75f7d6d86cdf45d`
  y manifests `linux/amd64` y `linux/arm64`.
- El worker no se publica. Se reconstruyó localmente como `1.0.37` y quedó
  healthy/idle, conservando identidad y volumen, con dataset GIS y caché del
  Predictor válidos.
- El gate final superó 1.229 pruebas y el smoke completo. La prueba servida
  reutilizó un precálculo anterior desactualizado con fecha/hora visible y sin
  cálculo nuevo. No se lanzó ni monitorizó otro precálculo durante la release.
- El alcance incluye Predictor multiversión en las tres vistas operativas,
  preferencia independiente, corrección local del Historial y sus métricas
  hold-out, y la prohibición de cálculo online automático en HA real. Historial
  no forma parte del precálculo semanal y por ello no está disponible en HA
  real bajo esta política; se reemplazará según la decisión anterior.

## 2026-09-01 - [REEMPLAZADA][PREDICTOR] La preferida no forma parte de la identidad científica

- La versión preferida es únicamente el valor operativo por defecto de la UI.
  El precálculo ya contiene todas las versiones operativas instaladas, por lo
  que mover la preferencia V4→V6→V4 no cambia modelos, meteorología ni
  predicciones almacenadas.
- `Usar como preferida` persiste el puntero y libera la caché de instancias del
  Predictor, pero no republica el runtime, no cambia su fingerprint y no marca
  el precálculo como desactualizado.
- El runtime incluye una copia canónica del registro con un valor interno
  estable para las rutas que aún requieren un default. Mover el puntero de UI
  no cambia esa copia; sólo cambia si deja de ser una versión instalada. No se
  crea una segunda identidad ni una capa de compatibilidad: sigue existiendo
  una sola huella de runtime.
- Los cambios científicos reales —modelos o generaciones instaladas,
  meteorología, perfiles, features, áreas o estaciones— siguen cambiando esa
  huella. Los avisos de entrenamiento o precálculo desactualizados se
  conservan.
- El esquema interno de publicación pasa a `1.2` para descartar una vez la
  publicación local anterior. No cambia el contrato de manifiesto que consume
  el worker.

## 2026-09-01 - [VIGENTE][PREDICTOR] Continuidad con precálculo anterior y HA real sin cálculo local

- Mientras se construye un sustituto, el último SQLite compatible seguirá
  sirviendo respuestas completas aunque su fingerprint ya no sea el vigente.
  La UI mostrará su fecha/hora, `Necesita actualizarse`, el motivo conocido y
  si la actualización ya está pendiente o en ejecución.
- La diferencia de modelos o meteorología convierte el resultado en
  `desactualizado`; no autoriza a mezclar filas, omitir versiones solicitadas ni
  aceptar un fichero corrupto, incompatible o fuera de cobertura.
- En HA real el servidor no invocará cálculo científico local. Tras un miss solo
  mostrará indisponibilidad y tampoco creará automáticamente un trabajo remoto.
  Una posible acción manual futura deberá elegir explícitamente un worker.
  MapLibre será de solo lectura y no creará trabajos.
- Implementado en el worktree: `lookup_active_artifact` intenta leer el SQLite
  íntegro aunque su fingerprint sea anterior; un hit se marca
  `outdated_used`, muestra la fecha/hora operativa del fichero y evita toda
  inferencia. Esto presupone que la publicación runtime y el artefacto usan
  esquemas aceptados por el lector; la decisión del 2026-09-02 gobierna los
  cambios incompatibles. Fuera del laboratorio local, cualquier miss termina
  antes de la selección de ejecutor.

## 2026-09-01 - [VIGENTE][PREDICTOR] Multiversión coherente en las tres vistas operativas

- `Esta semana`, `Por especie` y `Consultar fecha` comparten selección de
  versiones, gates, ranking por escenario y trazabilidad. La selección viajará
  al cambiar de pestaña, día, especie, área o ficha.
- El recomendador continúa siendo global y puede elegir especies diferentes por
  día; la selección multiversión define con qué versiones se evalúan todos los
  candidatos. MapLibre consumirá la misma identidad.
- Elegir versiones para una consulta no cambia la preferida. La acción separada
  `Usar como preferida` sí persiste el puntero operativo.
- El SQLite semanal guarda los miembros de todas las versiones operativas. El
  lector compone desde esos miembros cualquier subconjunto representado para
  las tres vistas; no mantiene respuestas duplicadas para cada combinación ni
  vuelve a inferir. Implementado, probado, validado visualmente y publicado en
  HA `0.2.291`.

## 2026-09-01 - [VIGENTE][PREDICTOR] El recomendador semanal tiene identidad global

- `Esta semana` evalúa todas las especies entrenadas; la especie seleccionada
  que llega desde otra pestaña es estado de navegación y no identidad
  científica. `Por especie` sí conserva la especie en su identidad.
- El artefacto almacena una sola respuesta global usando una especie canónica.
  El lookup debe canonizar cualquier otra especie antes de buscar y restaurarla
  únicamente en la petición reflejada por la UI.
- La identidad del artefacto ancla una semana completa en su `issue_date`,
  mientras la UI expresa el día desde el que se abre. Durante la cobertura
  vigente, el lookup usa el ancla semanal para localizar cualquier respuesta y
  conserva el `issue_date` solicitado en la respuesta reflejada. Sin esta
  normalización, un artefacto válido dejaba de tener hits al día siguiente.
- Diagnóstico real: un falso `request_not_precomputed` ejecutó 203,986 s en HA;
  otra petición esperó 72,076 s el bloqueo global. El cliente agotó su espera,
  pero el cálculo siguió hasta completar, tras lo cual repetir fue rápido por
  caché.
- Un request directo local no posee `job_id` y no puede prometer cancelación del
  servidor. La UI permite `Dejar de esperar`; sólo los jobs remotos con id usan
  la cancelación real.
- La prueba fría con el SQLite local real, reiniciando HA entre consultas,
  confirmó `Precálculo: usado`: 1,87 s para Aereus/Olvan por fecha y 0,33 s al
  regresar al recomendador; el cálculo informado fue `<0,1 s` en ambas.

## 2026-09-01 - [REEMPLAZADA][PREDICTOR] Elegir para una consulta y guardar la preferida son acciones distintas

- Las casillas `Versiones incluidas en la predicción` eligen qué versiones usa
  la consulta. El selector `Preferida` solo elige el puntero que se guardará;
  cambiar uno no modifica el otro.
- Una acción POST explícita `Usar como preferida` valida y persiste el puntero,
  y libera la caché de instancias. No lanza una predicción, no navega, no
  republica el runtime ni invalida el precálculo; la pantalla actualiza por
  separado el badge y qué versión está guardada.

## 2026-09-01 - [VIGENTE][ALMACENAMIENTO] Copias reconstruibles verificadas salen de `/share`

- Con backup previo confirmado y autorización explícita se retiraron unos
  405,6 MiB de `/share`: 328,6 MiB de modelos, 39,3 MiB de resultados privados
  terminales, 18,8 MiB de rollback duplicado y 18,8 MiB de seis artefactos raíz.
- Los destinos necesarios se verificaron en `/media` antes del borrado; el
  recibo de transición registraba 691 ficheros, 276.957.056 bytes y cero
  conflictos. No se tocaron meteorología, observaciones, catálogos, perfiles,
  imágenes/vídeos ni backups, y no cambió la retención.

## 2026-08-31 - [VIGENTE][RELEASE] HA 0.2.284 estabiliza presencia y reconciliación del worker

- HA `0.2.284` y `latest` comparten el índice OCI
  `sha256:b00ec790287648c9fde654ee8430fabb708036ee9b7f8af2ab7a63c9eaf8708c`
  con manifests `linux/amd64` y `linux/arm64`. El worker permanece en `1.0.31`
  porque la corrección pertenece al coordinador.
- El intervalo real del worker es 5 s. HA ya no usa ese mismo valor como
  frontera exacta de desconexión: mantiene presencia durante 15 s para absorber
  jitter ordinario sin ocultar una caída real.
- Un heartbeat nunca debe ejecutar planificación científica síncrona. Una
  solicitud de precálculo pendiente se agenda fuera del request y como máximo
  una vez por `(worker_id, revision, artifact_id)`. El job ya creado conserva
  su cola/retry normal; una nueva solicitud avanza la revisión.
- La decisión corrige dos evidencias reales distintas: alternancia de
  `En espera`/`Desconectado` por el umbral de 5 s y timeouts mientras la primera
  planificación pendiente se ejecutaba dentro del heartbeat.
- Validación: 293 pruebas del servidor y smoke completo de 1.180 pruebas. La
  instalación y medición en HA real siguen pendientes.

## 2026-08-31 - [REEMPLAZADA][RELEASE] HA 0.2.283 y worker privado 1.0.31

- Las selecciones operativas que desbordaban el claim se externalizaron a un
  endpoint autenticado y ligado a job, worker y token; el worker admite tanto
  el contrato antiguo inline como la referencia nueva.
- HA registró un único intento de materialización por revisión para impedir que
  cada heartbeat reconstruyera el plan tras una cancelación. `0.2.284`
  reemplaza esta release porque además separa la primera planificación del
  request heartbeat y añade margen real al control de presencia.

## 2026-08-31 - [REEMPLAZADA][ALMACENAMIENTO] 317,6 MiB en share requieren gates distintos

- El montaje real midió 179,6 MiB en seis bundles coordinador de trabajos
  completados y limpiados en el worker, más un TAR legacy de runtime de 138 MiB.
- Los bundles parecen reclamables, pero el reconciliador conserva hoy jobs
  completos de rebuild/ML si no constan como promovidos. Corregir el ciclo de
  vida requiere autorización y pruebas; no borrar manualmente.
- El TAR legacy no se retirará hasta que exista y se verifique su sustituto en
  `/media/rainmapper/runtime-cache/predictor-runtime-archives`. Al cierre había
  cero TAR en esa ruta. El batch ML activo de ~176 MiB está referenciado por las
  versiones instaladas y no es residuo.
- Reemplazada por la decisión del 2026-09-01 después de verificar los destinos,
  recibir autorización explícita y ejecutar la limpieza acotada.

## 2026-08-30 - [REEMPLAZADA][RELEASE] Precálculo Predictor en HA 0.2.281 y worker privado 1.0.30

- HA `0.2.281` y `latest` comparten el índice OCI
  `sha256:892fa5accda4b2588c7e6abc65a91b6058155a9d43893fe032a00cb1dc415fd0`
  con manifests `linux/amd64` y `linux/arm64`.
- El worker no se publica. Se reconstruyó localmente como `1.0.30`,
  conservando identidad y volumen; su health confirmó
  `predictor_precompute_v1`.
- El artefacto vive en `/media/rainmapper/predictor_precompute` en HA, fuera
  del backup del add-on. HA consulta primero su copia y un hit no crea un job ni
  necesita al worker.
- Un miss hace fallback íntegro al Predictor vivo y conserva la selección
  explícita del ejecutor. El precálculo no se lanza al navegar: lo solicita el
  usuario o, asíncronamente, el runner meteorológico al terminar sus tareas.
- La matriz SQLite contiene los bloques por versión necesarios para recomponer
  las selecciones multiversión, no todas sus combinaciones. Cobertura parcial,
  corrupción o identidad distinta invalidan el hit completo.
- La validación local comparó recommender, semana, multiversión de un área y
  fecha/todas las áreas con datos: 4/4 resultados científicamente equivalentes
  al cálculo vivo. El artefacto medido ocupó `462974976` bytes.
- La entrega pasó 1.164 pruebas y todos los validadores. La instalación y el E2E
  en HA real quedan a cargo del usuario y no se consideran todavía confirmados.

## 2026-08-29 - [VIGENTE] Precálculo semanal opcional y distribuido del Predictor

- Se implementará como caché SQLite regenerable para todas las especies, áreas,
  hoy + seis días, V0 y todas las versiones operativas instaladas. No sustituye
  al Predictor: ausencia, invalidez o cobertura parcial hacen fallback completo
  al flujo vigente.
- El cálculo automático se ejecutará únicamente en el worker operativo
  preferido. El coordinador conservará una copia verificada y la consultará
  primero para cualquier petición UI, aunque la sesión tenga seleccionado el
  worker; así un hit no crea un job ni paga polling. El worker conservará la
  misma construcción para lookup local tras un miss y para equivalencia.
- Se separan `artifact_id`, derivado de la identidad científica canónica, y
  `file_sha256`, integridad de los bytes concretos. Un recálculo forzado conserva
  `artifact_id`; solo las copias de una misma construcción deben compartir SHA.
- El estado deseado será persistente y latest-wins. El worker tendrá un carril
  foreground y otro `background_precompute`, con prioridad inferior, leases,
  heartbeat y cancelación independientes. El job fija un runtime inmutable para
  no mezclar generaciones durante un runner o promoción simultáneos.
- La publicación entre máquinas usa dos fases: HA valida y activa primero; el
  worker activa localmente solo después del recibo sellado. Un resultado
  sustituido o una confirmación perdida se reconcilian por identidad y SHA.
- El panel principal ofrecerá `Lanzar precálculo` y `Recalcular igualmente`,
  siempre hacia el worker preferido y nunca con fallback de cálculo a HA. El
  trigger del scheduled runner se conectará únicamente tras validar equivalencia,
  sustitución, concurrencia, transporte, publicación y fallback.
- La especificación vinculante y sus criterios de aceptación están en
  `docs/mushrooms/mushroom-predictor-weekly-precompute-spec-es.md`.

## 2026-09-01 - [VIGENTE][ML] No reutilizar catálogos de ajustes de otro lote

- Si el manifest de un lote instalado referencia un catálogo cuyo
  `source_batch_id` pertenece a otro lote, ese fichero es un residuo inválido:
  se elimina y no se usa como entrada del entrenamiento.
- La actualización local reconstruye el catálogo desde los artefactos
  verificados del propio lote instalado. Los catálogos que declaran pertenecer
  al lote actual conservan las comprobaciones estrictas de ruta, digest,
  identidad y número de ajustes.
- Esta recuperación no elige ganadores ni reutiliza métricas antiguas: recupera
  los parámetros de ajuste necesarios para volver a entrenar los candidatos.

## 2026-08-29 - [REEMPLAZADA][RELEASE] HA 0.2.280 publicada y worker local 1.0.29

- HA `0.2.280` y `latest` comparten el índice OCI
  `sha256:91dba9bf08c2d428a0541814d348c4eaaf3b367746a2d14f4a6b07fb3a3789c6`,
  con manifests `linux/amd64` y `linux/arm64`.
- El coordinador reconstruye desde los modelos instalados el catálogo de tuning
  cuando el manifest del batch lo declara pero el fichero falta. Los catálogos
  presentes conservan la validación estricta de digest e identidad.
- El worker no cambia y permanece en `1.0.29`; el fallo ocurría antes de que el
  tercer job fuese reclamado.
- Validación definitiva: smoke completo con 1.100 pruebas y todos los
  validadores, más `git diff --check` correcto.

## 2026-08-29 - [REEMPLAZADA][RELEASE] HA 0.2.279 publicada y worker local 1.0.29

- HA `0.2.279` y `latest` comparten el índice OCI
  `sha256:da7a0d034e22542a4f95c01fc02e68cdd0474212f624793f2b35390012941967`,
  con manifests `linux/amd64` y `linux/arm64`.
- El worker privado se reconstruyó como `1.0.29`, conservando la identidad
  `worker_1a9a232c20fe2ee2`, el volumen `rainmapper-worker-data` y las cachés GIS
  y Predictor válidas.
- La preparación del job multiversión se persiste antes de materializar sus
  inputs, de modo que el trabajo previo deja de ser un intervalo invisible en
  la UI.
- Cada generación operativa nueva persiste su catálogo de tuning y la siguiente
  cadena lo valida por manifest y hash, evitando releer y deserializar todos los
  modelos instalados. Las generaciones antiguas conservan el fallback completo.
- El fallo real del último entrenamiento no ocurrió durante los fits: al acabar
  el cálculo, HA rechazó el primer TAR con `404: Not found.` porque
  `/api/mushrooms/workers/jobs/multiversion-result-bundle` no figuraba en la
  allowlist del listener dedicado. `0.2.279` permite esa ruta y añade una prueba
  centinela.
- Validación definitiva: smoke completo con 1.099 pruebas y todos los
  validadores, 295 pruebas dirigidas de protocolo/resultados, siete pruebas de
  empaquetado y `git diff --check` correcto.

## 2026-08-29 - [REEMPLAZADA][RELEASE] HA 0.2.278 publicada y worker local 1.0.28

- HA `0.2.278` y `latest` comparten el índice OCI
  `sha256:f793d2f75bc1ead6924efe61a4aedac179ba4385294ee6a0f14f388b0b7f534c`
  con manifests `linux/amd64` y `linux/arm64`.
- Los snapshots encadenados reutilizan por hardlink los inputs inmutables. La
  entrega multiversión usa gzip acotado, expone `Uploading` antes de transferir
  y reanuda desde recibos por ruta sin reenviar objetos ya verificados.
- El worker privado se reconstruyó como `1.0.28`, conservando identidad
  `worker_1a9a232c20fe2ee2`, volumen `rainmapper-worker-data` y cachés GIS y
  Predictor; quedó `idle`.
- El smoke definitivo pasó 1.096 pruebas y todos los validadores; después de
  los bumps mecánicos pasaron siete pruebas de empaquetado. La instalación de
  HA y cualquier entrenamiento real quedan en manos del usuario.

## 2026-08-28 - [REEMPLAZADA][RELEASE] HA 0.2.277 publicada y worker local 1.0.27

- HA `0.2.277` y `latest` comparten el índice OCI
  `sha256:a1a1b5da33bb4a2155b2d73c4bc0f0c82ed797b532637874e020fce9f85402b4`
  con manifests `linux/amd64` y `linux/arm64`.
- Agrupa los resultados multiversión en TAR sin compresión de hasta 16 MiB,
  conserva fallback para ficheros grandes, valida cada miembro y reutiliza
  recibos ligados a la identidad del fichero. La promoción usa identidad de
  generación meteorológica y ocho checkpoints persistentes.
- El worker privado se reconstruyó como `1.0.27`, conservando identidad
  `worker_1a9a232c20fe2ee2`, volumen `rainmapper-worker-data` y caches GIS y
  Predictor; quedó `healthy` e `idle`.
- El smoke definitivo pasó 1.092 pruebas y todos los validadores. La instalación
  de HA y el entrenamiento real quedan en manos del usuario.

## 2026-08-28 - [REEMPLAZADA][RELEASE] HA 0.2.276 publicada y worker local 1.0.25

- HA `0.2.276` y `latest` comparten el índice OCI
  `sha256:70013bb4d17dfca0ec46652398da39119c00e9e78790dd4941b71f5692635b36`
  con manifests `linux/amd64` y `linux/arm64`.
- Su instalación en HA real queda en manos del usuario y no está confirmada al
  cierre. La última versión confirmada allí es `0.2.275`.
- El único worker es privado y local al M1; no se publica en GHCR. Se reconstruyó
  como `1.0.25` conservando identidad `worker_1a9a232c20fe2ee2`, volumen y
  cachés, y quedó `healthy` e `idle`.
- La release pasó, antes de los bumps mecánicos, 49 pruebas dirigidas, 327 de
  integración, siete de empaquetado y el smoke completo de 1.089 pruebas.
  Commit publicado: `8085e464fdca686cc57c2026163ac08d8cdb6374`.

## 2026-08-28 - [VIGENTE][ML] La identidad del scope representa ciencia, no envolturas de artefacto

- Features se identifican por las filas científicas ordenadas. Known-sites se
  identifica por su contenido científico omitiendo recursivamente solo
  `generated_at` y `updated_at`.
- Rutas, timestamps de generación y timestamps de reconciliación no pueden
  cambiar el scope si el contenido científico es idéntico. Una feature, altitud
  u otro valor científico distinto sí debe invalidarlo.
- Esta decisión corrige una divergencia comprobada: local y HA tenían las mismas
  439 filas y contenido científico, pero producían scopes distintos por sus
  metadatos volátiles.
- Con los inputs reales actuales ambas rutas producen el scope
  `sha256:47d934d7c4fadde8b533efc35964b833d4e0f9710ee1dc4cebc4e4275830ec07`.

## 2026-08-28 - [VIGENTE][WORKER] Telemetría no bloqueante y entrega final recuperable

- Control y progreso se desacoplan del callback científico mediante un único
  intercambio en segundo plano, coalesciendo el último progreso y limitando la
  cadencia normal. Un timeout de telemetría no aborta ni serializa el cálculo.
- Una vez calculado un resultado, la entrega se reintenta hasta recuperar al
  coordinador o recibir cancelación. HA acepta como idempotente una reentrega
  byte a byte idéntica y rechaza con conflicto cualquier contenido distinto.
- No se generaliza una espera infinita a todas las comunicaciones: claim,
  descargas e inicio conservan sus límites para no introducir una cola
  persistente ni una máquina de estados más compleja.

## 2026-08-28 - [VIGENTE][UX] Tiempo y porcentaje inexactos permanecen como deuda de observabilidad

- La UI actual pierde preparación y pausas entre jobs, y presenta porcentajes
  internos de fase como si fueran progreso total; por eso el porcentaje puede
  retroceder.
- La corrección queda en TODO. No bloquea entrenamiento ni Predictor y no existe
  evidencia de que el contador visual reduzca el rendimiento científico.
- Hasta corregirla, medir una cadena con hora de pulsación y promoción final;
  no usar la suma de duraciones mostradas ni el porcentaje como ETA integral.

## 2026-08-28 - [REEMPLAZADA][RELEASE] HA 0.2.272 publicada y worker 1.0.22 instalado

- HA `0.2.272` está publicada en GHCR. `0.2.272` y `latest` comparten el índice
  OCI `sha256:d54ec58efa88b01c650d9c1f6a23fc754419d491e0856365a58cd1fad52d433a`
  y contienen manifests `linux/amd64` y `linux/arm64`.
- El único worker se actualizó a `1.0.22` con el script oficial y el volumen
  `rainmapper-worker-data`. Conservó la identidad
  `worker_1a9a232c20fe2ee2`; quedó `healthy`, `idle`, con GIS y Predictor
  válidos y heartbeat restaurado.
- Antes del bump pasó el smoke completo de 1.078 pruebas; después, 301 pruebas
  dirigidas de scope, worker, empaquetado y HA. No se tocó HA real, el worker
  normal, la retención ni los datos reales.
- La instalación de HA y los entrenamientos comparativos quedan pendientes de
  las acciones del usuario. Hasta su confirmación, el estado HA conocido sigue
  siendo `0.2.271`; el worker está confirmado en `1.0.22`.

## 2026-08-28 - [VIGENTE][ML] Un único alcance sellado gobierna local, HA y worker

- El conjunto de especies operativo se calcula una sola vez, después de la
  agregación canónica de episodios y de todos los gates científicos. El
  resultado incluye admitidas, excluidas y motivos, y queda sellado con el
  snapshot y el plan.
- Reconstrucción, ML v0, preparación, hold-out, tuning, entrenamiento,
  verificación y promoción deben consumir ese alcance exacto. Ningún paso puede
  redescubrir especies recorriendo de nuevo las observaciones.
- La ruta local ejecutará el mismo plan serializable que la ruta HA/worker. La
  diferencia permitida es el transporte, no el contenido científico ni la
  selección.
- Antes del trabajo pesado se comprobará que el catálogo de tuning cubre todo
  el alcance. Una carencia es visible y preserva los modelos vivos; no autoriza
  decisiones implícitas ni una promoción parcial.
- Diseño vinculante:
  `docs/mushrooms/mushroom-operational-training-scope-unification-spec-es.md`.

## 2026-08-28 - [REEMPLAZADA][ML] Compartir source y scripts garantizaba equivalencia local/remota

- La ejecución real demostró que compartir repositorio, primitivas y scripts no
  basta: `mushroom_local_full_update` decidió por filas, ML v0 volvió a decidir
  por episodios y V2–V6 recorrió otra vez el snapshot.
- Catálogos instalados diferentes ocultaron localmente el defecto. La sustituye
  la decisión de alcance y plan únicos; una validación local solo prueba la ruta
  remota cuando ambas ejecutan ese mismo plan sobre idénticos inputs y catálogo.

## 2026-08-28 - [DUDA][ML] Alta de una especie elegible sin tuning congelado

- Falta decidir si una especie recién elegible exige benchmark previo o puede
  entrar mediante una configuración base explícita y versionada.
- Hasta resolverlo no se copiará tuning de otra especie ni se sintetizará un
  fallback. El preflight debe exponer el hueco y preservar la generación viva.

## 2026-08-28 - [VIGENTE][PREDICTOR] HA reutiliza únicamente resultados exactos persistidos

- La clave liga worker, petición normalizada y fingerprint del runtime. Antes
  del uso se verifican referencia externa, tamaño, SHA-256 y petición embebida;
  cualquier discrepancia ejecuta el camino remoto normal.
- Se conserva la retención existente y la UI distingue trabajo, cálculo y
  resultado reutilizado. En HA real 0.2.271 se observó un hit de 0,6 s con
  cálculo inferior a 0,1 s.

## 2026-08-28 - [VIGENTE][TELEMETRÍA] El presupuesto operativo empieza en created_at

- Los 10 minutos se miden desde la pulsación/creación hasta la promoción final,
  no desde que el worker reclama cada job.
- La UI debe separar duración total, espera/claim y duración de fase. La cadena
  fallida ocultó 3 min 55 s antes del primer claim y 1 min 27 s entre ML v0 y
  V2–V6 al mostrar solo tiempos desde `started_at`.

## 2026-08-28 - [REEMPLAZADA][RELEASE] HA 0.2.271 instalada; worker 1.0.21 conservado

- HA 0.2.271 está instalada en HA real según confirmación del usuario; el
  worker normal observado es 1.0.21 y conserva su identidad y volumen.
- `0.2.271` y `latest` comparten el índice OCI
  `sha256:31c53e089935804892d057c3ef01470de7e5dd0abde3db1d7a34ddc1e64d6bfd`
  con manifests `linux/amd64` y `linux/arm64`; commit `29aca9c`.
- Antes de la release pasaron 298 pruebas dirigidas y el smoke completo de
  1.071 pruebas. La release incorpora reutilización exacta persistida del
  Predictor y telemetría visual; no modifica la retención.

## 2026-08-27 - [REEMPLAZADA][RELEASE] HA 0.2.267 y worker privado 1.0.18

- La optimización local de `Reconstruir y reentrenar operativo` queda entregada
  sin relajar hashes, cancelación, retry, rollback ni promoción atómica. El
  recorrido completo midió 534,571 s en frío y 473,654 s en caliente, con
  714/714 ajustes, cero fallos y equivalencia de artefactos; el detalle y la
  telemetría por fase están en
  `docs/reports/operational-rebuild-10m-lab-2026-08-26.md`.
- El smoke definitivo previo al bump pasó 1.035 pruebas en 53,394 s, además de
  compilación y validadores. Después del bump pasaron las siete pruebas de
  empaquetado dirigidas y `git diff --check`.
- `ghcr.io/cginebrosa/rainmapperha:0.2.267` y `latest` comparten el índice OCI
  `sha256:5efdf1cacdf98e6fb6f402fa2731792cda3091c7a61b0853c0873b2a5b88fe9c`,
  verificado con manifests `linux/amd64` y `linux/arm64`.
- El worker normal fue recreado como `1.0.18` sobre el volumen externo
  `rainmapper-worker-data`. Conservó la identidad
  `worker_1a9a232c20fe2ee2`, los fingerprints de dataset y Predictor, y quedó
  `healthy`, `idle`. La imagen local arm64 tiene ID
  `sha256:2aeaaeab26802c25f0511ca0e44342429a66a52476108db8a7e667c515fbfdfe`.
- El paquete privado `~/Desktop/RainmapperWorker-1.0.18/` contiene un TAR arm64
  de 293 MiB con SHA-256
  `7af6d4ce271bb97d040b9604c0a889f5e601233b7bbd244203f56ad4ab764c34`;
  no contiene ni modifica el volumen persistente.
- HA real no fue instalado ni probado, no se lanzó trabajo contra él, no se usó
  Tailscale, no se cambiaron opciones de retención y no se borraron datos.
- La entrega de código y documentación quedó publicada en `origin/inicial` con
  el commit `4b6422d`.

## 2026-08-23 - [VIGENTE][PARCHE] HA 0.2.265 migra de forma respaldada el registro ML 1.0

- La instalación HA de `0.2.264` encontró el registro persistente creado por
  `0.2.263` con esquema 1.0. El seeding rechazó el esquema antes de escribir y
  el reconciliador quedó en `dry-run`, `removed=0`, `errors=1`; el usuario
  detuvo el add-on. No se ejecutó `apply` ni se borraron datos.
- `0.2.265` valida la estructura legacy, conserva todas sus generaciones,
  convierte únicamente el objetivo operacional explícito en generación
  instalada/preferida y guarda antes una copia byte a byte
  `mushroom_ml_version_registry.schema-1.0.backup.json`. Si no puede demostrar
  una migración segura, no modifica el registro original.
- Pruebas dirigidas: 278 correctas. Smoke definitivo: 1.006 pruebas y todos los
  validadores correctos. `git diff --check`: correcto.
- `0.2.265` y `latest` comparten el digest multiarch
  `sha256:f0c2fee0a90ac365d36cdfd05412475a0357b9483d45648efed46cfbefc511ba`;
  commit publicado `a14560b`. El worker permanece en `1.0.17` y no se
  reconstruyó ni reemparejó para este parche.
- Pendiente: validar el arranque en HA con `mode=dry-run removed=0 errors=0` y
  revisar el informe antes de cualquier autorización de `apply`.

## 2026-08-23 - [REEMPLAZADA][RELEASE] HA 0.2.264 y worker 1.0.17 publicados sin instalación HA

- El usuario autorizó publicar conjuntamente el bloque transversal validado.
  El smoke definitivo previo al bump pasó 1.003 pruebas en 48,411 s, además de
  compilación, validadores de sintaxis/fixtures y `git diff --check`.
- `ghcr.io/cginebrosa/rainmapperha:0.2.264` y `latest` comparten el índice
  multiarch
  `sha256:3835fa0fe59889873386661f31e1823a77a0b174ef89d8e6772ae14efa195dc5`,
  con manifests `linux/amd64` y `linux/arm64`. El commit `ea75d95` está
  publicado en la rama `inicial`.
- El worker normal se reconstruyó como `1.0.17` reutilizando el volumen externo
  `rainmapper-worker-data`; conservó `worker_id: worker_1a9a232c20fe2ee2`,
  quedó sano e idle y el usuario confirmó que HA lo ve. La imagen local
  `1.0.16` se retiró solo después de esa comprobación; no se tocó el volumen.
- El paquete privado arm64 contiene el TAR con SHA-256
  `90e4ce8abd2ddbdda7df0e820d3e2710c76cebe2c43485badf88134fe02e0df8`.
- La imagen HA no se instaló ni probó en HA real. No se usó Tailscale, no se
  borraron datos y `ml_storage_reconciliation_apply` permanece deshabilitado.
  La instalación y cualquier `apply` requieren autorizaciones posteriores y
  separadas.

## 2026-08-23 - [OBSOLETA][ML] Benchmark como candidata instalable y rollback manual por versión

- Queda retirada la arquitectura en la que un benchmark se archivaba como
  candidata completa, se preparaba, activaba y revertía manualmente desde la
  UI. También quedan obsoletos su módulo específico, handlers públicos,
  `ml_models/candidates` y `promotion-history` como estados operativos vivos.
- La sustituyen dos flujos: mantenimiento completo autopromocionado para las
  versiones instaladas y benchmark científico compactado a evidencia no
  instalable. El rollback que permanece es transaccional durante instalación y
  el único backup del rebuild completo, no una acción del historial científico.
- Los documentos que describen la promoción genérica anterior se conservan
  como diseño histórico y deben leerse con su nota de reemplazo.

## 2026-08-23 - [VIGENTE][ALMACENAMIENTO ML] Auditoría automática primero; borrado solo mediante gate explícito

- La caché TAR del Predictor es regenerable y vive fuera de `/share`, en
  `/media/rainmapper/runtime-cache/predictor-runtime-archives`; GIS/DEM continúa
  separado en `/media/rainmapper/mushroom-GIS`.
- Un reconciliador común calcula primero un plan y solo aplica eliminaciones si
  `ml_storage_reconciliation_apply` está activado. Su valor predeterminado es
  `false`; por tanto, el primer arranque del add-on Rainmapper y los hooks del
  ciclo de vida escriben diagnóstico `dry-run`, no limpian datos.
- La instalación conserva rollback transaccional mientras está en curso y un
  único backup del rebuild completo después. Solo quedan protegidos de forma
  permanente los batches referenciados por una generación instalada.
- Todo benchmark verificado se compacta inmediatamente a `evidence_only`; no
  existe ya un candidato operativo derivado del benchmark. Los resultados
  pesados de ejecuciones operativas fallidas, canceladas o interrumpidas se
  conservan 24 horas, y los payloads del Predictor los últimos 10 o las últimas
  24 horas, lo que proteja más.
- La implementación y las pruebas locales no autorizan migración, instalación,
  build o release. Evidencia y estado exacto:
  `docs/mushrooms/mushroom-ml-storage-retention-spec-es.md`.

## 2026-08-23 - [VIGENTE][HISTÓRICO METEO] Promover solo una generación oficial reparada, compacta y sin pérdida

- La generación de HA descargada el 23 de agosto no contenía la reparación
  oficial auditada: AEMET carecía de humedad en 2012–2025 y Meteocat mantenía
  particiones dispersas después de 2016. El IDW consumía correctamente esa
  entrada, pero no podía recuperar métricas inexistentes.
- La promoción manual debe reemplazar únicamente `weather-history`, con
  Rainmapper detenido. Los CSV diarios vivos permanecen en HA y el primer
  runner posterior debe ejecutarse manualmente tras verificar la generación.
- La entrega válida está en
  `docker-data/audits/ha-weather-history-check-20260823/ready-to-upload-final/weather-history`.
  Sus objetos activos contienen 46 particiones, 5.480.224 filas y 49.590.594
  bytes. Tras detectar que el primer manifiesto compacto conservaba una
  referencia a un predecesor no entregado, `CURRENT` se rebasó de forma
  verificada a la raíz `20260823T003617919308Z-58903f62a763`, con los mismos
  objetos y `previous_generation_id: null`.
- Una entrega autosuficiente que omite generaciones históricas debe publicar
  una raíz independiente; no debe conservar referencias a manifiestos no
  incluidos ni restaurar objetos antiguos solo para satisfacer la poda. La
  corrección mínima para una instalación que ya tiene los objetos está en
  `ready-to-upload-root-fix/weather-history` y se aplica manifiesto primero,
  `CURRENT.json` al final.
- AEMET y Meteocat superan la puerta de cero claves antiguas perdidas;
  Wunderground y Meteoclimatic conservan exactamente sus objetos de HA. El
  preparador ML recupera las 374 observaciones con target operativo.
- Una reconstrucción masiva no se promoverá directamente si el merge vuelve a
  materializar grupos de 128 filas. Debe corregirse el escritor o compactarse
  transaccionalmente a la granularidad contractual de 8.192 filas, verificando
  igualdad lógica y todos los hashes antes de activar el resultado.
- Evidencia:
  `docs/reports/mushroom-weather-history-repair-audit-2026-08-23.md`.

## 2026-08-23 - [VIGENTE][ML] Selección operativa, fiabilidad, consenso y aplicabilidad son contratos separados

- Ventana fija y retardo/evento eligen ganadores independientemente. Los gates
  son disponibilidad/probabilidad válida, aplicabilidad aceptable, Brier
  estrictamente mejor que prevalencia y ROC-AUC >= 0,55. El ranking posterior
  prioriza mayor mejora Brier, menor Brier y mayor ROC-AUC. Si no hay candidato
  elegible, el escenario se abstiene y conserva motivos por gate.
- La fiabilidad estadística califica al ganador mediante ROC-AUC, mejora relativa
  Brier, tamaño/clases del hold-out y aplicabilidad. El consenso no reutiliza esa
  etiqueta: mide separación entre familias metodológicas elegibles. Variantes
  Smooth Species/Shared/Partial pertenecen a una sola familia logística; su
  acuerdo se informa como interno, no como replicación independiente.
- La UI ofrece veredictos visibles y mantiene debajo la evidencia por escenario.
  Solo se abren automáticamente los detalles de versiones con algoritmos
  elegidos; las demás versiones incluidas permanecen plegadas y auditables.
- [Cláusula reemplazada por la decisión del 17/09/2026; estado histórico]
  La aplicabilidad aprendía mínimo, máximo, media y desviación por columna,
  pero clasificaba con dos constantes de política no calibradas: 5 % de columnas
  fuera del rango o una salida a 3 sigma. No describen si lluvia/temperatura son
  ecológicamente buenas o malas; solo el soporte estadístico marginal del
  artefacto. Se auditarán antes de discutir cualquier cambio.
- Diseño y fórmulas completos:
  `docs/mushrooms/mushroom-ml-multiversion-runtime-spec-es.md`.

## 2026-08-22 - [VIGENTE][ML] Ventana predictiva y calentamiento físico son contratos distintos; retirar V5/V6-365 legacy

- Las versiones operativas son `biology_v5_windowed_raw_weather` y
  `biology_v6_windowed_smooth_hierarchical`. Cada una tiene perfiles
  predictivos de 30, 60 y 90 días. El modelo recibe únicamente los retardos
  meteorológicos de su ventana y los escalares físicos declarados; no recibe
  365 días de canales diarios como variables predictivas.
- `weather_lookback_days=365` se conserva solo para los perfiles que necesitan
  calentamiento causal del estado físico: ET0, balance hídrico, fracción de
  agua del suelo/SMI y resúmenes derivados. Ese histórico puede prepararse o
  cachearse una vez y compartirse; `predictive_window_days=30|60|90` determina
  las columnas que ve cada modelo. Los perfiles sin estado físico no deben
  solicitar 365 días por defecto.
- Las definiciones no-windowed `biology_v5_raw_weather_discovery` y
  `biology_v6_smooth_hierarchical` siguen actualmente en el registro como
  `status: reference` por compatibilidad. Se decide retirarlas definitivamente
  en una tarea posterior, una vez demostrado que ninguna generación instalada,
  puntero, manifiesto, adaptador o ruta runtime las referencia.
- Esta decisión reemplaza la cláusula «nunca se borran del registro» de la
  decisión de 2026-08-19. La retirada de los contratos legacy no autoriza
  borrar informes de benchmark históricos; su conservación o migración se
  decide aparte.

## 2026-08-22 - [VIGENTE][ML][ARQUITECTURA] Multiversión rutinaria por revisiones y caché; benchmark reservado a contratos nuevos

- Una vez instaladas las versiones actuales, el mantenimiento ordinario debe
  permitir reentrenar una, varias o todas las versiones instaladas y producir
  en la misma pasada artefactos y evidencia hold-out sincronizada. El benchmark
  científico independiente queda para añadir o modificar versiones, perfiles,
  features, estimadores o contratos, no como requisito de cada mantenimiento.
- La frescura rutinaria se decide comparando un vector pequeño de revisiones
  (`observations`, generación/manifiesto meteorológico, sites, estaciones,
  catálogos, GIS y contrato de entrenamiento). Un cambio posterior al
  entrenamiento genera un aviso trazable; no desencadena una comprobación
  profunda ni invalida automáticamente un artefacto íntegro.
- Los hashes completos siguen protegiendo la entrada de objetos, manifests,
  instalación y auditorías explícitas. Promocionar, cambiar la versión
  preferida o consultar el Predictor no debe releer todo el histórico.
- El worker debe mantener una caché meteorológica persistente por digest y
  descargar solo objetos ausentes o modificados. El coordinador debe evitar
  copiar y rehashear snapshots equivalentes. Esta optimización no permite
  mutar históricos ni omitir verificaciones de integridad al ingresar objetos.
- El estado instalado actual sigue siendo monoversión hasta implementar la
  migración documentada; esta decisión describe el objetivo, no afirma que el
  runtime actual ya lo cumpla.

## 2026-08-19 - [OBSOLETA][ML] `lactarius_deliciosus` no converge en ninguna ventana V5w 30/60/90

- Verificación parcial con datos reales locales del perfil
  `biology_v5_windowed_raw_weather`: reducir la ventana predictiva sí resuelve
  la no convergencia de `sparse_group_logistic_raw365_v1` para varias especies
  (p.ej. `amanita_caesarea` converge en 60/90d pero no en 30d — coherente con
  un problema de dimensionalidad frente a muestras), pero `lactarius_deliciosus`
  sigue sin converger en las 3 ventanas (30/60/90d).
- No se ha investigado la causa: al no ser un problema de dimensionalidad (ya
  se probó la ventana más corta posible sin éxito), debe tratarse de otra
  cosa — posible desbalance de clases, colinealidad específica de esa
  especie, o insuficiente soporte real. Sin datos suficientes para afirmar
  cuál. Pendiente explícito en `docs/todo.md` (P2 — Ventanas y coste
  científico).
- Resolución posterior: el benchmark completo del 2026-08-21 terminó con
  174/174 fits y 0 fallos; `lactarius_deliciosus` convergió en las tres
  ventanas. La duda dejó de describir el estado actual.

## 2026-08-20 - [VIGENTE][ML][RENDIMIENTO] Perfilado de predictor y entrenamiento: no se reescribe en C, se elimina redundancia en haversine

- Motivo: el usuario reportó tiempos de 10-12s por consulta del Predictor y 5-6 minutos por entrenamiento de versión completa, y preguntó si convenía reescribir en C el kernel de predicción/entrenamiento.
- Medido con `cProfile` sobre una consulta real del Predictor (`MushroomMLPredictor`, especie `boletus_edulis`): tiempo total 1.9s. Desglose: IDW meteorológico (`mushroom_weather_idw.py`) ~0.86s con **104.086 llamadas** a `haversine_km`, carga de artefactos joblib ~0.57s, predicción real del modelo ~0.22s. No hay cuello de botella algorítmico "puro Python" que justifique una reescritura en C: sklearn/NumPy ya delegan en BLAS/LAPACK compilado; el coste real es I/O (carga de artefactos) y una redundancia de cálculo evitable en el IDW.
- Medido sobre un benchmark real completo (suma de duraciones de fit reportadas en manifiestos): V4 41.5s, V3 22.3s, V5w 79.6s, V6w 10.6s, V2 11.0s — la suma de todos los fits está muy por debajo de los 5-6 minutos de reloj de pared que percibe el usuario. Confirmado en vivo (dos comprobaciones seguidas durante una ejecución real) que la fase que domina el tiempo de reloj es la preparación de inputs compartidos / evaluación de filas hold-out (`Preparing shared inputs — Evaluating selected V2--V5 hold-out rows`), no el ajuste de los modelos en sí.
- Decisión: no se reescribe nada en C. Se corrige la única redundancia identificada como fácil y de bajo riesgo: en `rainmapper_core/mushroom_weather_idw.py`, `build_daily_weather_idw_series` y `build_daily_rain_idw_series` recalculaban `haversine_km` una vez por estación para filtrar por radio y luego otra vez por estación y por día/métrica dentro de `estimate_daily_weather_idw`/`estimate_daily_rain_idw`. Ahora la distancia se calcula una sola vez por estación (`station_distances_km`) y se propaga como parámetro opcional (`Mapping[StationKey, float] | None`) a ambas funciones de estimación; si no se pasa, cada función sigue calculando la distancia como antes (compatible con otros llamadores).
- Verificado: 960 tests y `git diff --check` limpios tras el cambio.
- Pendiente explícito (no abordado ahora): investigar por qué la fase de preparación de inputs compartidos / evaluación hold-out domina el tiempo de reloj de un benchmark completo — no se ha perfilado esa fase en detalle, solo se ha confirmado en vivo que es donde se concentra el tiempo. Ver `docs/todo.md`.

## 2026-08-20 - [VIGENTE][BUG CORREGIDO] predict_bundle no aplicaba el preprocesador suave a V6 windowed

- Síntoma real: tras preparar y activar `biology_v6_windowed_smooth_hierarchical` como versión completa, el Predictor mostraba `runtime_model_incompatible` en las 6 combinaciones (3 ventanas × 2 contratos).
- Causa: `mushroom_ml_runtime_inference.py::predict_bundle` decidía si aplicar el `SmoothLagPreprocessor` comprobando `artifact_ref.version_id == "biology_v6_smooth_hierarchical"` (comparación exacta, solo la versión retirada). Para el version_id nuevo caía al `elif isinstance(preprocessor, Mapping)`, que tampoco aplicaba (el preprocesador es una instancia de clase, no un `Mapping`), y acababa alimentando al modelo la fila cruda sin proyectar — sklearn rechazaba la forma y el error genérico se mostraba como incompatibilidad.
- Es el mismo patrón de dispatch explícito por `version_id` ya documentado en la entrada de perfiles de ventana; este era un tercer sitio (además de `mushroom_ml_runtime_trainer.py` y `mushroom_ml_runtime_features.py`) que se pasó por alto en la primera implementación porque solo se ejercita en el camino de inferencia real del Predictor, no en el benchmark/entrenamiento.
- Corregido cambiando la comprobación a `in {"biology_v6_smooth_hierarchical", smooth.WINDOWED_VERSION_ID}`. Verificado con datos reales: fit + `predict_bundle` para 2 especies × 3 ventanas × 3 estimadores (18 combinaciones) devuelven probabilidades válidas sin excepción. 960 pruebas y `git diff --check` limpios.
- De paso se completaron dos referencias cosméticas que solo afectaban a etiquetas de UI (no a la inferencia): `VERSION_CAUTIONS` en `mushroom_ml_quality_catalog.py` y los diccionarios de nombre corto/descripción en `mushroom_predictor_ui.py`, que no tenían entrada para los dos version_id nuevos y por tanto mostraban el version_id crudo en vez de una etiqueta corta.

## 2026-08-19 - [VIGENTE][EXCEPCIÓN EXPLÍCITA] Los benchmarks científicos archivados son historia viva, no retención permanente

- Decisión explícita del usuario: "no quiero tener benchmarks para siempre... tiene que ser una historia viva. Así puedo mantener únicamente los que sean interesantes." Se añade un botón "Borrar" por fila en "Historial de benchmarks" que elimina físicamente `ml_models/benchmarks/<batch_id>/` (informe, predicciones hold-out, artefactos) del disco. Es irreversible y requiere confirmación en la UI.
- Verificado antes de implementar: `retention_policy.benchmark_generations: "permanent"` del registro **no aplica hoy** a estos directorios. Los batches de benchmark en `ml_models/benchmarks/` nunca se registran como `generations` dentro de una versión (las 7 versiones del registro tienen `generations: []` vacío); esa política protege únicamente generaciones ya registradas mediante `append_generation`, que hoy no se usa para benchmarks. Por tanto, borrar un batch de benchmark archivado **no contradice** la política de retención documentada tal como está escrita — es una historia paralela, no cubierta por esa regla.
- Salvaguarda: `mushroom_ml_benchmark_reports.delete_report` solo borra un directorio bajo `ml_models/benchmarks/<batch_id>/` cuyo `manifest.json` declare `job_purpose: "benchmark"` — nunca un batch operativo ni una candidata (`ml_models/candidates/`), y valida el `batch_id` contra el mismo patrón que `load_report`/`list_reports` para evitar traversal.
- Si en el futuro se implementa el registro de `generations` para benchmarks (hoy sin consumidores), esta excepción debe revisarse explícitamente: no debe poder borrarse un batch que ya esté registrado como generación permanente.

## 2026-08-19 - [REEMPLAZADA] Perfiles de ventana predictiva 30/60/90 días en V5/V6, retirando raw365/smooth-365

Reemplazada por la decisión vigente del 2026-08-22. La implementación de
ventanas permanece válida; queda reemplazada la retención «nunca borrar» de las
definiciones V5/V6-365 legacy.

- Motivo: el benchmark real de Biology V4 en producción reveló, por una vía
  distinta, que V5 (`sparse_group_logistic_raw365_v1`) no converge para 4/9
  especies (`"did not converge within 1000 iterations"`), muy probablemente
  por la altísima dimensionalidad (~2.557 columnas) de alimentar 365 valores
  diarios crudos por canal frente a pocas muestras por especie. Esto reabrió
  una discusión previa (con Codex, sin cerrar entonces) sobre separar el
  calentamiento físico de 365 días de la ventana que realmente ve el modelo,
  documentada como pendiente en `docs/todo.md`.
- Sustituye explícitamente la decisión "Ventanas runtime por contrato y
  experimento físico V2/V3 preservado" (2026-08-18) en la parte que exigía
  conservar V5/V6-365 hasta una comparación emparejada previa contra V5/V6-90.
  Se decide retirar V5/V6-365 directamente, sin esa comparación previa, dado
  que ya se observó que el diseño de 365 días crudos da señales
  contradictorias (convergencia nula en varias especies) y complica la
  interpretación. El resto de esa decisión (V2/V3/V4 a 90 días, cálculo de
  ET0/balance/SMI por perfil, `LOOKBACK_DAYS` como constante canónica) sigue
  vigente sin cambios.
- Diseño: `biology_v5_raw_weather_discovery` y `biology_v6_smooth_hierarchical`
  pasan a `status: "reference"` y `benchmark_available: false`, con
  `operational_eligible: false` en todos sus perfiles — **nunca se borran**
  del registro (`retention_policy.deactivation_action:
  change_status_to_reference_never_delete`), así que los benchmarks ya
  archivados que los referencian siguen siendo válidos e íntegros para
  lectura/comparación histórica.
- Se crean dos versiones nuevas, cada una con 3 perfiles que compiten entre sí
  únicamente por la ventana predictiva (30/60/90 días de meteorología cruda):
  `biology_v5_windowed_raw_weather` (perfiles `raw_window_{30,60,90}d_plus_physical_state`,
  mismos estimadores y contratos temporales que el V5 retirado) y
  `biology_v6_windowed_smooth_hierarchical` (perfiles
  `smooth_window_{30,60,90}d_plus_physical_state`, mismos estimadores que el
  V6 retirado). No se acuñan contratos temporales nuevos: los perfiles de
  ventana reutilizan los mismos `temporal_contract_id` y
  `derived_feature_contract_id` que las versiones retiradas, porque describen
  la misma forma de entrada preparada (serie de área de 365 días); solo cambia
  qué subconjunto de columnas ve cada perfil, igual que ya convivían seis
  variantes de perfil bajo un mismo contrato en el V5 original.
- Balance hídrico y SMI se mantienen **comunes/compartidos** entre las 3
  ventanas: siguen calculándose con el calentamiento de 365 días de siempre
  (sin tocar `mushroom_climatic_water_balance.py`/`mushroom_soil_water_state.py`),
  y solo se exponen al modelo como los 7 escalares `PHYSICAL_STATE_SCALARS`
  agregados — nunca las series diarias completas de balance/SMI/ETO. Lo único
  que se recorta a 30/60/90 días son las columnas crudas de lluvia,
  temperatura y humedad (`RAW_CHANNELS`).
  **[OBSOLETA como siguiente paso desde 20/09/2026]** La propuesta de reiniciar
  balance/SMI por ventana no se adopta: la reserva conserva historia independiente
  del periodo visible/predictivo según la referencia SMI compartida. Se conserva
  esta anotación como antecedente, no como instrucción de implementación.
- Implementación: `mushroom_ml_raw_weather.windowed_feature_columns`/
  `windowed_profile_id` (V5) y los parámetros nuevos `channels`/`window_days`
  de `mushroom_ml_smooth_hierarchical.smooth_lag_basis`/`raw_columns`/
  `SmoothLagPreprocessor` (V6, con valores por defecto que preservan el
  comportamiento exacto del perfil retirado). `mushroom_ml_runtime_trainer.py`
  (`_columns`, `fit_artifact`, `_fit_v6`), `mushroom_ml_runtime_features.py`
  (inferencia del Predictor) y `mushroom_ml_multiversion_comparison.py`
  (`_weather_requirements`) añaden ramas paralelas para los dos version_id
  nuevos, siguiendo el mismo patrón explícito por versión que ya usaba el
  código (no hay despacho genérico). `mushroom_ml_multiversion_plan.build_plan`
  no requirió cambios: es genérico sobre `catalog_entries`.
- Validado: 957 pruebas (`unittest discover -s tests`), `git diff --check`
  limpio, y una prueba manual de `fit_artifact` end-to-end para un perfil de
  cada versión nueva confirma el recorte real de columnas (159 para V5-30d,
  309 antes de compresión B-spline para V6-60d).

## 2026-08-19 - [VIGENTE][BUG CORREGIDO] Elegibilidad de especies duplicada entre HA local y worker para benchmarks V2–V6

- Síntoma real observado por el usuario: un benchmark científico de Biology V4
  lanzado en HA real contra el worker M1 (`create_mushroom_ml_multiversion_job`,
  rama sin `triggered_by_job_id`) planificó 384 fits sobre 16 especies con 168
  fallos (`"Runtime artifact requires both classes"`), lo que bloqueó
  `Preparar candidata completa` con `"Operational batch does not contain every
  required artifact"` (`mushroom_ml_multiversion_transport.py:194-209`). El
  mismo benchmark lanzado como "Home Assistant local"
  (`mushroom_local_full_update.run_local_benchmark`) sobre el mismo dataset
  dio 216/216 fits sin fallos.
- Causa verificada: **no era un problema de datos** — las observaciones de
  `docker-data/mushroom-data/` y `/share/rainmapper/mushroom-data/` son
  idénticas byte a byte (comprobado con diff). El problema era que existían
  dos funciones de elegibilidad de especies distintas para el mismo concepto
  ("especies entrenables para un benchmark/operativo V2–V6"):
  - Ruta HA local: `mushroom_local_full_update._eligible_training_species`
    (ahora pública, `eligible_training_species`), que exige ≥10 filas válidas
    en `mushroom_observation_features_v0.json` y **ambas clases**
    (`favorable`/`unfavorable`) representadas por especie.
  - Ruta worker sin job de rebuild vinculado: `web_server.py`, función
    `eligible_model_species_ids(observations)` (`web_server.py:14632`), que
    solo exige `validation_status=valid`, `calibration_use=include` y
    coordenadas — sin mínimo de filas ni comprobación de clase. Esta función
    sigue siendo correcta para su uso original (alcance amplio de ML v0), pero
    no era apta para decidir el plan de un benchmark/operativo V2–V6.
- Corrección aplicada: `create_mushroom_ml_multiversion_job` (rama sin
  `triggered_by_job_id`, `web_server.py:13193-13196`) ahora llama a
  `mushroom_local_full_update.eligible_training_species(feature_path)`, la
  misma función que usa la ruta HA local. Las demás llamadas a
  `eligible_model_species_ids` (ML v0, pendientes de reconstrucción, etc.) no
  se han tocado porque responden a un alcance distinto y correcto.
- Validado con 949 pruebas (`unittest discover -s tests`) y `git diff --check`
  limpio. Pendiente: repetir el benchmark V4 vía worker para confirmar que
  ahora también resuelve 9 especies (o el conjunto que corresponda con datos
  vivos) sin fallos, igual que en HA local.

## 2026-08-19 - [VIGENTE][FASE 4 EN PRUEBA LOCAL] La unidad de promoción es la versión completa

- `operational_eligible` significa que el runtime puede entrenar, verificar y
  ejecutar el perfil; no significa que haya ganado el benchmark.
- La elección final es humana y las métricas son orientativas. El benchmark no
  prepara, instala ni activa modelos automáticamente.
- Se activa `version_id/generation_id`, incluyendo todos los perfiles técnicos
  de esa versión. Para `biology_v3` son V3 core y V3+ físico, cada uno con fixed
  y lag visibles en Predictor; no hay un perfil principal implícito.
- `Preparar candidata completa` reentrena sobre entradas vivas y archiva el
  resultado sin tocar runtime. `Activar versión completa` es una segunda acción
  confirmada. La promoción guarda journal y copias anteriores, y ofrece rollback
  exacto de registro y descriptor.
- El contrato es declarativo: para habilitar otra versión deben estar definidos
  todos sus perfiles operativos, inputs, adaptador y política de miembros. No se
  añaden ramas de promoción basadas en el nombre `Vx`.
- Smoke completo (935 pruebas), `git diff --check`, reconstrucción HA local y
  presencia contextual de la acción de candidata están validados. Queda que el
  usuario ejecute candidata, activación, cuatro salidas y rollback reales.

## 2026-08-18 - [VIGENTE CON AMPLIACIÓN 2026-08-19][FASES 1 Y 2] Separar operación y benchmark científico

- La reconstrucción habitual dejará de entrenar automáticamente todo V2–V6.
  Ajustará únicamente la generación que alimenta el Predictor; mientras no se
  promocione otra, V2 continúa operativo y completo en fixed/lag.
- V2–V6 seguirán registrados y reproducibles mediante un benchmark bajo
  demanda, ligado a snapshot inmutable y sin promoción automática.
- Habrá dos acciones principales: `Reconstruir y reentrenar operativo` y
  `Ejecutar benchmark científico`. `Ver comparación` será una acción del job
  terminado, con informe persistente por especie/contrato/horizonte/estimador.
- Un benchmark podrá ofrecer promoción humana explícita de una generación
  completa, nunca de una celda aislada. Exigirá elegibilidad operativa,
  integridad, paridad, completitud y entradas vivas compatibles. La ampliación
  del 2026-08-19 habilita V3 core y V3+ conjuntamente; V4–V6 siguen sin ser
  técnicamente elegibles.
- El primer experimento controlado será V3 core frente a un perfil nuevo
  V3 physical/V3+: mismas filas, targets, splits, contratos y estimadores; la
  única adición será balance hídrico y SMI derivados del IDW. No se modifica
  silenciosamente V3 core.
- Solo si el bloque físico mejora de forma repetible se abrirán ablaciones de
  balance/SMI y variantes V5 de 30/60/90 días. V5/V6-365 se conservan como
  controles históricos reproducibles.
- La implementación se divide en separación de jobs, informe seleccionable,
  V3 physical, promoción genérica y experimentos posteriores. Antes de release
  se requiere autorización explícita.
- La fase 1 usa `job_purpose=operational|benchmark`. El flujo operativo resuelve
  la versión activa del registro (`altitude_v2` actualmente), prepara solo sus
  fuentes fixed/lag y exige todos sus artefactos sin fallos. El benchmark manual
  conserva V2–V6 y se archiva sin escribir `runtime-batch.json`.
- El transporte ya no instala al completar una subida. Un resultado operativo
  queda verificado en staging y se instala únicamente dentro de la promoción
  conjunta; si esta falla antes de completar la generación se restaura el
  descriptor runtime anterior y se elimina el batch nuevo. El flujo local usa
  la misma política compensatoria.
- La UI separa ambas acciones. Solo un job operativo enlazado puede disparar la
  promoción automática; un benchmark terminado nunca la dispara. Los workers
  destinados al flujo completo deben declarar `ml_job_purpose_v1`.
- La fase 2 valida una selección no vacía de perfiles comparables y la conserva
  en job, plan, manifiesto e informe. Cada batch científico archiva sus
  predicciones hold-out, métricas sin promediar especies, fallos y duraciones
  por fit/versión/perfil/estimador. `Ver comparación` y el historial leen ese
  archivo persistente, no la retención temporal de la cola.
- Un resultado científico externo debe declarar `ml_benchmark_report_v1`; HA
  verifica identidad y hashes del informe y de sus predicciones antes de
  archivarlo. Este contrato no concede elegibilidad ni promoción automática.
- Especificación:
  `docs/mushrooms/mushroom-ml-operational-benchmark-separation-design-es.md`.

## 2026-08-18 - [VIGENTE][INTERPRETACIÓN] Biology V3 no equivale a covariables biológicas directas

- V3 introduce principalmente contratos de muestra/target, preservación de
  observaciones y validación por grupos de florada. Sus variables activas son
  fundamentalmente meteorológicas; no incorpora por ese nombre huésped,
  bosque o sustrato.
- V4–V6 heredan esa línea contractual y añaden simultáneamente otras variables,
  representaciones y algoritmos. Comparar versiones completas no permite
  atribuir causalmente la mejora a una sola familia.
- Las comparaciones futuras deben mantener filas, splits, contratos y
  estimadores y cambiar un único bloque predeclarado siempre que sea posible.

## 2026-08-18 - [VIGENTE][RELEASE] HA 0.2.261 y worker privado local 1.0.14

- Publican el contrato operativo `lag_event` con horizontes 1..7, eliminando
  los falsos `model_not_installed` de h4/h5/h6 sin multiplicar los ajustes.
- Gate: 51 pruebas dirigidas, smoke completo 898/898 y `git diff --check`.
- HA `0.2.261` y `latest` comparten
  `sha256:ad0dc1fba3ea7a420b05cc9ca4bcae9d035ebb0aefccd9680dd4892f7467aec2`,
  con `linux/amd64` `sha256:5a5a2e10fcfa33e0829ec3af5d411b24c8b53ab6cb6cef7c7fc095032a1a209c`
  y `linux/arm64` `sha256:dd9a1b0c66fa518164c2ee5c12c5c3b28e2fdf75f732022ed8a252cf67def4bf`.
  El worker arm64 local `1.0.14` tiene imagen
  `sha256:a9dda8c58eda5b91087ed651decc777b9f03d0fcf382ec308e90a6c44461606c`
  y no se publicó en ningún registro.

## 2026-08-18 - [VIGENTE][CONTRATO] Lag operativo cubre toda la semana 1..7

- Los horizontes operativos de `lag_event` son los siete enteros 1..7. Los
  cortes 1/2/3/7 son diagnósticos de calidad y no pueden crear huecos de modelo
  en h4/h5/h6.
- Sigue existiendo un único ajuste por especie+contrato+perfil+estimador; añadir
  las filas y referencias intermedias no multiplica el número de fits.
- Evidencia del defecto: el runtime real declaraba 215 artefactos lag y todos
  llevaban `supported_horizons=[1,2,3,7]`; por eso el Predictor interpretaba los
  días 4–6 como `model_not_installed` y volvía a encontrar el mismo artefacto en
  h7.

## 2026-08-18 - [VIGENTE][RELEASE] Worker privado local 1.0.13

- Despliega la reutilización del runtime actual y el fallback verificado por
  fichero cuando el tar no concuerda con su manifest.
- Se recreó el contenedor conservando el volumen: servicio `idle`, caché GIS
  válida de 12 ficheros/6.341.520.039 bytes y caché Predictor válida de
  143.696.061 bytes con fingerprint
  `sha256:5d828e31ef1f3165e5741b82419851dd51d0aaa33016fa5678c86c92fc1c398f`.
- Gate: smoke completo 896/896 y `git diff --check`. Imagen arm64 local
  `rainmapper-worker:1.0.13`, digest
  `sha256:230737ae0328425997b698d4c830ecf3489c121b5cc241cf394d8042bb634f41`;
  no se publicó en ningún registro.

## 2026-08-18 - [VIGENTE][FIX] El runtime actual también fuerza sincronización delta

- El tar completo solo se intenta cuando el worker no conserva ni una versión
  actual del runtime ni objetos transitorios producidos por entrenamiento.
  Cualquiera de las dos fuentes puede evitar descargas por SHA-256.
- Si un tar está corrupto o no concuerda con su manifiesto, el Predictor no
  falla directamente: vuelve al transporte por fichero, que verifica tamaños y
  hashes mediante el mismo contrato.
- Evidencia real: tras una primera sincronización correcta en 31 s, dos jobs
  calientes fallaron al descargar de nuevo 143,7 MB y rechazar el tar. El
  runtime actual seguía presente en el volumen del worker.

## 2026-08-18 - [VIGENTE][RELEASE] HA 0.2.260 y worker privado local 1.0.12

- La carga fría del Predictor reutiliza por SHA-256 los modelos creados por el
  mismo worker y usa sincronización delta cuando existe ese almacén local; el
  tar único queda para runtimes sin objetos reutilizables.
- La comprobación UI de vigencia confía en la identidad inmutable de la
  generación meteorológica y no trata el rebasing de una salida derivada como
  cambio de sus entradas autoritativas.
- Gate: smoke completo 894/894 y `git diff --check`. HA `0.2.260` y `latest`
  comparten `sha256:c9ad3fcc04f47d39f1bb6f9f0e848f34670e0af5c6eeaf9babb54e527f3e281a`,
  con `linux/amd64` `sha256:35d685d57a7110ed49464f13889b7f1f93c9ea574176e9a4d61d149986b2f2c4`
  y `linux/arm64` `sha256:8667d0ee1f37dba8fc7edf253a7ddbad0956f28e23f2b25b922a88c3aae41cdf`.
  El worker no se publicó en registro: imagen local arm64 `1.0.12`, digest
  `sha256:451f8c9c706af37c527013f946428fe94142b352f79f9a31c1e2fd30112d8056`.

Nota de auditoria 2026-07-20: este fichero es un log cronologico/historico. Las
entradas antiguas se conservan para trazabilidad y pueden describir fases ya
reemplazadas; prevalece siempre la decision vigente mas reciente. Este fichero
no declara el estado operativo actual: para versiones instaladas, prioridades y
riesgos hay que leer `docs/active-context.md`. El repo GitHub continúa público.
Datos vivos/privados bajo
`docker-data/mushroom-data` en local y `/share/rainmapper/mushroom-data` en HA,
y GIS/DEM bajo `/media/rainmapper/mushroom-GIS`, no deben borrarse,
sobrescribirse ni versionarse. Toda UI de setas debe ser humana, coherente y
multiidioma mediante labels `en`, `es` y `ca`.

## 2026-08-18 - [VIGENTE][ARQUITECTURA] El worker reutiliza los modelos que entrena

- Una prueba real posterior a la regeneración produjo un runtime Predictor de
  518 ficheros y 143.698.035 bytes. Aunque el mismo worker acababa de entrenar
  los modelos, su limpieza terminal eliminaba los directorios de trabajo y la
  caché Predictor descargó desde HA 96.018.385 bytes de modelos ya producidos.
- Antes de limpiar un job ML v0 o V2–V6, el worker conserva sus modelos en un
  almacén transitorio dirigido por SHA-256. La materialización del runtime busca
  primero la versión Predictor anterior y después esos objetos locales; solo
  descarga los hashes ausentes. Tras enlazarlos en una versión inmutable, poda
  el almacén transitorio para no acumular generaciones.
- HA ofrece además un único tar content-addressed y verificado por manifest. Es
  respaldo para ficheros ausentes, resultados creados por otro worker o cachés
  perdidas; trabajadores antiguos conservan el fallback de una petición por
  fichero.
- La vigencia de entrenamiento no considera el JSON derivado de features como
  entrada autoritativa binaria: la promoción cambia únicamente metadatos de
  rutas al rebasarlo. Observaciones, catálogos, GIS, estaciones, perfiles,
  registro y generación meteorológica continúan comprobándose. Para la alerta
  UI, la meteorología particionada usa su generación y digest de manifest
  inmutables; las promociones siguen realizando la validación profunda.

## 2026-08-18 - [VIGENTE CON FASE 1] La generación externa completa se promociona automáticamente

- «Reconstruir y reentrenar operativo» ya es una única intención del usuario y
  encadena reconstrucción, ML v0 y la generación activa V2 fixed/lag. Una segunda aprobación al final no
  aporta una revisión adicional: la promoción ejecuta validaciones automáticas.
- La regeneración real de HA `0.2.258` terminó V2–V6 a las 03:12:53 CEST. Antes
  de la activación manual, el runner programado `source=schedule`, `action=all`
  actualizó `weather-history/CURRENT.json` a las 05:04:52 CEST. La promoción se
  rechazó correctamente por hash y fingerprint obsoletos, pero se perdió una
  cadena de cálculo válida por una ventana de espera innecesaria.
- Tras completar el entrenamiento operativo enlazado, HA inicia inmediatamente la promoción
  completa usando el ID del ML v0 padre. La propia operación exige que el ML
  proceda de una reconstrucción `full_update` y que su generación V2 esté completa.
- Se conservan el chequeo de frescura, la verificación de manifests, la
  instalación atómica, el rollback de artefactos si falla ML y la liberación de
  caché. No se reintenta automáticamente una cadena pesada si las entradas ya
  cambiaron.
- Los jobs fallidos, los benchmarks V2–V6, las reconstrucciones
  parciales y los experimentos quedan fuera de esta automatización. El botón
  manual puede permanecer como recuperación ante un fallo al iniciar la
  promoción, no como paso normal del flujo completo.

## 2026-08-18 - [VIGENTE][CORREGIDO EN HA 0.2.258] El V2–V6 enlazado debe heredar las especies entrenadas

- En la primera regeneración real con HA `0.2.257`, ML v0 recibió 9 especies y
  entrenó 8, pero el coordinador reconstruyó para V2–V6 una lista independiente
  de 16 mediante `eligible_model_species_ids(observations)`. El job real
  `worker_job_lpQr8P_ab4aFsha0` demuestra ese alcance y terminó con 868 fits:
  487 correctos y 381 fallidos. La generación completa no fue activada.
- No es un defecto del trainer ni del worker. La ruta local ya limitaba el
  alcance; faltaba hacerlo en el flujo externo HA→worker. La corrección guarda
  en el job ML el `trained_species` procedente del manifiesto que HA ya verificó
  y obliga al preparador enlazado a consumir exactamente esa lista. No confía en
  el conteo declarado por el worker ni recalcula elegibilidad desde observaciones.
- Aplicando el filtro al manifiesto real, las 8 especies entrenadas representan
  432 fits: 429 artefactos y únicamente 3 fallos sparse-group conocidos
  (Amanita caesarea, Boletus aereus y Lactarius deliciosus). Los otros 436
  intentos no debían planificarse.
- Validación local: 241 pruebas dirigidas y smoke completo con 886 pruebas,
  compilación Python/JS/shell, fixtures y `git diff --check` correctos. La
  corrección se publicó en HA `0.2.258`; worker `1.0.11` no cambia. Los tags
  `0.2.258` y `latest` comparten el índice OCI
  `sha256:ccf54f9a4596a3bb15d7009fd8d92778874850c445a004d5a6b1db44a4966928`,
  con `linux/amd64`
  `sha256:9c45b6b046b2529b7eda5ede51e8d77c2d245572dcd649da5be476632a34ff1b`
  y `linux/arm64`
  `sha256:18bc28f384b686b98a3344fcc9ea7f0c9c32485085c38607c30f1c3e5afa623c`.
  Corrección `bce180d`, release `be674d1`. No activar el candidato de `0.2.257`
  ni relanzar producción hasta instalar `0.2.258`.

## 2026-08-18 - [VIGENTE][RELEASE] HA 0.2.257 publicada y worker privado 1.0.11 actualizado

- El usuario autorizó expresamente la entrega HA+worker después de validar el
  Predictor local. El gate previo superó 883 pruebas, compilación Python/JS/shell,
  fixtures y `git diff --check`.
- `ghcr.io/cginebrosa/rainmapperha:0.2.257` y `latest` comparten el índice OCI
  `sha256:67a4d38890591adbc53bb441ff39ae2c9a544f5d78aefe45f74560daa4d86bc5`.
  Se verificaron los manifests `linux/amd64`
  `sha256:7a06463088ee099da9e2c99f4097276f5385dbf11c066de01d2d3f56683613b6`
  y `linux/arm64`
  `sha256:d3db4a35f734fe23d36bce42b8f3587ff87fb602cd96b82bf3d12cf8852022fc`.
- El worker normal se recreó únicamente con la imagen privada `1.0.11`, imagen
  local `sha256:94466c8365b729e43df4329eae1702bd76a05bd72340f9372878f963381baa8d`,
  conservando `rainmapper-worker-data`, identidad y cachés. El endpoint local lo
  revalidó `healthy`, `idle` y con las capacidades esperadas. No se usó
  Tailscale ni se modificó HA real.
- Código, bump y contratos quedaron publicados en `origin/inicial`, commit
  `c5b51e8`. HA `0.2.257` todavía debe instalarse y validarse en la RPi4; no se
  considera instalada ni dada por buena por el hecho de estar en GHCR.

## 2026-08-18 - [REEMPLAZADA][ML][RENDIMIENTO] Ventanas runtime por contrato y experimento físico V2/V3 preservado

- Los 365 días diarios de V5/V6 son el alcance congelado de esos experimentos,
  no una ventana biológica respaldada por la literatura ni el default del
  Predictor. V2/V3 actuales materializan 90 días IDW; V4 materializa 90 días y
  solo calcula estado físico para perfiles que lo declaran; únicamente V5/V6
  conservan 365 días.
- El runtime decide ET0, balance y SMI por el perfil exacto instalado. Omitir
  ese cálculo cuando las columnas no forman parte del bundle evita trabajo que
  se descartaba, pero no elimina la implementación ni su posible uso.
- Se preserva como experimento futuro una variante explícita V2/V3
  `IDW + estado físico`, entrenada y comparada como perfil/contrato distinto
  frente a V2/V3 `common_idw`/`core`. No se puede añadir balance/SMI a un bundle
  ya entrenado ni sustituir silenciosamente sus variables actuales.
- La evidencia local revisada concentra retardos meteorológicos de fructificación
  en semanas y aproximadamente un mes; 90 días es un máximo conservador para
  meteorología diaria, sujeto a comparación científica. Esto no demuestra que
  los días 91–365 carezcan de señal. **Sustituida el 2026-08-19** por
  «Perfiles de ventana predictiva 30/60/90 días en V5/V6, retirando raw365/
  smooth-365»: en vez de exigir la comparación emparejada previa contra
  V5/V6-90, se retiran directamente V5/V6-365 (a `status: reference`,
  `benchmark_available: false`, `operational_eligible: false` en todos sus
  perfiles) y se sustituyen por versiones nuevas con 3 perfiles de ventana
  compitiendo entre sí. La cláusula posterior de conservar para siempre las
  definiciones legacy queda reemplazada por la decisión vigente del
  2026-08-22. Señales de ciclo previo
  como NDVI, huésped o fuego deben entrar como variables ecológicas explícitas,
  no como 275 días meteorológicos extra por defecto.
- `mushroom_ml_raw_weather.LOOKBACK_DAYS` es la única constante canónica de la
  longitud V5/V6. No es un ajuste de UI: cambiarla altera columnas y exige un
  contrato nuevo y reentrenado.
- El Predictor valida una vez el manifiesto inmutable por petición, reutiliza
  su índice y los bundles verificados por hash. En la misma consulta local de
  referencia pasó de 116,011 s en caliente a 13,185 s; cambiar al día siguiente
  dentro del mismo proceso tardó 12,435 s. Estas cifras son del entorno local,
  no una garantía para HA real.

## 2026-08-17 - [DUDA][IDW][ML] Vacío IDW en Salteguet y modelo fijo no entrenado

- Salteguet muestra lluvia IDW `-` para 2026-08-17 aunque hay estaciones
  cercanas con `0.0`; IALP87 aparece `N/A`.
- El código filtra estaciones con valor no finito antes de interpolar: un
  `N/A` aislado no entra en la media ni propaga `NaN`. Para lluvia existe además
  un umbral de soporte ponderado; si no se alcanza, devuelve `null` aun con
  estaciones finitas. Falta reproducir el punto exacto antes de modificarlo.
- «Ventana ciega fija de 7 días · model_not_trained» pertenece al bloque
  operativo/sombra. No está demostrado que sea el miembro V2 del batch, que sí
  contiene artefactos `altitude_v2`. Edulis tiene 27 episodios, pero el tramo
  temporal de entrenamiento solo contiene una clase; falta trazar la omisión.
- Ambas dudas bloquean la release. No hay autorización de publicación.

## 2026-08-17 - [VIGENTE][RELEASES] Separación del arreglo urgente y la migración multicoordinador

- La primera entrega HA+worker incluirá únicamente el cierre urgente ya
  validable en local: regeneración V2–V6 desde snapshot fresco, manifiesto de
  entrenamiento, promoción completa única, limpieza de staging, resumen de
  confianza del Predictor y progreso granular del ejecutor HA local.
- La migración de credenciales se publicará después en una release independiente
  del worker, tras probar el mismo worker contra dos coordinadores HA locales
  aislados. No se mezcla esa migración sensible con la corrección urgente.
- El HA de la primera entrega debe seguir siendo compatible con ese worker. Una
  release HA adicional se reserva para la protección `409` al revocar durante
  un job activo, si la revisión del protocolo confirma que necesita cambio en
  el coordinador.
- `0.2.257` y `1.0.11` son candidatos secuenciales, no versiones asumidas ni
  reservadas. Todo bump, build o publicación requiere primero cerrar las
  validaciones y recibir autorización explícita del usuario.

## 2026-08-17 - [VIGENTE][DISEÑO PENDIENTE][ARQUITECTURA] Un worker podrá atender varios coordinadores

- El objetivo futuro sustituye la limitación de una sola conexión del worker,
  no el runtime instalado: worker `1.0.10` continúa siendo monocoordinador.
- Una instalación conservará un único `worker_id`, volumen, caché y slot global
  de ejecución, con URL y token aislados por coordinador. El M1 podrá atender
  al HA real y al laboratorio local sin reemparejar, cambiar la URL real ni
  crear identidades o volúmenes temporales.
- Los heartbeats serán independientes; los claims se arbitrarán justamente y
  cada job se comunicará solo con su coordinador de origen. Reconstrucción, ML
  v0 y V2–V6 seguirán encadenados con una única promoción completa.
- El número máximo de asociaciones será el parámetro persistente
  `max_coordinators`, default 4, configurable desde el arranque/CLI y validado;
  no una constante rígida. Seguirá habiendo un solo job pesado concurrente.
- Una revocación desde HA elimina primero la credencial del servidor. Ante el
  `401` inequívoco del siguiente heartbeat/consulta, el worker eliminará solo
  la asociación correspondiente. Timeout, DNS, desconexión o `5xx` nunca
  borrarán credenciales. Con un job de ese HA activo, la revocación se rechazará
  con `409` hasta cancelarlo o finalizarlo correctamente.
- El worker no tendrá UI propia. Pairing y revocación normal se inician desde
  cada coordinador; el script/CLI local permitirá listar y olvidar una
  asociación inaccesible sin revelar secretos.
- Especificación y criterios de aceptación:
  `docs/mushrooms/mushroom-worker-multicoordinator-design-es.md`.

## 2026-08-17 - [VIGENTE PARA EL RUNTIME ACTUAL][ARQUITECTURA] Un worker real y un ejecutor HA exclusivo del laboratorio local

- El worker M1 conserva una sola identidad, un solo volumen y una sola conexión
  saliente al HA real de la RPi4. No se reempareja alternativamente con el HA
  local ni se mantiene un segundo worker ficticio para pruebas.
- El montaje temporal `Validación local` y los puertos `8103`/`8111` no forman
  parte de la arquitectura. El HA local canónico vuelve a `8101` y comparte el
  registro histórico, aunque vea desconectado el M1 mientras este sirve al HA
  real.
- Para poder validar en el M1 sin alterar el worker normal, únicamente el compose
  local activa `RAINMAPPER_LOCAL_HA_COMPUTE_ENABLED=true`. Esta opción ejecuta
  dentro del contenedor HA local los mismos contratos y scripts que el worker;
  la imagen/despliegue HA real permanece coordinador-only por defecto.
- Tanto el camino del worker como el ejecutor HA local encadenan tres trabajos:
  reconstrucción, ML v0 y V2–V6. Solo existe una promoción de la generación
  completa y no se habilita hasta terminar los tres. No se publica un candidato
  parcial ni se hace fallback silencioso desde un worker desconectado.
- Preparar o publicar una release requiere una autorización explícita posterior
  del usuario, incluso si el gate local termina correctamente.

## 2026-08-17 - [VIGENTE][ML][ARQUITECTURA] Regeneración V2–V6 reproducible y aviso de vigencia

- Se elimina la dependencia operativa de los JSON del snapshot de laboratorio
  `mushroom-ml-snapshot-20260816`. Cada regeneración construye sus entradas
  V2–V6 desde el snapshot fresco creado por HA y consumido por el worker.
- No se añade una reconstrucción parcial: la acción existente encadena
  reconstrucción, ML v0 y V2–V6 para mantener todas las versiones alineadas con
  la misma información disponible.
- V2, V3, V4, V5 y V6 tienen el mismo estatus experimental. V2 aparece primero
  únicamente por cronología y continuidad de UI; no es la versión preferida ni
  el baseline que deba ganar por defecto.
- El batch guarda una identidad de entradas con hashes, sin datos brutos ni
  rutas privadas. El Predictor usa esa identidad para avisar si la generación
  está desactualizada o no puede verificarse.
- Las copias temporales de resultados solo se borran tras instalación íntegra;
  los fallos se conservan para diagnóstico.
- Las imágenes públicas contienen código, dependencias y defaults. HA incluye
  una plantilla de observaciones vacía; ninguna imagen incorpora observaciones,
  snapshots, hold-outs, benchmarks o modelos entrenados.
- Esta decisión reemplaza únicamente la dependencia runtime del snapshot fijo
  descrita en entradas anteriores. El snapshot de 2026-08-16 sigue vigente como
  evidencia científica inmutable para reproducir aquellos informes.

## 2026-08-17 - [VIGENTE][RELEASE] HA 0.2.256 y worker privado 1.0.10

- El usuario autorizó publicar la pareja validada localmente. El smoke previo
  superó 845 pruebas. Durante esta sesión el usuario mostró HA `0.2.256` y
  worker M1 `1.0.10` ya instalados y emparejados; esta observación no fue
  revalidada directamente por Codex contra los hosts al cierre.
- `ghcr.io/cginebrosa/rainmapperha:0.2.256` y `latest` comparten el índice OCI
  `sha256:880c2edb4a384f0e3585d9bb9c82417e988a8d2c48799f5aab2a2c7548e86665`,
  verificado con manifiestos `linux/amd64`
  `sha256:aba74127fe736b439b6941f6e786898a6bd702c1c82ca6487cfecec3e7224443`
  y `linux/arm64`
  `sha256:ee203b3579e1095beaa38de367db1c34b0c1851a190f9ddbff291fef2c80cb6c`.
- El worker sigue siendo privado y no se publica en GHCR. La imagen arm64
  `rainmapper-worker:1.0.10` tiene digest local
  `sha256:b56d68e5de63b90b120155ab23554390a8e40e6102798c4bb1fd4df18872fdd4`.
  El TAR del paquete `~/Desktop/RainmapperWorker-1.0.10/` tiene SHA-256
  `b582120db939a6e5823095b243430119d5cd993d94b57dc0c7962d93d3da2de2`;
  no contiene el volumen persistente y el paquete anterior no se sobrescribe.
- Orden de instalación: worker `1.0.10` primero y HA `0.2.256` después. El
  coordinador HA `0.2.254` ya validaba capacidades como una lista abierta bajo
  schema `0.1`, por lo que acepta las dos capacidades nuevas del worker. Así,
  cuando arranque HA `0.2.256`, ya encontrará un ejecutor V2--V6 compatible.
- La regeneración real completó reconstrucción y ML v0, pero el paso V2–V6
  falló porque `0.2.256` dependía de un fichero del laboratorio ausente en HA.
  La release permanece como estado instalado, pero su regeneración multiversión
  queda corregida solo en local y exige una release posterior antes de repetirla
  en producción.

## 2026-08-16 - [VIGENTE][ML] `lag_event` ajusta un modelo y proyecta sus horizontes

- Un modelo ajustado se define por especie, contrato temporal y estimador. En
  `lag_event`, `horizon_days` es una variable predictiva del contrato, no la
  identidad de cuatro modelos distintos.
- Las métricas y el consenso de horizontes 1/2/3/7 se calculan filtrando las
  probabilidades del mismo hold-out del modelo completo. Está prohibido volver
  a ajustar por horizonte.
- El comportamiento anterior —modelo completo más cuatro reentrenamientos—
  queda **[OBSOLETA]**: multiplicaba el coste aproximadamente por cinco y
  respondía a otra pregunta científica. Su JSON se conserva como evidencia con
  `decision_eligible=false`.
- La corrección mantiene exactamente cobertura, particiones y métricas del
  modelo completo; `lag/groups7` baja de 650,68 s a unos 157 s. Una prueba
  cuenta las evaluaciones para impedir la regresión.

## 2026-08-16 - [VIGENTE][ML] Calidad antes que acuerdo y sin Brier medio

- La selección se hace por especie, contrato temporal y estimador. No se usa un
  Brier medio entre especies ni se escoge un algoritmo por un agregado pooled.
- El consenso se estudia solo después de identificar algoritmos que superan la
  prevalencia de entrenamiento en el mismo hold-out. Dos modelos parecidos que
  predicen peor no forman una combinación útil.
- RF+ET es la pareja con mayor acuerdo bruto, pero no queda seleccionada. Un
  ensemble futuro debe materializar su probabilidad y superar al mejor miembro
  individual antes de poder activarse.
- El informe vigente es
  `docs/reports/V2_V3_V4_consensus_report002.md`. El informe 001 queda
  **[REEMPLAZADA]** para decisiones.

## 2026-08-16 - [VIGENTE][BIOLOGY V3/V4] Meteorología IDW común para comparar versiones

- V2, V3 y V4 se comparan con las mismas filas y la misma meteorología espacial:
  lluvia, Tmin, Tmax, RHmin y RHmax por IDW diario de todas las fuentes
  disponibles, radio 15 km, potencia 2 y mínimo una estación válida.
- Tmin/Tmax se corrigen a la altitud DEM de cada microárea antes de ponderar;
  RHmin/RHmax no tienen corrección altitudinal. Después se agrega por área.
- La reproducción V2 operativa de estación única se conserva como referencia,
  pero no se usa para atribuir a la versión diferencias causadas por otra base
  meteorológica.
- Procedencia, cobertura, distancias, estaciones y motivos de descarte son
  calidad auditable y nunca entran en `X`. Lluvia ausente no equivale de forma
  general a cero; solo el duplicado positivo suprimido con causa conocida usa
  la excepción ya acordada.

## 2026-08-16 - [VIGENTE][ML][DATOS] Snapshot canónico, versiones persistentes y huella

- `docker-data/mushroom-data/` contiene los ficheros canónicos de trabajo local;
  `docker-data/audits/<generación>/` conserva fuentes, derivados, hashes y
  evidencia inmutable. `/private/tmp` es solo scratch y nunca fuente de una
  instalación.
- El snapshot científico vigente es `mushroom-ml-snapshot-20260816`: 395
  observaciones, 59 microáreas, 352 filas fixed y 1.408 tareas lag elegibles. Su
  manifiesto fija los benchmarks y comparaciones de aquellos informes. No es
  una dependencia de una regeneración instalada; esa parte queda reemplazada
  por la decisión de snapshot fresco por job del 2026-08-17.
- V2/V3/V4 y futuras versiones se registran de forma genérica y se preservan
  aunque dejen de ser operativas. Los estados no se codifican con condicionales
  específicos de versión.
- Bundles nuevos usan contrato de columnas e identidad semántica por área. Un
  cambio de nombre/nota no invalida; geometría, pertenencia, posición o altitud
  invalidan las áreas afectadas. Bundles legacy sin esa identidad mantienen la
  barrera estricta de hash bruto.
- Los bundles legacy pueden bloquearse ante cambios de `known_sites`; queda
  prohibido relajar la barrera o parchearlos. Los batches nuevos comparan la
  identidad de entrenamiento del snapshot fresco y muestran su vigencia en la
  UI.

## 2026-08-19 - [VIGENTE][ML] Selección genérica y promoción manual V4–V6

- V4, V5 y V6 pasan a estado técnico `candidate`, con predicción operativa y
  todos los perfiles declarados de cada versión marcados como elegibles.
- La elegibilidad significa que entrenamiento, artefactos e inferencia tienen
  contrato implementado; no significa superioridad científica ni recomendación.
- La activación continúa siendo manual y en dos pasos: candidata completa y
  confirmación separada de la versión completa. No se promociona por métricas.
- Para cada especie, perfil y contrato, cualquier estimador declarado puede
  aportar el score si su Brier hold-out mejora la prevalencia y no está excluido
  para la entrada. Gana el menor Brier; se elimina la distinción LR/RF frente a
  modelos sombra en el dictamen operativo.
- V4 hereda explícitamente la evidencia ecológica V3. V5/V6 calculan desde su
  raw365 el evento significativo de los 90 días previos y su edad al target,
  sin añadir esos campos a `X`.

## 2026-08-16 - [SUSTITUIDA 2026-08-19][BIOLOGY V4] V4 permanece propuesta, no candidata

- V4 core reproduce V3 y valida el comparador. La meteorología ampliada y el
  balance no mejoran Brier consistentemente entre especies; SoilGrids empeora
  generalmente predicción y continuidad.
- Balance y suelo se conservan, materializan, entrenan y documentan como
  experimentales, pero quedan desactivados para predicción. Desactivar nunca
  significa borrar o dejar de validar.
- Dos observaciones revisadas ya cambian ganadores y dejan `boletus_edulis` sin
  dos clases en la partición de grupos 7. El soporte no permite promoción.
- Esta era una recomendación científica conservadora. La decisión del
  2026-08-19 permite que el usuario la active manualmente sin presentarla como
  ganadora ni eliminar esa evidencia histórica.

## 2026-08-16 - [VIGENTE][HISTÓRICO METEO] Autocuración acotada de huecos oficiales

- Una instalación existente conserva el solape diario de siete días y añade un
  detector de días completos ausentes de Meteocat y AEMET más allá de ese
  margen. No interpreta el alta o baja de una estación como hueco de red.
- Los huecos se guardan en una cola persistente, agrupados en bloques máximos de
  15 días. Cada runner procesa como máximo un bloque debido por fuente y aplica
  espera de 1/2/4/7 días ante fallos.
- Meteocat mantiene dos consultas por bloque —lluvia y condiciones— y una pausa
  de cinco segundos. AEMET usa climatología diaria con una sola petición de
  hasta 15 días por runner; no se identifica este contrato conservador con el
  backfill masivo histórico, que agrupaba dos peticiones como un mes.
- Toda reparación se archiva primero en el histórico particionado. Después se
  reaplica al CSV vivo de 180 días y solo entonces se reconoce el lote. Un
  bloque antiguo repara el histórico aunque no altere el CSV; un reinicio entre
  fases conserva el pendiente y permite terminarlo en el runner siguiente.
- El resultado pendiente es degradado, no fatal, y queda en estado e informe
  persistentes. La presentación específica en Diagnostics/Errors queda
  pendiente. La implementación está validada solo en local y no está desplegada
  en HA.
- El bootstrap histórico de una instalación virgen queda fuera de este alcance
  y continúa como tarea futura no prioritaria.

## 2026-08-13 - [VIGENTE SALVO AUTORIDAD LR/RF, SUSTITUIDA 2026-08-19][BIOLOGY V3] Tres ejes, extremos meteorológicos y consenso entre estimadores

- La nomenclatura canónica separa tres ejes: **contrato temporal**
  (`fixed_gap_7d_biology_v3` o `lag_event_biology_v3`), **estimador ML**
  (seis algoritmos) y **especie**. Un modelo ajustado es una combinación
  especie × contrato × estimador. Las especies no se denominan modelos y los
  contratos no se denominan algoritmos.
- Los seis estimadores reciben exactamente las mismas columnas activas dentro
  de un contrato y una comparación. La antigua separación LR/RF frente a
  estimadores experimentales queda sustituida por la regla genérica del
  2026-08-19.
- El Brier se calcula y decide por especie. Los agregados entre especies son
  solo diagnósticos y nunca seleccionan estimador. Cada Brier se contrasta con
  la prevalencia de entrenamiento de esa misma especie.
- El consenso se mide fila a fila entre las 15 parejas de estimadores sobre el
  mismo hold-out. Se publican diferencia de probabilidad, coincidencia respecto
  a 0,5 y proporciones de consenso alto/moderado/bajo con los umbrales ya usados
  por el Predictor. No se inventa una única etiqueta agregada por especie.
- La matriz activa no contiene medias meteorológicas. Usa lluvia IDW acumulada,
  racha seca, temperatura máxima/mínima y humedad relativa máxima/mínima. Las
  medias continúan materializadas, registradas y validadas, pero quedan
  inactivas y fuera de `X`.
- Temperatura usa los extremos de los siete días anteriores al corte, con
  corrección por altitud. Humedad relativa usa extremos en ventanas 0–3, 4–7,
  8–14 y 15–21; conserva el selector V2 sensible al corte. Así se mantiene la
  secuencia conjunta con la lluvia sin imponer un mínimo de milímetros.
- No aparece un ganador universal. En `lag_event`, el ganador por Brier es
  estable entre agrupaciones 7/14: LR para Amanita caesarea, KNN para Boletus
  aereus y Morchella, RF para B. edulis y B. pinophilus, y HGB para Lactarius
  deliciosus. RF+ET es la pareja que más coincide de forma sistemática, pero
  el consenso solo se considera útil cuando ambos superan la prevalencia.
- El soporte sigue siendo pequeño: las filas de `lag_event` repiten cada
  observación por horizonte y no cuentan como observaciones independientes.
  Ningún resultado autoriza entrenar o promover un candidato operativo.

## 2026-08-13 - [VIGENTE][BIOLOGY V3] Validación temporal y gate operativo

- La validación principal usa un corte cronológico 70/30 por especie y mantiene
  enteros los grupos de florada especie+área de hasta 14 días. La repetición con
  7 días mide sensibilidad; ninguna observación se fusiona, elimina o cruza el
  corte dentro de su grupo.
- `fixed_gap_7d_biology_v3` es la vista principal por corresponder a la salida
  semanal. `lag_event_biology_v3` se conserva como diagnóstico para horizontes
  1, 2, 3 y 7, no como una competición para escoger el score más favorable.
- Las comparaciones activan todo, quitan lluvia, temperatura o humedad relativa
  por separado, quitan temperatura+humedad y usan solo meteorología. Son pruebas
  de contribución, no instrucciones para borrar variables.
- Una promoción futura exige V2/V3 sobre las mismas filas, mejora de Brier
  repetible con grupos de 7 y 14 días, calibración/log loss no peores y ausencia
  de regresiones graves por especie cuando exista soporte suficiente.
- Mes y altitud directa permanecen inactivos en `X`, materializados y
  validados; la altitud continúa aplicándose a la corrección de temperatura.
  Las conclusiones preliminares basadas solo en LR y Brier combinado entre
  especies quedan reemplazadas por la matriz de seis estimadores por especie.

## 2026-08-13 - [OBSOLETA][GIS] Eliminar la copia local `mushroom-GIS-HA`

- `mushroom-GIS-HA` fue una copia mínima de preparación para HA, no una raíz
  consumida por el código. La resolución vigente usa la variable explícita,
  `/media/rainmapper/mushroom-GIS`, `/share/rainmapper/mushroom-GIS` como
  fallback controlado y `mushroom-GIS/` en el repositorio de trabajo.
- Antes de borrarla se comprobó que no estaba versionada, no tenía procesos con
  ficheros abiertos y que sus diez ficheros de datos eran idénticos byte a byte
  a los existentes en `mushroom-GIS`; los otros dos eran `.DS_Store`.
- Se eliminó con autorización explícita el 2026-08-13, recuperando unos 5,9 GB,
  y se retiró su regla de `.gitignore` para que una reaparición no quede oculta.
- Estado `OBSOLETA` significa aquí que la carpeta/concepto queda retirado. La
  fuente local vigente es `mushroom-GIS/`; no recrear `mushroom-GIS-HA`.

## 2026-08-13 - [VIGENTE][CONTINUIDAD] El MCP Codebase no requiere autorización

- Consultar el MCP Codebase es una acción no destructiva y está autorizada por
  defecto. No pedir permiso antes de búsquedas, trazas o lectura del grafo.
- Se mantiene la obligación de consultar antes de acciones destructivas,
  escrituras en HA no autorizadas o ampliaciones materiales de alcance.

## 2026-08-13 - [VIGENTE][GIS][UI] La altitud DEM de microárea se materializa al cambiar su geometría

- Crear una microárea o cambiar su polígono calcula automáticamente mínimo,
  máximo y media de altitud mediante una malla 5x5 dentro de la geometría y los
  guarda en `known_sites` con método, fecha y fuentes DEM. Guardar sin cambio
  geométrico reutiliza el valor materializado.
- Benchmarks, entrenamiento y predicción leen la altitud guardada; no consultan
  el DEM repetidamente. La media representativa de un área sigue siendo la
  media de las altitudes DEM medias de todas sus microáreas configuradas.
- La operación automática solo acepta altitud. Vegetación, suelo, orientación y
  demás sugerencias GIS permanecen en el flujo explícito de revisión humana.
- Las dos rutas de mantenimiento —pantalla de áreas y edición/creación desde el
  mapa de observaciones— aplican la misma regla en HA `0.2.255`, cuya imagen
  está publicada pero aún no instalada. El `known_sites` vivo de HA sí fue
  materializado con backup previo y validación 58/58.
- La cadena se amplía con el MDT25 del IGN, hoja MTN50 592, como tercer
  respaldo. Una carga masiva sobre copia local resolvió 58/58 microáreas: 396
  muestras del DEM Catalunya, 9 del DEM Andorra y 15 del IGN.
  `puertomingalvo_pm_arriba` queda en 1.329,6 m de media y
  `puertomingalvo_mas_del_sapo` en 1.279,9 m. No se infiere una altitud desde
  observaciones ni nombres; si ninguna cobertura responde se conserva
  `no_data`.

## 2026-08-13 - [VIGENTE][GIS][BIOLOGY V3] DEM oficial de Andorra como fallback transfronterizo

- El DEM ICGC de Catalunya conserva prioridad. Si devuelve ausencia o `NoData`,
  Rainmapper consulta el Model Digital d'Elevacions oficial de Andorra; si
  tampoco aporta cota, mantiene `area_altitude_missing`.
- La fuente andorrana es un raster de 5 m del Govern d'Andorra/CREAF, basado en
  cartografía de 1995, con NTF / Lambert zona III (`EPSG:27563`) y elevaciones
  originales en decímetros.
- Para operación se usa un GeoTIFF derivado autocontenido: CRS embebido, metros
  `Float32`, fondo `32768` convertido en `NoData=-9999`, compresión DEFLATE y
  hash `10e9a27d97c7e3fb05b9411e8604cdd3674df128d61fbabf6a491a64ed5bbb22`.
- Validación independiente: en `caso-1` el DEM devuelve 2073,5 m y
  el GPS del iPhone registró 2080 m, una diferencia de 6,5 m. El centro del área
  Ordino devuelve 2063,2 m.
- El derivado forma parte del dataset GIS inmutable transportado al worker y se
  reutiliza por hash en su caché. No se empaqueta en la imagen ni se transporta
  el RAR. La ausencia de licencia explícita de redistribución obliga a mantener
  los binarios fuera de Git y de releases.
- Evidencia y contrato de formato completos en `mushroom-GIS/dem-andorra/README.md`.

## 2026-08-13 - [SUSTITUIDA POR V2][BIOLOGY V3] La lluvia es IDW diaria en la microárea

- Biology V3 usa siempre una estimación espacial IDW de lluvia en el punto
  representativo de la microárea, no la estación más cercana ni un IDW solo
  cuando discrepan estaciones.
- Contrato `daily_rain_idw_radius15km_power2_v1`: radio 15 km, potencia 2 y
  distancia mínima de peso 0,1 km. Participan todas las estaciones activas con
  valor diario utilizable.
- Un cero observado es cero. Ausencia, error, valor negativo, más de 300 mm/día,
  repetición positiva consecutiva suprimida y estación retirada no participan.
  Sin contribuyentes el día queda ausente; nunca se fabrica lluvia cero.
- La fórmula coincide con MapLibre, pero el gate visual dependiente de la escala
  de color no forma parte del modelo. Prueba local real: `46,003 mm` sumando IDW
  diario y `46,059 mm` con los acumulados Tomap redondeados para la misma
  ventana/punto.
- La serie se materializa por microárea/fecha y conserva procedencia técnica
  fuera de X. Su agregación al área se rige por la decisión siguiente.
- Implementado en módulos nuevos y cubierto por pruebas; no cambia Altitude
  V2, HA ni ningún modelo promovido.

## 2026-08-15 - [VIGENTE][BIOLOGY V3/V4] Un duplicado positivo suprimido representa 0 mm

- Se conserva el IDW diario por microárea, radio 15 km, potencia 2 y agregación
  posterior por la media diaria de todas las microáreas del área.
- La decisión de calidad ya adoptada se hace efectiva y versionada: si la
  lectura de lluvia es `N/A` porque el proceso la identificó específicamente
  como repetición positiva del día anterior, esa estación aporta `0 mm` ese
  día. Es más probable que el sensor no registrase nueva lluvia que repetir
  exactamente un acumulado diario positivo.
- No se generaliza la regla: `N/A` sin esa causa, errores, negativos, valores
  mayores de 300 mm/día y estaciones retiradas siguen sin participar. Si no
  queda ningún contribuyente real o imputado, el día continúa ausente.
- Nuevos IDs:
  `daily_rain_idw_radius15km_power2_duplicate_zero_v2` y
  `area_daily_mean_microarea_idw_duplicate_zero_v2`.
- Calidad publica por separado días observados, ausentes, suprimidos e
  imputados por duplicado. Ninguno de esos contadores entra en `X`.
- El cambio está probado y aplicado solo al código y benchmarks locales; no se
  ha desplegado en HA/M1 ni se ha reconstruido un modelo operativo.

## 2026-08-13 - [VIGENTE][BIOLOGY V3] El área contextualiza la florada pero no segmenta el modelo

- Biology V3 aprende un modelo común por especie con observaciones procedentes
  de todas las áreas. `area_id` identifica el lugar donde se materializa la
  meteorología y se emite la predicción, pero no entra en X ni crea modelos
  separados por área.
- La unidad original de evidencia es la observación. Las vistas canónicas por
  microárea, fecha o área permanecen para resolver conflictos y auditar el
  target, pero no sustituyen varias observaciones por una única fila de
  entrenamiento ni reducen el recuento de evidencia disponible.
- Una florada pertenece a una especie y un área y puede contener múltiples
  observaciones. Como regla biológica general, una florada corta puede durar
  hasta 7 días y una larga hasta 14; su continuidad concreta depende de si se
  mantienen las condiciones de lluvia, temperatura y humedad. Estas ventanas
  relacionan muestras y validan ambos tipos de duración, pero no agregan ni
  eliminan observaciones. El contrato 7/14 es común a las especies objetivo;
  posibles excepciones por especie se conservarán como evidencia y solo
  cambiarán el contrato si los datos y la literatura lo justifican.
- Todas las observaciones se conservan. Las observaciones relacionadas pueden
  compartir un identificador de grupo para impedir que una misma florada cruce
  train/test, pero siguen siendo muestras separadas. Los informes publican por
  separado observaciones, fechas, áreas y grupos de validación.
- La lluvia es una condición biológica necesaria pero no suficiente. El modelo
  debe aprender cuánta lluvia, durante qué periodo y bajo qué combinación de
  temperatura y humedad resulta favorable; no se codifica un umbral biológico
  fijo como gate. Los gates del benchmark son exclusivamente de disponibilidad
  y calidad de medición.
- Una variable deja de participar en la predicción mediante estado de registro,
  no borrándola. Se sigue calculando, validando, comparando y documentando para
  que pueda reactivarse sin reconstruir su significado.

## 2026-08-15 - [REEMPLAZADA EN ESTADO OPERATIVO][BIOLOGY V4] Cierre local sin candidatura operativa

Estado histórico del experimento; sus métricas siguen siendo evidencia de aquel
contrato. No describe el catálogo operativo ni el SMI de 0.2.315. Ver adopción
compartida del 20/09/2026; no convertir retrospectivamente estos resultados.

- Biology V4 queda técnicamente cerrada y permanece `proposed`: no se elimina,
  no sustituye V2/V3 y conserva contratos, benchmarks, informes y variables
  para reevaluación futura.
- La comparación V2/V3/V4 usa filas idénticas, seis estimadores, especies y
  contratos separados. No existe Brier medio entre especies. El balance V4 no
  mejora Brier de forma estable: es desfavorable en fixed y aproximadamente
  equilibrado en lag, con direcciones distintas por especie.
- El balance sí reduce el parpadeo global de probabilidades diarias en ambos
  contratos y particiones 7/14, pero ese beneficio no compensa la ausencia de
  mejora predictiva consistente.
- El depósito SoilGrids `wv0033_0_30cm`, reconstruido por microárea y fecha,
  empeora continuidad en conjunto y tampoco fue ganador en Brier. Se conserva
  experimental, materializado, entrenable y validable, pero no seleccionado.
- Solo hay 50 etiquetas especie–área–fecha en las secuencias semanales del
  hold-out; no se aprende ni activa una capa de continuidad con tan poco
  soporte. Su contrato permanece desactivado para poder reabrirlo.
- La paridad local train/inferencia es exacta sobre 399 muestras fixed y 1.596
  lag para core, balance y suelo. La paridad de empaquetado HA–worker pertenece
  a una futura integración.
- Al no superar el gate no se entrena candidato V4, no se promociona nada y no
  se toca HA, M1, GHCR ni el `known_sites` operativo.

## 2026-08-13 - [VIGENTE CON SEMÁNTICA V2][BIOLOGY V3/V4] La lluvia del área es la media de sus microáreas

- Contrato vigente `area_daily_mean_microarea_idw_duplicate_zero_v2` (sustituye
  a `area_daily_mean_microarea_idw_v1` solo en el tratamiento de duplicados): cada día del área es la media
  aritmética de los IDW disponibles de todas sus microáreas configuradas. Una
  microárea ausente se omite; solo queda ausente si ninguna aporta valor.
- No se usa el IDW del centroide del área porque ese centroide es una geometría
  calculada y no un punto real de evidencia.
- El modelo acepta el resultado como lluvia canónica: sin penalización,
  intervalo de incertidumbre ni advertencia por la procedencia de las
  estaciones. AEMET, Meteocat, Meteoclimatic y Wunderground participan si sus
  datos superan las mismas reglas de validez.
- La procedencia de estaciones se conserva únicamente para reproducción y
  auditoría técnica; no entra en X ni modifica la predicción.
- Auditoría reproducible sobre 7.262 días-área: diferencia frente al centroide
  mediana 0,001 mm, p95 0,62 mm, p99 1,89 mm, máximo 7,89 mm; la dispersión
  entre microáreas llegó a 43,94 mm.
- Evidencia:
  `docker-data/audits/mushroom-weather-backfill-20260811/reports/biology-v3-area-idw-20260813.json`.

## 2026-08-13 - [VIGENTE][BIOLOGY V3] La incertidumbre se expresa en la predicción, no en cautelas operativas

- Una predicción futura siempre contiene incertidumbre. Biology V3 debe
  expresarla mediante probabilidades calibradas y un dictamen claro, no mediante
  una sucesión de reservas sobre cada dato ya aceptado por contrato.
- La lluvia media IDW, la corrección térmica y las demás entradas canónicas se
  usan como datos del modelo una vez superadas sus reglas de validez. No reciben
  penalizaciones ni advertencias repetidas por ser estimaciones.
- Procedencia, estaciones contribuyentes, dispersión y otros diagnósticos se
  conservan para reproducción y auditoría interna; no debilitan el resultado ni
  aparecen como un «sí, pero» en la predicción ordinaria.
- La UI solo muestra una advertencia cuando existe una incidencia accionable o
  el cálculo no puede realizarse. La ausencia total de un dato obligatorio puede
  provocar abstención; la mera naturaleza probabilística del futuro, no.

## 2026-08-13 - [REEMPLAZADA][BIOLOGY V3] La unidad operativa era especie, área y fecha

- Un episodio de entrenamiento es `(species_id, area_id, observed_at)` porque
  responde a «¿merecía la pena ir a algún lugar de esta área para esta especie
  en esta fecha?».
- Antes de formar el episodio se canonicalizan duplicados por
  `(species_id, micro_area_id, observed_at)`. Las filas originales, abundancias,
  conflictos e IDs se conservan como evidencia.
- El episodio es favorable si alguna microárea conocida fue favorable;
  desfavorable si todas las conocidas fueron desfavorables; desconocido si
  ninguna aportó target conocido. Un episodio mixto conserva sus recuentos y no
  se presenta como si toda el área hubiera respondido igual.
- Reconciliación sobre 399 filas: 348 unidades canónicas, 278 episodios (188 F,
  87 D, 3 desconocidos), 275 entrenables, 9 mixtos reales entre microáreas y 2
  conflictos internos. Los antiguos 275/11 eran la vista entrenable agrupada
  antes de canonicalizar; no hubo pérdida ni cambio de datos.
- Reemplazada el mismo día por la decisión «El área contextualiza la florada
  pero no segmenta el modelo»: esta agrupación se conserva como vista de
  evidencia y auditoría, pero las observaciones originales son las muestras de
  aprendizaje y no se fusionan.

## 2026-08-13 - [REEMPLAZADA][ML] Toda actualización operativa reconstruye y reentrena globalmente

- Reemplazada como dirección futura el 2026-08-18 por la separación entre
  entrenamiento operativo y benchmark científico. Sigue describiendo el
  comportamiento implementado hasta que se complete esa migración.
- Si cambian observaciones y se quiere incorporarlas al Predictor, se
  reconstruyen todos los artefactos y se reentrenan todos los modelos. La regla
  no depende de que existan 399 o 39.999 observaciones.
- La UI no ofrece reconstrucción por especie, solo pendientes ni generación de
  artefactos aislada. No se mantienen controles cuyo texto no corresponda al
  efecto real del servidor.
- Se conserva una única acción humana: `Reconstruir y reentrenar todo`,
  ejecutada por el worker externo para no cargar la RPi4.
- Motivo: un artefacto regenerado sin reentrenar no actualiza el modelo; los
  candidatos parciales pueden mezclar generaciones y conservar relaciones
  eliminadas, como ocurrió con la observación corregida Edulis/Olvan.
- Implementado y publicado en HA `0.2.252`, commit `8010b89`.

## 2026-08-13 - [VIGENTE][ARQUITECTURA] Dos jobs diagnósticos, un flujo y una activación conjunta

- La actualización completa conserva `worker_candidate_rebuild` y
  `worker_ml_train_v0` como jobs separados. Así mantienen diagnósticos, progreso,
  errores y resultados independientes sin obligar a refactorizar los motores.
- Al terminar verificado el candidato global, el coordinador crea
  automáticamente el training y le entrega el `features.json` candidato. No
  entrena sobre el artefacto vivo anterior.
- Los dos resultados se activan como una sola generación lógica: el coordinador
  reserva ambos, promociona artefactos y modelos, invalida la caché y limpia
  pendientes únicamente tras el éxito completo.
- Si falla la promoción de modelos, se restauran los artefactos previos; la
  promoción de modelos también revierte destinos escritos parcialmente.
- Esta decisión reemplaza el workflow manual sin chaining de 2026-08-03, pero
  conserva su separación técnica entre rebuild y training.

## 2026-08-13 - [VIGENTE][UX] Las discordancias ecológicas avisan, no prohíben

- Fecha fuera de meses habituales, altitud discordante o primera observación de
  una especie en un área/microárea deben producir un aviso evidente y
  confirmable al crear, editar o importar observaciones.
- El usuario puede aceptar la excepción. El sistema no reclasifica, descarta ni
  corrige automáticamente: las especies pueden fructificar fuera de los rangos
  habituales.
- El Predictor tampoco debe tratar `fuera de temporada` como una verdad absoluta
  cuando existan condiciones compatibles; debe expresarlo como cautela.
- Estado de implementación: pendiente. La decisión y el comportamiento deseado
  son vigentes; los cambios UI pertenecen al bloque posterior a Biology V3 o a
  una tarea independiente.

## 2026-08-11 - [VIGENTE][DATOS] Backfill histórico completo por fuente, aislado en el lab

- La recuperación meteorológica no se limita a las ventanas concretas de las
  observaciones ni a estaciones situadas dentro de 15 km. Se descargan todas
  las estaciones conocidas de cada servicio histórico para no tener que repetir
  la adquisición al añadir áreas, cambiar el selector o comparar otros modelos.
- El inicio común es `2012-06-19`, 150 días antes de la primera observación
  actual (`2012-11-16`). Cada fuente termina el día anterior al inicio de su
  histórico local ya materializado: Meteocat `2016-12-19`, Wunderground
  `2023-07-31` y AEMET `2026-05-24`.
- Meteoclimatic queda excluido de la descarga remota histórica mientras no haya
  una API o archivo validado. Sus datos locales existentes se conservan.
- El backfill complementa, no reemplaza, el histórico actual. La unión usa
  fuente, estación y fecha local; conserva filas y valores útiles previos, y
  nunca convierte silenciosamente una estación inexistente, un periodo vacío o
  un error de API en precipitación cero.
- El radio de 15 km es una regla posterior de selección: sobre el Parquet
  candidato se elige la estación históricamente utilizable más cercana y se
  hace fallback hasta ese límite. No es un filtro de adquisición.
- Descarga, normalización, unión, reconstrucción y benchmark se realizan primero
  y exclusivamente en
  `docker-data/audits/mushroom-weather-backfill-20260811/`, con respuestas
  crudas cacheadas y candidatos separados. HA permanece en solo lectura.
- Promover CSV a HA será una tarea posterior y explícita: exige backup,
  comprobación de cero pérdidas/duplicados, validación de unidades y rangos,
  reconstrucción coherente y comparación antes/después con rollback disponible.
- Contrato y manifiestos:
  `docs/mushrooms/mushroom-weather-historical-backfill-handoff-es.md`.

## 2026-08-11 - [VIGENTE][DISEÑO] El sucesor ML predice utilidad de salida y separa calidad

- El target operativo responde a si merecía la pena realizar una salida en el
  área y fecha: `scarce` o superior es favorable, `very_scarce/absent` es
  desfavorable y `pending/no visitado/no buscado` es desconocido.
- La unidad derivada canonicaliza primero especie, microárea y fecha; después
  agrega a área conservando número de microáreas favorables, desfavorables y
  desconocidas, conflictos y episodios mixtos. Un área es favorable si alguna
  microárea comprobada justificó la salida, pero la evidencia local no se
  elimina.
- Los contratos altitude v2 se congelan como referencia. Cualquier cambio de
  target, unidad o lista de columnas recibe nuevos IDs y no puede cargar bundles
  v2 por fallback.
- Cobertura, huecos, supresiones y censura son controles de calidad, no señal
  biológica. Permanecen auditables y deciden elegibilidad, pero no entran en la
  matriz X.
- La auditoría del snapshot actual produce 399 observaciones, 350 incluibles,
  275 episodios y 122 con meteorología utilizable para el corte fijo. Estas
  cifras son checks ligados a hashes, no constantes del producto.
- La implementación especificada termina en un benchmark sucesor; no entrena,
  promociona ni publica modelos. Referencias:
  `docs/mushrooms/mushroom-ml-v3-data-audit-es.md` y
  `docs/mushrooms/mushroom-ml-v3-implementation-spec-es.md`.

## 2026-08-08 - Esquema diagnóstico 2.2 y Gantt multifuente

Estado: IMPLEMENTADO Y VALIDADO EN LOCAL; PENDIENTE DE AGRUPAR EN UNA RELEASE HA.

Decisión:

- Conservar todos los diagnósticos `2.1` ya existentes en HA. No borrarlos ni
  migrarlos destructivamente: siguen siendo válidos para métricas, anomalías,
  evolución y comparación A/B.
- Tratar la versión del esquema como capacidades. La UI marca `2.1` como
  **limited detail** y `2.2` como **full source detail**, sin inventar fases que
  una ejecución antigua no registró.
- Instrumentar las fases reales de AEMET, Meteoclimatic, Meteocat y
  Wunderground con inicio inmediato y final, y persistir los intervalos
  completos también en el resumen compacto de cada fuente.
- Usar timestamps UTC inequívocos para alinear fases paralelas con la operación
  global y evitar desplazamientos por zona horaria o DST.
- Representar cada fuente como un grupo plegable sobre el mismo eje temporal
  A/B. Al desplegarlo aparecen solo sus subfases; el detalle textual usa también
  un acordeón independiente por fuente.
- Mantener los eventos globales separados de los intervalos de las fuentes. Un
  evento de AEMET nunca se coloca bajo Wunderground por orden de presentación.

Motivo: las duraciones agregadas permiten saber qué fuente fue lenta, pero no
distinguen descarga, parseo, incremental o escritura, ni permiten representar
correctamente cuatro trabajos paralelos. Los intervalos reales permiten localizar
la fase responsable sin sacrificar los históricos previos. La especificación y
el procedimiento de validación viven en `docs/runtime-diagnostics.md`.

## 2026-08-08 - Diagnostics como observabilidad histórica comparable

Estado: IMPLEMENTADO Y VALIDADO EN LOCAL; PENDIENTE DE AGRUPAR EN UNA RELEASE HA.

Decisión:

- Sacar la caja negra de Summary y concentrar estado, evolución, comparación
  A/B, Gantt, histórico y descarga en una pestaña Diagnostics.
- No fijar siete días como horizonte único. La evolución temporal permite
  7/30/90 días o toda la retención compacta; el análisis por release conserva
  las cinco versiones más recientes disponibles.
- Separar siempre Runner de Predictor y subdividir por carga comparable. Las
  medias entre acciones, vistas o cargas frías/calientes no son válidas.
- Mantener dos planos de datos: detalle corto para fases/Gantt y resumen largo
  para series y agregados. Las comparaciones antiguas sobreviven aunque roten
  sus fases, pero la UI no inventa un Gantt cuando falta detalle.
- Representar por versión media y rango mínimo-máximo junto al número de
  muestras. Una sola ejecución se muestra como muestra única, no como evidencia
  de una tendencia.
- Cargar el histórico de forma diferida y por periodo mediante el endpoint de
  Diagnostics. Summary mantiene su polling ligero.
- Usar SVG/HTML nativo, sin incorporar una dependencia de gráficas ni una base
  de datos temporal mientras el JSONL acotado cubra el uso monousuario en RPi4.

Motivo: comparar solo ejecuciones sueltas o una ventana fija de siete días no
permite atribuir una mejora/regresión a una versión si esta se instaló antes de
esa ventana. La separación entre detalle reciente y resúmenes compactos permite
conservar contexto histórico con coste acotado y sin aumentar el trabajo del
runner. La especificación completa vive en `docs/runtime-diagnostics.md`.

## 2026-08-07 - Medición automática y exclusión runner/Predictor en RPi4

Estado: INCLUIDO EN `0.2.227` PUBLICADA; PENDIENTE DE VALIDACIÓN EN RPi4.

Decisión:

- Registrar en JSONL acotado las cargas frías del Predictor, el proceso de
  actualización y la acción completa del runner, incluyendo memoria del proceso,
  cgroup, host, CPU, temperatura, duración y contadores OOM.
- Tomar muestras durante las operaciones y snapshots de memoria retenida o
  recuperada a 60 y 600 segundos. El diagnóstico es best-effort y nunca puede
  hacer fallar una predicción o actualización.
- Impedir el solapamiento mediante un lock común. Antes de lanzar un runner se
  eliminan las instancias de Predictor, su histórico meteorológico compartido y
  se fuerza una recolección de basura. Predictor muestra un aviso multiidioma
  mientras el runner está activo.
- Exponer desde el panel un ZIP limitado a métricas, último log y manifiesto; no
  exportar configuración, credenciales, observaciones, media, modelos ni datos
  meteorológicos.
- No cerrar el P0 por estimaciones locales. Seguir el ensayo de
  `docs/runtime-diagnostics.md` y revisar los ZIP reales de la RPi4.

Motivo: las gráficas de Home Assistant pueden omitir picos breves y obligaban a
vigilar manualmente. La medición persistente permite comparar runner y Predictor
por separado y comprobar tanto el pico como la recuperación posterior.

## 2026-08-07 - Corrección P0: predicate pushdown exige row groups filtrables

Estado: INCLUIDO EN `0.2.227` PUBLICADA; PENDIENTE DE VALIDACIÓN EN RPi4.

Decision:

- Conservar el filtro top-5 a ≤15 km, pero ordenar `weather_daily.parquet` por
  `(source, station_code, local_date)` y escribir row groups de 512 filas de
  forma atómica. El Parquet operativo existente tras instalar `0.2.226` contiene
  las 625.434 filas en un único row group y
  `pd.read_parquet(..., filters=...)` todavía puede leerlo completo antes de
  filtrar.
- Rechazar el layout monolítico en la ruta interactiva antes de materializar el
  DataFrame. La UI muestra un mensaje multiidioma para ejecutar primero una
  actualización meteorológica; nunca hace fallback a cargar todos los CSV.
- Crear/refrescar el catálogo ligero en streaming si falta o está obsoleto.
- Incluir el filtro normalizado en la clave de caché, usar locks single-flight y
  hacer que instancias existentes vuelvan a consultar mtime antes de predecir.
- Entre las cinco estaciones más próximas, elegir la de mayor cobertura en la
  ventana de features ya existente de 30 días y usar distancia como desempate.
  Esto evita añadir un umbral meteorológico nuevo.

Medición local: el Parquet monolítico filtrado alcanzó 318,2 MiB de RSS máximo;
el mismo conjunto con row groups de 512 alcanzó 236,1 MiB y materializó 70.490
registros/100 estaciones. La prueba arm64/RPi4 sigue siendo obligatoria antes de
cerrar el P0.

## 2026-08-07 - P0 Predictor/RPi4: filtro espacial top-5 estaciones a ≤15 km por micro-área

Estado: REEMPLAZADA PARCIALMENTE por la corrección de row groups anterior. El
filtro espacial se conserva, pero por sí solo no resolvía el pico de lectura.

Decision:

- Filtrar `weather_daily.parquet` a las ~100 estaciones relevantes (top-5 a ≤15 km
  de cada micro-área del modelo) antes de materializar objetos `DailyWeatherRecord`.
- No usar LRU, chunks por fechas ni particionado del parquet en esta fase.
- La caché `_shared_weather_stations` con invalidación por mtime (ya en 0.2.225) se
  mantiene; ahora guardará ~100 estaciones en lugar de 1.932.
- Nuevo artefacto `weather_stations_catalog.parquet`: una fila por estación con
  coordenadas y metadatos (~100 KB), generado por el runner junto al parquet diario.
- `select_station()` ampliada para intentar hasta 5 candidatas en orden de distancia
  cuando la más cercana no tiene cobertura suficiente.

Mediciones (docker-data, 2026-08-06):

| Variante | Estaciones | Filas | Estimación RAM |
|---|---|---|---|
| Actual | 1.932 | 625.434 | ~358 MiB |
| Top-5 ≤15 km / micro-área | 100 | 70.490 | ~40 MiB |

Las 46 micro-áreas del modelo quedan cubiertas. Reducción esperada: 89%.

Motivo:

- La materialización completa del histórico provoca un pico cercano a 1 GB en RPi4,
  causando pérdida de conectividad y necesidad de corte físico de alimentación.
- El filtro espacial es el mínimo cambio efectivo: elimina el 89% de los objetos sin
  afectar al modelo, al worker ni al pipeline de entrenamiento.

Alternativas descartadas para esta fase:
- Chunks por ventana de 120 días: sin filtro espacial, los últimos 120 días siguen
  conteniendo 1.765 estaciones (124.938 filas). Beneficio menor del 80%.
- LRU de ventanas: útil como segunda optimización, no como primera.
- Particionar el parquet por estación: mejora I/O futuro, no resuelve el pico inmediato.

Ver diseño detallado en `docs/mushrooms/mushroom-predictor-design-es.md`, sección 0.4.

## 2026-08-03 - [REEMPLAZADA] Worker job ml_train_v0: dos jobs separados, no chaining automatico

Estado: REEMPLAZADA el 2026-08-13 por chaining automático del coordinador y
promoción conjunta. Sigue vigente únicamente la separación técnica de los dos
jobs para diagnóstico.

Decision:

- `rebuild_v0` genera el artefacto de features (`mushroom_observation_features_v0.json`).
  `ml_train_v0` entrena modelos scikit-learn a partir de ese artefacto. Son dos jobs
  independientes, no un job monolitico.
- El campo `triggered_by_job_id` (cadena vacia = trigger manual) es el gancho para
  chaining futuro en el coordinador. No implementado aun; trigger es siempre manual.
- `work_key = "ml_train:v0:{features_digest}"`: si el usuario lanza dos jobs sobre
  el mismo features.json, el segundo es rechazado como duplicado activo.
- `promotion_eligible = True` siempre para ml_train. La promocion es manual desde la
  UI "Workers y trabajos" (boton "Promote models").
- Sin freshness check durante la promocion de ml_train: el freshness check verifica
  que inputs de reconstruccion (observaciones, GIS, weather) no han cambiado desde
  el snapshot; no aplica a training, que solo usa el artefacto de features ya generado.
- El bundle de inputs son 3 ficheros planos escritos por el coordinador:
  `job_spec.json`, `features.json`, `known_sites.json`. Sin estructura de snapshot GIS.
- La imagen worker instala `numpy==2.4.6 pandas==2.2.2 scikit-learn==1.9.0`.
- Staging usa prefijo `ml.{job_id}` para evitar colision con directorios de resultado
  de rebuild que usan solo `{job_id}`.
- Endpoints separados para evitar confusion: `/api/mushrooms/workers/jobs/ml-result-file`
  y `/api/mushrooms/workers/jobs/ml-result-complete`.

Motivo:

- Separar reconstruccion y entrenamiento permite reutilizar el mismo artefacto de
  features para multiples runs de training sin repetir GIS/DEM ni meteorologia.
- El chaining automatico requiere logica de coordinador no implementada; la separacion
  permite entregar el primer training sin esa complejidad.

Consecuencias:

- `mushroom_worker_jobs.py`, `mushroom_worker_results.py`, `mushroom_worker_transport.py`,
  `mushroom_worker_service.py`, `web_server.py`, `mushroom_workers_ui.py` y
  `rainmapper-worker/Dockerfile` modificados.
- Nuevo script `scripts/run-mushroom-ml-train-job.py` (subprocess del worker).
- 9 labels nuevos en `mushroom_labels.json` (`ui.worker_ml_train*`).

## 2026-08-03 - UI Predictor completada (Fase 4)

Estado: VIGENTE

Decision:

- Pantalla "Predictor" en `mushroom_predictor_ui.py` con 4 vistas:
  "Esta semana", "Por especie", "Consultar fecha", "Historial".
- Historial con tarjetas de estadisticas clicables que filtran por correct/FN/FP.
- Cache lazy por especie en `web_server.py`; modelos joblib cargados bajo demanda.
- Al faltar joblib (modelos no entrenados), `raise ImportError` en lugar de
  `sys.exit()` para no matar el servidor.

Bugs corregidos durante implementacion:

- numpy 1.25.2 → 2.4.6 para compatibilidad con joblib generado por scikit-learn 1.9.0.
- scikit-learn 1.9.0 anadido a `requirements.txt`.
- Historial usaba key `date`; corregido a `observed_at`.
- Estadisticas FN/FP usaban key `actual_label`; corregido a `actual`.
- Columna "Real" mostraba etiqueta de 3 vias; corregida a binaria favorable/no favorable.

## 2026-08-02 - Analisis de viabilidad ML: 8 especies, corte 2018+, Meteocat

Estado: VIGENTE

Decision:

- Dataset disponible al 2026-08-02: 772 observaciones (126 `include` + 646
  `review` pendientes de revision). Con corte 2018+ y fuente weather Meteocat,
  8 especies alcanzan el umbral minimo de ≥20 observaciones para un primer
  modelo con sentido.
- Especies viables (observaciones ≥20 desde 2018): Boletus edulis 152, Boletus
  aereus 151, Boletus pinophilus 100, Lactarius deliciosus 93, Amanita caesarea
  77, Hygrophorus marzuolus 66, Cantharellus cibarius s.l. 28, Morchella elata
  complex 22.
- Las 9 especies restantes tienen entre 2 y 7 observaciones y no entran en
  el modelo v1.
- Corte 2018+: Meteocat (XEMA) proporciona datos desde 2016-12-20. Las
  observaciones anteriores a 2018 son pocas (≤19 por especie) y no justifican
  el coste de revision para el modelo predictivo v1.
- Fuente weather confirmada para el modelo: Meteocat es la unica fuente con
  historico util para el periodo 2017-2022. Wunderground y Meteoclimatic tienen
  cobertura mas limitada hacia atras.
- Umbral empirico de observaciones: 22 (Morchella elata complex) se considera
  limite con incertidumbre alta; 66+ (Hygrophorus marzuolus) es un punto de
  partida comodo. Se usa ≥20 como criterio de entrada al modelo v1.
- El framing "primera especie: boletus_aereus" del plan ML original estaba
  escrito con 13 observaciones. Con el dataset actual, B. edulis lidera (152
  obs) y B. aereus queda en segundo lugar (151 obs). Ambas son candidatas
  igualmente validas para el primer modelo.

Motivo:

- La campana de importacion masiva de fotos de campo (646 observaciones)
  amplio el dataset de forma significativa en agosto 2026.
- Sin datos meteorologicos historicos, una observacion antigua no aporta al
  modelo predictivo aunque este bien documentada; la revision manual no
  justifica ese coste para el modelo v1.

Consecuencias:

- `docs/mushrooms/mushroom-ml-training-plan-es.md` actualizado: alcance
  multi-especie, tabla de 8 especies viables, corte 2018+, Meteocat confirmado
  como fuente weather, umbral empirico documentado.
- Las 646 observaciones importadas estan en estado `review` y deben revisarse
  antes de usarlas en calibracion o entrenamiento.
- Las observaciones pre-2018 siguen siendo validas como contexto y para futura
  expansion de cobertura weather, pero no entran en el modelo v1.

## 2026-07-20 - Publicacion HA 0.2.208 con coordinador externo

Estado: PUBLICADA, PENDIENTE DE INSTALAR EN HA

Decision y resultado:

- El usuario autorizo expresamente el paso de release. Se publico la imagen HA
  normal `ghcr.io/cginebrosa/rainmapperha:0.2.208` y `latest`, sin crear una
  imagen de desarrollo/sideload.
- Ambos tags apuntan al digest multi-arch
  `sha256:68990c43959f31a9364b18aed2c053ef2487385d283251ba6c72302a166552ab`,
  con manifests `linux/amd64`
  `sha256:82cb3d9584862b8e5bcd85fb8acc6fcd3923e5cb8cf9de633c7017560d660410`
  y `linux/arm64`
  `sha256:0be801513e0a0a397a8363731ea868d4ee5c8bb85c57640205fbc605fffbb724`.
- La importacion remota arm64 cargo coordinador/UI/core y confirmo version
  `0.2.208`, conexiones externas `False` y reconstrucciones externas `False`.
- Commit `e2f117d Release Home Assistant 0.2.208` pusheado a
  `origin/inicial`.

Validacion previa:

- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh`: OK, 369 tests.
- Tests focalizados de empaquetado/configuracion/auth: 167 OK.
- Validador micologico: 0 errores/11 warnings conocidos.
- Sin secretos, datos privados, GIS/DEM ni ficheros grandes en el contenido
  versionado o en las imagenes.

Pendiente:

- Instalar `0.2.208` en HA, comprobar arranque/fallback con ambos interruptores
  apagados y solo despues configurar privadamente `8100` y emparejar el M1.

## 2026-07-20 - Listener privado y dos interruptores para workers externos

Estado: VIGENTE

Decision:

- La web y el Ingress conservan `8099`. El protocolo headless del worker usa
  un segundo listener dedicado en `8100`; cada listener aplica una lista
  cerrada de rutas y rechaza las del otro.
- `8100/tcp` se declara en la app HA pero queda sin publicar por defecto. La
  instalacion real debera asignarle un puerto host privado y limitarlo mediante
  LAN/Tailscale, ACL y TLS segun la topologia elegida.
- La configuracion HA muestra dos opciones independientes:
  `Enable external worker connections` arranca el listener y
  `Allow external rebuilds and promotion` autoriza trabajo operativo. Ambas
  quedan desactivadas por defecto y la autenticacion Bearer es obligatoria.
- Los controles humanos de workers que permanecen en `8099` solo aceptan el
  proxy Ingress autenticado de Home Assistant. El laboratorio local habilita
  su acceso directo mediante un flag explicito que no se activa en HA.
- Borrar el token persistido del worker es una operacion local y no depende de
  que el coordinador anterior siga accesible.

Consecuencias:

- Una sonda manual desde el contenedor worker alcanzo `8100` por la red Docker;
  el host solo publico la web de laboratorio y `8099` rechazo el protocolo. El
  proceso worker antiguo no se reinicio y conserva en memoria `:8099` hasta que
  el launcher migre su configuracion en el proximo arranque. Suite: 369 tests;
  validador: 0 errores/11 warnings conocidos.
- El empaquetado local construido con el Dockerfile HA normal quedo
  inspeccionado sin volumenes: no contiene datos privados/GIS ni credenciales y
  conserva el fallback `legacy`. Quedan para P1 la eleccion/prueba de la
  publicacion privada, ACL y TLS reales. No se ha autorizado ningun bump,
  release, commit/push ni instalacion.

## 2026-07-20 - Cierre seguro del coordinador antes del empaquetado HA

Estado: VIGENTE

Decision:

- La API del worker permanece deshabilitada por defecto; la autenticacion es
  obligatoria por defecto y el modo operacional exige API y autenticacion.
- Los mensajes JSON del protocolo se limitan a 64 KiB; los uploads de
  artefactos conservan limites separados.
- Todo path recibido en manifests de snapshots/GIS debe ser relativo,
  normalizado y quedar dentro de su raiz. Se recalcula tambien la huella de
  identidad del manifest.
- Una promocion externa elimina paths auxiliares del worker y rebasa los
  metadatos conocidos a las rutas autoritativas de HA antes de instalar los
  nueve artefactos.
- `docker-data` y `mushroom-GIS` permanecen fuera del contexto de imagen. El
  coordinador puede empaquetarse en la siguiente imagen HA sin quedar
  habilitado hasta definir la opcion y la exposicion privada.

Consecuencias:

- La suite consolidada queda en 366 tests y el validador en 0 errores/11
  warnings conocidos.
- La topologia del puerto de HA, TLS/ACL Tailscale y la inspeccion de la imagen
  construida siguen siendo P1 y bloquean cualquier publicacion, no este cierre
  local.

## 2026-07-20 - Version HA normal antes de probar el worker contra HA real

Estado: VIGENTE

Decision:

- No existe ni se creara una imagen HA de desarrollo/sideload para probar el
  worker.
- La release `0.2.207` no contiene el coordinador, pairing, registro/heartbeat,
  cola, transporte ni UI del worker; por ello no puede participar en una prueba
  funcional M1 ↔ HA real.
- Primero se revisara y consolidara el prototipo local. Despues se preparara una
  version HA normal con coordinador, UI, los tres alcances y fallback HA.
- Bump, build/push, commit/push e instalacion solo se haran tras una peticion
  expresa del usuario.
- Solo despues de instalar esa version se emparejara el M1 con HA real y se
  probaran red, seguridad, cache, reconstruccion completa/parcial,
  cancelacion, freshness y promocion.
- La topologia Tailscale del host/sidecar puede estudiarse antes, pero no se
  presentara como una prueba funcional contra `0.2.207`.

Motivo:

- Probar HA real antes de que HA contenga el coordinador es circular e
  imposible; introducir una imagen paralela de desarrollo crearia complejidad
  operacional que el usuario ha descartado.

Consecuencias:

- Queda REEMPLAZADO cualquier orden anterior que situara la prueba M1 ↔ HA real
  antes de la nueva version HA.
- La reconstruccion local de HA permanece siempre como fallback y no depende de
  que exista un worker disponible.

## 2026-07-18 - Limpieza conservadora de GHCR tras 0.2.207

Estado: COMPLETADA

- Se eliminaron 60 package versions de `0.2.194` a `0.2.205`, incluidos sus
  auxiliares sin tag.
- GHCR conserva 10 entradas: `0.2.207/latest`, rollback `0.2.206` y los cuatro
  manifests auxiliares multi-arch/attestation de cada push.
- Tras la limpieza, `0.2.207`, `latest` y `0.2.206` respondieron anonimamente
  con HTTP 200 y `docker buildx imagetools inspect` confirmo `amd64`, `arm64` y
  attestations.
- El repo GitHub continua publico y no se modificaron releases ni versiones.
- Actualización 2026-08-13: tras validar HA `0.2.252`, se eliminaron 110
  entradas antiguas. GHCR conserva exactamente 10: `0.2.252/latest`, rollback
  `0.2.251` y los cuatro manifests auxiliares de cada índice. Ambos tags
  versionados siguen resolviendo `linux/amd64`, `linux/arm64` y attestations.
- Actualización 2026-08-14: con `0.2.254` instalada y `0.2.255` publicada pero
  todavía no instalada, se eliminaron las diez entradas de `0.2.251` y
  `0.2.252`. Se conservaron 15 entradas: `0.2.255/latest`, la activa `0.2.254`,
  `0.2.253` como rollback de la activa y los cuatro auxiliares de cada índice.
  Los cuatro tags consultables se verificaron después del borrado; mantienen
  índices OCI con `linux/amd64`, `linux/arm64` y attestations, y
  `0.2.255/latest` comparten el digest
  `sha256:6f91231bb721d2bdffeb56e05c77573e1f08350ef0e851271b57856c3c782de2`.

## 2026-07-18 - Objetivo V0 gobernado por el catalogo de abundancia

Estado: VIGENTE

Decision:

- Las observaciones guardan `flush_abundance`; no guardan un segundo objetivo
  manual ni requieren migracion.
- Cada entrada de `catalogs.observation_flush_abundance` define el entero
  tecnico `prediction_favorable` (`0`/`1`). El pipeline deriva de ahi el
  objetivo favorable/desfavorable y lo materializa en artefactos reconstruibles.
- `analysis_result` (`present`/`absent`) conserva su significado biologico y de
  compatibilidad, pero no es el objetivo de entrenamiento V0.
- La politica, mapping y huella del catalogo se incluyen en los artefactos y el
  modelo para auditar cada reconstruccion.
- Una reconstruccion debe fallar de forma explicita si falta el campo o no es
  un entero 0/1; no se permite un fallback hardcoded silencioso.

Motivo:

- La utilidad predictiva buscada es decidir si una salida merece la visita, no
  solo si hubo algun ejemplar.
- Mantener la regla en el catalogo permite cambiar la politica sin duplicar
  datos derivados en las observaciones ni usar textos traducibles como claves.

Consecuencias:

- El catalogo persistente de HA debe actualizarse antes de reconstruir con una
  politica nueva.
- La UI puede mostrar Favorable/Desfavorable junto a la abundancia original sin
  anadir otra columna ni alterar el JSON fuente.
- Falta verificar explicitamente en HA los recuentos finales de todas las
  abundancias tras la reconstruccion `0.2.207`.

## 2026-07-18 - Plataforma privada de computo externo para reconstruccion y ML

Estado: VIGENTE

Decision:

- Generalizar el worker V0 a una plataforma de jobs privados para
  reconstruccion, construccion de datasets, entrenamiento y evaluacion ML.
- La primera topologia sera solo HA + Mac M1. M5 y una posible VM en AWS quedan
  como destinos futuros y no bloquean la primera implementacion.
- Conservar la reconstruccion V0 local de HA como fallback permanente. El
  entrenamiento ML experimental puede esperar al worker sin fallback en la
  Raspberry ni afectar al modelo activo.
- HA y el worker deben llamar a pipelines compartidos en `rainmapper_core`, con
  entradas/salidas explicitas; no se aceptan implementaciones paralelas.
- Separar `rebuild_v0`, `build_ml_dataset`, `train_ml_model` y
  `evaluate_ml_model` para reutilizar datasets inmutables sin repetir GIS/DEM o
  meteorologia en cada entrenamiento.
- El primer worker ejecutara en el M1 una imagen ligera, sin GIS/DEM ni otros
  datasets pesados semiestaticos. HA conserva su copia autoritativa; el worker
  los sincroniza la primera vez a un volumen persistente versionado y despues
  solo cuando cambia el manifest.
- Imagen, servicio/contenedor y volumen usaran nombres genericos
  `rainmapper-worker:<version>`, `rainmapper-worker` y
  `rainmapper-worker-data`; no llevaran sufijos M1/M5 ni configuracion del host.
  La imagen y el Compose seran identicos al moverlos. El primer arranque solo
  necesitara bootstrap seguro de HA/Tailscale, generara una identidad opaca y
  creara o reutilizara el volumen persistente.
- La imagen se construira y transferira de forma privada con Docker; no se
  publicara en GHCR ni en Internet. `docker save/load` no transporta el volumen;
  un host nuevo lo reconstruye desde HA o mediante una exportacion privada
  separada y validada.
- HA seguira siendo fuente de verdad de datos vivos, jobs y artefactos
  operativos aceptados. El worker iniciara conexiones, descargara snapshots y
  subira resultados; nunca escribira directamente en las rutas vivas.
- La comunicacion usara una URL Tailscale fija de HA. Se evaluaran Tailscale en
  el host y Tailscale dentro del despliegue Docker; esta segunda opcion favorece
  portabilidad, pero requiere un spike de red/permisos y no elude las politicas
  de un equipo de trabajo.
- Una reconstruccion V0 obsoleta se rechaza. Un run ML puede conservarse como
  candidato historico ligado a su snapshot/dataset, pero ningun modelo se
  activa automaticamente: la promocion sera humana, explicita y reversible.

Motivo:

- La reconstruccion completa medida por el usuario tarda aproximadamente 40 s
  en un M1 Pro y 4 min 44 s en HA/Raspberry Pi.
- El mayor coste inicial esta en reconstruccion GIS/meteo y features; despues,
  validacion cruzada y experimentos ML pueden reutilizar la misma capacidad sin
  duplicar transporte, seguridad ni coordinacion.

Consecuencias:

- No cambia el release HA actual. Desde el 2026-07-19 existe un prototipo local
  del pipeline comun y un CLI de salida aislada. El mismo dia se anadio
  `InputManifest 0.1`,
  snapshot privado con hashes y comparacion semantica automatica; los nueve
  artefactos resultaron equivalentes a HA `0.2.207`. Despues se conecto
  `web_server.py` al pipeline mediante un flag opt-in, con `legacy` como default;
  una imagen HA local aislada completo la ruta compartida en unos 41,7 s y
  mantuvo equivalencia 9/9 sin tocar datos vivos. El adaptador compartido
  genera los nueve artefactos en staging, los promociona con rollback y solo
  entonces limpia el estado pendiente. Se verificaron fallos unitarios en las
  cuatro fases, rollback durante promocion, un fallo real en Meteorologia
  despues de GIS/DEM y cancelacion real al 1 % de GIS/DEM; en ambos runs reales
  se conservaron los nueve artefactos aceptados y se limpiaron temporales.
- `JobSpec 0.1` y `ResultManifest 0.1` quedan implementados localmente. El job
  fija snapshot, datasets, alcance y nueve salidas; el resultado liga sus nueve
  hashes/tamanos al job y comprueba contadores derivados de los JSON. Un run
  real dio 9/9 artefactos validos y equivalentes; alterar el snapshot declarado
  o un artefacto hizo fallar la validacion.
- La ruta compartida sigue siendo opt-in y `legacy` continua como default. No
  se cambiara ese default ni se publicara una version HA sin una decision y
  validacion explicitas.
- Pipeline, snapshot y contratos de job/resultado ya estan verificados en
  local. La primera imagen `rainmapper-worker:local-contract-test` tambien queda
  validada en arm64: 151.477.088 bytes, contenido minimo, ejecucion no-root sin
  red, job completo en 42,130 s y 9/9 artefactos equivalentes. El volumen
  `rainmapper-worker-data` sobrevivio al reemplazo del contenedor y fue
  verificado desde una instancia nueva. La cache GIS versionada y su transporte
  autenticado se probaron despues localmente; Tailscale sigue pospuesto hasta
  cerrar fallos/freshness y primera descarga grande real.
- El roundtrip local `docker save/load` queda comprobado: TAR de 151.497.216
  bytes y SHA-256
  `69a266478efdcdb45cb4e19afa928c5a10e917bb81a6745e9806bea4545829c2`;
  `docker load` restauro una etiqueta retirada con el mismo image ID y esta
  reutilizo el volumen 9/9 sin red ni pull. Esto valida formato y arranque
  local, no sustituye una futura prueba en daemon limpio u otro host, porque la
  etiqueta original mantuvo las capas durante el ensayo.
- La sincronizacion de datasets pesados usa staging, hashes y activacion
  atomica. Un fallo conserva la version anterior y no inicia el calculo. Desde
  el 2026-07-19 esa semantica esta implementada y probada localmente para
  `mushroom_gis_v0`: 10 ficheros/6.306.367.027 bytes en
  `rainmapper-worker-data`, verificacion profunda valida, reutilizacion
  superficial sin recopia y rebuild sin montaje GIS del host en 42,033 s con
  equivalencia 9/9. Desde el 2026-07-20 el coordinador sirve ademas manifest y
  bytes por un endpoint ligado a Bearer/worker/claim y a los paths exactos del
  JobSpec. El worker compara fingerprint, comprueba espacio, transmite
  directamente a staging y activa atomicamente. Tests sinteticos validan carga
  ausente, reutilizacion sin red, cambio y fallo conservando la version activa.
  Una prueba real posterior partio de un volumen nuevo aislado, transfirio los
  10 ficheros/6.306.367.027 bytes, supero verificacion profunda y en un segundo
  job reutilizo la cache con cero bytes. El volumen habitual no se sustituyo ni
  borro. Sigue pendiente una segunda version real del dataset y repetir la
  portabilidad en otro host/daemon.
- La primera UI solo necesitara HA/M1. M5 y AWS requeriran sus propias pruebas
  de arquitectura, privacidad, red, rendimiento y coste cuando se incorporen.
- La interfaz humana se centraliza en la UI de Rainmapper, no en el contenedor
  headless. La primera pantalla local `Workers y trabajos` consulta el health
  real mediante la red Docker privada `rainmapper-local-compute`, conserva HA
  como destino operativo y deja visible pero deshabilitada la ejecucion externa
  hasta que el worker anuncie una API de jobs compatible. La consulta directa
  inicial de un unico health queda reemplazada por registro/heartbeat outbound:
  cada instalacion persiste `worker_id` y nombre visible en su volumen, anuncia
  aparte la maquina fisica y la UI renderiza una coleccion de workers. El nombre
  humano nunca sustituye al ID opaco. No se simulara un envio externo ni se
  duplicara la logica de reconstruccion.
- La identidad de trabajo se separa de la asignacion: un `work_key` derivado de
  tipo, alcance y snapshot impide dos ejecuciones equivalentes activas aunque
  apunten a workers distintos. Un claim usa lease/token y queda revocado al
  reasignar antes del inicio; despues del inicio se cancela y se crea otro
  intento. El calculo corre en un subproceso supervisado para permitir
  cancelacion cooperativa o forzada sin detener heartbeats. HA puede cercar y
  rechazar resultados de un worker incomunicado, pero no matar fisicamente un
  contenedor remoto sin un canal de administracion adicional.
- El alta local usa pairing, no copia manual de tokens: Rainmapper muestra un
  unico codigo temporal activo de 10 minutos/uso unico y el launcher lo recibe
  por stdin o prompt oculto. HA guarda solo el hash del token permanente por
  `worker_id`; el token real vive exclusivamente en el volumen del worker.
  Heartbeat y API de jobs exigen Bearer, una nueva alta rota la credencial y la
  UI puede revocarla. Revocar da de baja tambien el registro/heartbeat visible
  y restablece HA si ese worker era el ejecutor predeterminado; el historial de
  jobs conserva el nombre del destino. La URL de ping sigue siendo publica solo para descubrir
  compatibilidad y que hace falta pairing, no para ejecutar trabajos.
- La entrega de inputs del worker se hace por pulls HTTP autenticados y
  autorizados tambien por el claim del job. Rainmapper congela `JobSpec 0.1`,
  manifest y datos vivos en un bundle privado; el worker solo puede pedir paths
  declarados, descarga a staging con limites y SHA-256 y exige la huella GIS
  exacta antes de persistir. La prueba local real transfirio 7 ficheros y
  111.031.244 bytes sin montar `docker-data`, ejecutar el pipeline ni modificar
  el modelo. Si falta la version GIS requerida, el mismo contrato descarga solo
  los paths declarados a staging, valida SHA-256 y activa la version de forma
  transaccional antes de iniciar el calculo.
- Desde el 2026-07-20 el protocolo local ejecuta ademas un rebuild candidato
  completo. El worker usa el pipeline compartido en un subproceso cancelable,
  publica progreso, sube primero `ResultManifest` y despues las nueve rutas
  exactas. Rainmapper vuelve a autorizar por Bearer/worker/claim, valida contrato,
  tamanos, hashes y contadores, guarda solo un candidato privado y lo compara
  contra los artefactos vivos. La primera prueba real termino 9/9 `equivalent`;
  las nueve huellas vivas permanecieron intactas.
- Una validacion local integral posterior comprobo cancelacion cooperativa y
  forzada durante GIS/DEM, limpieza de parciales, corte/reconexion de la red
  Docker con continuacion del mismo job, reintentos idempotentes y rechazo de
  corrupcion o inputs obsoletos. La promocion operativa es siempre manual: HA
  vuelve a validar el candidato y la freshness, instala atomicamente las nueve
  rutas, conserva los artefactos anteriores en una copia por `job_id` y solo
  despues limpia el estado pendiente. El primer job operativo local completo
  termino en 49 s, fue 9/9 equivalente y se promociono con copia de seguridad y
  recibo auditable. Para evitar acumulacion, solo se conservan las dos copias de
  promocion mas recientes; cada una contiene los nueve artefactos derivados
  (aproximadamente 2 MB), no GIS/DEM. La poda de copias anteriores ocurre
  unicamente despues de una promocion exitosa.
- El selector externo se habilita exclusivamente en el Compose del laboratorio
  mediante `RAINMAPPER_WORKER_OPERATIONAL_ENABLED=true`. Admite alcance
  completo, pendientes y una especie. En alcances parciales, Rainmapper crea
  antes de la promocion un conjunto completo mezclando solo los IDs declarados
  por el JobSpec con las salidas vivas; despues sustituye atomicamente las nueve
  rutas. El valor por defecto, el release HA y sus rutas de fallback no cambian.
  Habilitarlo en HA real exige una decision/release posterior y una prueba
  Tailscale.
- La unica entrada visible para iniciar reconstrucciones pasa a ser `Workers y
  trabajos`. El aviso de modelo desactualizado y las antiguas acciones de
  Observaciones/modelo aprendido navegan alli con el alcance preseleccionado;
  no lanzan una reconstruccion al hacer clic. La pagina conserva `Todas`,
  `Pendientes` y `Una especie` para HA.
- El registro privado multi-worker conserva tambien un
  `default_executor`: `home_assistant` o `worker:<worker_id>`. Es una
  preseleccion explicita, no una politica de failover. Si ese worker esta
  desconectado, no emparejado, sin API compatible o no admite el alcance, la UI
  bloquea el envio, explica el motivo y permite elegir manualmente HA u otro
  destino. Nunca cambia a HA en silencio. Dos reconstrucciones externas sobre
  especies disjuntas pueden ejecutarse en paralelo, pero una completa o dos
  alcances con especies comunes se rechazan mientras sigan activos. Sus
  promociones se serializan para que cada mezcla parcial lea el ultimo modelo
  aceptado y no pierda el resultado disjunto promocionado justo antes.
- La barra superior de `Workers y trabajos` contiene las acciones compactas de
  emparejamiento y ejecutor predeterminado, siguiendo el mismo patron visual de
  las pantallas de mantenimiento. La seleccion parcial externa se habilito solo
  despues de validar contrato, mezcla, cancelacion y promocion local.
- El diseno completo y sus preguntas abiertas quedan en
  `docs/mushrooms/mushroom-v0-external-worker-design-es.md`.

## 2026-07-11 - Cache-busting runtime del MapLibre protegido

Estado: VIGENTE

Decision:

- El `index.html` protegido de MapLibre debe servirse con `Cache-Control:
  no-store`.
- `web_server.py` debe reescribir los query strings de assets del visor
  protegido a `RAINMAPPER_APP_VERSION`.
- Los cache-busters versionados de `index.html` siguen actualizandose con cada
  release, pero la ruta protegida no debe depender solo de ese valor estatico.

Motivo:

- En `0.2.198`, la imagen contenia el codigo nuevo del popup IDW con
  `pointValues.rain`, pero el HTML seguia referenciando `app.js?v=0.2.196`.
- En navegadores/HA esto podia cargar JavaScript antiguo aunque la imagen nueva
  estuviera instalada.

Consecuencias:

- Si un cambio de MapLibre no aparece en HA, comprobar primero el HTML servido,
  el query string de assets y la cache antes de modificar el calculo.
- `0.2.198` queda reemplazada funcionalmente por `0.2.199` para esta parte.

## 2026-07-11 - Backfill mensual con ventanas locales exactas

Estado: VIGENTE

Decision:

- `backfill_months_enabled` activa reconstrucciones por ventanas mensuales.
- Antes del primer lanzamiento se hace backup de incrementales.
- `months_init`, `months_end`, `months_interval` y
  `backfill_pause_seconds` controlan el rango, tamano de ventana y pausa.
- `Current step` debe mostrar tambien las pausas entre ventanas.
- Wunderground en modo backfill mensual recibe fechas locales exactas
  `YYYY-MM-DD` de la ventana; no debe aplicar el desplazamiento/relectura del
  modo normal por dias.
- El modo normal por dias mantiene deliberadamente la relectura de mes anterior
  cuando el rango cruza mes, para refrescar datos recientes que Wunderground
  puede cerrar tarde.

Motivo:

- El primer backfill mensual reutilizo la logica normal de Wunderground y
  repitio llamadas de meses adyacentes, por ejemplo julio de 2024 en dos
  ventanas consecutivas.
- Ese comportamiento es util en updates normales cercanos a cambios de mes,
  pero no en una reconstruccion administrativa por ventanas exactas.

Consecuencias:

- Hay dos comportamientos deliberados: backfill mensual exacto y update normal
  tolerante/relector.
- Para reconstrucciones largas, el coste esperado sigue siendo estacion x mes;
  usar filtros, ventanas pequenas y pausas.

## 2026-07-11 - Filtro de estaciones por fuente en backfill

Estado: VIGENTE

Decision:

- `backfill_station_filter` acepta entradas con separador `source::ids`.
- Ejemplo: `wunderground::ICANIL20`.
- Los IDs multiples se separan por coma.
- Aunque conserva ese nombre por compatibilidad, no depende de
  `backfill_months_enabled`: se aplica también a los updates Wunderground
  normales y debe restaurarse a vacio tras una ejecucion dirigida.
- Solo Wunderground consume actualmente el filtro. La sintaxis reserva el
  prefijo de fuente para una posible extension futura, pero AEMET, Meteocat y
  Meteoclimatic todavía lo ignoran.

Motivo:

- Reconstruir historico completo por todas las estaciones es innecesario cuando
  solo se han anadido una o dos estaciones.
- El separador `::` evita ambiguedades razonables si algun ID externo contiene
  `:`.

Consecuencias:

- Wunderground ya se puede probar de forma acotada por estacion.
- La sintaxis conserva sitio para extender el filtro a otras fuentes sin crear
  parametros separados por fuente.
- Dejar el filtro configurado limita también las siguientes actualizaciones
  ordinarias de Wunderground.

## 2026-07-11 - Valores IDW puntuales en popup MapLibre

Estado: VIGENTE

Decision:

- El popup de click largo debe mostrar `Valores IDW` antes de la estacion con
  lluvia mas cercana.
- Debe calcular y mostrar todas las metricas relevantes del punto, no solo la
  metrica seleccionada en el mapa.
- Orden actual: lluvia, temperatura, temperatura corregida por DEM, humedad y
  viento/racha.
- Si el punto no tiene soporte IDW para una metrica, mostrar `-`.

Motivo:

- El color del overlay ayuda por zonas, pero para consultar un punto concreto el
  usuario necesita valores numericos sin cambiar de selector de variable.

Consecuencias:

- El calculo extra se ejecuta solo al click largo, no en cada render continuo.
- La lluvia debe aparecer aunque el mapa tenga seleccionada otra metrica.

## 2026-07-11 - API keys locales y Meteocat

Estado: VIGENTE

Decision:

- El entorno local puede pasar `GMAP_API_KEY` y `AEMET_API_KEY` desde variables
  de entorno si las opciones HA locales no las tienen.
- No guardar claves reales en el repo.
- No anadir de momento una clave Meteocat a `config.yaml`.

Motivo:

- La clave detectada era de Meteocat, pero el flujo actual usa Dades Obertes de
  GENCAT; no sirve para resolver el limite historico de esa fuente sin cambiar
  la integracion.

Consecuencias:

- AEMET local no deberia fallar por ausencia de variable si existe en `.venv` o
  en el entorno que arranca Docker.
- Meteocat historico con token queda descartado por ahora.

Actualizacion 2026-07-10: `0.2.194` cambia Wunderground para usar la API diaria JSON como fuente primaria de datos mensuales, con fallback al scraper HTML solo cuando la API no devuelve datos. Para que el rendimiento mejore realmente, los metadatos de estacion se leen de `estacions_wunderground.csv` y solo se consulta HTML si falta cache o si la API falla. Prueba local con 99 estaciones: `scrape_seconds=8.2s`, `Updated stations: 99`, `Failed stations: 0`, `API fallback errors: 6` para `ICASCA2`, `IPUIGR11` e `IQUERA1` en dos cortes mensuales. Estado de release: REEMPLAZADA por versiones posteriores; la decision de API primaria Wunderground sigue VIGENTE.

Actualizacion 2026-07-11: la correccion por altitud de la capa MapLibre `IDW`
deja de ser una aproximacion por altitud media de estaciones y pasa a usar DEM
Terrarium/Mapzen por celda, solo para metricas de temperatura. El calculo se
mantiene en navegador, acotado por viewport y limites conservadores de
celdas/tiles; si el DEM externo no esta disponible o excede esos limites, el
visor vuelve al IDW normal. La cabecera del mapa solo muestra estado cuando el
usuario tiene IDW activo, esta mirando temperatura y la correccion esta
activada: badge verde `IDW DEM` si se usa DEM, badge rojo `IDW sin DEM` si hay
fallback. Con correccion desactivada o metrica no temperatura, no muestra badge.
Se anade `maplibre_estimated_field_dem_zoom` como default HA y setting por
dispositivo (`8|9|10`, default `9`), mas globos de ayuda traducidos solo en los
settings IDW para evaluar el patron antes de llevarlo al resto de paneles.
Estado de release: REEMPLAZADA por `0.2.199`; la decision tecnica DEM sigue
VIGENTE. Publicado originalmente en imagen HA `0.2.196` y `latest`, digest
multi-arch
`sha256:98ff4f9399cf0ef9f8b3bf8b513b92c9977ac6f520fbbc634af6a39374ba4284`;
la validacion activa ya no es esta version sino `0.2.199`.

## 2026-07-10 - GHCR multi-arch y repo publico durante instalacion HA

Estado: VIGENTE

Decision:

- Mantener el repositorio GitHub abierto/publico durante la deteccion,
  instalacion o update de Home Assistant cuando HA necesite leer metadata desde
  GitHub.
- No limpiar GHCR hasta que el usuario confirme que la version HA actual instala
  y arranca.
- Al limpiar GHCR, conservar siempre la version activa, `latest`, el rollback
  inmediato y las entradas auxiliares sin tag asociadas a los manifests
  multi-arch/attestations de esas versiones.
- Si HA devuelve `manifest unknown` para una version recien publicada, verificar
  primero con `docker buildx imagetools inspect` y con acceso anonimo al
  manifest GHCR antes de hacer bump de version.

Motivo:

- Tras publicar `0.2.193`, una limpieza GHCR borro manifests auxiliares sin tag
  del push multi-arch. Docker local seguia pudiendo mostrar informacion parcial
  si habia cache/autenticacion, pero HA fallo con `manifest unknown`.
- Republicar la misma etiqueta `0.2.193` restauro los manifests necesarios sin
  cambiar codigo ni version.

Consecuencias:

- La limpieza GHCR debe ser conservadora y consciente de la estructura
  multi-arch, no solo de tags visibles.
- No cerrar el repo ni tocar el paquete mientras HA esta instalando.

## 2026-07-09 - Fotos de observaciones como media persistente

Estado: VIGENTE

Decision:

- Guardar fotos reducidas de observaciones bajo
  `mushroom-data/media/observation-photos/<year>/<nombre-original>`.
- Conservar nombre original de la imagen dentro de una carpeta anual para evitar
  carpetas por observacion y mantener trazabilidad con `source.name`.
- Mantener las fotos y JSON operativo fuera de Git; en local viven bajo
  `docker-data/mushroom-data/` y en HA bajo `/share/rainmapper/mushroom-data/`.
- El preview EXIF de alta/edicion/duplicado es un modal separado: cancelar no
  modifica el formulario; aceptar aplica fecha, coordenadas, altitud y origenes
  al formulario, pero nada se escribe al JSON hasta `Guardar observacion`.
- Las miniaturas abren modal interno de imagen/EXIF; no se abre una pestana
  externa del navegador.

Motivo:

- El usuario quiere poder auditar posteriormente la foto usada para posicionar
  cada observacion sin guardar originales enormes.
- Una imagen alrededor de 1-2 MB por observacion es aceptable para el volumen
  previsto.
- La aplicacion debe evitar aplicar por error datos de una foto equivocada.

Consecuencias:

- Al mover datos locales a HA para validar fotos, copiar tanto
  `mushroom_observations.json` como `mushroom-data/media/`.
- Los campos de origen de ubicacion/altitud deben derivarse del flujo EXIF y
  ser visibles/editables con cuidado; si una observacion antigua tiene foto
  asociada cuyo EXIF coincide, puede reconstruirse como foto/EXIF.

## 2026-07-05 - `mushroom-data` como fuente operativa unica de setas

Estado: VIGENTE

Decision:

- Centralizar datos micologicos vivos, artefactos v0 reconstruibles y estado del modelo bajo `/share/rainmapper/mushroom-data/`; en desarrollo local esto es `docker-data/mushroom-data/`.
- Dejar `tmp/mushroom-lab/` solo para pruebas locales explicitas, QGIS o scripts exploratorios. No usar `mushroom-lab` para artefactos estables del modelo v0.
- No mantener fallbacks de lectura a rutas antiguas del modelo. Si falta `mushroom-data/mushroom_model_v0.json`, la UI debe tratar el modelo como pendiente y reconstruirlo desde las observaciones actuales.
- Persistir el estado de especies pendientes en `mushroom-data/mushroom_model_v0_state.json`.
- Al subir este trabajo a HA, reemplazar los datos de especies, observaciones, catalogos, mappings, labels y artefactos v0 por la copia validada local de `mushroom-data`; no mezclarla con datos micologicos antiguos de HA.

Motivo:

- El proyecto ya no esta en una fase de laboratorio separada para estas piezas. Mantener rutas paralelas (`mushroom-data`, `mushroom-lab/working`, defaults versionados) hizo que pantallas distintas leyeran estados distintos y genero confusion sobre si el modelo estaba actualizado.
- Home Assistant tendra menos CPU que el Mac local; por eso el estado pendiente permite reconstrucciones manuales y acotadas por especies, pero sin ocultar que el modelo esta desactualizado.

## 2026-07-04 - Modelo aprendido v0 como evidencia descriptiva

Estado: VIGENTE

Decision:

- Mantener `mushroom_model_v0.json` como salida descriptiva/auditable del laboratorio local.
- No tratarlo todavia como predictor operativo ni como modelo ML supervisado completo.
- Generarlo desde observaciones locales reconstruidas, separando positivos y negativos cuando existan.
- Mostrar soporte, ratios, gaps y rangos observados por especie.
- No escribir `mushroom_profiles.json` desde el modelo aprendido.
- No fijar pesos, umbrales ni ventanas meteorologicas por especie a partir de pocas observaciones.

Motivo:

- El usuario quiere empezar a aprender desde las observaciones ya disponibles sin esperar miles de datos.
- Con pocas observaciones, el valor real esta en ver relaciones, contradicciones y gaps, no en producir una puntuacion aparentemente definitiva.
- La v0 debe seguir siendo explicable y trazable.

Consecuencias:

- La pantalla `Evidencia > Modelo aprendido` es una auditoria tecnica.
- El valor principal debe aparecer junto al parametro revisado: `Parametros`, `Especies > General`, `Especies > Ecologia` y `Fenologia y Topografia`.
- Cualquier promocion de candidatos al perfil debe ser manual, visible y reversible.

## 2026-07-04 - Reconstruccion de modelo v0 desde observaciones, no solo GIS

Estado: VIGENTE

Decision:

- El laboratorio de observaciones deja de tratarse como una accion aislada de "reconstruir GIS".
- La accion visible debe reconstruir el modelo v0 local desde las observaciones seleccionadas o visibles:
  GIS/DEM por observacion, contexto meteorologico, features v0 unificadas y modelo aprendido v0.
- Las features v0 deben conservar la procedencia de los valores cuando sea posible:
  `field` para lo declarado por el observador y `gis` para lo inferido por capas GIS/DEM.
- La pantalla `Parametros` debe comparar perfil, evidencia v0 y valores emergentes mostrando la fuente dentro de cada chip.
- "Evidencia observacional" no debe usarse para una mezcla de observacion de campo y GIS si no se distingue la procedencia.

Motivo:

- El usuario necesita ver juntos los tres puntos de vista: parametros declarados de la especie, lo observado en campo y lo que dicen GIS/DEM.
- Una observacion puede no declarar todos los arboles o rasgos presentes, y GIS puede aportar contexto adicional; a la vez, GIS puede ser incompleto o depender de mappings.
- Llamar "GIS" al flujo completo confundia el objetivo real y ocultaba que el resultado alimenta el modelo v0 aprendido.

Consecuencias:

- El modelo aprendido v0 sigue sin escribir perfiles automaticamente.
- Cualquier promocion futura de valores debe ser manual y mostrar soporte por fuente.
- La pantalla `Evidencia` debe distinguir mejor en futuras iteraciones entre evidencia declarada por observador, evidencia GIS/DEM y coincidencias mixtas.
- La entrada de observaciones debe distinguir siempre campo (`field`) de GIS/DEM (`gis`) en features/modelo; el formulario ya captura hosts, bosque, suelo, habitat y orientacion observados como evidencia de campo opcional.

## 2026-07-04 - Evidencia local no modifica perfiles automaticamente

Estado: VIGENTE

Decision:

- Las decisiones de evidencia GIS (`promover`, `ignorar`, `mantener`, `dudoso`, `confirmar`, `reiniciar`) guardan estado de revision interno.
- Ese estado permite ordenar el trabajo humano y evitar repetir decisiones.
- No cambia automaticamente hosts, bosques, suelos, habitat, altitud, fenologia ni meteorologia en el perfil.

Motivo:

- Evita contaminar perfiles productivos con inferencias prematuras.
- Permite iterar con observaciones reales sin convertir cada gap o candidato en dato productivo.

Consecuencias:

- Hace falta una fase futura de "candidatos/diff/promocion" para aplicar cambios al perfil.
- Esa fase debe mostrar de donde sale cada propuesta y permitir revertir.

## 2026-07-04 - Directiva UI multiidioma y usable

Estado: VIGENTE

Decision:

- Toda pantalla nueva o modificada del dominio setas debe ser coherente con el look and feel existente, usable para una persona y multiidioma.
- No se aceptan paneles tecnicos crudos salvo acuerdo explicito con el usuario.
- Estados, decisiones, botones, cabeceras y ayudas visibles deben tener labels traducibles.

Motivo:

- El mantenimiento de especies/catalogos/evidencias va a crecer y debe seguir siendo operable.
- La UI de Rainmapper ya soporta `ui_language`; romper esa regla crea deuda inmediata.

Consecuencias:

- Antes de hardcodear texto visible en `mushroom_profiles_ui.py`, revisar si pertenece a `mushroom_labels.json`.
- Las futuras pantallas de evidencias/modelo deben priorizar comparacion visual y claridad, no dumps JSON.

## 2026-06-27 - Mantener JSON de setas como defaults versionados y copia editable en HA

Estado: VIGENTE

Decision:

- Tratar `mushroom-data/mushroom_profiles.json`, `mushroom-data/mushroom_reference_catalogs.json` y `mushroom-data/mushroom_gis_mappings.json` como defaults versionados empaquetados con la app.
- En Home Assistant, mantener la copia viva editable en `/share/rainmapper/mushroom-data/`.
- La UI de administracion de setas debe editar la copia persistente, no los defaults de la imagen.
- En primer arranque o primera activacion del modulo, si faltan ficheros persistentes, copiarlos desde los defaults; si existen, no sobrescribirlos al actualizar.
- El futuro motor de prediccion debe leer primero `/share/rainmapper/mushroom-data/` y usar los defaults versionados solo como fallback.
- Las pantallas de mantenimiento de perfiles y catalogos deben prever importacion/exportacion JSON y exportacion de una plantilla vacia del modelo.
- La primera fase de UI de mantenimiento cubre `mushroom_profiles.json` y `mushroom_reference_catalogs.json`; `mushroom_gis_mappings.json` queda como dato versionado, validable y consultable para impacto, pero sin editor completo hasta una fase posterior.
- Los valores controlados no ecologicos, como `review_status`, confidence y prioridades de calibracion, son contrato del modelo/validador/backend, no un campo `controlled_values` dentro de los JSON de perfiles.
- Estados validos de `metadata.review_status`: `draft`, `needs_review`, `reviewed`, `validated`, `deprecated`.

Motivo:

- Los perfiles y catalogos necesitan mantenimiento desde HA sin perder cambios en actualizaciones.
- Los defaults versionados siguen dando una base reproducible, testeable y recuperable.
- La importacion/exportacion permite mantenimiento externo, backup manual y migraciones controladas.

Consecuencias:

- Cualquier guardado desde UI debe validar antes de persistir, crear backup con timestamp y escribir de forma atomica.
- Importar un JSON debe mostrar resumen de cambios antes de confirmar y bloquear referencias rotas.
- Exportar plantilla vacia debe preservar `schema_version`, `model_purpose`, estructura raiz y grupos/campos principales, pero sin datos de especies o catalogos.
- No modificar automaticamente perfiles al importar catalogos, ni catalogos al importar perfiles, salvo flujo de migracion explicito y confirmado.
- En pruebas locales, la unica copia operativa es `docker-data/mushroom-data/`,
  porque representa `/share/rainmapper/mushroom-data/` y es lo que lee la UI.
  Los scripts de mantenimiento que afecten a datos visibles deben apuntar por
  defecto a esa copia viva mediante `rainmapper_core.mushroom_paths`; los
  defaults versionados se actualizan solo con una opcion explicita.
- Cuando se decida subir el modulo de setas a HA, los datos micologicos vivos
  de HA no son fuente de verdad para especies, observaciones, catalogos ni
  mappings. En esta fase la fuente de verdad funcional es la copia local
  `docker-data/mushroom-data/`; el despliegue debe reemplazar en HA:
  `mushroom_profiles.json`, `mushroom_observations.json`,
  `mushroom_reference_catalogs.json`, `mushroom_gis_mappings.json` y
  `mushroom_labels.json` por los equivalentes locales validados.
- Ese reemplazo no afecta a `users.json`, `devices.json`, historicos
  meteorologicos, ficheros de estaciones ni datos de lectura de fuentes
  meteorologicas bajo `/share/rainmapper/Data/`.

Estado de implementacion:

- Commit `54a86d0` introduce los defaults versionados, documentacion, validador y tests.
- La capa backend minima queda en `rainmapper_core/mushroom_store.py`.
- La imagen HA copia `mushroom-data/` y `scripts/validate-mushroom-data.py` a `/app/`.
- Endpoints admin disponibles en `rainmapper-app/app/web_server.py`: `GET/POST /api/mushrooms/validate`, `GET /api/mushrooms/export?file=profiles|catalogs|gis&source=current|persistent|default`, `GET /api/mushrooms/template?file=profiles|catalogs` y `POST /api/mushrooms/import` con `{file, data}`.
- `POST /api/mushrooms/import` solo permite `profiles` y `catalogs`; `gis` queda solo lectura en esta fase.
- Primera UI WebUI de catalogos disponible en `/mushrooms/catalogs`: hub de metricas, filtros por grupo, busqueda, tabla de IDs, creacion de entradas nuevas por grupo con plantilla minima validada, detalle con JSON editable por entrada, panel de validacion cruzada y bloque avanzado de import/export/plantilla JSON del catalogo completo.
- La UI de catalogos usa POST server-side por ingress HA, igual que `Users`; los endpoints JSON quedan como base para futuras pantallas cliente.
- Primera release HA que incluye backend/store y UI de catalogos: `0.2.150`, imagen `ghcr.io/cginebrosa/rainmapperha:0.2.150/latest`, digest multi-arch `sha256:35e42628eeb0937ec800608e9251fa0ef8148d4f6a626aea52a13a341ba71c0f`, commit `ecf2ed8`. Validacion local: `./scripts/smoke-test.sh` OK con 97 tests. Validacion HA: no cerrarla como buena por 404 en HA ingress al pulsar `Mushroom catalogs`; fix local aplicado con rutas relativas, seeding de defaults al arrancar y contador `Reference errors` derivado del validador para evitar falsos positivos GIS.
- La semantica exacta de `Reference errors` debe revisarse cuando esten completos el mantenimiento de perfiles, el mantenimiento GIS y el motor de prediccion; por ahora no debe contar cadenas tecnicas GIS que no sean IDs internos de catalogo.

## 2026-06-28 - Borrado defensivo de especies mediante archivado previo

Decision:

- No permitir borrado irreversible directo de una especie activa desde `mushroom_profiles.json`.
- El flujo soportado es activo -> archivado -> restaurado o borrado permanente desde archivo.
- Las especies archivadas se guardan fuera del JSON activo, en `/share/rainmapper/mushroom-data/archived/mushroom_profiles_archived.json`.
- `Restore species` solo puede restaurar si el `species_id` no existe ya en perfiles activos.
- `Delete permanently` solo aparece para especies archivadas y debe mostrar doble advertencia de navegador, incluyendo que no se puede deshacer.

Motivo:

- `species_id` es clave estable del modelo de prediccion; borrar un perfil activo por error podria romper mantenimiento, calibracion futura u observaciones asociadas.
- Archivado conserva recuperacion y auditoria practica sin contaminar el JSON activo que consume el motor.
- El borrado permanente queda disponible para limpiar pruebas, pero requiere una accion previa defensiva.

Consecuencias:

- La UI debe presentar `Archive species` para perfiles activos, no `Delete species` directo.
- El archivo de especies archivadas no forma parte del modelo predictor activo; se usa solo para mantenimiento.
- Si en el futuro hay observaciones/calibraciones vinculadas, el archivado/restauracion debera validar tambien esas referencias.

Actualizacion 2026-06-28: `0.2.169` no debe cerrarse como buena para este flujo porque en HA los modales de `New species`, `Duplicate species` y `Restore species` quedaban visibles pero no interactivos por una colision de `z-index` del backdrop heredada de los modales antiguos de Users. `0.2.170` corrige esa capa y queda como version a validar para el ciclo de vida defensivo.

Actualizacion 2026-06-28: desde `0.2.171`, `Archive species` no requiere reescribir manualmente el `species_id`. La UI muestra el ID seleccionado en solo lectura y el POST confia en el `species_id` oculto de la accion seleccionada. La confirmacion defensiva queda en el modal y el `confirm()` del navegador; el requisito de escribir el ID se retira porque era redundante y poco ergonomico para mantenimiento HA local.

## 2026-06-29 - Observaciones de setas como store propio y calibracion futura

Decision:

- Guardar observaciones de floradas en `mushroom-data/mushroom_observations.json`, separado de `mushroom_profiles.json` y `mushroom_reference_catalogs.json`.
- Mantener los valores tabulados de observaciones en `mushroom_reference_catalogs.json`, no hardcodeados en UI/backend.
- Usar `mushroom_labels.json` como diccionario general de labels de setas, sustituyendo el antiguo `mushroom_parameter_labels.json`.
- Tratar el alta/edicion de observaciones como mantenimiento HA server-side, con validacion global antes de persistir y backup atomico como perfiles/catalogos.
- Aplicar estrategia defensiva al borrado: una observacion activa solo puede archivarse; el borrado permanente solo existe desde observaciones archivadas y exige doble confirmacion de navegador mas confirmacion backend por `observation_id`.
- Mantener `calibration_use`, `validation_status` y `source_quality` como conceptos separados: uso en calibracion, aceptacion/validacion y fiabilidad del origen no significan lo mismo.

Motivo:

- Las observaciones seran la base para calibrar o confirmar si los parametros de especies son correctos frente a datos reales de campo.
- Separarlas de perfiles evita mezclar modelo teorico con evidencia observada.
- Los catalogos tabulados permiten cambiar opciones de abundancia, origen, validacion o uso sin tocar codigo.

Consecuencias:

- `rainmapper_core/mushroom_store.py` debe sembrar y validar tambien `observations`.
- `scripts/validate-mushroom-data.py` valida especies, coordenadas, fechas, catalogos de observacion y rangos de calidad.
- La UI inicial de `Observations` cubre alta, edicion, archivo, restauracion y borrado permanente; importacion CSV/JSON queda como tarea futura.
- `ui_language` queda disponible en `config.yaml`; desde `0.2.177` se aplica al dominio `mushrooms` via `RAINMAPPER_MUSHROOM_UI_LANGUAGE` tras reiniciar el add-on. Control Board y Users quedan fuera de esta primera fase.

Estado:

- Publicado en HA `0.2.175`, imagen/digest documentados en la nota de auditoria superior de su cierre; pendiente de validacion operativa en Home Assistant.
- Publicado en HA `0.2.176`: los grupos de reference catalogs se etiquetan desde `mushroom_labels.json` (`catalog_group.*`) para todos los catalogos actuales, sin fallback silencioso; si falta una clave, la UI muestra `missing label: catalog_group.<grupo>`. Imagen/digest/commit documentados en la nota de auditoria superior; pendiente de validacion visual en HA.
- Publicado en HA `0.2.177`: labels visibles de perfiles, parametros, calibracion, observaciones y reference catalogs se leen desde `mushroom_labels.json` segun `ui_language`; `/mushrooms/catalogs` cuenta referencias desde `mushroom_observations.json` para evitar falsos unused en catalogos de observaciones. Imagen/digest/commit documentados en la nota de auditoria superior; pendiente de validacion visual en HA.
- Publicado en HA `0.2.178`: la pantalla interna `Especies` traduce labels de meteorologia/scoring y valores controlados mediante `mushroom_labels.json` (`value.*`), y el resumen `General` traduce patrones de temporada desde catalogos. Imagen/digest/commit documentados en la nota de auditoria superior; pendiente de validacion visual en HA.
- Publicado en HA `0.2.179`: el tab interno de especies `Fenologia y Topografia` separa secciones, usa pastillas editables para meses, compacta retrasos/altitudes en grids 2x2 y anade label para `snowmelt_bonus`. Queda pendiente revisar el schema climatico cuando se defina el motor de prediccion: semantica de saturacion 30d, lluvia acumulada 30d y ubicacion conceptual de deshielo.
- Publicado y validado en HA `0.2.180`: el editor de especies conserva el tab interno tras guardar o tras errores de validacion; los filtros de observaciones son editables; los pesos de scoring se separan del modelo de habitat en Parametros; patrones de temporada y orientaciones pasan a pastillas catalogadas traducidas; la lista lateral de especies anade cabecera `Conf./Prio./Rev.`, tooltips y scroll interno.

## 2026-06-29 - Evidencia obligatoria para el motor predictivo de setas

Decision:

- No fijar parametros numericos del futuro motor predictivo de setas por intuicion de Codex.
- No convertir una deduccion general de literatura en umbral, peso o ventana especifica por especie sin fuente documental verificable o calibracion local.
- No asumir que una fuente contiene un dato si no se ha podido leer su contenido real.
- No presentar como decision tecnica un supuesto que no se pueda demostrar con documentacion, codigo fuente real o datos locales trazables.
- Mantener una biblioteca/manifiesto de fuentes en `docs/mushrooms/literature/README.md`, separando PDFs locales reales, fuentes open access bloqueadas para descarga automatica y referencias `DOI-only`.
- Si una fuente no esta disponible como texto completo local, la documentacion debe decirlo y limitar las conclusiones al nivel de evidencia realmente revisado.

Motivo:

- El motor de prediccion afectara decisiones operativas y no debe apoyarse en parametros inventados.
- Rainmapper ya tiene datos meteorologicos amplios; el reto es elegir features y calibrarlas con evidencia, no aumentar el schema por especulacion.
- Las observaciones reales deben convertirse en la fuente principal para ajustar el modelo local cuando la literatura no proporcione valores transferibles a Cataluna.

Consecuencias:

- `docs/mushrooms/mushroom-predictor-design-es.md` debe distinguir evidencia, hipotesis y decisiones pendientes.
- Cualquier implementacion futura del motor debe poder explicar de donde sale cada parametro: fuente documental, valor global conservador o calibracion local.
- Las fuentes bloqueadas por Cloudflare/Anubis/paywall no deben guardarse como falsos PDFs ni tratarse como leidas completas.
- Si no hay evidencia suficiente, la salida correcta del motor o de la documentacion es "datos insuficientes", no un parametro inventado.

## 2026-07-02 - Perfiles v0 promovidos dentro del schema rico

Decision:

- Promover la primera carga v0 a `mushroom-data/mushroom_profiles.json`.
- Mantener la estructura rica completa de `mushroom_profiles.json`, pero
  tratar como activos v0 solo ecologia amplia, temporada, altitud amplia y
  estado de revision/calibracion.
- Conservar la UI rica actual como vista avanzada/aparcada. La futura UI v0
  debe mostrar solo campos activos, no borrar ni reescribir el trabajo rico.
- Si el schema rico exige campos numericos para validar, permitir placeholders
  marcados explicitamente como `v0_placeholder`. La proyeccion v0 no debe
  usarlos como pesos ni parametros.
- Conservar afinidades enriquecidas antiguas que no proceden de la fuente v0
  dentro de los arrays ricos, pero marcarlas con `v0_active: false` para que la
  proyeccion v0 las ignore.
- Promover tambien los gaps de catalogo v0 a
  `mushroom-data/mushroom_reference_catalogs.json`, siempre referenciandolos en
  los perfiles productivos que los solicitaron para no introducir warnings de
  catalogo sin uso.

Motivo:

- El usuario quiere evitar tirar el trabajo ya hecho en perfiles, catalogos y
  UI, pero tambien necesita una v0 operativa y explicable.
- La fuente normalizada cubre 21 especies, incluyendo las 11 iniciales y 10
  especies incorporadas en esta promocion.
- Los catalogos iniciales cubrian la mayor parte de la v0. Los gaps detectados
  se promocionan de forma controlada junto con sus referencias de perfil.

Estado:

- Implementado `scripts/build-mushroom-profile-v0-candidate.py`.
- Documentado en `docs/mushrooms/mushroom-profiles-v0-candidate-build-es.md`.
- `mushroom-data/mushroom_profiles.json` contiene 21 perfiles productivos.
- `mushroom-data/mushroom_reference_catalogs.json` contiene los 12 IDs nuevos
  necesarios para cerrar los gaps v0 iniciales, con 32 referencias desde
  perfiles.
- El script sigue generando salidas revisables en
  `tmp/mushroom-lab/working/profiles/` y reporte en
  `tmp/mushroom-lab/output/reports/`.
- Cubierto por `tests.test_mushroom_profile_v0_candidate_builder`.
- No hay bump de version HA ni publicacion de imagen por esta decision.

## 2026-07-04 - Retirar `v0_catalog_gap_promoted` como origen visible

Decision:

- Eliminar `v0_catalog_gap_promoted` de los perfiles productivos y del builder
  candidato v0.
- Mantener los IDs de catalogo ya promovidos y las referencias desde perfiles,
  pero no tratarlos como un origen ecologico separado.
- No mostrar `Catalogo v0` como origen en la UI. Los origenes operativos deben
  quedar limitados a fuentes comprensibles para revision humana: perfil
  original, Marc Estevez, observacion de campo y GIS/DEM.

Motivo:

- `v0_catalog_gap_promoted` era metadato tecnico de una migracion: indicaba que
  un ID faltaba en catalogos y fue creado para poder representar una senal de la
  fuente v0.
- Ese flag no aporta fuerza ecologica ni evidencia adicional. Mantenerlo en la
  UI confundia el origen real de la afinidad con un detalle de construccion.
- El proyecto aun tiene pocas especies y pocas observaciones; es mejor retirar
  ahora el ruido tecnico que arrastrarlo hasta HA.

Consecuencias:

- El builder puede seguir usando `catalog_gap_candidates` como entrada historica
  para asegurar referencias validas, pero no escribira flags ni notas de
  promocion en cada afinidad.
- La auditoria historica queda en Git, en la fuente normalizada de Marc y en
  esta decision, no en campos visibles de mantenimiento.

## 2026-07-04 - Marc Estevez como fuente documental primaria reutilizable

Decision:

- Crear `scripts/apply-mushroom-literature-source.py` para aplicar fuentes
  literarias normalizadas a afinidades ecologicas de perfiles.
- Usar `source_ids` como metadato minimo de procedencia dentro de cada afinidad,
  sin crear una estructura grande de evidencias persistidas.
- Aplicar la fuente normalizada de Marc Estevez como `relationship: primary`
  para cada afinidad listada.
- Mantener `affinity: 0.0` + `v0_placeholder: true` solo cuando haya que crear
  una fila nueva para cumplir el schema rico, sin tratarlo como peso numerico.

Motivo:

- Marc Estevez es la fuente documental mas fiable disponible en esta fase. Si
  lista una afinidad, la ficha debe reflejarla como afinidad fuerte salvo que
  una fuente normalizada futura marque explicitamente lo contrario.
- La UI necesita mostrar de donde sale una relacion (`Marc`) sin mezclarlo con
  evidencia local viva (`Obs`, `GIS/DEM`) ni con detalles tecnicos de catalogo.
- El mismo flujo debe poder reutilizarse si se anade otra fuente literaria
  fiable o nuevas especies.

Consecuencias:

- `source_ids` es procedencia documental, no parametro del motor numerico.
- Observaciones y GIS/DEM seguiran entrando por el modelo v0 aprendido o por
  promocion manual revisable, no por este script.
- La operativa queda documentada en
  `docs/mushrooms/mushroom-literature-source-apply-es.md`.

## 2026-07-01 - GIS mappings como contrato revisable entre capas locales y catalogos internos

Decision:

- Mantener `mushroom-data/mushroom_gis_mappings.json` como contrato revisable entre valores crudos de capas GIS y IDs internos de `mushroom_reference_catalogs.json`.
- Preferir la seccion `exact_value_mappings` para capas locales activas como MVC50 y geologia 1:50.000.
- Identificar cada mapping por `source_id`, `field` y `raw_value`.
- No permitir IDs de destino como texto libre en UI: los destinos se eligen mediante opciones cerradas contra `host_taxa`, `forest_types`, `soil_types`, `lithology_types` y `habitat_features`.
- Mantener tres estados cerrados de revision:
  - `accepted`: revisado, usable y computable.
  - `pending_review`: persistido para no perderlo, pero pendiente de decision; puede tener IDs propuestos, pero no emite salida computable.
  - `ignored`: revisado y descartado; no emite IDs y evita que el valor vuelva a aparecer como candidato pendiente.
- El reconstructor GIS lee mappings, pero no debe escribirlos automaticamente. La escritura ocurre desde la pantalla `GIS mappings`.
- Para `geology_50000`, mapear por `Codi` y mostrar `Descripcio` como contexto humano; no crear mappings independientes para `Descripcio` si el codigo ya identifica la unidad.

Motivo:

- El futuro predictor debe comparar datos GIS contra catalogos internos estables, no contra textos crudos de proveedores externos.
- Los valores GIS observados en campo real necesitan revision humana, trazabilidad y posibilidad de descarte.
- Persistir `pending_review` e `ignored` evita perder trabajo entre reconstrucciones y evita que el mismo valor reaparezca continuamente como nuevo.

Consecuencias:

- `accepted` es el unico estado que alimenta features computables del laboratorio y futuro motor.
- `pending_review` e `ignored` deben conservarse como valores conocidos sin salida computable.
- La UI `/mushrooms/gis-mappings` debe mantener filtros por mapeado/pendiente, busqueda, ordenacion, fila seleccionada visible, detalle editable, modal visible de errores y selector de IDs restringido a grupos relevantes.
- Nota supersedida por la decision del 2026-07-05: el contrato persistente ya queda resuelto. Las salidas HA reutilizables de setas viven bajo `/share/rainmapper/mushroom-data/`; `tmp/mushroom-lab/` queda para pruebas locales/QGIS.

Estado:

- Implementado localmente en commit `ef9bbc6 Add GIS mappings lab UI`.
- Validado en esa implementacion con `py_compile`, `git diff --check`, `tests.test_mushroom_store`, `tests.test_mushroom_data_validator` y `scripts/validate-mushroom-data.py` con 0 errores y 7 warnings conocidos.
- No hay bump de version HA ni publicacion de imagen por esta decision.

## 2026-07-04 - Rutas micologicas centralizadas para HA y laboratorio local

Decision historica, supersedida en parte por la decision del 2026-07-05 `mushroom-data` como fuente operativa unica:

- Centralizar la resolucion de rutas de setas en `rainmapper_core/mushroom_paths.py`.
- Mantener un unico contrato conceptual:
  - defaults versionados: `mushroom-data/` en repo o `/app/mushroom-data/` en imagen HA;
  - datos vivos editables: `/share/rainmapper/mushroom-data/`;
  - artefactos derivados del modelo v0: desde 2026-07-05 tambien `/share/rainmapper/mushroom-data/`;
  - desarrollo local: `docker-data/` representa `/share/rainmapper`;
  - `tmp/` queda para artefactos temporales/locales no persistentes, como QGIS o pruebas aisladas.
- Los modulos `mushroom_store`, `mushroom_gis_lab`, `mushroom_observation_context`, `mushroom_observation_features` y `mushroom_learned_model` deben usar este helper en vez de repetir heuristicas propias.
- Se conserva compatibilidad con overrides por entorno (`RAINMAPPER_SHARE_ROOT`, `RAINMAPPER_MUSHROOM_DATA_DIR`, rutas concretas de artefactos y `RAINMAPPER_WEATHER_DATA_DIR`). No reintroducir `RAINMAPPER_MUSHROOM_LAB_DIR` para artefactos operativos estables.

Motivo:

- El rebuild completo del modelo v0 podia vaciar el modelo aprendido si un modulo leia defaults vacios en vez de la copia persistente con observaciones.
- Tener la logica de rutas repetida en cada builder aumenta el riesgo de que HA, Docker local y scripts lean/escriban sitios distintos.

Consecuencias:

- Antes de subir este flujo a HA, la ruta contractual para datos maestros, features, modelos reconstruibles y estado es `/share/rainmapper/mushroom-data/`.
- `docker-data/mushroom-data/` es la representacion local de ese contrato.
- Los defaults versionados solo sirven para seed/fallback, tests y recuperacion; no deben ganar prioridad sobre datos persistentes existentes.

## 2026-07-04 - Rebuild v0 con progreso visible y tiempos

Decision:

- La accion de reconstruir modelo v0 desde Observaciones no debe bloquear la pagina hasta terminar.
- El POST arranca un job en segundo plano y vuelve inmediatamente a la pantalla con una ventana modal de progreso.
- La ventana consulta `/api/mushrooms/rebuild-status` y muestra:
  - fase actual y numero de fase;
  - porcentaje total;
  - porcentaje de fase;
  - tiempo total transcurrido;
  - tiempo de la fase actual;
  - ETA total y ETA de fase cuando hay progreso medible;
  - mensaje final o error.
- La ventana no se cierra automaticamente. El boton `Close` solo aparece cuando el job termina o falla, para poder leer el tiempo final real.
- El paso GIS/DEM reporta progreso por observacion mediante callback. Las fases meteorologia, features y modelo aprendido reportan inicio/fin de fase y tiempos, sin inventar progreso interno.

Motivo:

- En Mac el rebuild puede parecer rapido, pero en Home Assistant puede tardar bastante mas.
- El usuario necesita saber si la reconstruccion sigue viva, que paso esta ejecutando y cuanto tarda cada fase antes de promover el flujo a HA.

Consecuencias:

- El estado del job es en memoria y sirve para feedback operativo de la WebUI; los artefactos persistentes operativos son JSON/CSV bajo `mushroom-data/`.
- Si se reinicia el servidor durante un job, se pierde la ventana de estado pero no cambia el contrato de datos.
- Si una fase futura necesita progreso interno fiable, debe exponer callback o contadores; no simular porcentajes tecnicos sin soporte.

## 2026-07-04 - Vista V0 como default operativo de setas

Decision:

- La WebUI de mantenimiento de setas entra por defecto en vista `V0` cuando la
  URL no trae `view`.
- La vista `Enriched` sigue existiendo, pero debe pedirse explicitamente con
  `view=enriched` desde el conmutador.
- Los enlaces y selectores de especie deben preservar `view=v0` para no saltar
  accidentalmente a `Enriched` al navegar entre especies o secciones.

Motivo:

- La revision diaria de observaciones, evidencia, parametros y modelo v0 se
  esta haciendo sobre el contrato operacional v0. Que `Enriched` sea el default
  confundia el estado visual y ocultaba si se estaba trabajando en el contrato
  productivo o en el perfil rico completo.

## 2026-06-29 - Laboratorio local como base del predictor de floradas

Decision:

- Cambiar el enfoque del motor de setas desde literatura incompleta hacia evidencia local reproducible.
- Crear un laboratorio local bajo `tmp/mushroom-lab/`, ignorado por Git, para procesar fotos geolocalizadas, observaciones positivas/negativas, historicos meteorologicos copiados de HA y capas DEM/GIS.
- Usar `docker-data/` como copia mutable local de `/share/rainmapper` cuando se quiera capturar observaciones con la WebUI real sin tocar Home Assistant.
- Mantener los datos reales del laboratorio fuera del repo: fotos, coordenadas, historicos HA y capas GIS no se versionan.
- Generar primero condiciones observadas y parametros candidatos experimentales, no cambios automaticos sobre `mushroom_profiles.json`.
- Posponer cualquier boton productivo de UI para recalcular parametros hasta validar el pipeline local.
- Usar la UI local de observaciones como herramienta de captura rapida, no como fuente productiva hasta que el usuario decida subir version HA.

Motivo:

- Las fuentes bibliograficas localizadas no bastan para fijar umbrales por especie transferibles a Catalunya.
- El usuario dispone de fotos geolocalizadas y observaciones reales de los ultimos anos, incluidas posibles salidas negativas.
- Rainmapper ya tiene los historicos meteorologicos necesarios para reconstruir lluvia, temperatura, humedad y viento previo a cada observacion.
- Las capas oficiales de ICGC/ICC e IGN/CNIG pueden aportar DEM, topografia, cubiertas, vegetacion, litologia y suelos.

Consecuencias:

- El siguiente trabajo debe empezar por copiar historicos HA a `tmp/mushroom-lab/input/ha-data/` y construir un extractor local.
- Para acelerar la captura manual, la UI de observaciones puede importar fotos EXIF, duplicar observaciones como plantilla sin guardar, recuperar EXIF desde duplicados, importar varias fotos/carpeta, ordenar la tabla por cabeceras, seleccionar filas completas y preservar filtros/archivadas despues de acciones; esos guardados siguen siendo datos locales cuando se usa `rainmapper-ha-ui` montando `docker-data/`.
- El primer POC debe resolver observaciones + meteorologia antes de anadir DEM/GIS.
- DEM/GIS se incorporan despues como enriquecimiento local, preferentemente con raster/vector descargados o WCS/WFS; WMS sirve para visualizar, no como fuente primaria de atributos.
- Un futuro boton de UI deberia llamarse conceptualmente `Recalcular candidatos desde observaciones`, mostrar diferencias y requerir aplicacion manual campo a campo. No debe sobrescribir parametros de especie automaticamente.
- La documentacion canonica de este flujo es `docs/mushrooms/mushroom-local-observation-lab-es.md`.

## 2026-06-30 - `mushroom_gis_mappings.json` como contrato de traduccion GIS

Decision:

- Mantener `mushroom_gis_mappings.json` como pieza necesaria para el predictor espacial.
- Usarlo para traducir codigos externos de capas GIS oficiales a IDs internos de `mushroom_reference_catalogs.json`.
- No depender en el motor de nombres crudos de capas externas ni de textos libres.
- No completar mappings por intuicion: cada mapping debe provenir de una capa concreta, campo concreto y valor externo comprobado.
- Si una coordenada cae en una clase externa sin mapping, el motor debe reportar un gap de GIS y reducir confianza si procede, no inventar una equivalencia.

Motivo:

- Los perfiles de especie expresan ecologia en vocabulario interno estable.
- Las capas oficiales describen territorio con codigos y nomenclaturas propias.
- Sin una capa de traduccion, cualquier cambio de fuente GIS obligaria a tocar perfiles o codigo del predictor.

Consecuencias:

- El laboratorio GIS debe documentar fuente, licencia, cobertura, resolucion, CRS, capa, campo y valores usados.
- ICGC/ICC queda como primera fuente candidata para Catalunya: DEM, cubiertas, vegetacion/habitats, geologia/litologia y suelos si existe capa util.
- IGN/CNIG queda como fuente candidata estatal: MDT/DEM, SIOSE/coberturas y otras capas descargables o consultables por WFS/WCS.
- WMS puede usarse para inspeccion visual, pero no debe ser fuente primaria del calculo porque devuelve imagen y no atributos estructurados.
- La UI de catalogos debe seguir mostrando impacto de dominio y referencias GIS, pero una UI completa para mappings puede esperar hasta elegir fuentes GIS definitivas.

## 2026-06-30 - Duplicado de observaciones como plantilla no persistida

Decision:

- `Duplicar` una observacion no debe crear un registro nuevo inmediatamente.
- Debe abrir una plantilla prellenada sin `observation_id`.
- El `observation_id` se genera solo al guardar, usando la fecha final de la observacion.
- Si desde la plantilla duplicada se sube una o varias fotos EXIF, las observaciones creadas usan fecha, coordenadas, altitud y origen de cada foto.

Motivo:

- El formato operativo `obs_YYYYMMDD_NNNN` solo tiene sentido si la fecha del ID coincide con la fecha real guardada.
- Duplicar es una herramienta de velocidad para registrar varias especies de una misma salida o reutilizar una observacion como plantilla de importacion EXIF.
- Crear primero y editar despues genera IDs incoherentes cuando se cambia fecha o se recupera EXIF de otra foto.

Consecuencias:

- El backend conserva un handler defensivo para `duplicate_observation`, pero el flujo normal de UI usa query `duplicate_from` y formulario `create_observation`.
- Guardar desde duplicado puede crear una o varias observaciones.
- Las acciones de observaciones deben preservar filtros, ordenacion, especie seleccionada, observacion seleccionada y estado del panel de archivadas.

## 2026-06-30 - Importacion EXIF de observaciones y subida colaborativa futura

Decision:

- Mantener `Pillow==12.2.0` en `requirements.txt` mientras exista importacion o recuperacion EXIF desde observaciones.
- La UI de observaciones puede importar una o varias fotos JPEG con EXIF, usando una plantilla comun para observador, experiencia, calidad, abundancia, validacion, especie y uso en calibracion.
- Los campos extraidos automaticamente desde EXIF son fecha de observacion, latitud, longitud, altitud si existe, `source.type = photo_exif`, `location.source = photo_exif` y `source.label` basado en el nombre del archivo.
- Si una foto no tiene EXIF util de fecha/GPS, no se deben inventar coordenadas ni fecha.
- HEIC/HEIF no queda garantizado por esta decision. Si se necesita soportarlo, evaluar conversion server-side a JPEG preservando EXIF util y documentar dependencias extra en HA.
- La subida futura desde MapLibre para colaboradores debe quedar detras de un permiso/toggle de usuario, por ejemplo `can_upload_mushroom_observations`, similar a metricas, IDW y Heatmap.
- Las observaciones subidas por colaboradores deben quedar pendientes de revision y fuera de calibracion automatica hasta validacion manual del propietario.

Motivo:

- Las fotos geolocalizadas del usuario son la via mas rapida para construir una base local de observaciones historicas.
- Duplicar observaciones y recuperar EXIF reduce mucho el tiempo de carga cuando una salida contiene varias especies.
- La subida colaborativa puede acelerar la recopilacion, pero introduce riesgos de privacidad, calidad de datos y validacion.

Consecuencias:

- El laboratorio local puede crecer con datos reales sin tocar HA productivo si se usa `rainmapper-ha-ui` contra `docker-data/`.
- No persistir imagenes completas salvo decision explicita posterior; la preferencia inicial es guardar metadata/observacion.
- Validar tamano, cantidad, EXIF ausente y permisos antes de exponer esta funcionalidad en MapLibre.
- Documentacion relacionada: `docs/mushrooms/mushroom-local-observation-lab-es.md`, `docs/mushrooms/ui/profiles/mushroom-observations-ui-current-state-es.md`, `docs/mushrooms/mushroom-predictor-design-es.md` y `docs/todo.md`.

## 2026-06-27 - Compactar panel expandido de usuarios sin cambiar contratos backend

Decision:

- Ajustar solo el contenido del usuario expandido en Home Assistant `Users`, sin redisenar toda la pantalla.
- Mantener `User details`, `Permissions` y `Audit` dentro del formulario `update_user` para no romper el guardado actual.
- Convertir `Permissions` en un grid de tarjetas con metadata centralizada para que nuevos permisos puedan anadirse sin duplicar markup.
- Mover `Security` a un bloque separado y compacto, preservando los forms/handlers actuales de `Set password`, `Reset password` y `Delete user`.
- Trackear la especificacion y referencia visual en `docs/ui/rainmapper-user_panel_redesign.md` y `docs/ui/rainmapper-user_panel_redesign.png`.

Motivo:

- La version accordion de `Users` funciona, pero el panel expandido seguia ocupando demasiado espacio y dejaba mucho desbalance visual entre detalles, permisos, seguridad, dispositivos y auditoria.
- Los permisos van a crecer si la app evoluciona, por lo que conviene preparar una UI en tarjetas sin cambiar todavia el modelo backend.
- Evitar cambios de endpoints o backend reduce el riesgo en una pantalla sensible de administracion.

Consecuencias:

- Los nombres de campos POST y `admin_action` existentes se conservan: `update_user`, `set_password`, `reset_password`, `delete_user`, `delete_device` y `delete_all_devices`.
- La auditoria sigue siendo informativa y compacta dentro del formulario de guardado.
- La seguridad queda visualmente separada para evitar forms anidados, manteniendo confirmaciones existentes.
- La validacion relevante debe hacerse dentro de HA/ingress por anchura real de pantalla y estilos de Home Assistant.

Estado:

Publicado inicialmente en imagen HA `0.2.148` con digest multi-arch `sha256:a2fcab2222519150bd20a3f9cbb1949736b03384e1c6b79f36ef50d79d28c821` y commit `48629ff`. En HA se detecto que el acordeon aparecia totalmente desplegado porque `.user-panel { display: grid; }` pisaba el atributo `hidden`, y ademas el JS podia abrir/restaurar automaticamente un usuario al cargar. `0.2.149` corrige el comportamiento: todos los usuarios nacen cerrados, pulsar un usuario abierto lo cierra, abrir un usuario cierra todos los demas y el refresh manual deja el listado cerrado. Imagen HA `0.2.149` publicada con digest multi-arch `sha256:3a488f597e34d2caba2c30edc90f5426813eb0c19858e2dcd679b197abda474b` y commit `039e615`. Validacion local: `python3 -m unittest tests.test_web_server_auth` OK y `./scripts/smoke-test.sh` OK. Instalada y validada/dada por buena en HA por el usuario el 2026-06-27.

## 2026-06-27 - Redisenar Control Panel HA como dashboard con tabs internos

Decision:

- Redisenar el Control Panel principal de Rainmapper dentro de Home Assistant como un dashboard compacto con tabs internos: `Summary`, `Data sources`, `Viewers`, `Maps`, `Logs` y `Errors`.
- Mantener la WebUI del Control Panel en ingles, aunque los documentos/mockups de trabajo puedan estar en castellano.
- Usar HTML/CSS/JS server-side generado desde `rainmapper-app/app/web_server.py`, sin dependencias frontend nuevas, para mantener compatibilidad con HA ingress.
- Preservar todos los handlers y acciones existentes: `Run update`, `Generate maps`, `Run all`, `App settings`, `Users`, `Update only` por fuente, abrir visores, abrir mapas, abrir log, `Disable all` y `Enable all`.
- No anadir confirmacion a `Disable all` / `Enable all`, porque son acciones reversibles y el usuario rechazo introducir friccion de seguridad ahi.

Motivo:

- El panel anterior era funcional pero demasiado alto y dificil de escanear conforme crecen fuentes, mapas, logs y errores.
- Home Assistant ya proporciona navegacion lateral; anadir una segunda sidebar dentro de Rainmapper seria mas pesado y menos coherente dentro de ingress.
- Los tabs internos permiten separar resumen, fuentes, visores, mapas, logs y errores sin perder acceso rapido a las acciones operativas principales.
- Mantener contratos POST y endpoints evita riesgo innecesario en una pantalla de control ya usada en produccion.

Consecuencias:

- El codigo de `web_server.py` crece con helpers server-side pequenos para renderizar fragments del dashboard, tablas, tarjetas, listas de mapas y preview de logs.
- La UX se valida en HA/ingress, no solo en HTML local, porque los estilos y anchuras reales dependen del contenedor de Home Assistant.
- Futuras mejoras del panel deben preservar primero los handlers existentes y anadir tests que comprueben enlaces/acciones criticas.

Estado:

Publicado en imagen HA `0.2.147` con digest multi-arch `sha256:368c910b9a31fba587c1e1cbca0201395feeecca3bf9e8884f62ccc08a76feef` y commit `9ffecab`. Validacion local: `./scripts/smoke-test.sh` OK. El usuario reporto el 2026-06-27 que la `0.2.147` parece funcionar bien en HA.

## 2026-06-25 - Mantener permisos funcionales simples por usuario solo como fase actual

Decision:

- Aceptar temporalmente `can_use_heatmap`, `can_use_layer_metrics` y `can_use_estimated_field` como flags directos por usuario en `users.json`.
- No seguir acumulando muchos flags independientes en cada usuario sin revisar antes el modelo de permisos.
- Si crece el numero de funcionalidades protegidas, definir una arquitectura de permisos por perfil/tipo de usuario en un JSON separado, con overrides opcionales por usuario.

Motivo:

- Ahora solo hay pocas funciones con permisos y el cambio por usuario es simple, compatible y facil de operar desde la WebUI.
- Si la app evoluciona hacia mas funcionalidades, mapas, zonas o perfiles comerciales, duplicar permisos en cada usuario seria fragil y dificil de mantener.
- Separar identidad de usuario, perfil base y overrides deja una ruta mas limpia hacia perfiles `free/basic/pro/admin` u otros modelos futuros.

Consecuencias:

- El modelo actual es suficiente para la fase inmediata de heatmap/metrica, pero queda marcado como deuda arquitectonica.
- Antes de anadir mas permisos funcionales, revisar un posible `permission_profiles.json` o equivalente persistido en `/share/rainmapper`.
- Cualquier migracion futura debe mantener compatibilidad con los flags existentes y defaults actuales: admins con permisos activos por defecto y resto de roles sin permisos experimentales salvo override.

## 2026-06-24 - Backfill manual AEMET con climatologia diaria

Decision:

- Se anade `scripts/aemet-backfill-30-days.py` como helper local para generar `Aemet_incremental.csv` de dias cerrados desde el endpoint diario de climatologia AEMET.
- El helper queda fuera del pipeline HA normal: por defecto escribe en `tmp/aemet-backfill-<timestamp>/`, no toca `Data/` y no modifica el historico horario AEMET.
- Para conservar metadatos enriquecidos se debe pasar `--station-catalog` apuntando al `estacions_aemet.csv` actual; para fusionar con un historico ya descargado de HA se puede pasar `--existing-incremental`.
- La subida a HA sigue siendo manual y debe tratarse como operacion sobre historicos: revisar salida y aplicar `docs/history-safety.md` antes de reemplazar CSV reales.

## 2026-06-23 - Promover AEMET al visor estandar protegido

Decision:

- Tras validar/dar por buena `0.2.108` en HA, AEMET pasa a formar parte del Tomap/GeoJSON estandar generado por la app HA.
- Los comandos de mapas de HA ejecutan `rainmapper_core.tomap` con `--include-aemet true`, de modo que `/protected/maplibre/index.html`, Leaflet y Bokeh consumen el mismo dataset de produccion con AEMET cuando exista `Aemet_incremental.csv`.
- Mantener `rainmapper_core.tomap` con AEMET excluido por defecto para pruebas locales/controladas; la promocion a produccion se decide en los comandos HA, no cambiando el default global del modulo.
- Desactivar la ruta experimental publica `/local/rainmapper-maplibre-aemet/index.html` mediante `PUBLISH_AEMET_EXPERIMENTAL_MAPLIBRE = False`, sin borrar todavia el codigo del publicador.
- Dejar documentada como tarea pendiente la retirada definitiva del publicador experimental AEMET cuando la ruta estandar quede validada durante uso real.

Motivo:

- La ruta experimental ya permitio validar integracion AEMET, bounds dinamicos, contador de coordenadas invalidas, atribuciones y duplicados diarios.
- Mantener dos visores con datasets distintos deja de aportar valor operativo y puede confundir las pruebas con usuarios reales.
- Conservar temporalmente el codigo experimental desactivado permite volver rapido al modo test si la promocion a produccion descubre un problema inesperado.

Consecuencias:

- El numero de estaciones del visor protegido aumentara cuando AEMET este habilitado y haya `Aemet_incremental.csv`.
- `Generate maps` y `Run all` en HA regeneran el dataset estandar incluyendo AEMET; si `create_aemet=false` o falta historico AEMET, el resultado sigue funcionando con el resto de fuentes.
- En la siguiente publicacion, la WebUI deberia dejar de mostrar el enlace `AEMET test viewer` porque la carpeta experimental se limpia al publicar.
- Hay que eliminar mas adelante el flag y `publish_aemet_experimental_maplibre()` para no dejar codigo de rollback indefinidamente.

## 2026-06-23 - Guardar la vista inicial MapLibre solo por accion explicita

Decision:

- Anadir en Settings de MapLibre protegido una accion explicita `Set current view as default` / `Usar vista actual por defecto`.
- Guardar en `devices.json` la vista elegida (`lng`, `lat`, `zoom`, `bearing`, `pitch`) como `map_view`, saneada por el backend.
- Al abrir o refrescar el visor protegido, si el dispositivo tiene `map_view`, restaurar esa vista en lugar de hacer `fitBounds()` a todos los datos.
- No guardar automaticamente cada movimiento, zoom o pan del mapa.

Motivo:

- Con AEMET, el dataset cubre mucho mas territorio y el encuadre automatico inicial muestra "demasiado mapa".
- Guardar cada movimiento escribiria con frecuencia en `/share/rainmapper/devices.json` en la Raspberry Pi 4. La preferencia debe ser deliberada y de baja frecuencia, igual que los ajustes persistidos al cerrar Settings.

Consecuencias:

- La vista por defecto se actualiza solo cuando el usuario pulsa el boton en Settings y cierra el panel, no al navegar normalmente por el mapa.
- Si no hay vista guardada, se mantiene el comportamiento anterior de encuadrar los datos cargados.
- La ruta experimental/fallback sin autenticacion no usa settings de dispositivo y por tanto conserva el encuadre automatico.

## 2026-06-23 - Atribuciones visibles por fuente en MapLibre

Decision:

- Mostrar atribucion especifica por fuente en la ficha de cada estacion MapLibre y retirar la fila generica `Source:` del popup.
- Mantener AEMET en castellano: `Fuente: AEMET - Informacion elaborada por Rainmapper a partir de datos de la Agencia Estatal de Meteorologia`.
- Mostrar Meteocat siempre en catalan, con el formato de fuente indicado por la Generalitat y el organismo/dataset XEMA: `Font: Generalitat de Catalunya. Departament de Territori, Habitatge i Transicio Ecologica. METEOCAT. Dades meteorologiques de la XEMA. Dades elaborades per Rainmapper.`
- Mostrar Meteoclimatic de forma conservadora y en castellano como `Fuente: Informacion elaborada por Rainmapper a partir de datos de Meteoclimatic (www.meteoclimatic.net)` hasta localizar un texto legal mas especifico para el RSS usado por Rainmapper.
- Mostrar Wunderground de forma conservadora y en ingles como `Source: Information elaborated by Rainmapper from Weather Underground data` hasta definir un texto contractual/legal concreto; esta atribucion no cambia la decision previa de no basar una app comercial en Wunderground sin acuerdo escrito.
- Incluir las mismas fuentes en el panel de creditos/informacion del visor.

Motivo:

- La Generalitat exige atribuir la reutilizacion de datos abiertos indicando `Generalitat de Catalunya`, el departamento y, si aplica, el organismo o entidad autonoma. Para XEMA, el dataset publico identifica el departamento `Territori, Habitatge i Transicio Ecologica` y `METEOCAT` como organismo/fuente.
- AEMET ya estaba atribuido; al anadir mas fuentes, la fila `Source:` duplicaba informacion y era menos clara que una atribucion visible.
- Meteoclimatic y Wunderground requieren revision adicional de terminos/formato exacto, pero en la fase privada actual es preferible mostrar al menos una fuente visible antes que ocultarla.

Consecuencias:

- Los creditos de MapLibre mezclan textos en distintos idiomas deliberadamente: AEMET y Meteoclimatic en castellano, Meteocat en catalan y Wunderground en ingles.
- Antes de publicar Rainmapper fuera del uso privado actual, revisar de nuevo Meteoclimatic y Wunderground y sustituir las atribuciones conservadoras por el texto legal/acuerdo aplicable.
- El codigo del visor MapLibre es compartido; desde la promocion de AEMET, el protected estandar usa el dataset con AEMET. La ruta experimental queda apagada y solo deberia reactivarse como rollback temporal.

## 2026-06-23 - Usar AEMET OpenData horario como nueva fuente candidata

Decision:

- Usar como candidato principal de AEMET el endpoint global `/opendata/api/observacion/convencional/todas`.
- Llamarlo como maximo una vez por ejecucion de `Run all`/schedule, nunca por estacion.
- Tratar `fint` como timestamp UTC de fin de la hora observada.
- Tratar `prec` como lluvia horaria acumulada durante los 60 minutos anteriores a `fint`.
- Deduplicar por `AEMET + idema + fint`.
- Guardar primero observaciones horarias y construir acumulados de periodo desde nuestro historico, no asumir que la respuesta es un dia completo.
- Si AEMET devuelve `429 Too Many Requests` u otro fallo temporal, la fuente debe degradar sin romper el pipeline completo.
- Dejar el endpoint diario de climatologia como posible backfill futuro de dias cerrados, no como fuente operativa inmediata.
- Si se muestran datos AEMET en visores o exports para terceros, mostrar atribucion visible a AEMET. Para estaciones AEMET en MapLibre, la ficha de estacion debe incluir al menos `Fuente: AEMET`; si el dato se mezcla o transforma dentro de Rainmapper, usar el texto ampliado `Informacion elaborada utilizando, entre otras, la obtenida de la Agencia Estatal de Meteorologia`. El panel de creditos/informacion del visor debe incluir una referencia agregada a AEMET cuando el dataset cargado contenga alguna estacion AEMET.

Motivo:

- El schedule real de HA ejecuta `Run all` unas 8 veces al dia, por lo que una llamada global cada 3 horas encaja con el endpoint horario sin hacer scraping agresivo.
- La respuesta trae en el mismo registro `idema`, coordenadas, nombre de estacion y lluvia horaria, suficiente para integrarla sin llamadas por estacion.
- El endpoint diario puede ser util para completar historicos, pero se publica con retraso, no trae coordenadas en el registro de datos y requiere unir con el inventario de estaciones.
- AEMET aplica limites de uso: durante pruebas manuales varias llamadas seguidas llegaron a `429`.
- La nota legal oficial de AEMET permite reutilizacion comercial y no comercial, pero exige no desnaturalizar la informacion, citar a AEMET como fuente, mencionar fecha de actualizacion cuando conste, conservar metadatos aplicables y no sugerir patrocinio, participacion o apoyo de AEMET.

Consecuencias:

- La implementacion debe ser muy conservadora con llamadas externas: una llamada de indice, una descarga de la URL temporal `datos`, sin bucles por estacion.
- El historico AEMET no debe mezclarse ingenuamente con historicos diarios existentes hasta definir el corte UTC/local. El plan inicial es almacenar UTC y hacer la conversion/control de periodos en el agregador.
- Cualquier escritura de historicos CSV para AEMET debe seguir `docs/history-safety.md`: backup o copia temporal, fixtures, validacion de estructura y deduplicado antes de tocar datos reales.
- Los CSV exploratorios en `tmp/aemet-test/` son solo material temporal de analisis y no forman parte del pipeline.
- La integracion debe preservar en los datos publicados metadatos suficientes para atribucion: `Source=AEMET`, timestamp de observacion `fint` en UTC y, si esta disponible, timestamp de generacion/actualizacion del dataset. `estacions_aemet.csv` actua como catalogo persistente de estaciones y debe preservar campos enriquecidos manualmente, como `Comarca`, `Municipi` y `Provincia`, aunque AEMET no los entregue en el endpoint horario. No usar logo AEMET salvo que venga integrado o se revise expresamente su uso; texto es suficiente para la primera version.
- Durante la validacion inicial, `tomap.py` excluia AEMET por defecto y solo lo incluia con `--include-aemet true`; la WebUI HA publicaba una variante experimental `/local/rainmapper-maplibre-aemet/index.html`. Tras validar `0.2.108`, HA pasa a generar el Tomap estandar con `--include-aemet true` y la ruta experimental queda desactivada por flag como rollback temporal.
- El reverse geocoding vive en `rainmapper_core/geocoding.py` y lo comparten las fuentes existentes y AEMET. AEMET debe seguir el mismo criterio operativo que Meteoclimatic/Wunderground: consultar Google Maps cuando la estacion sea nueva, falten `Municipi`/`Provincia` o cambien sus coordenadas. El enriquecimiento usa `GMAP_API_KEY`/`RAINMAPPER_GMAP_API_KEY`, preserva campos ya rellenados si las coordenadas no cambian y evita resultados tecnicos tipo `plus_code` cuando hay alternativas. `Comarca` no queda disponible de forma fiable desde Google y no se usa como condicion para repetir llamadas; si llega, se conserva. El CLI de AEMET permite `--skip-station-enrichment` solo para pruebas temporales.

Estado:

Diseno aceptado por el usuario como direccion para continuar. Primera implementacion completada de forma opcional y desactivada por defecto: `rainmapper_core/create_aemet.py`, opciones `create_aemet`/`aemet_api_key`, integracion opcional en `rainmapper_core.rainmapper`, consumo bajo flag en `tomap.py`, inferencia `Source=AEMET` en GeoJSON, atribucion AEMET en MapLibre y ruta experimental `/local/rainmapper-maplibre-aemet/index.html`. El 2026-06-23 se ejecuto una prueba real temporal con reverse geocoding en `tmp/aemet-geocode-test-v2/`: 802 estaciones, 802 con `Municipi`, 800 con `Provincia` y 7 con `Comarca`; `REUS AEROPUERTO` quedo como `Reus`, coherente con la localidad esperada. Durante la primera prueba HA, `0.2.103` ejecuto AEMET pero fallo la publicacion experimental al reconstruir Tomap por un `pd.merge` sobre columnas opcionales con tipos distintos (`object`/`float64`). La union de fuentes en Tomap debe tratarse como union de filas, no como join relacional por todas las columnas; desde `0.2.104`, `merge_dataframes()` usa `pd.concat(...).drop_duplicates()` para aceptar fuentes con columnas opcionales heterogeneas. Desde `0.2.105`, AEMET persiste tambien temperatura `ta` y humedad `hr` horarias cuando existen, agregandolas como max/min diarios, y MapLibre deja de recortar estaciones por bounds regionales: solo descarta coordenadas geograficamente invalidas y muestra `Invalid: N`. `0.2.108` queda validada/dada por buena en HA y se decide integrar AEMET en el visor protegido estandar, manteniendo el publicador experimental desactivado solo como rollback temporal.

## 2026-06-22 - La ruta activa del repo es `/Users/carlosginebrosa/Developer/RainmapperHA`

Decision:

- Usar `/Users/carlosginebrosa/Developer/RainmapperHA` como unica copia activa para desarrollo, tests, builds, documentacion y commits.
- No usar la copia antigua situada bajo iCloud/Mobile Documents porque quedo desfasada y puede provocar ediciones sobre un arbol incorrecto.

Motivo:

- Durante la sesion se detecto que el entorno podia arrancar en la ruta antigua de iCloud mientras el repositorio actualizado vivia en `~/Developer/RainmapperHA`.
- Documentar la ruta evita repetir el problema en futuras sesiones de Codex.

Consecuencias:

- Antes de cualquier cambio relevante, comprobar `pwd` y `git status` en la ruta real.
- Si una herramienta apunta a la ruta iCloud, corregir el `workdir` antes de leer o escribir ficheros.

## 2026-06-21 - Proteger MapLibre y GeoJSON con autenticacion ligera

Estado: VIGENTE para MapLibre protegido y autenticacion ligera; REEMPLAZADA
desde 2026-07-08 en lo relativo a mantener Leaflet publico como fallback por
defecto.

Decision:

- MapLibre pasa a abrirse desde `/protected/maplibre/index.html` en la webUI de Home Assistant.
- Los GeoJSON y `source_status.json` de MapLibre se sirven desde `/protected/maplibre/data/*` y requieren sesion valida.
- Leaflet se mantenia publicado en `/local/rainmapper-leaflet` como fallback sin autenticacion durante la transicion; desde 2026-07-08 queda como salida legacy bajo `publish_to_www`.
- Los usuarios se gestionan de forma manual en `/share/rainmapper/users.json`.
- Historial de formato: primero se considero un fichero plano separado por punto y coma. Esa decision queda reemplazada por `users.json` como formato unico.
- `users.json` permite campos extensibles: `username`, `name`, `email`, `password`, `role`, `enabled`, `max_devices` y `must_change_password`. `username` es el identificador de login; `name` es el nombre de la persona; `email` queda como contacto.
- Roles soportados: `free`, `basic`, `pro` y `admin`.
- Limites por defecto: `free=1`, `basic=2`, `pro=3`, `admin=0`; `0` significa dispositivos ilimitados. El campo `max_devices` permite sobrescribir el limite por usuario.
- El primer login de un usuario registra un `device_id` generado por el navegador en `/share/rainmapper/devices.json`; nuevos dispositivos se aceptan hasta el limite del usuario. Los dispositivos ya registrados pueden reutilizarse aunque el usuario haya alcanzado su limite.
- En HA, `run.sh` crea `users.json` desde `users.example.json` y `devices.json` vacio si faltan, sin sobrescribir ficheros existentes.
- La WebUI HA incorpora una pagina `Users`, pensada para acceso por Ingress/Home Assistant, para crear usuarios, borrar usuarios, activar/desactivar acceso, editar rol/max_devices, establecer nuevas contrasenas, forzar cambio de contrasena y borrar dispositivos de forma granular. `Delete user` borra tambien todos sus dispositivos asociados. `Set password` guarda una contrasena definida por el administrador y borra dispositivos; `Reset password` marca `must_change_password=true`, borra dispositivos y obliga al usuario a elegir una contrasena distinta tras autenticarse con la actual.

Motivo:

- Evitar compartir un enlace publico sin control durante pruebas con terceros.
- Mantener una solucion simple y reversible antes de construir una gestion real de usuarios, permisos o suscripciones.
- Proteger los datos en servidor, no solo ocultar controles en JavaScript.

Alternativas descartadas:

- Proteger solo el HTML del visor: insuficiente, porque los GeoJSON seguirian accesibles directamente.
- Implementar ya una base de datos de usuarios completa: excesivo para la fase actual de pruebas privadas.
- Usar cookies de sesion como unico mecanismo: se evita de momento para mantener un flujo simple y portable entre Safari, Chrome, Firefox y Android/iOS usando `localStorage` + cabeceras.

Consecuencias:

- Si un usuario con limite de dispositivos borra datos del navegador, generara un nuevo `device_id` y puede quedar bloqueado hasta que se limpie o desactive un registro anterior en `devices.json`.
- El add-on HA publica `8099/tcp` para que Cloudflared pueda apuntar al servidor Rainmapper con `service: http://<HA_IP>:8099`; las reglas externas de Cloudflare para MapLibre deben apuntar a `/protected/maplibre/index.html`, no a `/local/rainmapper-maplibre/index.html`.
- La limpieza defensiva de `/config/www/rainmapper-maplibre/data` queda preparada en codigo, pero aplazada temporalmente para mantener `/local/rainmapper-maplibre/index.html` como fallback funcional mientras se valida Cloudflared/puerto 8099.
- Las contrasenas en claro de `users.json` se migran automaticamente a hash PBKDF2 al primer login correcto.
- El formato antiguo separado por punto y coma se retira tras validar la migracion en la unica instalacion HA activa. Desde este punto, `users.json` es el unico formato soportado.
- El visor Docker local queda sin autenticacion para mantenerlo como entorno rapido de pruebas.
- Modificado el 2026-06-22: los fallbacks externos `leaflet.nomentero.com` y `maplibre.nomentero.com` quedan detras de Cloudflare Access. El fallback local `/local/rainmapper-maplibre` sigue existiendo en HA, pero ya no debe quedar expuesto externamente sin login de Cloudflare.

Estado:

Implementado en varios pasos. La proteccion basica de MapLibre fue validada manualmente por el usuario en HA `0.2.82`: `admin` pudo entrar desde Mac e iPhone, y un usuario normal quedo limitado a un dispositivo. La ampliacion a `users.json` con `username`, `name`, `email`, roles `free/basic/pro/admin` y `max_devices` esta publicada como imagen `ghcr.io/cginebrosa/rainmapperha:0.2.83` y cubierta por `tests/test_web_server_auth.py`. El usuario valido en HA que el login creaba `users.json` desde el formato anterior; despues se decide retirar completamente el formato anterior para evitar ambiguedades futuras. La WebUI de gestion queda publicada como imagen `ghcr.io/cginebrosa/rainmapperha:0.2.84`; la correccion del auto-refresh de formularios queda publicada como imagen `ghcr.io/cginebrosa/rainmapperha:0.2.85`; la gestion clara de `Set password`/`Reset password` queda publicada como imagen `ghcr.io/cginebrosa/rainmapperha:0.2.86` y pendiente de validacion HA.

## 2026-06-20 - Retirar wrappers raiz `Rainmapper.py` y `Rainmapper_Client.py`

Decision:

- Se eliminan `Rainmapper.py` y `Rainmapper_Client.py` de la raiz.
- Docker local, Home Assistant y la webUI ejecutan directamente `python -m rainmapper_core.rainmapper` y `python -m rainmapper_core.bokeh_maps`.
- La imagen HA deja de copiar wrappers Python de raiz; solo copia `stations.example.txt`, `rainmapper_core/`, `web_server.py` y `run.sh`.

Motivo:

- Los wrappers ya no aportaban compatibilidad operativa suficiente y mantenian la confusion sobre donde vive el codigo real.
- El core ya esta empaquetado como modulo ejecutable y el build HA se hace desde la raiz del repositorio.

Consecuencias:

- Cualquier uso manual antiguo `python Rainmapper.py ...` debe cambiarse por `python -m rainmapper_core.rainmapper ...`.
- Cualquier uso manual antiguo `python Rainmapper_Client.py` debe cambiarse por `python -m rainmapper_core.bokeh_maps`.
- Los wrappers shell (`run.sh`, `local_all.sh`, `local_maps.sh`, `local_update.sh`) se mantienen como interfaz comoda de usuario.

## 2026-06-20 - Retirar wrappers raiz de configuracion e incremental upsert

Decision:

- Se eliminan `const.py`, `config.py`, `config_wunderground.py` e `incremental_upsert.py` de la raiz.
- El codigo y los tests importan directamente desde `rainmapper_core.config` y `rainmapper_core.incremental_upsert`.
- La imagen HA deja de copiar esos wrappers desde la raiz.

Motivo:

- Ya no hay codigo interno que dependa de los imports legacy top-level.
- Mantener esos wrappers en la raiz creaba confusion sobre donde vive la configuracion real.
- La raiz queda reservada a entrypoints shell de usuario que siguen aportando compatibilidad, como `run.sh` y `local_*.sh`; los entrypoints Python se ejecutan con `python -m rainmapper_core...`.

Consecuencias:

- Cualquier uso manual antiguo `from const import ...` o `from incremental_upsert import ...` debe cambiarse a imports desde `rainmapper_core`.
- Este cambio requiere validar Docker local, smoke test y build HA porque afecta al contenido copiado a la imagen.

## 2026-06-20 - Construir HA desde la raiz y retirar copias fisicas de core

Sustituye la decision operativa anterior de sincronizar raiz -> `rainmapper-app/app` con `scripts/sync-app-files.sh`.

Decision:

- `rainmapper-app/Dockerfile` se construye con la raiz del repositorio como contexto.
- La imagen HA copia `rainmapper_core/`, wrappers raiz, configuracion compartida y los modulos HA de `rainmapper-app/app/` directamente desde la raiz.
- `rainmapper-app/app` queda reservado a codigo especifico de HA; actualmente contiene `web_server.py`, `mushroom_catalogs_ui.py`, `mushroom_profiles_ui.py` y `mushroom_gis_mappings_ui.py`.
- `scripts/sync-app-files.sh` y `scripts/sync-manifest.sh` se retiran.

Motivo:

- Eliminar la duplicidad fisica que obligaba a sincronizar manualmente o mediante script.
- Evitar que HA y Docker local puedan quedar con versiones distintas del core.
- Hacer que `requirements.txt` tenga una sola fuente de verdad para el build HA.

Alternativas descartadas:

- Mantener copias HA sincronizadas: resuelto temporalmente, pero seguia generando confusion y trabajo recurrente.
- Convertir ya todo en paquete instalable Python: se pospone; el build desde raiz resuelve la duplicidad con menos riesgo.

Consecuencias:

- El build HA ya no soporta usar `rainmapper-app` como contexto Docker aislado; debe usarse la raiz del repo.
- `scripts/build-push-ha-image.sh` y `.github/workflows/build-rainmapper-app.yml` usan ese contexto raiz.
- `scripts/smoke-test.sh` valida que no vuelvan copias de core a `rainmapper-app/app`.

## 2026-06-20 - Retirar wrappers raiz/HA de Tomap y GeoJSON

Se eliminan los wrappers `tomap_builder.py` y `tomap_to_geojson.py` de la raiz y sus copias en `rainmapper-app/app`.

Decision:

- `rainmapper_core.tomap` se ejecuta directamente con `python -m rainmapper_core.tomap`.
- `rainmapper_core.geojson` se ejecuta directamente con `python -m rainmapper_core.geojson`.
- Docker local, Home Assistant, webUI, smoke test y pruebas Docker offline pasan a usar esos modulos core.

Motivo:

- Tomap y GeoJSON ya son piezas del core y no necesitan wrappers historicos en raiz.
- Reducir entrypoints duplicados evita confusion sobre donde vive la implementacion real.

Alternativas descartadas:

- Mantener wrappers por compatibilidad: ya no aportan suficiente valor frente a la confusion que generan.
- Renombrar comandos de usuario locales: se pospone; `local_maps.sh` y `local_all.sh` siguen siendo la interfaz comoda para pruebas.

Consecuencias:

- Cualquier uso manual antiguo `python tomap_builder.py` o `python tomap_to_geojson.py` debe cambiarse por `python -m rainmapper_core.tomap` o `python -m rainmapper_core.geojson`.
- Sustituida por la decision posterior de construir HA desde la raiz: la imagen HA copia `rainmapper_core/` durante el build, pero no se versiona una copia fisica en `rainmapper-app/app`.

## 2026-06-20 - Mover `Rainmapper.py` a `rainmapper_core/rainmapper.py`

Se mueve la implementacion real del runner principal de descarga y actualizacion al paquete compartido `rainmapper_core`.

Decision:

- `rainmapper_core/rainmapper.py` pasa a ser la unica implementacion real de descarga, historicos, estado por fuente y metricas.
- `Rainmapper.py` queda como wrapper compatible que ejecuta `rainmapper_core.rainmapper`; HA lo copia desde la raiz durante el build.
- No se parte todavia la logica interna del runner; esta fase solo elimina la duplicidad real raiz/app HA.

Motivo:

- `Rainmapper.py` era el ultimo bloque grande con implementacion duplicada entre raiz y HA.
- Mantener el nombre historico como wrapper evita romper Docker local, HA, scripts existentes y uso manual.

Alternativas descartadas:

- Renombrarlo a `runner.py`: descartado por preferencia del proyecto y porque `rainmapper.py` describe mejor el modulo principal.
- Partir fuentes/CLI/estado en la misma fase: descartado para no mezclar movimiento estructural con reescritura funcional.

Consecuencias:

- Sustituida por la decision posterior de construir HA desde la raiz: no queda copia versionada de `rainmapper_core/` dentro de `rainmapper-app/app`.
- Validado localmente con smoke, Docker offline y `local_update.sh`; HA 0.2.79 valido el movimiento antes de retirar las ultimas copias.

## 2026-06-20 - Mover Bokeh y visores compartidos a `rainmapper_core`

Se mueve la implementacion compartida de mapas clasicos Bokeh y los visores web estaticos al paquete core.

Decision:

- `Rainmapper_Client.py` queda como entrypoint compatible y la implementacion real pasa a `rainmapper_core/bokeh_maps.py`.
- Los visores pasan a:
  - `rainmapper_core/viewers/leaflet-viewer/`
  - `rainmapper_core/viewers/maplibre-viewer/`
- Se retiran las rutas compatibles `leaflet-viewer/` y `maplibre-viewer/` de la raiz; las pruebas locales usan directamente `rainmapper_core/viewers/...`.
- `web_server.py` publica directamente desde `/app/rainmapper_core/viewers/leaflet-viewer` y `/app/rainmapper_core/viewers/maplibre-viewer`, por lo que se retiran las copias separadas `rainmapper-app/app/leaflet-viewer` y `rainmapper-app/app/maplibre-viewer`.

Motivo:

- Bokeh y visores son compartidos por Docker local y Home Assistant, no especificos de ningun runtime.
- Moverlos como bloques coherentes reduce la estructura hibrida sin tocar todavia `web_server.py`, URLs publicas ni Dockerfile de HA.

Alternativas descartadas:

- Mantener copias separadas en `rainmapper-app/app`: descartado tras validar que `web_server.py` puede publicar directamente desde `rainmapper_core/viewers`.
- Eliminar rutas compatibles de raiz: se descarta temporalmente porque romperia comandos locales, documentacion y pruebas existentes.

## 2026-06-20 - Mover configuracion Python compartida a `rainmapper_core/config`

Se mueve la implementacion real de `rainmapper_core/config/const.py`, `rainmapper_core/config/config.py` y `rainmapper_core/config/config_wunderground.py` a `rainmapper_core/config/`.

Motivo:

- Son configuracion compartida por Docker local y Home Assistant.
- Mantenerlas en raiz perpetua la estructura hibrida que se quiere reducir en la fase 5.
- Moverlas como bloque coherente evita una secuencia indefinida de micro-refactors.

Decision:

- Crear `rainmapper_core/config/`.
- Mantener wrappers compatibles en raiz y en `rainmapper-app/app`.
- Actualizar imports internos para usar `rainmapper_core.config`.
- Mantener los wrappers aunque el codigo interno ya no dependa de ellos, para no romper usos manuales o scripts externos con imports historicos.

Detalle importante:

- `rainmapper_core/config/const.py` mantiene nombres historicos con guion bajo (`_DATA_PATH`, `_max_threads`, etc.). La decision posterior del 2026-06-20 retira el wrapper raiz, por lo que el import canonico es `rainmapper_core.config.const`.
- La implementacion movida calcula `_script_path` como la raiz del runtime, no como `rainmapper_core/config`, para conservar rutas `Data`, `Tomap` y `Plots`.

Alternativas descartadas:

- Eliminar wrappers en la misma fase: mas limpio a largo plazo, pero menos conservador. Se pospone hasta que no haya riesgo de romper usos externos o hasta una fase de limpieza dedicada.
- Mover constantes una a una: descartado porque prolonga la refactorizacion sin aportar seguridad adicional.

## 2026-06-20 - Mover runtime Docker local a `rainmapper-local`

### Decision
Mover los ficheros especificos del Docker local a `rainmapper-local/` y mantener wrappers compatibles en la raiz para no romper comandos habituales.

Quedan en `rainmapper-local/`:

- `Dockerfile`
- `docker-compose.yml`
- `run.sh`
- `local_all.sh`
- `local_maps.sh`
- `local_update.sh`

La raiz conserva `local_all.sh`, `local_maps.sh`, `local_update.sh` y `run.sh` como wrappers, y `docker-compose.yml` como include de compatibilidad. No se conserva `Dockerfile` en raiz para evitar builds directos incorrectos con `docker build .`; la ruta canonica es `rainmapper-local/Dockerfile`.

### Motivo
Avanzar la fase 5 hacia la estructura `core/app/local` sin tocar todavia la imagen de Home Assistant ni la logica de descarga. Esto separa responsabilidades de carpetas sin mezclarlo con cambios funcionales.

### Alternativas consideradas
Mover tambien la app HA en el mismo paso, eliminar wrappers de raiz inmediatamente, o mantener todo el runtime local en raiz hasta una reestructuracion completa.

### Consecuencias
Los comandos antiguos desde raiz siguen funcionando, pero la ubicacion canonica del runtime local pasa a ser `rainmapper-local/`. La fase siguiente puede centrarse en mover mas codigo compartido a `rainmapper_core/` sin arrastrar Docker local en la raiz.

### Ficheros afectados
- `rainmapper-local/`
- `Dockerfile`
- `docker-compose.yml`
- `run.sh`
- `local_all.sh`
- `local_maps.sh`
- `local_update.sh`
- `docs/core-refactor.md`
- `docs/architecture.md`
- `docs/codex-handoff.md`
- `docs/todo.md`

### Estado
Implementada en alcance conservador. Pendiente de validacion final y commit.

## 2026-06-20 - Mantener estructura hibrida, pero mover librerias internas por fuente

### Decision
Mantener de momento la estructura actual del repositorio:

- Scripts/entrypoints locales en la raiz.
- Paquete compartido progresivo en `rainmapper_core/`.
- Paquete de Home Assistant en `rainmapper-app/`.
- Copia operativa empaquetada en `rainmapper-app/app`, sincronizada desde la raiz.

Modificacion posterior de la misma fase: mover las librerias internas acopladas a fuentes dentro de `rainmapper_core/sources/`:

- `sodapy_local/` -> `rainmapper_core/sources/sodapy_local/`
- `meteoclimatic_local/` -> `rainmapper_core/sources/meteoclimatic_local/`
- `util/` -> `rainmapper_core/sources/wunderground/`

### Motivo
La estructura no es la ideal a largo plazo, pero funciona como transicion segura. Cambiar ahora carpetas, imports, Dockerfiles y contexto de build de Home Assistant en el mismo bloque aumentaria el riesgo sin aportar una mejora funcional inmediata.

El build de HA y el fallback de GitHub Actions usan `rainmapper-app` como contexto Docker. Hacer que la imagen copie directamente ficheros desde la raiz requeriria cambiar ese flujo y podria afectar instalacion/publicacion en HA, asi que esa parte se mantiene sin cambios.

Mover las librerias completas por fuente reduce duplicidad y aclara donde viven los clientes/helpers de ingesta sin partir todavia la logica de `Rainmapper.py`. Se evita mover constantes o funciones una por una.

### Alternativas consideradas
Reorganizar ya el repositorio hacia una estructura tipo `src/`, dejar las librerias internas en raiz hasta el refactor completo de `Rainmapper.py`, o cambiar el Dockerfile de HA para construir desde la raiz del repo.

### Consecuencias
La duplicidad fisica raiz/app HA se mantiene por ahora, pero queda controlada operativamente con `scripts/sync-manifest.sh`, `scripts/sync-app-files.sh` y `scripts/smoke-test.sh`.

La reorganizacion global de carpetas queda aplazada hasta que el core este mas separado y haya mas cobertura alrededor de `Rainmapper.py`. Las librerias de fuente ya no deben importarse desde rutas top-level antiguas.

### Ficheros afectados
- `scripts/sync-manifest.sh`
- `scripts/sync-app-files.sh`
- `scripts/smoke-test.sh`
- `rainmapper_core/sources/`
- `Rainmapper.py`
- `docs/core-refactor.md`
- `docs/architecture.md`
- `docs/codex-handoff.md`
- `docs/todo.md`

### Estado
Confirmada como criterio conservador para cerrar Fase 3 inicial.

## 2026-06-19 - Upsert incremental por estacion y dia

### Decision
Actualizar los historicos `Data/*_incremental.csv` con una regla comun en `rainmapper_core/incremental_upsert.py`: la identidad logica de una lectura diaria es `Codi Estació` + `Data Local`.

La fila nueva manda para todos los valores no nulos. Si una descarga nueva trae `NaN` en una columna, se conserva el valor antiguo no nulo de esa misma estacion/dia.

### Motivo
El patron anterior combinaba `csv_old.update(csv)` por `Codi Estació` + `Data Local` con un `merge` posterior por todas las columnas. Eso evitaba duplicados exactos, pero podia dejar duplicados logicos cuando una fila nueva tenia `NaN` en temperatura/humedad y la antigua tenia valores. Se detecto en Meteocat con datos reales copiados de HA: 28 filas duplicadas por clave, algunas recientes de junio de 2026.

### Alternativas consideradas
Mantener `merge` por todas las columnas, hacer append puro, quedarse siempre con la fila mas completa o migrar ya a SQLite/Parquet.

### Consecuencias
El CSV sigue siendo el formato persistente, pero la semantica de actualizacion queda explicita y testeada. Se limpian duplicados existentes cuando el incremental se vuelve a guardar. La migracion a SQLite/Parquet queda pospuesta hasta que haya una razon clara de rendimiento, consulta o integridad.

### Ficheros afectados
- `rainmapper_core/incremental_upsert.py`
- `Rainmapper.py`
- `rainmapper-app/app/Rainmapper.py`
- `tests/test_incremental_upsert.py`

### Estado
Implementada y validada localmente con datos copiados de HA. `MAX_THREADS=3 ./local_update.sh` termino con exit code 0; Meteocat quedo en 316685 filas y 0 duplicados por clave; Meteoclimatic y Wunderground quedaron con 0 duplicados. `MODE=maps`, tests unitarios y `./scripts/smoke-test.sh` pasaron correctamente. Validada tambien en HA `0.2.77`: `Run update` termino con exit code 0, Meteocat quedo en 316685 filas y `Generate maps` publico visores con `v=0.2.77`.

## 2026-06-19 - Medir duraciones por fuente con temporizadores locales

### Decision
Guardar duraciones reales por fuente en `Data/source_status.json` usando temporizadores locales por proceso, y mostrarlas en la webUI de Home Assistant. Para Meteocat se guardan ademas subtiempos de metadata, condiciones, precipitacion, merge y guardado.

MapLibre no debe mostrar tiempos de proceso; el visor solo necesita estado operativo por fuente para saber si los datos publicados son frescos, degradados o desconocidos.

### Motivo
Al ejecutar fuentes en paralelo, los logs basados en `start_count()`/`end_count()` no son metricas fiables porque usan un temporizador global compartido. En el log de HA `0.2.75`, Meteocat mostraba subtiempos y un supuesto final incoherentes porque otros hilos podian pisar el temporizador.

### Alternativas consideradas
Seguir interpretando los tiempos del log, rehacer todo el sistema de logging, o mostrar todas las metricas tambien en MapLibre.

### Consecuencias
La webUI pasa a ser el sitio operativo para comparar duraciones por fuente y diagnosticar cuellos de botella. Los logs antiguos siguen siendo utiles como trazas humanas, pero no como base para decisiones de rendimiento cuando hay hilos.

### Ficheros afectados
- `Rainmapper.py`
- `rainmapper-app/app/Rainmapper.py`
- `rainmapper-app/app/web_server.py`
- `docs/codex-handoff.md`
- `docs/architecture.md`
- `docs/todo.md`

### Estado
Implementada y validada en Docker local con `MAX_THREADS=2 ./local_update.sh`: `source_status.json` incluye duraciones reales para Meteoclimatic, Meteocat y Wunderground, y subtiempos para Meteocat. Pendiente de validar visualmente en HA tras bump/publicacion.

## 2026-06-19 - Extraer Tomap de forma conservadora

### Decision
Crear `tomap_builder.py` como script independiente para reconstruir CSV `Tomap` desde historicos incrementales `Data/`, y usarlo en `MODE=maps`/`Generate maps` antes de generar Bokeh y GeoJSON.

Modificacion del 2026-06-19: tras validar `Generate maps` en HA `0.2.74`, se retira el bloque ejecutable inline de generacion `Tomap` de `Rainmapper.py`. Despues de validar `Run all` y la actualizacion local de incrementales, se eliminan tambien los helpers legacy `create_grouped` y `create_last_rains` de `Rainmapper.py`.

### Motivo
Permite regenerar mapas y GeoJSON tras cambios de formato o de `last_rains_history` sin descargar datos nuevos ni ejecutar un `Run all`. Mantener `Rainmapper.py` intacto reduce el riesgo inicial porque el flujo historico de `Run all` sigue disponible mientras se valida el nuevo builder.

### Alternativas consideradas
Eliminar directamente el bloque `Tomap` de `Rainmapper.py`, importar funciones desde `Rainmapper.py`, o esperar a una separacion completa del core en paquete reutilizable.

### Consecuencias
La ruta activa de generacion `Tomap` pasa a ser `tomap_builder.py`. `Rainmapper.py` queda centrado en descarga, historicos y estado por fuente.

### Ficheros afectados
- `tomap_builder.py`
- `run.sh`
- `rainmapper-app/run.sh`
- `rainmapper-app/app/web_server.py`
- `scripts/sync-app-files.sh`
- `tests/test_tomap_builder.py`

### Estado
Implementada. `Run all` local queda validado con `local_all.sh`, `Generate maps` queda validado en HA, y la limpieza de helpers legacy queda validada con `MAX_THREADS=3 ./local_update.sh`, comprobando que las descargas actuales quedan contenidas en sus incrementales.

## 2026-06-18 - No basar una app comercial en Wunderground sin acuerdo escrito

### Decision
Mantener Wunderground como fuente operativa de uso propio por ahora, pero no considerarlo una fuente valida para una futura app comercial sin permiso/acuerdo escrito de The Weather Company.

### Motivo
La API PWS/Data Feed oficial de The Weather Company requiere API key y el pricing publico de Weather Data APIs muestra un plan Standard de 500 USD/mes, con enfoque enterprise, lo que no encaja con el proyecto actual. Ademas, las condiciones de uso de TWC/Wunderground consultadas el 2026-06-18 limitan el uso general de los servicios y el PWS Data Feed a uso personal/no comercial, prohiben copiar/monitorizar datos mediante scrapers para fines comerciales o no autorizados sin permiso escrito, y exigen acuerdo separado para uso comercial del Data Feed.

### Alternativas consideradas
Usar la API PWS oficial de The Weather Company, usar scraping HTML de Wunderground como fuente comercial, buscar endpoints no oficiales usados por la web, sustituir Wunderground por fuentes con licencia compatible o negociar derechos.

### Consecuencias
La optimizacion de Wunderground puede seguir teniendo sentido para uso privado y para la instalacion actual, pero la arquitectura comercial futura debe prever retirar Wunderground, reemplazarlo por otra fuente o negociar licencia. Cualquier investigacion de endpoints no oficiales queda como opcion tecnica de alto riesgo y no como base comercial.

### Ficheros afectados
- `Rainmapper.py`
- `rainmapper_core/sources/wunderground/`
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/decisions.md`

### Estado
Confirmada como restriccion de estrategia. No implica cambios de codigo inmediatos.

## 2026-06-18 - Permitir update degradado por fuente con estado explicito

### Decision
Si una fuente completa falla durante `update`, Rainmapper intenta continuar usando su incremental previo y marca la fuente como `STALE` en `Data/source_status.json`. Si no hay incremental utilizable, la marca como `NOK`. La webUI de Home Assistant muestra estado y exit code por fuente.

Modificacion del 2026-06-18: el exit code global debe distinguir tres estados: `0` exito completo, `2` exito degradado con al menos una fuente habilitada usable y `1` fallo total/no recuperable. `Run all` debe continuar a `maps` cuando `update` devuelve `2`, pero conservar `2` como resultado final.

### Motivo
Un fallo temporal de Meteocat, Meteoclimatic o Wunderground no deberia impedir publicar datos actualizados de las otras fuentes. Al mismo tiempo, no se deben publicar mapas parciales o con datos reutilizados sin una senal visible.

### Alternativas consideradas
Mantener el fallo global inmediato ante cualquier excepcion de fuente, o silenciar el fallo y publicar mapas sin trazabilidad.

### Consecuencias
Los mapas pueden combinar datos frescos con incrementales previos si una fuente cae, pero la webUI deja trazabilidad visible. MapLibre muestra badges de estado por fuente cuando `source_status.json` esta publicado. El exit code `2` permite automatizaciones y webUI distinguir exito degradado sin tratarlo como fallo total.

### Ficheros afectados
- `Rainmapper.py`
- `rainmapper-app/app/Rainmapper.py`
- `rainmapper-app/app/web_server.py`
- `rainmapper-app/CHANGELOG.md`

### Estado
Implementada parcialmente en `0.2.71` y ampliada con semantica global `0/2/1` tras la decision del 2026-06-18; pendiente de validacion HA con fallo real o simulado.

## 2026-06-17 - Ejecutar Home Assistant en modo serve (fecha aproximada)

### Decision
La app de Home Assistant debe arrancar normalmente en `mode: serve`.

### Motivo
Permite tener la app viva en sidebar, webUI por ingress, schedule interno y botones manuales sin depender de arrancar contenedores puntuales.

### Alternativas consideradas
Ejecutar contenedores de un solo uso con `update` o `all` desde automatizaciones externas.

### Consecuencias
El contenedor queda abierto, pero consume pocos recursos. La webUI pasa a ser el punto operativo principal.

### Ficheros afectados
- `rainmapper-app/config.yaml`
- `rainmapper-app/run.sh`
- `rainmapper-app/app/web_server.py`

### Estado
Confirmada.

## 2026-06-17 - Persistir datos fuera del contenedor (fecha aproximada)

### Decision
Los datos viven en `/share/rainmapper` en Home Assistant y en `docker-data` en Docker local.

### Motivo
Evitar perder historicos y configuraciones al actualizar/reinstalar la app.

### Alternativas consideradas
Guardar datos dentro de la imagen/contenedor.

### Consecuencias
Los updates no deben machacar `stations.txt`, `ignore_stations_tomap.txt` ni historicos CSV. Hay que tener cuidado con permisos y symlinks.

### Ficheros afectados
- `rainmapper-app/run.sh`
- `docker-compose.yml`
- `.gitignore`

### Estado
Confirmada.

## 2026-06-17 - Mantener Docker local para pruebas en Mac (fecha aproximada)

### Decision
Conservar un Docker local separado del paquete HA.

### Motivo
Permite probar cambios de core y mapas antes de llevarlos a Home Assistant/RPi.

### Alternativas consideradas
Desarrollar directamente sobre la app HA.

### Consecuencias
Hay duplicidad de scripts entre raiz y app HA. Se gana seguridad operativa a costa de sincronizacion manual.

### Ficheros afectados
- `Dockerfile`
- `docker-compose.yml`
- `run.sh`
- `rainmapper-app/app/`

### Estado
Confirmada, revisable.

## 2026-06-17 - Publicar mapas en /config/www (fecha aproximada)

### Decision
Cuando `publish_to_www` esta activo, la app copia mapas y visores a `/config/www` para servirlos como `/local/...`.

### Motivo
Permite abrir mapas desde HA, movil y enlaces externos via dominio/Cloudflare.

### Alternativas consideradas
Servir solo desde la webUI/ingress de la app.

### Consecuencias
Los mapas pueden quedar accesibles por URL publica si HA esta publicado. La autorizacion granular no esta implementada todavia.

### Ficheros afectados
- `rainmapper-app/app/web_server.py`
- `rainmapper-app/config.yaml`

### Estado
REEMPLAZADA parcialmente por la decision 2026-07-08: `/config/www` queda solo
para salidas legacy cuando `publish_to_www=true`.

## 2026-06-17 - Mantener Bokeh, Leaflet y MapLibre durante transicion (fecha aproximada)

### Decision
No retirar Bokeh todavia; publicar tambien Leaflet y MapLibre. MapLibre queda como visor principal recomendado y Leaflet como fallback.

### Motivo
Bokeh es la referencia historica. Leaflet funciona bien en movil segun validacion manual/reportada por el usuario; pendiente de confirmacion automatizada. MapLibre permite mapas vectoriales mas nitidos y desde `0.2.47` tambien puede cubrir las capas raster Hybrid y Topographic que antes estaban solo en Leaflet. Desde `0.2.48`, MapLibre tambien prueba Satellite+, combinando imagen Esri con orientacion vectorial OpenFreeMap.

### Alternativas consideradas
Eliminar Bokeh inmediatamente o sustituir Leaflet por MapLibre de golpe.

### Consecuencias
Hay mas mantenimiento, pero se puede comparar comportamiento y calidad antes de migrar. MapLibre ya esta validado manualmente como funcional en movil segun reporte del usuario; pendiente de confirmacion automatizada. Modificado en `0.2.47`: MapLibre incorpora Hybrid raster por defecto y Topographic raster, manteniendo los estilos vectoriales. Modificado en `0.2.48`: se descarta Tracestrack por ahora porque requiere app key para vector maps; el coste/condiciones exactas quedan pendientes de confirmar si se retoma. Se prueba Satellite+ con OpenFreeMap sobre imagen Esri. Modificado en `0.2.53`: MapLibre queda como visor principal recomendado tras validacion manual en HA/iPhone; Leaflet sigue publicado como fallback.

### Ficheros afectados
- `Rainmapper_Client.py`
- `tomap_to_geojson.py`
- `leaflet-viewer/`
- `maplibre-viewer/`
- `rainmapper-app/app/web_server.py`

### Estado
REEMPLAZADA por la decision 2026-07-08. MapLibre protegido sigue siendo el
visor principal; Bokeh, Leaflet publico y visores publicos antiguos quedan como
legacy opcional bajo `publish_to_www`.

## 2026-06-17 - Retirar ruta legacy rainmapper-mobile

### Decision
Dejar de publicar `/local/rainmapper-mobile` desde la app de Home Assistant.

### Motivo
La ruta legacy ya no se utiliza. Cloudflare tenia redirecciones hacia `/local/rainmapper-leaflet` y `/local/rainmapper-maplibre` segun reporte del usuario. Modificado por la decision del 2026-06-21: MapLibre debe exponerse mediante `/protected/maplibre/index.html`; Leaflet se mantiene en `/local/rainmapper-leaflet` como fallback.

### Alternativas consideradas
Mantener `/local/rainmapper-mobile` indefinidamente como alias de compatibilidad.

### Consecuencias
Se reduce una ruta duplicada y se simplifica la publicacion. En la siguiente generacion de mapas se elimina cualquier carpeta antigua `/config/www/rainmapper-mobile` que quedara publicada.

### Ficheros afectados
- `Rainmapper.py`
- `rainmapper-app/app/Rainmapper.py`
- `rainmapper-app/app/web_server.py`
- `rainmapper-app/config.yaml`
- `rainmapper-app/Dockerfile`
- `rainmapper-app/CHANGELOG.md`
- `README.md`
- `rainmapper-app/README.md`
- `rainmapper-app/DOCS.md`

### Estado
Confirmada.

## 2026-06-17 - App settings con enlaces fallback

### Decision
La pagina `/settings` de la webUI muestra el enlace recomendado a la configuracion de la app y rutas fallback en vez de redirigir automaticamente a una unica URL.

### Motivo
La ruta de configuracion de Home Assistant puede variar por version o por formato de slug. Una redireccion automatica a una sola URL podia funcionar en una instalacion y fallar en otra sin dejar alternativas visibles.

### Alternativas consideradas
Mantener la redireccion automatica a `/config/app/<slug>/config`.

### Consecuencias
Abrir la configuracion requiere un clic adicional, pero la pagina es mas portable y da opciones visibles si cambia la ruta o el slug. Modificado en `0.2.44`: solo se muestra el enlace recomendado por defecto; los fallbacks quedan en una seccion avanzada porque en la instalacion actual solo funciona el recomendado.

### Ficheros afectados
- `rainmapper-app/app/web_server.py`
- `rainmapper-app/config.yaml`
- `rainmapper-app/Dockerfile`
- `rainmapper-app/CHANGELOG.md`
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/architecture.md`

### Estado
Confirmada, modificada en `0.2.44`.

## 2026-06-17 - Ingles para webUI HA y changelog

### Decision
Usar ingles para los textos visibles de la webUI de Home Assistant, metadata de la app HA y `rainmapper-app/CHANGELOG.md`.

### Motivo
Home Assistant y el changelog son superficies de usuario/soporte donde conviene mantener un idioma consistente y portable.

### Alternativas consideradas
Mantener mezcla de ingles/espanol o traducir tambien todos los logs internos en el mismo cambio.

### Consecuencias
La version `0.2.45` corrige los textos visibles detectados y traduce entradas antiguas del changelog. Modificado en `0.2.46`: los logs operativos principales del core tambien pasan a ingles, incluyendo progreso y resumen Wunderground. README/DOCS de la app HA se mantienen en espanol de momento porque la app es principalmente de uso propio y no una distribucion publica para terceros.

### Ficheros afectados
- `rainmapper-app/app/web_server.py`
- `rainmapper-app/config.yaml`
- `rainmapper-app/Dockerfile`
- `rainmapper-app/CHANGELOG.md`
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/decisions.md`

### Estado
Confirmada.

## 2026-06-17 - Usar GeoJSON como capa comun para visores nuevos (fecha aproximada)

### Decision
Leaflet y MapLibre consumen GeoJSON generado desde `Tomap`.

### Motivo
Separar datos de visualizacion, reutilizar los mismos datos para varios visores y preparar una futura app movil.

### Alternativas consideradas
Parsear directamente CSV `Tomap` en navegador o seguir solo con HTML Bokeh.

### Consecuencias
`tomap_to_geojson.py` se vuelve pieza clave. Cambios en `Tomap` requieren revisar el conversor.

### Ficheros afectados
- `tomap_to_geojson.py`
- `rainmapper_core/viewers/leaflet-viewer/app.js`
- `rainmapper_core/viewers/maplibre-viewer/app.js`

### Estado
Confirmada.

## 2026-06-18 - Usar terreno 3D en MapLibre con DEM externo

### Decision
Anadir `3D terrain`, apagado por defecto, en MapLibre usando una fuente externa Terrarium/Mapzen como `raster-dem`. Modificado el 2026-06-18: tras validacion manual en local, HA e iPhone, deja de considerarse prototipo experimental y queda como funcionalidad definitiva.

### Motivo
MapLibre permite inclinar/rotar la camara, pero para relieve real necesita tiles DEM codificados. Los mapas actuales Satellite+, Hybrid, Topographic y Liberty no contienen elevacion usable por si mismos. El fichero local `Iberia_HighResolution.CDEM` no fue reconocido por GDAL y Land no permitio exportarlo correctamente durante una prueba manual fuera del repo; pendiente de confirmar si se retoma esa via.

### Alternativas consideradas
Incluir un DEM dentro de la imagen Docker, convertir primero datos IGN/CNIG/Copernicus, usar el CDEM de Land/TwoNav o no probar 3D.

### Consecuencias
No se aumenta el tamano de la imagen Docker. La opcion queda dependiente de un proveedor externo; si esa dependencia falla, rinde mal o se quiere mas control, se estudiara generar tiles DEM propios y servirlos fuera de la imagen, por ejemplo desde `/config/www` o Cloudflare R2.

### Ficheros afectados
- `rainmapper_core/viewers/maplibre-viewer/`
- `docs/codex-handoff.md`
- `docs/architecture.md`
- `docs/todo.md`

### Estado
Funcionalidad definitiva, apagada por defecto. Validacion manual/reportada en local, HA e iPhone; pendiente solo de observacion operativa de rendimiento/dependencia externa.

## 2026-06-17 - Crear smoke test versionado

### Decision
Mantener un comando unico `./scripts/smoke-test.sh` para validaciones rapidas del repositorio.

### Motivo
El proyecto no tiene framework de tests completo y hay riesgo recurrente de errores de sintaxis, metadata HA desalineada o copias raiz/app HA desincronizadas.

### Alternativas consideradas
Seguir ejecutando comandos manuales sueltos en cada sesion.

### Consecuencias
El smoke test no sustituye pruebas funcionales en Docker/HA ni validacion movil, pero deja una red basica repetible para cambios pequenos y medianos.

### Ficheros afectados
- `scripts/smoke-test.sh`
- `README.md`
- `docs/architecture.md`
- `docs/codex-handoff.md`
- `docs/todo.md`

### Estado
Confirmada.

## 2026-06-17 - Sincronizacion operativa raiz/app HA sin refactor

### Decision
Mantener la duplicidad actual entre raiz y `rainmapper-app/app`, pero anadir `scripts/sync-app-files.sh` como comando explicito para copiar scripts raiz y visores a la app HA.

### Motivo
La duplicidad todavia existe y una refactorizacion estructural del core seria mas amplia. Un comando versionado reduce errores manuales mientras se mantiene el flujo actual.

### Alternativas consideradas
Refactorizar ya el core en un paquete Python unico o seguir copiando ficheros manualmente.

### Consecuencias
`scripts/sync-app-files.sh` sincroniza raiz -> app HA y `scripts/smoke-test.sh` verifica que las copias quedan identicas. No elimina la deuda arquitectonica; solo la mitiga operativamente.

### Ficheros afectados
- `scripts/sync-app-files.sh`
- `scripts/smoke-test.sh`
- `README.md`
- `docs/codex-handoff.md`
- `docs/architecture.md`
- `docs/todo.md`

### Estado
Confirmada.

## 2026-06-17 - Proteger historicos antes de cambios de escritura CSV

### Decision
Antes de cambios que puedan escribir o reestructurar historicos CSV, se debe trabajar con backup o copia temporal y validar la salida con `scripts/check-history.py`.

### Motivo
Los CSV historicos son el activo central del proyecto y pueden corromperse si hay errores en pandas, merges, deduplicado, fechas o escritura de columnas.

### Alternativas consideradas
Confiar solo en validacion manual despues de ejecutar contra datos reales.

### Consecuencias
Los cambios de core de datos llevan un paso operativo adicional, pero reducen el riesgo de perdida o corrupcion de historicos.

### Ficheros afectados
- `scripts/backup-data.sh`
- `scripts/check-history.py`
- `docs/history-safety.md`
- `README.md`
- `docs/codex-handoff.md`
- `docs/todo.md`

### Estado
Confirmada.

## 2026-06-17 - Ignorar estaciones anomalas con fichero manual (fecha aproximada)

### Decision
Crear `ignore_stations_tomap.txt` y aplicarlo solo al generar GeoJSON.

### Motivo
Permite ocultar estaciones con outliers sin borrar ni alterar historicos. Si el outlier caduca del periodo, la estacion puede volver quitandola del fichero.

### Alternativas consideradas
Borrar datos historicos, filtrar automaticamente outliers o desactivar descarga de la estacion.

### Consecuencias
El control es manual. Afecta solo Leaflet/MapLibre, no Bokeh ni historicos.

### Ficheros afectados
- `tomap_to_geojson.py`
- `rainmapper-app/run.sh`
- `rainmapper-app/app/web_server.py`
- `README.md`
- `rainmapper-app/DOCS.md`

### Estado
Confirmada.

## 2026-06-17 - Mantener stations.txt fuera de la imagen (fecha aproximada)

### Decision
`stations.txt` se crea/preserva en `/share/rainmapper` o `docker-data`, no dentro de la imagen como unica fuente editable.

### Motivo
Permite anadir/quitar estaciones Wunderground sin reconstruir imagen.

### Alternativas consideradas
Incluir `stations.txt` fijo en Docker.

### Consecuencias
La primera instalacion debe crear una plantilla si falta. Los updates no deben sobrescribir el fichero del usuario.

### Ficheros afectados
- `rainmapper-app/run.sh`
- `docker-compose.yml`
- `stations.example.txt`

### Estado
Confirmada.

## 2026-06-17 - [REEMPLAZADA] Usar Wunderground con un thread por defecto en RPi (fecha aproximada; reemplazada el 2026-06-20)

La recomendación histórica de 3 no describe la instalación actual: el 07/11
el usuario confirmó 1 en HA real y se igualó local; véase el acuerdo operativo.
El default del add-on sigue en 3.

### Decision
Mantener `max_threads: 1` por defecto.

Modificacion 2026-06-20: esta decision queda reemplazada. Tras pruebas locales comparativas y observacion nocturna de schedules en Home Assistant/RPi sin problemas reportados, `max_threads: 3` pasa a ser el valor operativo recomendado. `max_threads: 1` queda como modo conservador de diagnostico si aparecen timeouts, errores de Wunderground o carga excesiva.

### Motivo
La RPi no debe cargarse excesivamente. El scraper es el cuello de botella, pero estabilidad y baja carga pesan mas que paralelizar agresivamente.

### Alternativas consideradas
Subir threads para acelerar scraping.

### Consecuencias
La ejecucion completa tarda mas, pero la carga es estable. Se anaden metricas para entender donde optimizar. El rendimiento actual reportado por el usuario es aceptable: update completo + generacion de mapas tarda unos 7 minutos; pendiente de confirmar automaticamente. Por eso, cambios de timeout/observabilidad quedan en baja prioridad hasta acumular mas datos.

### Ficheros afectados
- `rainmapper-app/config.yaml`
- `docker-compose.yml`
- `Rainmapper.py`

### Estado
Reemplazada el 2026-06-20 por `max_threads: 3` como valor operativo recomendado.

## 2026-06-17 - Guardar metricas de Wunderground en CSV (fecha aproximada)

### Decision
Guardar tiempos por estacion en `Data/metricas_wunderground.csv`.

### Motivo
Permite analizar estaciones lentas sin depender solo del log y prepara posible explotacion futura en Grafana/InfluxDB.

### Alternativas consideradas
Solo log, InfluxDB inmediato.

### Consecuencias
Se acumula otro CSV operativo. InfluxDB queda como mejora futura.

### Ficheros afectados
- `Rainmapper.py`
- `rainmapper-app/app/Rainmapper.py`

### Estado
Confirmada.

## 2026-06-17 - Soportar multiples patrones Meteoclimatic (fecha aproximada)

### Decision
`meteoclimatic_pattern` acepta varios patrones separados por coma, punto y coma o ` - `.

### Motivo
Permite recuperar varias zonas RSS sin cambiar codigo.

### Alternativas consideradas
Un solo patron fijo en `rainmapper_core/config/const.py`.

### Consecuencias
Hay un pequeno delay entre peticiones para no golpear el feed. Algunos prefijos pueden no estar soportados por Meteoclimatic aunque el codigo los acepte.

### Ficheros afectados
- `Rainmapper.py`
- `rainmapper-app/app/Rainmapper.py`
- `rainmapper-app/config.yaml`

### Estado
Confirmada.

## 2026-06-17 - API keys solo por entorno/configuracion (fecha aproximada)

### Decision
No guardar API keys reales en Git. Google se configura por variables/opciones. Modificada el 2026-06-18: Jawg Maps queda retirado y ya no se configura.

### Motivo
Evitar exposicion de credenciales. Ya hubo una alerta historica por una Google API key antigua.

### Alternativas consideradas
Hardcodear claves en scripts o HTML.

### Consecuencias
Cada instalacion debe configurar sus propias claves. En mapas cliente, tokens de tiles pueden ser visibles en navegador y deben restringirse por dominio si el proveedor lo permite; por esa razon se evita mantener proveedores opcionales con token cliente si no aportan valor claro.

### Ficheros afectados
- `rainmapper_core/config/const.py`
- `rainmapper-app/config.yaml`
- `rainmapper_core/viewers/leaflet-viewer/config.js`
- `rainmapper_core/viewers/maplibre-viewer/config.js`

### Estado
Confirmada, modificada para retirar Jawg.

## 2026-06-18 - Retirar Jawg Maps

### Decision
Eliminar las capas Jawg Street/Terrain de Leaflet y MapLibre, y retirar `jawgmaps_api_key`/`JAWGMAPS_API_KEY` de la configuracion.

### Motivo
MapLibre ya cubre el uso actual con Satellite+, Hybrid, Topographic, Liberty y el prototipo 3D. Jawg anadia una API key visible en cliente, dudas de uso/licencia y complejidad de soporte sin aportar valor suficiente.

### Alternativas consideradas
Mantener Jawg como capa opcional o investigar restricciones de token por dominio antes de decidir.

### Consecuencias
Los selectores de mapas quedan mas simples y no hay token Jawg que gestionar. Si en el futuro se necesita otro proveedor con clave cliente, se documentara como nueva decision y se evaluara licencia, costes y restricciones de dominio.

### Ficheros afectados
- `leaflet-viewer/`
- `maplibre-viewer/`
- `docker-compose.yml`
- `rainmapper-app/config.yaml`
- `rainmapper-app/run.sh`
- `rainmapper-app/app/web_server.py`
- `README.md`
- `rainmapper-app/README.md`
- `rainmapper-app/DOCS.md`

### Estado
Confirmada en `0.2.69`.

## 2026-06-17 - Exponer visor por dominio/Cloudflare sin auth propia por ahora (fecha aproximada)

### Decision
Usar dominio/Cloudflare para acceder a HA/visor, pero no implementar aun autenticacion propia de Rainmapper.

### Motivo
Permite compartir y probar el visor rapidamente.

### Alternativas consideradas
Construir backend/app con auth antes de publicar visores.

### Consecuencias
Es valido para pruebas privadas, pero no para producto publico con permisos por usuario/mapa. Hay que resolverlo antes de una app iOS/Android publica.

### Ficheros afectados
- No hay configuracion Cloudflare versionada en el repo.
- `rainmapper-app/app/web_server.py` publica contenido en `/config/www`.

### Estado
Confirmada para pruebas, revisable antes de publicacion.

## 2026-06-17 - Futura app movil con API propia antes de producto publico

### Decision
Para una futura app iOS/Android publica o bajo suscripcion, no depender directamente de Home Assistant como backend publico. Mantener HA como motor privado de generacion y disenar una API/backend externo intermedio para autenticacion, permisos, filtros y serving controlado de datos. Esto no contradice la API interna que ya existe en el add-on HA para el visor MapLibre protegido (`/auth/*`, `/protected/maplibre/*`).

### Motivo
Los visores actuales y GeoJSON protegidos funcionan bien para uso privado, pero no dan el nivel de control comercial por usuario, mapa o zona que requeriria una app publica. Una app comercial necesita autorizacion en un backend externo, revocacion de acceso y una forma segura de aplicar favoritos y filtros sin exponer rutas internas de HA.

### Alternativas consideradas
Consumir directamente los GeoJSON publicados en `/local/...` desde la app movil, convertir HA en backend publico, o migrar inmediatamente todos los datos a una base de datos nueva.

### Consecuencias
La primera fase de app movil deberia definir API, auth y permisos antes de producto publico. La migracion a base de datos queda como fase posterior si GeoJSON/CSV dejan de ser suficientes.

### Ficheros afectados
- `docs/mobile-app-architecture.md`
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/decisions.md`

### Estado
Propuesta inicial confirmada a nivel de diseno; pendiente de implementacion.

## 2026-06-17 - Cloudflare y app cross-platform como direccion de prototipo movil

### Decision
Para explorar la futura app iOS/Android, tomar como direccion preferente de prototipo una arquitectura con Cloudflare R2 para artefactos GeoJSON, Cloudflare Worker como API ligera y React Native + MapLibre React Native como app cross-platform.

### Motivo
Cloudflare forma parte del acceso externo actual segun reporte del usuario; pendiente de confirmar fuera del repositorio. Encaja con artefactos GeoJSON estaticos/cacheables. Workers evita operar un VPS en la primera fase. React Native permite una base comun iOS/Android y MapLibre alinea la app con el visor principal recomendado del proyecto.

### Alternativas consideradas
App nativa separada Swift/Kotlin, PWA, FastAPI en VPS, Supabase/Firebase como backend principal o consumo directo de GeoJSON publicados por Home Assistant.

### Consecuencias
La app futura deberia consumir una API controlada, no rutas `/local/...` de Home Assistant. Hay que definir estructura R2, manifiesto `latest.json`, endpoints minimos y una estrategia de auth/permisos antes de producto publico. La implementacion no es inmediata y puede revisarse si el prototipo muestra limitaciones.

### Ficheros afectados
- `docs/mobile-app-architecture.md`
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/decisions.md`

### Estado
Confirmada como direccion de diseno/prototipo; pendiente de implementacion.

## 2026-06-17 - Usar imagen preconstruida GHCR para la app HA

### Decision
Configurar la app de Home Assistant para usar la imagen preconstruida `ghcr.io/cginebrosa/rainmapperha:<version>` y publicar imagen multi-arch `amd64`/`arm64` con GitHub Actions.

### Motivo
Home Assistant estaba construyendo la imagen en la Raspberry Pi en cada update, con tiempos observados cercanos a 3 minutos incluso para cambios pequenos. La documentacion oficial de Home Assistant recomienda contenedores preconstruidos como metodo preferido porque el usuario solo descarga la imagen final y evita builds locales lentos.

### Alternativas consideradas
Mantener build local en HA, construir manualmente en Mac y subir imagen a mano, o posponer la preconstruccion hasta una fase mas estable.

### Consecuencias
Los updates de HA pasan a depender de que exista en GHCR la imagen de la version correspondiente antes de actualizar en HA. El paquete GHCR debe ser accesible para Home Assistant; si queda privado, habra que hacerlo publico o configurar autenticacion. La mejora de velocidad de instalacion/update en RPi fue validada manualmente por el usuario; pendiente de confirmacion automatizada. GitHub Actions con cache no resulto util segun esa observacion manual, por lo que se reemplazo como flujo normal por build/push local desde Mac.

### Ficheros afectados
- `.github/workflows/build-rainmapper-app.yml`
- `rainmapper-app/config.yaml`
- `rainmapper-app/Dockerfile`
- `rainmapper-app/CHANGELOG.md`
- `README.md`
- `docs/codex-handoff.md`
- `docs/todo.md`

### Estado
Implementada en `0.2.57`. La descarga de `ghcr.io/cginebrosa/rainmapperha:0.2.57` sin build local fue validada manualmente por el usuario; pendiente de confirmacion automatizada. Modificada en `0.2.58` para anadir cache Buildx/GHA en futuras Actions. Reemplazada como flujo normal en `0.2.60` por build/push local con Buildx antes del commit de version, dejando GitHub Actions como fallback manual.

## 2026-06-17 - Publicar imagen HA con Buildx local antes del commit de version

### Decision
Usar `scripts/build-push-ha-image.sh` como flujo normal para publicar desde el Mac la imagen multi-arch `ghcr.io/cginebrosa/rainmapperha:<version>` antes de hacer commit/push del cambio de version visible para Home Assistant. GitHub Actions queda disponible solo como workflow manual de fallback.

### Motivo
GitHub Actions con cache siguio tardando alrededor de 7 minutos y Home Assistant detecta el update en cuanto ve `config.yaml`, aunque la imagen todavia no este publicada. Publicar localmente primero elimina esa ventana y aprovecha que el Mac construye mas rapido que la Raspberry Pi.

### Alternativas consideradas
Mantener GitHub Actions automatico y esperar a que termine, construir en Home Assistant, o subir imagen manual sin script versionado.

### Consecuencias
El flujo de release exige login Docker contra GHCR en el Mac y disciplina de publicar imagen antes de subir el commit de version. A cambio, HA no deberia ofrecer un update cuyo tag de imagen aun no exista. GitHub Actions deja de ejecutarse automaticamente en cada push de `rainmapper-app`. El script publica la etiqueta versionada y `latest`; Home Assistant usa la etiqueta versionada. Desde el ajuste posterior a `0.2.60`, el script limpia etiquetas locales versionadas antiguas del mismo repositorio y conserva por defecto las dos ultimas mas `latest`. El smoke completo debe ejecutarse una vez antes del build/push; no se repite tras publicar si solo se actualiza documentacion con el digest, salvo que se toque codigo runtime, configuracion HA, assets, scripts o ficheros incluidos en la imagen despues de ese smoke.

Actualizacion operativa 2026-06-28, reforzada el 2026-06-29: el criterio de "version disponible para probar en HA" requiere tanto imagen GHCR publicada/verificada como commit de bump pusheado a GitHub. HA detecta la version desde `config.yaml` en GitHub, por lo que dejar el commit solo localmente o retrasar el push para documentar mantiene al usuario bloqueado. En releases de prueba HA, despues de verificar GHCR debe hacerse commit/push inmediato de los artefactos de release y avisar al usuario. Antes de ese aviso queda prohibida cualquier actualizacion de documentacion de continuidad. "Documentacion minima", "solo digest", "rapida" o "para evitar contradicciones" son excepciones falsas y no sustituyen el cierre posterior. No hay excepciones documentales antes de desbloquear HA; despues del aviso hay que completar continuidad real con estado, version, digest, validaciones y pendientes mientras el usuario instala/prueba.

Actualizacion operativa 2026-06-28: por las restricciones del sandbox de Codex, `git commit` puede requerir escritura elevada en `.git` y `git push`/GHCR requieren red. Cuando el usuario pida explicitamente subir a Git o publicar una version HA, primero se revisa estado/diff y se ejecutan las validaciones necesarias; despues se usan directamente permisos elevados para `git commit`, `git push`, build/push GHCR o comandos de red necesarios, evitando intentos previos que ya se sabe que fallaran por sandbox.

### Ficheros afectados
- `scripts/build-push-ha-image.sh`
- `.github/workflows/build-rainmapper-app.yml`
- `README.md`
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/architecture.md`
- `docs/decisions.md`

### Estado
Implementado en `0.2.60`: Home Assistant instalo la imagen publicada localmente desde GHCR sin build local segun validacion manual del usuario; pendiente de confirmacion automatizada. Modificado despues de validar `0.2.60` para anadir limpieza local de etiquetas antiguas al script de publicacion.

## 2026-06-17 - Exponer fuente de estacion en GeoJSON y filtros del visor

### Decision
Anadir propiedad `Source` a los GeoJSON generados e incorporar en MapLibre Settings un filtro por fuentes Meteocat, Meteoclimatic y Wunderground, junto al filtro existente de lluvia minima.

### Motivo
La futura app iOS/Android necesitara filtros de estaciones sin depender de logica duplicada en cada cliente. Los CSV `Tomap` actuales no traen una columna de origen, pero los codigos reales permiten una inferencia razonablemente conservadora sin tocar historicos: Meteoclimatic empieza por `ES` y tiene longitud larga, aproximada como minimo 15 caracteres; Wunderground empieza por `I`; Meteocat se limita a codigos de longitud 2. Cualquier otro codigo queda como `Unknown` y se avisa en stdout al convertir GeoJSON.

### Alternativas consideradas
Filtrar solo en el cliente por patrones de codigo, o modificar el pipeline principal `Rainmapper.py` para anadir origen a los historicos.

### Consecuencias
Los visores pueden usar `Source` directamente y el cliente futuro tendra un contrato de datos mas claro. La inferencia sigue acoplada al formato actual de codigos; si una fuente cambia su nomenclatura, habra que ajustar `tomap_to_geojson.py` y sus tests. No se modifica el historico CSV. `Unknown` se mantiene visible como filtro separado en MapLibre para no ocultar datos inesperados.

### Ficheros afectados
- `rainmapper_core/geojson.py`
- `rainmapper_core/viewers/maplibre-viewer/`
- `tests/test_tomap_to_geojson.py`

### Estado
Implementada en `0.2.58`; modificada en `0.2.59` para clasificar Meteocat solo con codigos de longitud 2 y avisar por `Unknown`. La inferencia esta cubierta por `tests/test_tomap_to_geojson.py`; la validacion visual en Home Assistant/iPhone fue reportada por el usuario y queda pendiente de automatizar.

## 2026-06-22 - Cerrar exposicion publica manteniendo actualizaciones HA

### Decision
Hacer privado el repo GitHub `cginebrosa/RainmapperHA`, mantener accesible el paquete GHCR necesario para Home Assistant, proteger los fallbacks externos con Cloudflare Access y endurecer el dominio con redireccion HTTPS y HSTS.

### Motivo
Antes de compartir el visor con companeros, se reviso el riesgo de exposicion. El repo publico permitia ver codigo, rutas y logica de descarga, incluyendo Wunderground. Ademas, antes de proteger el fallback externo, `https://maplibre.nomentero.com/local/rainmapper-maplibre/data/01d.geojson` devolvia `200` con GeoJSON sin login. Para uso privado y pruebas con terceros, la UI principal debe ir por login Rainmapper y los fallbacks no deben saltarse la autenticacion.

### Alternativas consideradas
Dejar el repo publico, borrar el fallback externo, hacer privado tambien GHCR, o retirar todos los subdominios fallback del tunel Cloudflared. Se descarta hacer privado GHCR por ahora porque Home Assistant descarga `ghcr.io/cginebrosa/rainmapperha:<version>` sin autenticacion de registry. Se descarta retirar los fallbacks porque el usuario quiere conservarlos como emergencia si falla la ruta principal.

### Consecuencias
El codigo deja de estar disponible publicamente y un tercero no puede anadir facilmente el repo como add-on repository en Home Assistant. Home Assistant puede seguir descargando la imagen versionada mientras GHCR siga accesible. Los fallbacks `leaflet.nomentero.com` y `maplibre.nomentero.com` siguen existiendo, pero requieren Cloudflare Access, igual que `router.nomentero.com`. HSTS con `includeSubDomains` obliga a que los subdominios actuales y futuros del dominio sigan funcionando por HTTPS. Si se quiere hacer privado GHCR en el futuro, habra que resolver autenticacion de registry desde HA o aceptar publicar temporalmente cada version.

### Verificaciones
- HTTP redirige a HTTPS para `rainmap.nomentero.com` y subdominios revisados.
- HSTS activo con `strict-transport-security: max-age=2592000; includeSubDomains`.
- `x-content-type-options: nosniff` presente.
- `router.nomentero.com` redirige a Cloudflare Access.
- `leaflet.nomentero.com/local/rainmapper-leaflet/index.html` y `data/01d.geojson` redirigen a Cloudflare Access.
- `maplibre.nomentero.com/local/rainmapper-maplibre/index.html` y `data/01d.geojson` redirigen a Cloudflare Access.
- `rainmap.nomentero.com/protected/maplibre/data/01d.geojson` devuelve `401 Authentication required` sin sesion.
- El 2026-06-22, `ghcr.io/cginebrosa/rainmapperha:0.2.100` seguia resolviendo manifest multi-arch `linux/amd64` y `linux/arm64` despues de la limpieza.
- El 2026-06-24, tras validar `0.2.111`, GHCR se limpio de nuevo: quedaron `0.2.111`, `latest` y cuatro entradas auxiliares sin tag del mismo push multi-arch/attestation. `ghcr.io/cginebrosa/rainmapperha:0.2.111` resolvio como index OCI con `linux/amd64` y `linux/arm64`. El repo remoto se verifico como `private`.
- El 2026-06-24 se publico `ghcr.io/cginebrosa/rainmapperha:0.2.112` y `latest` con digest multi-arch `sha256:37f841c9004ab879227d2cc67ee6f836d1e8c4adc14ae609ba9b7cf41b3637f7`, verificado como index OCI con `linux/amd64` y `linux/arm64`; quedo superado por `0.2.113` antes de validarse en HA.
- El 2026-06-24 se publico `ghcr.io/cginebrosa/rainmapperha:0.2.113` y `latest` con digest multi-arch `sha256:b8bdf0a9b433932c4fc7af012cd7d0876ea6d821aa7131b5e81458031c831627`, verificado como index OCI con `linux/amd64` y `linux/arm64`, y despues quedo validado/dado por bueno en HA.

### GHCR
Se borraron 179 versiones/entradas antiguas del paquete `rainmapperha` en GHCR. En ese momento quedaron `0.2.100`, `latest` y cuatro entradas auxiliares sin tag asociadas al mismo push multi-arch. El 2026-06-24 se repitio la limpieza tras validar `0.2.111`: quedaron `0.2.111`, `latest` y cuatro entradas auxiliares sin tag asociadas al mismo push multi-arch/attestation. Ese mismo dia se publicaron `0.2.112` y `0.2.113`; tras validar `0.2.113` en HA, se limpio GHCR de nuevo y quedaron solo `0.2.113`, `latest` y cuatro entradas auxiliares sin tag del mismo push multi-arch/attestation.

Auditoria real del 2026-06-24 tras publicar `0.2.118`: GHCR conserva `0.2.118,latest` con digest multi-arch `sha256:07ce37c45de5f705aeb1621f4fb680a7b2c9360014ee1ccbb95322e7815d0e96` y `0.2.117` como rollback con digest multi-arch `sha256:e12749d4b16a48c362f731eb4f03dbb850b71988061602396c51293ad0350d65`; cada una conserva cuatro entradas auxiliares sin tag del push multi-arch/attestation. Para futuras releases HA, la limpieza remota de GHCR pasa a ser parte del procedimiento estandar despues de validar la nueva version en HA: conservar solo la version actual, `latest`, el rollback inmediato y las entradas auxiliares de esos pushes multi-arch. No borrar la version que declare `rainmapper-app/config.yaml` ni sus entradas auxiliares mientras HA pueda necesitar reinstalarla. Actualizacion 2026-06-25: `0.2.137` queda validada/dada por buena en HA con digest multi-arch `sha256:539c879d2c7f9dfc282d671b71c627a858b48d59778e3195ec2d0254accee928`; GHCR remoto queda limpio tras borrar las versiones/entradas antiguas de `0.2.134`, `0.2.135` y `0.2.136`, y conserva solo `0.2.137`, `latest` y cuatro auxiliares sin tag del mismo push multi-arch.

Actualizacion 2026-06-29: despues de publicar `0.2.178`, la limpieza remota GHCR debe usar explicitamente `GH_TOKEN` desde el entorno local. No usar `git credential fill`/osxkeychain para la API de Packages: puede devolver una credencial valida para Git pero insuficiente para listar/borrar package versions. Reintentado con `GH_TOKEN`, se borraron 205 package versions antiguas con 0 fallos y quedaron 10 entradas: `0.2.178/latest`, `0.2.177` como rollback inmediato y sus manifests auxiliares sin tag. Tras publicar `0.2.179`, se borraron las 5 entradas de `0.2.177` con 0 fallos y quedaron `0.2.179/latest`, `0.2.178` rollback y sus manifests auxiliares. Tras publicar `0.2.180`, se borraron las 5 entradas de `0.2.178` con 0 fallos y quedaron `0.2.180/latest`, `0.2.179` rollback y sus manifests auxiliares.

Procedimiento vigente para limpiar GHCR desde esta maquina: no depender de
`gh`, porque puede no estar instalado. Usar `curl` con `GH_TOKEN` ya presente en
el entorno local. Primero listar y auditar:

```bash
zsh -ic 'curl -fsSL \
  -H "Accept: application/vnd.github+json" \
  -H "Authorization: Bearer $GH_TOKEN" \
  -H "X-GitHub-Api-Version: 2022-11-28" \
  "https://api.github.com/users/cginebrosa/packages/container/rainmapperha/versions?per_page=100" \
  -o /tmp/rainmapperha-ghcr-versions.json'

jq -r '.[] | [.id, (.metadata.container.tags|join(",")), .name, .created_at] | @tsv' \
  /tmp/rainmapperha-ghcr-versions.json
```

Conservar la version activa, el tag `latest`, el rollback inmediato y todas las
entradas sin tag asociadas a esos dos pushes multi-arch/attestation. Borrar solo
los IDs auditados como antiguos:

```bash
zsh -ic 'set -euo pipefail
ids=(ID_ANTIGUO_1 ID_ANTIGUO_2)
for id in $ids; do
  printf "Deleting GHCR package version %s\n" "$id"
  curl -fsSL -X DELETE \
    -H "Accept: application/vnd.github+json" \
    -H "Authorization: Bearer $GH_TOKEN" \
    -H "X-GitHub-Api-Version: 2022-11-28" \
    "https://api.github.com/users/cginebrosa/packages/container/rainmapperha/versions/$id" \
    >/dev/null
done'
```

Despues de borrar, volver a listar y verificar manifests con
`docker buildx imagetools inspect` para la version activa, `latest` y el
rollback. El 2026-07-11, tras validar `0.2.195` en HA, se uso este metodo y
GHCR quedo con 10 entradas: `0.2.195/latest`, rollback `0.2.194` y sus
auxiliares multi-arch/attestation.

### Ficheros afectados
- `docs/codex-handoff.md`
- `docs/todo.md`
- `docs/architecture.md`
- `docs/decisions.md`

### Estado
Completado operacionalmente el 2026-06-22 y revisado de nuevo el 2026-06-24. `0.2.113` quedo validado en HA y limpio en GHCR en su momento. Actualizacion 2026-06-25: `0.2.137` queda validada/dada por buena en HA; despues se puso el repo remoto en privado (`private=true`, `visibility=private`, rama `inicial`) y se limpio GHCR remoto conservando solo `0.2.137`, `latest` y cuatro auxiliares sin tag del mismo push multi-arch.

## 2026-06-26 - Capa MapLibre IDW calculada en cliente

### Decision
Anadir una capa experimental `IDW` en MapLibre para estimar un campo zonal de la metrica activa. La capa se calcula en el navegador solo para el viewport visible, se renderiza como `fill` GeoJSON con opacidad configurable y queda protegida por el permiso de usuario `can_use_estimated_field`.

### Motivo
El heatmap nativo de MapLibre usa densidad ponderada; por tanto, zonas con muchas estaciones pueden verse mas intensas que zonas con valores meteorologicos mayores pero menos estaciones. Para lluvia, temperatura, humedad y velocidad de viento se quiere una lectura aproximada de promedio espacial, no de concentracion de observaciones.

### Consecuencias
La Raspberry Pi no calcula la interpolacion; solo sirve el GeoJSON de estaciones y `config.js`. La carga pasa al dispositivo cliente y se limita al area visible. Los settings por dispositivo controlan activacion, opacidad, radio fisico, calidad, suavizado y correccion por altitud. Los parametros tecnicos de radios en km, radio fisico maximo, tamano fisico de celda en km, potencia IDW y gradiente termico viven en `rainmapper-app/config.yaml` para ajustar pruebas en HA sin publicar una nueva imagen. Las metricas ausentes/no numericas no participan en la interpolacion; las temperaturas negativas son valores validos. El viento se trata inicialmente como escalar, dejando una posible visualizacion vectorial con flechas para una fase posterior.

### Ficheros afectados
- `rainmapper-app/config.yaml`
- `rainmapper-app/run.sh`
- `rainmapper-app/app/web_server.py`
- `rainmapper_core/viewers/maplibre-viewer/`
- `users.example.json`
- `tests/test_web_server_auth.py`

### Estado
Publicado inicialmente en imagen HA `0.2.138` con digest multi-arch `sha256:c16e87c8e86186e09dc04f77759ffe2c1f1cbf0fa97e6b5e015364d38530cd17`. `0.2.139` intento limitar el azul de lluvia cero, pero en HA siguio mostrando un comportamiento demasiado parecido y expuso problemas de sincronizacion entre botones `Heatmap`/`IDW`. `0.2.140` corrigio la incompatibilidad Heatmap/IDW, hizo que los botones rapidos no persistieran, mantuvo persistencia solo desde Settings, paso radio y tamano de celda IDW a km configurables (`maplibre_estimated_field_radius_*_km`, `maplibre_estimated_field_grid_*_cell_km`) y evito que lluvia cero generase area visible por si sola. `0.2.141` y `0.2.142` ajustaron el refresco visual del source/layer IDW. `0.2.143` movio IDW por encima de los circulos de estacion para que la opacidad pueda taparlos. `0.2.144` mostro en Settings los valores efectivos de radio, celda y potencia `p` procedentes de `config.yaml`. `0.2.145` optimizo el refresco IDW con cache por clave de calculo para evitar recalcados duplicados y reconstrucciones innecesarias al alternar capas o refrescar estilo.

La implementacion de `0.2.145` hace que `updateEstimatedFieldLayer()` evite recalcados duplicados con una clave de calculo que incluye periodo, revision de datos, metrica, escala, viewport, canvas, fuentes activas y parametros IDW; si la clave no cambia reutiliza el GeoJSON calculado. Tambien limita a uno los callbacks `idle` pendientes cuando el estilo MapLibre aun no esta listo y evita reconstruir la capa de estaciones al activar IDW. Esta pauta queda documentada en `docs/architecture.md` como patron para futuras capas calculadas en cliente, por ejemplo el predictor de floradas de setas.

## 2026-06-27 - Redisenar WebUI Users como accordion server-side

### Decision
Refactorizar la pagina Home Assistant `Users` a una lista compacta tipo accordion, generada desde helpers Python en `rainmapper-app/app/web_server.py`, sin introducir framework frontend ni build step. Mantener todos los contratos POST existentes y anadir salvaguardas de confirmacion para acciones sensibles.

### Motivo
La tabla original funcionaba, pero ocupaba demasiado espacio por usuario y era dificil de mantener cuando habia varios dispositivos. La WebUI vive dentro de Home Assistant/ingress, por lo que conviene conservar HTML/CSS/JS embebido y dependencias cero. Helpers Python pequenos dan suficiente estructura sin crear una arquitectura frontend separada.

### Consecuencias
Cada usuario se muestra como una fila compacta con resumen, permisos y ultimo dispositivo visto; solo un usuario queda expandido cada vez. La creacion pasa a modal. Las acciones `Save user`, `Set password`, `Reset password`, `Delete user`, `Delete device` y `Delete all devices` requieren confirmacion del navegador. `users.json` incorpora campos de auditoria `created_at`, `updated_at` y `last_change`; los timestamps siguen en formato UTC `...Z`, ahora generados con `datetime.now(UTC)` para evitar `datetime.utcnow()` deprecado. La UI debe validarse dentro de Home Assistant porque el espacio real depende del iframe/ingress.

### Ficheros afectados
- `rainmapper-app/app/web_server.py`
- `tests/test_web_server_auth.py`
- `docs/ui/user-management-redesign.md`
- `docs/ui/user-management-accordion-prototype.png`

### Estado
Publicado en imagen HA `0.2.146` con digest multi-arch `sha256:fefbc22459cd8e388f6660ac533293557f157a33e3a1f8dc1cb781359a6c8ca8` y commit `ab5b2dd`. Validacion local: `./scripts/smoke-test.sh` OK. Validada/dada por buena en HA el 2026-06-27.

## 2026-07-01 - Predictor de setas v0 con senales amplias y calibracion progresiva

### Decision
No deshacer el trabajo de catalogos, observaciones, GIS mappings, DEM ni
reconstructor, pero usar una v0 del predictor de setas con menos parametros y
mas alineada con la literatura fiable disponible. La v0 debe trabajar con
senales amplias de habitat: vegetacion/bosque asociado, arbol huesped cuando
aplique, suelo acido/siliceo, calcario/basico, arenoso, humedo, yesifero o
variable, altitud aproximada, temporada y rasgos simples de habitat.

Las capas GIS siguen siendo necesarias para clasificar cada punto del mapa en
esas caracteristicas internas. La meteorologia de los incrementales de
Rainmapper se combina despues con esa aptitud estatica para estimar si hay
condiciones recientes de fructificacion. La geologia fina queda como
trazabilidad o apoyo, no como eje del scoring inicial.

### Motivo
La literatura y guias de campo accesibles al usuario describen las especies en
terminos ecologicos amplios, no como dependencia de codigos geologicos
detallados. Intentar mapear miles de clases GIS finas antes de tener un modelo
simple validable aumenta mantenimiento sin aportar necesariamente poder
predictivo. Un modelo v0 pequeno permite explicar resultados, revisar errores y
usar observaciones reales para enriquecer solo lo que demuestre valor.

### Consecuencias
`mushroom_gis_mappings.json` puede conservar litologias y mappings detallados,
pero el batch masivo de geologia debe priorizar tendencias edaficas amplias,
por ejemplo mediante `geology_soil_tendency_mappings`.

Aclaracion posterior del 2026-07-02: la v0 no debe interpretarse como reinicio
en un JSON paralelo que sustituya el mantenimiento existente. `mushroom_profiles.json`
sigue siendo la entidad principal y la v0 se expresa como proyeccion operativa
de campos activos, iniciada en `rainmapper_core/mushroom_profile_v0.py` y
documentada en `docs/mushrooms/mushroom-profiles-v0-operational-contract-es.md`.
La fuente estructurada revisada debe alimentar esos campos activos y catalogos
compartidos, no descartar el perfil rico ni la UI actual.

El schema rico y los campos ya existentes en `mushroom_profiles.json` quedan
como compatibilidad, UI rica aparcada y posible arquitectura futura, no como
contrato numerico de la v0. La v0 no se considera incompleta por no rellenar
cada parametro fino. La promocion de parametros adicionales solo debe ocurrir
cuando haya soporte documental o patrones locales reproducibles a partir de
observaciones y meteorologia historica.

Las observaciones reales no modifican automaticamente el modelo. Generan
candidatos o hipotesis reproducibles: ventanas de lluvia observadas, rangos
altitudinales locales, asociaciones de bosque/suelo o gaps de datos. Cada
candidato debe testearse en laboratorio y promocionarse manualmente si encaja
con datos y literatura disponible.

Actualizacion posterior del 2026-07-02: la UI de mantenimiento no se reinicia
ni se duplica en otra aplicacion. `/mushrooms/profiles` incorpora dos modos
sobre la misma estructura de datos: `Enriched`, que mantiene el editor completo
existente, y `V0`, que filtra la vista a los campos operativos de la v0 y oculta
campos aparcados. La vista `V0` es conservadora con la persistencia: no permite
guardar un formulario completo mientras haya campos ocultos para evitar
perdidas por POST parcial. La edicion completa, raw JSON e import/export quedan
en `Enriched`.

### Ficheros afectados
- `docs/mushrooms/mushroom-parameter-reconstruction-lab-plan-es.md`
- `docs/mushrooms/mushroom-predictor-design-es.md`
- `docs/mushrooms/mushroom-profiles-v0-operational-contract-es.md`
- `rainmapper_core/mushroom_profile_v0.py`
- `mushroom-data/mushroom_gis_mappings.json`
- `rainmapper-app/app/mushroom_profiles_ui.py`
- `rainmapper-app/app/web_server.py`
- `scripts/validate-mushroom-data.py`

### Estado
Decision documentada localmente durante la fase de laboratorio GIS. No hay bump
de version HA ni publicacion de imagen asociada.

## 2026-07-02 - UX humana por defecto en pantallas de mantenimiento

### Decision
Las pantallas nuevas de mantenimiento deben ser coherentes con el look&feel
existente, usables por una persona y orientadas a decisiones claras. La UI no
debe exponer por defecto dumps tecnicos, tablas crudas interminables ni textos
que obliguen a interpretar estructuras internas si existe una forma razonable
de presentar metricas, estados, acciones y contexto humano.

Las vistas tecnicas crudas siguen permitidas, pero solo cuando el usuario lo
pida explicitamente o se acuerde como modo avanzado/laboratorio. En ese caso
deben quedar separadas del flujo principal y no sustituir a una pantalla de
mantenimiento entendible.

### Motivo
RainmapperHA se opera desde una UI local/HA para mantenimiento real, no solo
como inspeccion de artefactos JSON. En el predictor de setas, especialmente,
los flujos de evidencia, GIS mappings y perfiles v0 necesitan ayudar a decidir
que revisar, promover, ignorar o mantener, no obligar a leer payloads tecnicos.

### Consecuencias
- Cualquier nueva pestaña o pantalla debe empezar por resumen, estados y
  acciones claras.
- Los detalles tecnicos pueden existir como `details`, modo avanzado o descarga,
  pero no como experiencia primaria.
- Si una sesion Codex propone una UI tecnica cruda, debe pedir acuerdo explicito
  antes de implementarla.

## 2026-07-02 - UI multiidioma por defecto

### Decision
Las pantallas visibles de RainmapperHA deben tratarse como multiidioma por
defecto. En el dominio de setas, cualquier texto visible nuevo debe salir de
`mushroom-data/mushroom_labels.json` mediante los helpers de labels existentes
(`ui_label`, `value_label`, etc.) y debe incluir al menos `en`, `es` y `ca`.

Esto aplica tambien a estados, decisiones, acciones, cabeceras, tooltips,
mensajes de ayuda y textos de pestanyas. Los textos hardcoded en Python solo
son aceptables para identificadores tecnicos no visibles, tests internos o
mensajes temporales de desarrollo que no formen parte de la UI.

### Motivo
El add-on ya expone `ui_language` y la WebUI de setas se usa en varios idiomas.
Mezclar textos fijos con labels traducibles degrada la experiencia y hace que
las revisiones futuras sean mas caras, especialmente en pantallas de
mantenimiento donde estados y acciones deben ser claros.

### Consecuencias
- Cualquier feature nueva de UI debe anadir sus labels junto con el cambio.
- Los tests deben aceptar el idioma por defecto o verificar explicitamente el
  idioma que se este cargando.
- Si aparece un `missing label: ...` durante desarrollo, debe resolverse antes
  de cerrar la tarea salvo que sea una prueba deliberada de deteccion.

## 2026-07-02 - Mapa hibrido externo para revision de evidencia local

### Estado
REEMPLAZADA el 2026-07-13 para los mapas internos de observaciones, evidencia,
EXIF y setales. Google Maps se conserva solo como enlace externo auxiliar.

### Decision
La pestanya `Evidencia` de especies puede usar Google Maps embebido en modales
de revision para inspeccionar observaciones concretas que alimentan un ID GIS
observado. El mapa debe ser hibrido/satelite, con zoom, y cada observacion debe
poder abrirse tambien en la pantalla interna de Observaciones.

Esta decision aplica solo a la revision manual en navegador. No convierte
Google Maps en dependencia del motor de scoring ni del reconstructor GIS.

### Motivo
Para decidir si un host, bosque, suelo o habitat observado por GIS debe
promocionarse al perfil, el contexto visual del punto es mas util que un mapa
abstracto. Google Maps hibrido resuelve esa inspeccion con poca infraestructura
y sin redisenyar la UI de observaciones.

### Consecuencias
- Al abrir el modal, el navegador consulta Google Maps con la coordenada
  seleccionada.
- El artefacto `gis_observation_reconstruction.json` puede guardar `location`
  para que la revision sea autocontenida; la UI puede usar
  `mushroom_observations.json` como fallback si el artefacto es antiguo.
- Si se necesita revision offline o sin dependencia externa, se debera crear
  una alternativa MapLibre con tiles/ortofoto controlados.

## 2026-07-04 - Derivados de fecha persistidos en observaciones

### Decision
Las observaciones de setas pueden guardar un bloque `derived` con campos
baratos calculados desde `observed_at`. La version inicial persiste:

- `derived.month`: mes numerico `1-12`.
- `derived.season`: estacion simple `winter`, `spring`, `summer` o `autumn`.

Estos campos se calculan mediante una rutina comun antes de guardar una
observacion desde alta manual, edicion, duplicado/plantilla o importacion EXIF.
Las observaciones existentes se pueden migrar una vez con
`scripts/update-mushroom-observation-derived-fields.py`.

### Motivo
En HA interesa reducir trabajo repetido durante reconstrucciones del modelo v0.
El proyecto acepta esta desnormalizacion controlada porque tenemos mas margen
de disco que de CPU. `observed_at` sigue siendo la fuente canonica y los campos
derivados son regenerables.

### Consecuencias
- Los rebuilds pueden leer `month` y `season` ya persistidos, con fallback a
  calculo en memoria para artefactos antiguos.
- El validador permite `derived` y comprueba que `month` y `season` tengan
  valores validos si existen.
- La estacion simple no sustituye a `phenology.main_months`,
  `secondary_months` ni `season_pattern_ids`; solo describe la fecha concreta
  de una observacion.

## 2026-07-04 - Guardado comun de perfiles y contexto de campo ampliado

### Decision
El guardado de perfiles de especie debe pasar por una normalizacion comun antes
de persistir. En esta fase se centraliza solo metadata de guardado
(`metadata.updated_at`, `metadata.updated_by`) para los caminos de formulario
completo, JSON raw, parametros y calibracion. No se recalculan parametros ni se
promociona evidencia automaticamente.

Las observaciones de campo pueden declarar, ademas de arboles observados:

- `site_context.observed_forest_type_ids`
- `site_context.observed_soil_tendency_ids`
- `site_context.observed_habitat_feature_ids`
- `site_context.observed_aspect_ids`

Estos valores son opcionales, catalogados y representan lo que declara el
observador. El joiner v0 los marca como fuente `field`; GIS/DEM sigue marcado
como fuente `gis`.

### Motivo
La UI y el modelo comparativo necesitan los tres puntos de vista: parametros de
la especie, evidencia declarada por observador y evidencia GIS/DEM. Sin bosque,
suelo, habitat y orientacion en la observacion, parte de esa evidencia nunca
podria ser observacional.

### Consecuencias
- `Enriched` debe ir siempre con `view=enriched` en URL; como `V0` es default,
  omitir `view` ya no significa enriched.
- Guardar desde cualquier subflujo de perfil preserva la vista activa.
- Las observaciones enriquecidas no modifican perfiles; solo alimentan features
  v0 y modelo aprendido descriptivo.

## 2026-07-05 - Capas GIS pesadas fuera de share en HA

### Decision
En Home Assistant, las capas GIS/DEM pesadas usadas para reconstruir contexto de
observaciones de setas deben vivir en:

```text
/media/rainmapper/mushroom-GIS/
```

El add-on declara acceso a `media`. El resolver GIS respeta primero
`RAINMAPPER_MUSHROOM_GIS_ROOT` si se fuerza explicitamente; sin override, busca
`/media/rainmapper/mushroom-GIS/` antes que otras copias locales/controladas.

### Motivo
`/share` entra como unidad completa en backups de Home Assistant y del add-on de
Google Drive Backup. Mantener 5-6 GB de capas GIS bajo `/share` infla backups,
puede agotar cuota remota y no aporta valor porque esas capas son copiables y
no son datos vivos editados por la UI.

### Consecuencias
- `/share/rainmapper` queda para historicos meteorologicos, datos operativos,
  JSON de setas y artefactos v0.
- `/media/rainmapper/mushroom-GIS` queda para capas pesadas no versionadas.
- Los backups de HA pueden incluir `share` sin arrastrar las capas GIS, siempre
  que no quede una copia residual en `/share/rainmapper/mushroom-GIS`.

## 2026-07-08 - Publicacion publica legacy controlada por `publish_to_www`

### Estado
VIGENTE.

### Decision
`publish_to_www` pasa a ser el unico interruptor para salidas publicas legacy:

- Bokeh/Google Maps HTML en `Plots`.
- Copia publica de Bokeh en `/config/www/Plots` y acceso `/local/Plots`.
- Leaflet publico en `/config/www/rainmapper-leaflet`.
- Heatmap/MapLibre publico experimental antiguo.

El valor por defecto es `false`. Con `false`, Rainmapper sigue reconstruyendo
Tomap y GeoJSON en `PublicData`, y el visor operativo recomendado sigue siendo
MapLibre protegido en `/protected/maplibre/index.html` con datos desde
`/protected/maplibre/data/*`. No existe un parametro separado
`generate_bokeh_maps`.

### Motivo
Las salidas publicas Bokeh/Leaflet/heatmap eran transicion/compatibilidad. Ya no
son necesarias para el uso normal y anadian tiempo al `run_all`, superficie de
exposicion publica y complejidad de configuracion.

### Consecuencias
- Las carpetas antiguas de `/config/www` pueden eliminarse; si se reactiva
  `publish_to_www=true`, las salidas legacy se regeneran.
- La limpieza es tolerante: no es problema que
  `/config/www/rainmapper-mobile` o `/config/www/rainmapper-maplibre-aemet` no
  existan.
- El visor protegido no debe depender de `/config/www`; consume `PublicData`
  mediante rutas protegidas.

## 2026-07-13 - Setales como jerarquia espacial propia del predictor

### Estado
VIGENTE.

### Decision
Los setales se modelan en un store propio, separado de reference catalogs, con
dos niveles: area y microarea. Ambos niveles pueden tener geometria poligonal y
contexto GIS/DEM propio. Las observaciones guardan solamente `micro_area_id`;
el area superior se resuelve desde el store y no se duplica.

La primera fase predictiva se limita a setales conocidos. Areas y microareas
son entidades del predictor, no una copia de campos observados. Sus valores
GIS/DEM mantienen procedencia y no sobrescriben observaciones de campo.

### Motivo
Una zona general como Olvan agrupa microareas ecologicamente diferentes. El
modelo necesita poder aprender tanto contexto de area como diferencias de
microarea, y necesita separar la prediccion en lugares conocidos de una futura
busqueda de nuevos setales.

### Consecuencias
- `mushroom_known_sites.json` tiene ciclo de vida, backups y validacion propios.
- No se puede archivar ni borrar un area/microarea referenciada.
- Aplicar una propuesta GIS/DEM modifica el formulario, pero solo `Guardar`
  persiste el cambio.
- Descubrir nuevos setales queda fuera de la primera fase ML.

## 2026-07-13 - Un unico MapLibre reutilizable para observaciones y setales

### Estado
VIGENTE. Reemplaza para estos flujos internos la decision del 2026-07-02 de
usar un mapa Google embebido como visor principal de revision.

### Decision
El mapa interno de observaciones, evidencia, preview EXIF y mantenimiento de
setales debe reutilizar el mismo nucleo MapLibre y variar su comportamiento
segun el contexto de llamada. Debe conservar una pila de retorno para cerrar un
modal o mantenimiento exactamente donde se abrio: formulario con borrador,
fila seleccionada, filtros, orden y posicion de scroll.

El mapa muestra areas/microareas visibles, permite asignarlas y, cuando el
contexto lo autoriza, crear o editar geometria. En modo geometrico se desactivan
popups que puedan interceptar los clics. En modo normal, un solo popup combina
observacion, area y microarea.

### Motivo
Duplicar mapas y modales produjo comportamientos divergentes, perdida de
contexto y mas codigo que mantener. El flujo habitual parte de una observacion
o foto EXIF, por lo que definir/asignar el setal debe poder hacerse sin salir de
ese trabajo.

### Consecuencias
- Satellite+ es la base inicial; se conservan Topografico, Hybrid, 3D, capas y
  brujula.
- El boton `Mapa` usa las coordenadas actuales del borrador, incluso antes de
  guardar una observacion nueva o duplicada.
- La seleccion manual de coordenadas consulta tambien altitud DEM y requiere
  confirmacion.
- Google Maps queda como enlace externo auxiliar, no como componente interno
  principal de estos flujos.

## 2026-07-13 - Una imagen asociada por observacion

### Estado
VIGENTE.

### Decision
Mientras no exista un caso de uso validado para multiples fotos, cada
observacion puede tener como maximo una imagen asociada. Sustituirla exige
comparar imagen existente y nueva, revisar sus EXIF y decidir explicitamente si
la anterior solo se desasocia o tambien se borra.

El borrado de fichero solo se ofrece cuando ninguna otra observacion lo
referencia. Desasociar y borrar son acciones irreversibles con modal de
confirmacion claro.

### Motivo
Varias imagenes con fechas o coordenadas distintas vuelven ambiguo que dato
representa la observacion y complican el flujo EXIF. Tambien era facil heredar
por error la foto de una observacion al duplicarla.

### Consecuencias
- El preview EXIF debe mostrar imagen existente y nueva como opciones
  seleccionables, con datos/mapa de la activa.
- `Aplicar datos EXIF` solo esta habilitado para la imagen nueva.
- La precision original se conserva en JSON; los redondeos son solo de UI.

## 2026-08-04 - Artefacto weather_daily.parquet como fuente canónica de datos meteorológicos para el predictor

### Estado
IMPLEMENTADO PARCIALMENTE (0.2.221). La caché con invalidación por mtime se
añadió en 0.2.22x, pero el OOM del Predictor no está resuelto: el parquet evita
leer varios CSV y compartir una copia por especie, pero el histórico completo
sigue expandiéndose a objetos Python y queda retenido en memoria.

### Decisión
El runner generará al final de cada actualización un único fichero
`weather_daily.parquet` combinando las cuatro fuentes meteorológicas
(Meteocat/XEMA, Meteoclimatic, Wunderground, AEMET). Este fichero sustituye
la lectura directa de los CSV incrementales en el predictor y en la generación
de artefactos de features ML.

Columnas del Parquet:
- `Codi Estació`, `source`, `Data Local`
- `Latitud`, `Longitud`, `Altitud`
- `Total` (precipitación mm)
- `max_temp_celsius`, `min_temp_celsius`
- `max_humidity_percent`, `min_humidity_percent`
- `wind_avg_kmh`, `wind_gust_kmh`

Los CSV incrementales siguen siendo la fuente de verdad histórica y no se
eliminan. El Parquet es un artefacto de lectura generado a partir de ellos.

### Motivo
Los cuatro CSV incrementales suman ~116 MB. `load_daily_weather_stations()`
los carga enteros en memoria para cada predicción aunque solo se necesite una
fracción de los datos. Con 7+ especies entrenadas, esto multiplicaba la carga
por el número de instancias de `MushroomMLPredictor` activas, causando OOM en
la RPi.

Parquet intentaba resolver dos problemas a la vez:
1. **Tamaño**: compresión columnar reduce ~116 MB de CSV a ~15-20 MB.
2. **Fuente única**: un solo fichero consolidado elimina la necesidad de leer
   y mergear 4 CSV en cada acceso.

La caché compartida a nivel de módulo (`_shared_weather_stations`) evita una
copia completa por especie, pero no es una solución válida para la RPi4 mientras
retenga las 622k filas expandidas. Debe sustituirse por lecturas filtradas y una
caché de ventanas acotada.

### Detalles de implementación a tener en cuenta
- **AEMET usa coma decimal** en `Latitud`/`Longitud` en su CSV
  (`"40,95806"`). La normalización ocurre en el runner al generar el Parquet;
  los consumidores reciben floats limpios y no necesitan saber esto.
- **Meteocat no tiene** `wind_min_kmh` ni `wind_max_kmh`. Esas columnas
  quedan como `NaN` para las filas de Meteocat; no se añaden al Parquet
  (no están en la lista de columnas seleccionadas).
- El Parquet se regenera entero en cada run — no hay append incremental.
  Es correcto: Parquet no está diseñado para append row a row.
- La columna `source` (`meteocat`, `meteoclimatic`, `wunderground`, `aemet`)
  permite filtrar por fuente sin joins adicionales.

### Ficheros afectados
- `rainmapper_core/rainmapper.py` — añadir paso de generación de Parquet al
  final del runner
- `rainmapper_core/mushroom_observation_context.py` — nueva función
  `load_daily_weather_parquet(data_dir)` que lee el Parquet; modificar
  `load_daily_weather_stations()` para usarla como fuente si el Parquet existe
- `rainmapper_core/mushroom_ml_predictor.py` — el caché compartido
  `_shared_weather_stations` sigue igual, solo cambia de dónde carga los datos

### Consecuencias
- La primera apertura lee un fichero comprimido pequeño, pero eso no limita la
  RAM: el loader expande todo el histórico a objetos Python.
- La generación de artefactos de features también se beneficia.
- Si el Parquet no existe (primera instalación o datos corruptos), fallback
  a los CSV para no romper el sistema.
- El worker de ML no se ve afectado: recibe las features ya calculadas.
- **Caché con invalidación por mtime** (añadido 2026-08-06): `_get_shared_weather_stations()`
  compara el `st_mtime` del parquet en cada petición al predictor. Si el runner
  ha regenerado el fichero desde la última carga, la caché se invalida
  automáticamente y se recarga. Sin este mecanismo, un proceso HA sin reiniciar
  durante semanas podría mostrar datos meteorológicos obsoletos en el predictor.

### Revisión 2026-08-06: incidente P0 de memoria

La afirmación anterior de que la apertura cargaba solo ~15-20 MB confundía el
tamaño comprimido en disco con la representación expandida en memoria.

Medición sobre la copia local fresca de HA:

- parquet de 3,5 MiB, 622.069 filas y un row group;
- 1.948 estaciones y 622.033 `DailyWeatherRecord` construidos;
- `ru_maxrss` de 95.731.712 a 929.153.024 bytes: incremento aproximado de
  795 MiB;
- unos 247 MiB de asignaciones Python todavía trazadas después de `gc`, sin
  incluir toda la memoria nativa ni la retenida por allocators.

Además, la carga fría no está serializada bajo `ThreadingHTTPServer` y las
instancias ya inicializadas pueden conservar referencias al histórico anterior
después de cambiar el parquet.

Decisión pendiente de implementación: separar el catálogo ligero de estaciones
del histórico y usar chunks de caché de 120 días filtrados por las estaciones
necesarias, manteniendo las features del modelo en 30 días. Recomendador/Por
especie reutilizan el contexto actual; Consulta por fecha carga un contexto
anclado solo cuando no haya cobertura; volver a las vistas actuales reactiva su
contexto. Historial/backtest agrupa ventanas por episodio. La LRU será pequeña e
invalidada por fingerprint. El fallback web a CSV debe fallar de forma acotada
en lugar de cargar el histórico completo. Diseño y validación detallados en
`docs/mushrooms/mushroom-predictor-design-es.md`, sección 0.

Hasta validar el arreglo en una imagen arm64 y en RPi4, no abrir Predictor de
forma remota ni considerar 0.2.221/0.2.225 como solución completa del OOM.

## 2026-07-13 - Pipeline ML posterior a estabilizar observaciones y setales

### Estado
VIGENTE.

### Decision
El modelo v0 actual sigue siendo descriptivo. El primer entrenamiento ML sera
un experimento por una especie con suficiente muestra, construido a partir de
episodios por especie, microarea y fecha, meteorologia diaria auditable y
validacion agrupada sin fuga. No se fabricaran negativos ni se fijaran ventanas
o umbrales por intuicion.

### Duda abierta
DUDA.

Todavia debe decidirse con datos reales si la unidad final de prediccion sera
microarea, area o una combinacion jerarquica de ambas. La geometria y el store
se han preparado para poder comparar esas alternativas sin redisenarlos.

## 2026-07-15 - Entrega de video privado compatible con Safari e ingress HA

### Estado
VIGENTE.

### Decision
La ruta privada de media de observaciones debe admitir `HEAD` y peticiones HTTP
`Range` de un solo intervalo. Una respuesta parcial valida usa `206`,
`Accept-Ranges: bytes`, `Content-Range` y la longitud exacta del fragmento; un
rango invalido o no satisfacible devuelve `416`. El visor declara explicitamente
`video/mp4`, `playsinline` y el poster JPEG.

FFmpeg y ExifTool son dependencias ejecutables del sistema instaladas en
`rainmapper-app/Dockerfile`. No se incorporan a `requirements.txt`, reservado
para paquetes Python importables.

### Motivo
Safari, especialmente a traves del ingress de Home Assistant, necesita entrega
parcial para iniciar y desplazar la reproduccion de MP4. El archivo normalizado
ya tiene tamano y codec adecuados; recomprimirlo mas no resuelve el contrato
HTTP.

### Consecuencias
- Los GET completos siguen devolviendo `200`; los parciales devuelven `206`.
- El soporte actual no acepta rangos multiples en una misma cabecera.
- La validacion local no sustituye la prueba real tras proxies de HA.
- Cambiar dependencias multimedia exige revisar el Dockerfile y ambas
  arquitecturas, no anadir nombres de binarios a `requirements.txt`.

## 2026-08-08 - Ciclo de vida recuperable de observaciones y media

### Estado
VIGENTE.

### Decision
Archivar una observacion conserva toda su media. Borrar definitivamente una
observacion o una imagen registra primero los paths candidatos en
`maintenance/observation_media_cleanup_queue.json`, guarda el cambio de datos y
despues vuelve a contar referencias entre observaciones activas y archivadas.
Un fichero solo se elimina cuando el contador es cero. Si `unlink` falla, el
trabajo permanece en la cola y se reintenta al arrancar Rainmapper o al ejecutar
otra accion de mantenimiento de perfiles.

Las mutaciones de perfiles y observaciones se serializan dentro del proceso web.
El movimiento activa -> archivada escribe primero la copia archivada; la
restauracion escribe primero la copia activa. Los errores controlados restauran
el fichero ya escrito. Ante un corte no recuperable se prefiere una posible
duplicacion a perder la unica copia de una observacion.

### Motivo
La auditoria del 2026-08-08 encontro 141 fotos sin referencia (558,1 MiB). El
borrado anterior a 2026-08-02 no limpiaba media y la primera correccion no tenia
reintento tras fallos parciales. La cola hace visible y recuperable esa ventana
sin poner en riesgo archivos compartidos.

### Validacion
- 486 tests unitarios OK.
- `tests.test_web_server_auth`: 177 tests OK.
- `./scripts/smoke-test.sh` OK.
- Cobertura nueva de media fisica, referencias compartidas, fallo/reintento de
  borrado y rollback de los dos stores.

## 2026-08-08 - Acotar artefactos reconstruibles de Docker Desktop

Estado: VIGENTE

- `build-push-ha-image.sh` conserva localmente solo el tag HA versionado más
  reciente y `latest`; los rollbacks se conservan en GHCR, no duplicados en el
  Mac.
- Tras cada publicación, la parte privada/reclamable de la caché Buildx se acota
  a 8 GiB mediante `docker buildx prune --max-used-space`. Docker puede mostrar
  además capas compartidas con imágenes conservadas. No se eliminan imágenes en
  uso, contenedores ni volúmenes; el coste de una capa eliminada es solo
  reconstruirla o descargarla de nuevo.
- `docker-offline-functional-test.sh` elimina al terminar su imagen temporal
  `rainmapperha:test`, salvo opt-in explícito con
  `KEEP_DOCKER_TEST_IMAGE=1`.
- La limpieza nunca toca `rainmapper-worker-data`, el worker activo ni
  `rainmapperha:local-ha-ui`, porque contienen estado o sirven al laboratorio
  local.

Resultado de la limpieza inicial, 2026-08-08:

- GHCR pasó de 75 a 10 entradas. Se conservaron `0.2.229`, instalada en HA como
  rollback operativo, y `0.2.231/latest`, pendiente de instalar, junto con los
  cuatro manifests auxiliares de cada índice. Los dos índices se verificaron con
  plataformas `linux/amd64` y `linux/arm64`.
- Docker local eliminó `rainmapperha:test` (imagen temporal de 13,5 GB),
  `ghcr.io/cginebrosa/rainmapperha:0.2.230` y
  `rainmapper-worker:0.2.225`. La primera procedía de una prueba offline cuyo
  `trap` solo eliminaba el directorio temporal, no la imagen construida.
- La caché Buildx pasó de 29,43 GB reclamables a 7,271 GB privados/reclamables.
  Docker informa además 4,913 GB compartidos con las imágenes conservadas; no
  son una segunda ocupación exclusiva de la caché.
- Se conservaron y verificaron el worker activo y healthy, el volumen
  `rainmapper-worker-data` de 11,11 GB, `rainmapper-worker:0.2.228-arm64/local`,
  `rainmapperha:local-ha-ui` y `ghcr.io/cginebrosa/rainmapperha:0.2.231/latest`.
## 2026-08-08 - Transporte Parquet y retencion acotada de bundles del worker

Estado: IMPLEMENTADO Y PUBLICADO EN HA `0.2.233`; WORKER `1.0.0` CONSTRUIDO Y
VALIDADO LOCALMENTE.

Decision:

- Los CSV incrementales meteorologicos siguen siendo la fuente autoritativa de
  descarga y actualizacion. No se cambia ese pipeline.
- Los snapshots de reconstruccion enviados por HA al worker prefieren el
  artefacto derivado `weather_daily.parquet`. Solo incluyen los cuatro CSV como
  fallback cuando el Parquet aun no existe.
- El protocolo del worker continua siendo dirigido por manifest y no cambia su
  esquema. La release HA y la imagen worker mantienen versiones independientes;
  HA `0.2.232` convivio con worker `0.2.228`.
- La imagen worker `0.2.228` contiene el lector Parquet en el codigo, pero no el
  motor `pyarrow`. La siguiente imagen worker debe instalar `pyarrow==25.0.0`.
  Es una dependencia de runtime, no una modificacion del protocolo.
- El registro persistente del job es el historial. El bundle privado de entrada
  se elimina tras una prueba de transporte terminal, un fallo/cancelacion o una
  promocion correcta. Se conserva mientras un candidato completo siga pendiente
  de promocion o descarte.
- Antes de encolar cualquier trabajo externo, el coordinador reconcilia bundles
  terminales, resultados ya promocionados, staging abandonado y bundles
  huerfanos antiguos. No depende del reinicio del add-on. Si encuentra restos,
  limpiezas remotas pendientes o errores, lo añade al mensaje visible del
  lanzamiento; la reparacion nunca es silenciosa.
- El historial conserva los 50 jobs mas recientes. Descartar o limpiar cambia
  su estado persistente, pero no elimina la fila. La UI carga los 50 dentro de
  una tabla con cabecera fija y altura aproximada de 10 filas.
- Tras recibir el acuse `finish` de HA, el worker elimina su directorio privado
  del job y confirma esa limpieza en el heartbeat siguiente. HA puede volver a
  solicitar la limpieza de jobs terminales antiguos sin tocar la cache GIS/DEM.
- Un resultado privado promocionado en HA se elimina despues de persistir el
  resultado de promocion; solo se aceptan borrados con receipt coincidente. Los
  candidatos pendientes y los dos backups de rollback se conservan.
- Las versiones son independientes. La siguiente imagen worker inicia la serie
  propia `1.0.0`, fijada como valor predeterminado de su Dockerfile; HA no debe
  inferir compatibilidad por similitud numerica. El
  heartbeat anuncia `weather_parquet_v1` y `terminal_job_cleanup_v1`; un worker
  sin la primera capacidad recibe automaticamente el snapshot CSV compatible.

Motivo:

- En HA los cuatro CSV copiados por cada reconstruccion ocupaban aproximadamente
  113--116 MB, frente a unos 12 MB del Parquet ya generado por el runner. Ademas,
  conservar una copia por job habia acumulado unos 2,8 GB sin aportar historial
  adicional al JSON de la cola.

Consecuencias:

- El transporte habitual baja alrededor de un 89 % sin migrar el almacenamiento
  autoritativo ni el proceso incremental.
- La compatibilidad CSV queda disponible para instalaciones y workers antiguos.
- La limpieza posterior a fallos se recupera en el siguiente lanzamiento a un
  worker y queda anunciada al usuario.

Validacion local:

- `./scripts/smoke-test.sh`: OK, 511 tests unitarios mas validadores de sintaxis,
  empaquetado HA, GeoJSON, historicos y backups.
- Worker M1 `rainmapper-worker:1.0.0` construido y arrancado healthy; anuncia
  `weather_parquet_v1` y `terminal_job_cleanup_v1`. Se retiraron sus tags locales
  legados `local` y `0.2.228-arm64` sin tocar el volumen persistente GIS/DEM.
- HA `0.2.233` publicada para `linux/amd64` y `linux/arm64` con digest
  `sha256:8289ee5bc28983f238a0b7fcc0718f6ad8d40492629699b52157cb3d9e9013c9`;
  pendiente de instalación y validación en la RPi4.
# 2026-08-09 - Predictor remoto con selección informada y diagnóstico en HA

- `MushroomMLPredictor` permanece como motor único en `rainmapper_core`.
- Se añade una fachada sin HTML compartida por HA y worker; no se duplica la
  inferencia en la aplicación ni se ejecuta Python en el navegador.
- HA es la autoridad de selección, progreso, resultados y caja negra. El worker
  solo sincroniza un runtime inmutable, calcula y devuelve telemetría.
- La entrada al Predictor presenta Auto/Manual. Auto recomienda el ejecutor
  compatible y libre con menor tiempo típico comparable; también se muestran
  última/típica fría y caliente y número de muestras.
- La comunicación continúa siendo saliente y autenticada desde el worker. El
  navegador no conoce credenciales ni endpoints privados del worker.
- Las versiones de HA y worker son independientes; la compatibilidad se negocia
  por capacidad y contratos (`predictor_v1`, features y formato de modelo).
- Diseño completo: `docs/mushrooms/mushroom-remote-predictor-design-es.md`.
- Implementación inicial: contratos 1.0, runtime SHA-256 incremental, capacidad
  `predictor_v1`, trabajo interactivo, selección Auto/Manual, progreso y
  estadísticas autoritativas en HA. Publicada en HA `0.2.234` sin alinear las
  versiones independientes de HA y worker.
- Prueba local real: M1 frío 2,5944 s con 15.808.259 bytes sincronizados; segunda
  ejecución 0,2505 s, caché reutilizada y cero bytes transferidos. HA conservó y
  renderizó ambos resultados.
- La entrada del panel se resuelve en un modal que conserva el enlace directo
  como fallback, transforma la selección en progreso y navega al Predictor solo
  cuando la respuesta está lista. El refresco periódico del panel no destruye el
  modal ni el trabajo en curso.
- La elección del ejecutor forma parte de la sesión de navegación del Predictor:
  pestañas y formularios la conservan, y sus esperas también usan el modal. Solo
  se vuelve a elegir por petición expresa o cuando el ejecutor deja de estar
  disponible; en ese caso HA refresca los candidatos antes de mostrarlos.
- `worker_predictor_v1` es un trabajo interactivo y se etiqueta como tal en el
  historial de workers. No representa una reconstrucción ni una promoción del
  modelo, aunque use la misma infraestructura de cola y transporte.
- La futura publicación del Predictor adopta una política server-side de dos
  capacidades: selección manual de ejecutor y permiso para ejecutar en HA. Las
  dos están fijadas ahora a `True` mediante constantes internas porque el panel
  privado de HA no proporciona una identidad Rainmapper; no son opciones del
  add-on y todavía no existe una regla activa por rol. Todo el flujo consume
  `PredictorExecutionPolicy`, por lo que una integración autenticada futura solo
  tendrá que obtener esos dos valores del rol o del usuario. El objetivo previsto
  para usuarios no administrativos es Auto + worker-only, sin fallback silencioso
  a la RPi: si no hay worker compatible y libre, el Predictor se declarará
  temporalmente no disponible.
- Evolución aprobada para una fase posterior: ofrecer el Predictor como feature
  autorizable desde MapLibre, manteniendo HA como único gateway y a los workers
  sin exposición entrante. Ver límites de permisos, privacidad, capacidad y
  caché en el documento de diseño.
- HA `0.2.234` publicada para `linux/amd64` y `linux/arm64`, tag de versión y
  `latest` con digest
  `sha256:431338d23b568ffb3671768766075aae52e2326b6d90a64ecf0aafc10af71199`.
- Validación HA real: ejecución correcta tanto en HA como en M1, con 40,2 s
  habituales para HA (1 muestra) y 3,6 s para M1 (2 muestras); Auto recomienda
  M1 y mantiene HA como alternativa manual.
- Se difiere expresamente cualquier cambio de topología de red. En una fase
  posterior se diseñará una URL de coordinador anunciada y agnóstica de LAN,
  VPN o proxy, entregada durante el emparejamiento y separada del perfil de lab.
  Hasta entonces el puerto privado `8100` es estable: cambiar su publicación
  requiere reconfigurar los workers existentes.
- La duración comparable se denomina **Operational duration** y conserva
  `wall_seconds`; no incluye las muestras posteriores. El Gantt separa esa cifra
  de **Diagnostic window (includes recovery samples)**. Los segundos se
  presentan como `m:ss` a partir de un minuto, conservando décimas donde el dato
  las tiene, sin migrar ni redondear los JSONL autoritativos.
- Recent history mantiene 20 ejecuciones pero limita el viewport a 10 filas con
  cabecera fija y scroll. Version averages usa la jerarquía Type → carga
  comparable → versiones, porque la comparación primaria debe ser entre la
  misma operación/carga en distintas releases; `Runner · all` se abre por
  defecto y el estado de los acordeones sobrevive al refresco del panel.
- Esta presentación se publica en HA `0.2.235`. Los tags `0.2.235` y `latest`
  comparten el digest multi-arquitectura
  `sha256:1489ab946820d780d8c810c21d02e051427a3cb2cd7e6835574bb71f824598ff`,
  verificado con manifests `linux/amd64` y `linux/arm64`. Queda pendiente su
  instalación y validación visual en la RPi4.
- Validación real posterior: el job remoto de `0.2.235` guardó correctamente
  `cold: true`, runtime sincronizado, 12.630.650 bytes y 5,8632 s de backend,
  pero el resumen diagnóstico omitió esos campos y lo agrupó como `warm` por
  defecto. La corrección HA propaga al cierre del monitor el estado autoritativo
  del worker, incluso si el monitor se reconstruye; el contrato y la imagen
  worker `1.0.0` ya eran suficientes y no se versionan.
- HA `0.2.236` publica la corrección con 518 tests. Los tags `0.2.236` y
  `latest` comparten el digest multi-arquitectura
  `sha256:1f02a833721b793e366b6818db020a9a9d1dbcca174465c00f7d2b09c1e96602`,
  verificado para `linux/amd64` y `linux/arm64`; queda pendiente comprobar en HA
  real una apertura remota fría seguida de otra caliente.

# 2026-08-09 - Sesión de ejecutor y caché de consultas del Predictor

- La validación de HA `0.2.237` demuestra que los enlaces sí conservaron el
  ejecutor M1 y que el worker reutilizó el runtime sin transferir archivos. La
  aparente selección de HA era visual: el estilo global de `form` anulaba el
  atributo HTML `hidden` y superponía una lista recalculada al progreso real.
- Selección y progreso pasan a ser estados excluyentes del modal. La navegación
  interna ejecuta directamente con el ejecutor fijado; solo «Cambiar ejecutor»
  o la indisponibilidad real vuelven a mostrar opciones.
- Reutilizar el runtime no equivale a reutilizar una respuesta. Se incorporan
  cachés LRU ligadas al fingerprint: 512 resultados área/fecha por especie y 32
  respuestas completas por servicio. La caja negra distingue ahora
  `runtime_cache_status` de `worker_response_cache_status`.
- Rankings, matriz semanal e historial agrupan sus filas y aplican cada modelo
  sklearn una vez por lote. No cambian features, probabilidades ni contrato;
  únicamente eliminan inferencias unitarias repetidas.
- Medición directa con los datos locales actuales del M1: ranking de 8 áreas,
  2,7817 s inicial y 0,0002 s repetido; matriz de 56 área/día, 2,6998 s inicial y
  0,0012 s repetida. Estos tiempos son backend puro y todavía deberán validarse
  extremo a extremo con la siguiente imagen worker y release HA.
- Worker `1.0.1` construido y validado healthy en el M1 con capacidad
  `predictor_v1`, caché GIS/DEM válida y coordinador de producción conservado.
  La imagen arm64 tiene ID
  `sha256:cab9d6b76d537f5104b57d1aebce63f8c01df624406b05ea0906cd7207d15103`;
  el paquete M5 exportado tiene SHA-256
  `d7038586920e8e4616588195abe8a837b016c24defe63bcff7479fc80008a35d`.
- HA `0.2.238` publicada para `linux/amd64` y `linux/arm64`. Los tags de
  versión y `latest` comparten el digest
  `sha256:90f87d105f08b0061c480dd8168126663cb947d4128771c70179b1379b7e5e0d`.
  El smoke previo pasó 530 tests y validadores; queda pendiente la validación
  funcional de ambas imágenes en HA real y M5.

# 2026-08-09 - [VIGENTE] El progreso del Predictor es presentación, no protocolo

- Una reproducción dentro del worker calculó la matriz semanal de 56 filas en
  2,617 s y la repetición cacheada en 0,001 s. Los jobs reales empleaban entre
  117 y 134 s aun reutilizando runtime y sin transportar archivos.
- [REEMPLAZADA] La implementación granular anterior hacía dos llamadas
  síncronas a HA por callback
  (cancelación y progreso), con un callback por área/día. El M1 no era más lento
  que la RPi4; estaba esperando al coordinador.
- Los jobs interactivos dejan de publicar progreso granular. Conservan inicio y
  final duraderos; la espera visual y su ETA se calculan exclusivamente en el
  navegador y no afirman representar porcentaje real del backend.
- La observabilidad autoritativa permanece en el resultado final y en la caja
  negra de HA. Cualquier futura traza detallada de fases se agregará en memoria
  en el worker y se enviará una sola vez al completar.
- El cambio de runtime se identifica como worker `1.0.2`; HA `0.2.239` está
  publicada con el nuevo modal y pendiente de validación conjunta en la RPi4.

# 2026-08-09 - [VIGENTE] El Predictor público será worker-only

- El panel privado de HA conserva por ahora selección manual y ejecución en HA;
  ambas capacidades de política son constantes internas `True`, no opciones del
  add-on ni permisos de usuario.
- Una futura integración autenticada en MapLibre asignará Auto a los usuarios
  normales y ejecutará exclusivamente en workers `predictor_v1` disponibles.
- No habrá fallback silencioso a HA/RPi4 cuando falte capacidad externa. Se
  mostrará indisponibilidad o se usará una cola expresamente acotada.
- El navegador seguirá hablando con el gateway de HA y nunca con un worker
  directamente. HA conserva autorización, jobs, resultados y Diagnostics.
- La exposición multiusuario requiere antes límites de concurrencia, rate
  limiting y caché compartida de respuestas. El objetivo no es únicamente
  mejorar latencia, sino proteger la RPi4 al escalar.

# 2026-08-09 - [DUDA] Fuente futura de permisos del Predictor

- Queda deliberadamente sin decidir si la selección manual y el permiso de usar
  HA se derivarán del rol Admin hardcoded, de campos por usuario o de perfiles.
- No existe hoy un mantenimiento de tipos de perfil que justifique añadir esa
  complejidad, y el panel privado por Ingress no aporta identidad Rainmapper.
- Hasta abordar la UI pública, no convertir estas políticas en opciones del
  add-on ni abrir un mantenimiento nuevo.

# 2026-08-09 - [VIGENTE] Telemetría acotada y promoción GIS con caché segura

- Reconstrucción y entrenamiento externos conservan solo el evento de progreso
  más reciente y publican control/progreso como máximo cada 2 s. Antes del
  cierre fuerzan la última comprobación de cancelación y el progreso pendiente.
- La promoción sigue verificando inputs autoritativos, pero reutiliza hashes GIS
  ligados a tamaño, mtime, ctime, dispositivo e inode. Si cambia cualquiera de
  esos campos, recalcula el SHA-256 completo del archivo afectado.
- Así se evita releer habitualmente los 5,87 GiB GIS durante la promoción sin
  aceptar como válida una caché cuya identidad de sistema haya cambiado.
- Worker M1 `1.0.3` construido y validado healthy/idle con identidad y cachés
  persistentes conservadas. HA `0.2.241` publicada para `linux/amd64` y
  `linux/arm64`; `0.2.241` y `latest` comparten el digest
  `sha256:cb33dc2854f51a2a42eb10de93deeabbf12711c9da6282bbe8c9971f7af1f3d5`.
- Smoke completo: 538 tests y validadores correctos.

# 2026-08-10 - [VIGENTE] El target V0 mide una salida minimamente interesante

- `prediction_target` no significa presencia biologica ni hallazgo de cualquier
  carpoforo. Clasifica si la florada observada alcanza una utilidad minima para
  recomendar una salida de recoleccion.
- La frontera autoritativa del catalogo es `scarce=1`, `very_scarce=0` y
  `absent=0`. Un hallazgo testimonial de uno o dos ejemplares puede conservar
  `analysis_result=present` y ser, al mismo tiempo, operacionalmente
  `unfavorable`.
- El entrenador conserva el holdout cronologico solo cuando ambos tramos tienen
  las dos clases, evalua con CV estratificada sobre todos los episodios y
  reajusta los modelos productivos con todos los episodios elegibles.
- El Predictor aplica la fenologia autoritativa de cada especie antes de cargar
  modelo o meteorologia y excluye del recomendador las fechas fuera de temporada.
- HA `0.2.242` y worker `1.0.4` incorporan esta politica. M1 queda healthy/idle
  con identidad y caches persistentes conservadas; el paquete arm64 privado del
  M5 queda preparado en el Escritorio.
- `0.2.242` y `latest` comparten el digest GHCR
  `sha256:3abd516d7aeac7bd4f8bfeacc2d96be2823f339a6c5d31cdc62caaf64ebc562b`
  y contienen manifests `linux/amd64` y `linux/arm64` verificados.
- Smoke completo: 543 tests y validadores correctos.

# 2026-08-10 - [VIGENTE] El siguiente hito es endurecer ML con el dataset actual

- La reconstrucción y el reentrenamiento reales de HA `0.2.242` han terminado.
  El siguiente trabajo no es ampliar el dataset ni Diagnostics: es pulir los
  modelos actuales y comparar alternativas más gestionables y explicables.
- No hay por ahora más observaciones de salidas ni más cobertura meteorológica.
  El benchmark debe trabajar con el snapshot actual sin fabricar negativos ni
  esperar a que crezca la muestra.
- El caso centinela Aereus/Coll de la Batalla/2026-08-14 produjo 71% mediante
  media no ponderada de LR 98% y RF 44%. El Parquet estaba completo hasta la
  fecha de emisión; cuatro días posteriores aún desconocidos hicieron caer
  artificialmente a cero `heat_stress_days` y `dry_spell_days`.
- La evaluación temporal de Aereus fue peor que azar: ROC-AUC `0,3818` para LR,
  `0,4545` para RF y accuracy `0,1875` para el ensemble. Esos modelos no deben
  conservar igual peso ni presentarse como probabilidades calibradas.
- Se priorizan tratamiento explícito de gaps, abstención, reducción a pocas
  variables, validación temporal reproducible y comparación con baselines. Se
  evaluarán LR reducida, árboles restringidos y un enfoque híbrido de
  elegibilidad ecológica más score estadístico antes de modelos más complejos.
- Diagnóstico y plan vinculante:
  `docs/mushrooms/mushroom-ml-model-hardening-plan-es.md`.

# 2026-08-10 - [VIGENTE] Los modelos nuevos se compararán sobre un benchmark temporal congelado

- La pregunta común es `P(florada en T | meteorología observada hasta T-h)`.
  No se utilizan predicciones meteorológicas ni se convierten días futuros en
  ceros observados.
- El artefacto unido conserva las series meteorológicas diarias en JSON, pero
  estas siguen fuera del CSV y del estimador operativo v0.
- `mushroom_ml_experiments.py` materializa muestras con fecha objetivo, fecha
  de corte y horizonte 0..6; todos los horizontes de un episodio y todas las
  áreas de una misma fecha/especie permanecen en una única partición temporal.
- `lag_event_v1` es la primera hipótesis de variables compactas: bandas de
  lluvia disjuntas, edad de eventos conocidos, condiciones posteriores y
  rachas observadas con censura explícita. No se promociona automáticamente.
- Cualquier comparación futura debe fijar hash del benchmark, feature set,
  estimador, hiperparámetros, semilla, imputación, calibración y métricas. El
  contrato completo está en
  `docs/mushrooms/mushroom-ml-experiment-contract-es.md`.

# 2026-08-10 - [VIGENTE] Fixed-gap y lag-event convivirán como modelos shadow

- `fixed_gap_7d_v1` oculta siempre `T-6..T` y calcula todas sus variables con
  corte `T-7`; `lag_event_v1` usa el corte de emisión y horizontes 0..6.
- Ambos usan las mismas familias LR reducida y RF restringido. Sus bundles se
  generan en el job de entrenamiento, se promocionan junto al modelo operativo
  y se incluyen en el runtime remoto, pero nunca sustituyen automáticamente
  `mushroom_ml_v0`.
- «Consultar fecha» ofrece una comparación opt-in con corte, LR, RF y resultado
  por contrato. Los scores shadow no son probabilidades calibradas y no cambian
  la recomendación oficial.
- La plausibilidad de casos concretos sirve para falsar modelos, no para
  validarlos. La decisión futura exigirá métricas temporales, casos centinela y
  predicciones prospectivas contrastadas sobre el terreno.

# 2026-08-10 - [VIGENTE] La lluvia tolera huecos y la estación debe ser elegible

- El artefacto experimental conserva 120 días y busca eventos hasta 90; una
  edad no encontrada vale 90 («90 o más»), nunca `null`.
- Lluvia ausente o explícitamente descartada aporta `0 mm` efectivos, pero se
  conservan días observados, ausentes y suprimidos. Temperatura y humedad se
  agregan solo sobre valores disponibles y mantienen cobertura propia.
- `lag_event_v1` corta en ayer o en el último día completo anterior y usa
  horizontes 1..7.
- Desde el centroide del área se prueban estaciones por cercanía hasta 15 km.
  La primera que alcance 19/21 y 81/90 de lluvia y 19/21 de temperatura y
  humedad es elegible; si ninguna cumple, el Predictor se abstiene.
- El contrato no pertenece solo al entrenamiento: el Predictor usa los mismos
  constructores versionados, tratamiento de lluvia, corte efectivo y selector
  de estación. La salida shadow conserva variables, coberturas y estación para
  poder auditar esa paridad.
- Un shadow puede ajustarse con el dataset completo cuando éste contiene las
  dos clases aunque su partición cronológica train/test no las contenga. En ese
  caso queda marcado sin validación temporal; la evaluación estratificada puede
  seguir disponible, pero una promoción deberá considerar expresamente esa
  limitación. Nunca se divide una misma fecha para fabricar clases a ambos lados.

# 2026-08-10 - [VIGENTE] La evaluación shadow principal es estratificada y la temporal es diagnóstica

- El 70/30 principal aproxima por separado la proporción de favorables y
  desfavorables, con semilla fija `42` y agrupación indivisible por especie y
  fecha objetivo.
- El 70/30 cronológico se conserva como diagnóstico secundario de deriva. Si
  train o test tienen una sola clase, queda marcado no disponible y no se
  fuerza un corte que divida episodios de una misma fecha.
- Los bundles de consulta se reajustan con todos los episodios después de la
  evaluación. Promoción y calibración deben considerar tanto el resultado
  estratificado como la disponibilidad del diagnóstico temporal.
- Esta decisión reemplaza la evaluación shadow exclusivamente cronológica; no
  cambia el corte meteorológico de `fixed_gap_7d_v1` ni `lag_event_v1`.

# 2026-08-10 - [REEMPLAZADA] Fixed-gap y lag-event sustituyen al v0 en la decisión visible

- `mushroom_ml_v0` no es válido como predictor futuro porque sus ventanas
  terminan en la fecha objetivo. Se conserva como baseline interno durante la
  transición, pero deja de decidir tarjetas, rankings, semana, Historial y
  factores meteorológicos visibles.
- `fixed_gap_7d_v1` y `lag_event_v1` conviven como pareja operativa. Sus LR, RF
  y medias no ponderadas permanecen auditables y no se presentan como
  probabilidades calibradas.
- Cada bundle incorpora métricas fuera de muestra. Por especie y contrato solo
  aporta referencia el estimador con menor Brier entre los que superan la
  prevalencia; si ninguno la supera, el Predictor se abstiene.
- Una diferencia LR/RF de al menos 20 puntos fuerza consenso bajo. El dictamen
  combina ese estado estadístico con cobertura, estación, temporada, evento de
  lluvia y retraso de fructificación mediante reglas deterministas y
  versionadas, nunca mediante texto libre generado.
- Un score estadístico no puede producir «favorable» si el perfil de la especie
  define una ventana de fructificación y no existe lluvia significativa en 90
  días o el evento queda más allá de su máximo. Esta barrera ecológica es común
  a todas las especies y deja los scores brutos visibles solo para auditoría.
- Para cada corte se prefiere la estación elegible más cercana que tenga ese día
  completo. Una estación globalmente válida pero retrasada se salta en favor de
  la siguiente elegible dentro de 15 km; solo se retrocede el corte si ninguna
  candidata dispone del día requerido.
- «Consultar fecha» conserva el detalle técnico de ambos modelos, elimina las
  barras meteorológicas del v0 y muestra dictamen resumido arriba y explicación
  debajo. Las vistas compactas usan el mismo contrato y enlazan al detalle.
- La implementación se valida primero en local. La publicación posterior exige
  actualizar juntos HA y workers porque ambos ejecutan el contrato, sin
  cambiar red, Tailscale ni la autoridad de HA.

# 2026-08-10 - [VIGENTE] El Predictor conserva señales no validadas y audita el dominio

- La prevalencia es un control de calibración sobre salidas seleccionadas por
  el observador, no la frecuencia real de floradas entre todos los días-área.
  No silencia por completo una señal útil para el barrido sistemático.
- Si ningún estimador mejora el Brier de prevalencia, el Predictor distingue
  señal favorable no validada, desfavorable no validada o no interpretable.
  Su rango bruto queda visible únicamente en la auditoría técnica: no participa
  en rankings ni se presenta como recomendación o probabilidad calibrada.
- Los bundles `1.1` conservan soporte de variables y predicciones holdout. Una
  LR que recibe una variable fuera del rango y a seis o más desviaciones
  estándar queda excluida; un conflicto validado de 50 puntos o más fuerza
  abstención.
- Para episodios conocidos del 30% test, Predictor e Historial muestran los
  scores del modelo que no vio el episodio. Para episodios train muestran el
  ajuste final y advierten que no es una comprobación histórica independiente.
- Los días no visitados y las especies no buscadas siguen siendo desconocidos,
  nunca negativas sintéticas. El éxito futuro se medirá también por ranking,
  recuperación de floradas, precisión top-k y recomendaciones prospectivas.

# 2026-08-10 - [VIGENTE] El laboratorio compara seis estimadores sin promoverlos por votación

- LR y RF mantienen provisionalmente la autoridad del dictamen para no cambiar
  el contrato operativo mientras se analiza el nuevo laboratorio.
- ET, HGB, KNN por distancia y SVM RBF calibrada se entrenan como modelos sombra
  sobre las mismas muestras y particiones. Sus scores, Brier y ROC-AUC aparecen
  en el detalle técnico, identificados con `*`, pero no votan ni alteran el
  rango de referencia.
- La SVM exige al menos dos ejemplos de cada clase en la partición train para
  poder calibrarse en dos folds. Si no se cumple, se omite para ese contrato y
  especie y se muestra el motivo; no se cambian particiones ni se sintetizan
  observaciones. Actualmente ocurre solo en Marçot/`fixed_gap_7d_v1`.
- Ningún candidato se promociona porque gane una métrica aislada. Se comparan
  estabilidad entre contratos y horizontes, Brier frente a prevalencia,
  capacidad de recuperar episodios favorables y falsos avisos prospectivos.

# 2026-08-10 - [REEMPLAZADA] El dictamen separa ecología, estadística y acción

- La compatibilidad ecológica, el soporte estadístico y el dictamen práctico
  son ejes diferentes del payload de interpretación y de la UI. «Confianza» se
  sustituye por evidencia ecológica y soporte estadístico para evitar que un
  veto fiable parezca consenso entre modelos.
- Una barrera ecológica incompatible decide «poco probable» aunque la capa
  estadística se abstenga. En ese caso los scores descartados no aparecen en
  la cabecera; permanecen auditables en la tabla técnica.
- Solo se muestra rango validado cuando al menos un estimador operativo mejora
  prevalencia y está dentro de dominio. Una sola familia validada produce
  soporte limitado; no se calcula consenso aunque aparezca en ambos contratos.
- La explicación textual rica se conserva y se divide conceptualmente en
  meteorología/ecología y estadística: evento, momento, estación, dominio,
  prevalencia, desacuerdo y condición histórica siguen siendo visibles.
- Las mismas reglas alimentan fecha, semana, especie, recomendador e Historial.
  Los modelos sombra nunca votan por acumulación ni superan un veto ecológico.
- La mejor sombra por Brier de cada contrato sí se resume como señal
  experimental favorable, desfavorable, incierta o contradictoria. Se muestran
  estimadores, rango y cautela fuera de dominio, pero esa señal no cambia el
  dictamen ni el orden de las vistas compactas hasta una promoción explícita.
- Si la ecología es compatible y la capa operativa se abstiene, el título es
  «Incierto — condiciones compatibles»; la dirección bruta de LR/RF y la señal
  experimental quedan diferenciadas en la explicación y auditoría.
# [VIGENTE] El posible LLM del worker será solo un narrador local opcional

- El Predictor determinista conserva toda la autoridad sobre compatibilidad
  ecológica, soporte estadístico, señales experimentales y dictamen.
- Un futuro worker podrá anunciar `predictor_narrative_v1` para redactar el
  resultado estructurado con un LLM pequeño y local, pero no podrá alterar el
  dictamen, seleccionar modelos, anular vetos ni inventar valores.
- La capacidad será independiente de la imagen base y siempre tendrá fallback
  al texto determinista; no se autoriza todavía instalar ni descargar modelos.
- Contrato y despliegue gradual:
  `docs/mushrooms/mushroom-worker-local-llm-narrator-design-es.md`.

# 2026-08-11 - [VIGENTE] Retención intradía meteorológica y escritura atómica

- `Aemet_hourly_incremental.csv` y
  `Meteoclimatic_observations_incremental.csv` conservan en producción
  siete fechas locales cerradas más la fecha actual. Se retienen fechas de
  calendario completas, no una ventana móvil de 168 horas.
- El corte ocurre después de fusionar/deduplicar y antes de reconstruir el
  diario. Una estación, fecha o variable ausente no crea filas ni lluvia cero.
- Los incrementales diarios preservan todas las claves anteriores: solo se
  actualizan las fechas realmente reconstruidas.
- Los CSV meteorológicos críticos se escriben mediante temporal en el mismo
  directorio y sustitución atómica. Un fallo de serialización conserva el
  destino anterior.
- La política fue validada primero en el M1 y después desplegada y comprobada
  mediante runners ordinarios e idempotencia en HA/RPi4.

## 2026-08-11 - [REEMPLAZADA] Separar cola viva e histórico monolítico

- Los cuatro CSV diarios no deben seguir siendo simultáneamente área de trabajo
  e histórico canónico. Tras el backfill superarían 5 millones de filas y unos
  872 MiB, mientras el Parquet equivalente ocupa unos 82 MiB.
- La propuesta recomendada conserva 180 fechas locales en los CSV vivos como
  colas de ingestión/recuperación y convierte el `weather_daily.parquet`
  monolítico actual en histórico canónico con upsert atómico.
- Predictor, reconstrucción y workers ya consumen ese Parquet; entrenamiento
  consume los artefactos reconstruidos. Tomap es la excepción actual: debe
  cambiar de los CSV a una lectura Parquet filtrada a 90 días.
- El runner `all` ya ejecuta `update` antes de `maps`. Antes del cambio se debe
  completar el schema de viento y bloquear publicación si la actualización no
  confirma un Parquet válido/fresco.
- Particionar por fuente/año queda como alternativa solo si el monolítico no
  cumple el presupuesto medido de RAM/tiempo.
- No se autoriza todavía compactar los CSV diarios. Antes deben migrarse y
  validarse claves/valores, frescura, cruces de año, MapLibre, features,
  rebuild, entrenamiento, snapshots de workers, backup y rollback.
- Diseño detallado y puerta de aceptación:
  `docs/weather-storage-retention-plan-es.md`.

## 2026-08-12 - [VIGENTE] Histórico meteorológico transaccional fuente/año

- Se mantiene la separación entre cuatro CSV vivos de 180 fechas y el
  histórico canónico, pero se descarta el upsert monolítico para la RPi4 de
  4 GiB. La prueba conservó los datos, pero su pico de memoria no deja margen
  operativo seguro a Home Assistant, Docker y los demás servicios.
- El histórico se organiza en particiones inmutables `source/year` y se publica
  como una generación completa mediante manifiesto y `CURRENT.json` atómico.
  Los lectores nunca hacen glob ni observan una mezcla de generaciones.
- El bootstrap parte de los cuatro CSV completos de un mismo rebase validado.
  Para el corte actual son los de `rebase-trials/20260811T114432Z/candidate/`,
  con 5.025.368 filas. Mezclar los `candidate/` originales con `current/`
  perdería 301 filas del rebase. Los cuatro legacy tienen 27 columnas y se
  normalizan al schema canónico de 28 con `source`.
  El Parquet candidato antiguo solo tiene 14 y no puede recuperar
  metadata/viento.
- La ruta normal archiva únicamente el lote fresco/corregido, previamente
  persistido como pending idempotente. Cada partición se fusiona como flujos
  ordenados, sin cargar el año completo en pandas. La cola de 180 fechas se
  reaplica solo en reparación explícita.
- Catálogo temporal, Predictor, reconstrucción, Tomap, snapshots y workers
  deben migrar al manifiesto; cachés se invalidan por `generation_id`.
- Revisión Sol-High: el archivador corre aislado después de `update-sources`.
  Objetivo: menos de 64 MiB RSS adicionales y 192 MiB absolutos; hard gate:
  menos de 128/256 MiB. Cada proceso normal del pipeline tiene objetivo menor
  de 256 MiB absolutos y hard gate menor de 384 MiB. Si una partición anual no
  cumple, se subdivide esa fuente/año por bloques deterministas de estación.
- No se autoriza compactar CSV reales ni promover el dataset. Especificación:
  `docs/weather-history-partitioned-implementation-spec-es.md`.
- El cutover deberá reconciliar una copia fresca y estable de los CSV de HA
  durante una ventana de mantenimiento autorizada. La generación del lab no se
  promueve directamente mientras el scheduled runner siga avanzando. Los jobs
  largos fijan su generación mediante leases y el GC empieza en modo audit-only.
- Estado local 2026-08-12: fases A–C implementadas con contrato ligero sin
  pandas, pending por sort externo, merge por cursores/slices, catálogo,
  receipts, commit, recuperación y reparación post-restore explícita. Benchmark
  Mac `aemet/2024`, row group 8.192: 3,167 s, +48.398.336 bytes RSS y
  2.006.676 bytes de salida. El gate arm64/RPi4 continúa siendo obligatorio.
  La captura por fuente, archivador aislado,
  pre/post-drain, `run.lock` y compactación streaming de los CSV vivos están
  integrados detrás de un feature flag desactivado por defecto; falta la
  validación arm64 antes de considerarlos publicables. Tomap, Predictor,
  catálogo, reconstrucción acotada y snapshots `0.2` consumen ya la generación
  por manifiesto en modo particionado. Una simulación local disposable de las
  cuatro fuentes conservó las 227.406 filas vivas, modificó solo las cuatro
  particiones 2026, cerró todos los pending y alcanzó 175.013.888 bytes RSS
  absolutos. No se ejecutó el runner ni se tocó HA.
- El split y la compactación inicial de los CSV vivos se ejecutan en el M1. El
  cutover autorizado entregará a HA candidatos de 180 fechas ya ordenados y
  validados; la RPi4 no cargará con el procesamiento inicial de los históricos
  completos.
- Revisión operativa 2026-08-13: el cutover descrito ya se ejecutó. Histórico,
  CSV vivos y colas intradía están desplegados; consumidores, runner ordinario,
  idempotencia y recursos de la RPi4 fueron validados y los schedules están
  activos. Las frases anteriores en futuro se conservan como trazabilidad del
  diseño, no como trabajo pendiente.

# 2026-08-11 - [VIGENTE] Temperatura corregida a la altitud representativa del área

- Se crean los contratos `fixed_gap_7d_altitude_v2` y
  `lag_event_altitude_v2`; los v1 se conservan como referencia reproducible.
- Toda temperatura se transforma antes de construir variables mediante
  `T_area = T_station + (z_station - z_area) / 100 * 0,65 °C` tanto en
  entrenamiento como en inferencia. La lectura meteorológica cruda no se
  modifica.
- `z_station` procede del catálogo meteorológico. `z_area` es la media de las
  altitudes DEM medias materializadas de todas las microáreas que pertenecen al
  área. No se usa el DEM puntual del centroide ni se consulta el DEM en vivo.
- La altitud representativa se calcula desde el conjunto completo de
  microáreas, no desde las observadas en el episodio; así no varía con la
  cobertura de una salida concreta.
- El gradiente de 0,65 °C/100 m forma parte del contrato versionado y coincide
  con el valor actual de MapLibre. No es una variable aprendida ni una opción
  dinámica de la consulta.
- Si falta la altitud de estación o área, las variables térmicas corregidas son
  ausentes. Está prohibido usar en silencio la lectura cruda en un bundle v2.
- Se retiran de v2 `heat_stress_observed_at_cutoff` y su censura, basados en el
  umbral global hardcoded de 28 °C. Se añaden temperatura máxima media y
  temperatura media de siete días, continuas y corregidas. Cada modelo aprende
  el comportamiento térmico por especie sin umbrales manuales por especie.
- La respuesta técnica conserva altitud de estación, altitud representativa,
  offset y gradiente para auditar cada predicción.

## 2026-08-11 - [VIGENTE] La auditoría fuera de dominio muestra magnitud y soporte

- El detalle técnico del Predictor no reduce una extrapolación al identificador
  interno de la variable. Para toda variable fuera de dominio muestra nombre
  legible, valor consultado, mínimo y máximo observados durante el entrenamiento
  y distancia respecto a la media aprendida en desviaciones estándar.
- Las unidades dependen del contrato de la variable: días, milímetros, grados,
  porcentaje, metros o recuentos. Las variables futuras desconocidas conservan
  un fallback legible y muestran igualmente sus valores y rango.
- `heat_stress_observed_at_cutoff` mide una racha de días, no una temperatura.
  Su umbral de 28 °C no fue aprendido ni procede de una fuente biológica citada:
  se introdujo como hipótesis experimental en HA 0.2.215 y fue heredado por los
  contratos v1. No se presenta en la UI como si fuese soporte aprendido. Los
  contratos `*_altitude_v2` posteriores ya lo sustituyen por variables térmicas
  continuas corregidas por altitud; v1 permanece solo como referencia.
- Para cada variable se muestra también `Δ`, calculado contra el límite de
  entrenamiento rebasado: positivo por encima del máximo y negativo por debajo
  del mínimo. El tooltip distingue valor actual, rango de entrenamiento, delta
  físico y distancia estadística en `σ`.
- Se listan todas las variables fuera de dominio; las que superan el umbral
  severo quedan marcadas explícitamente. Solo estas últimas activan exclusiones
  de estimadores o cautela en la interpretación.
- Caso centinela: Pinícola/Guils, 2026-08-14. `lag_event_v1` observa 14 días
  consecutivos por encima de 28 °C frente a un rango de entrenamiento 0–12,
  equivalente a 6,484 desviaciones estándar respecto a su media aprendida.

## 2026-08-10 - Predictor por contratos e interpretación separada

Estado: PUBLICADO EN HA `0.2.243`; WORKER M1 `1.0.5` ACTUALIZADO; PENDIENTE DE
INSTALAR Y VALIDAR EN HA REAL.

Decisión:

- Retirar de la recomendación visible el contrato v0 que necesita
  meteorología hasta la fecha objetivo y usar `fixed_gap_7d_v1` y
  `lag_event_v1` con los mismos constructores durante entrenamiento e
  inferencia.
- Separar dictamen práctico, compatibilidad/evidencia ecológica y soporte
  estadístico operativo. Los scores brutos permanecen para auditoría, pero no
  se muestran como probabilidades calibradas ni pueden anular un veto.
- Mantener ET, HGB, KNN y SVM como shadows. Su mejor señal validada se muestra
  de forma genérica y explícitamente experimental, sin modificar dictamen ni
  ranking.
- Usar el contrato meteorológico documentado: 120 días conservados, búsqueda
  de eventos hasta 90, cobertura explícita, tolerancia a huecos aislados y
  salto a una estación suficientemente completa hasta 15 km.
- Publicación HA verificada con digest
  `sha256:39c64c072d57259544a9290d15e117e811c38411cf3044afa5bb2cfd0af107cf`
  para `0.2.243` y `latest`, ambos con `linux/amd64` y `linux/arm64`.
# 2026-08-13 - [VIGENTE] La identidad de una generación se calcula con su forma viva final

- En el flujo reconstrucción → entrenamiento → promoción, el features candidato
  se serializa antes de entrenar con las mismas rutas y metadata que tendrá al
  quedar vivo. Los modelos guardan el hash de ese contenido final exacto.
- Preparación y promoción comparten una única función canónica de rebase. No se
  permite que la promoción modifique después del entrenamiento ningún byte que
  forme parte de la identidad verificada por el Predictor.
- El Predictor conserva la validación estricta: ante una discrepancia de hash
  bloquea la consulta en lugar de mezclar artefactos y modelos. La corrección es
  regenerar y promover conjuntamente, no relajar el control.
- Los errores técnicos completos se conservan para diagnóstico, pero las rutas
  y hashes largos deben envolver dentro del modal de la UI.

# 2026-08-13 - [VIGENTE] Altitude V2 exige rebuild y training compatibles

- El soporte de los tipos de job no demuestra compatibilidad del contrato ML.
  Worker `1.0.7` podía reconstruir y entrenar, pero produjo features sin
  `weather_station_altitude_m` y bundles V1; HA `0.2.253` ya solicitaba V2.
- Altitude V2 se cierra solo cuando el mismo pipeline materializa altitud de
  estación, entrena `fixed_gap_7d_altitude_v2` y `lag_event_altitude_v2`, y el
  Predictor consume esos bundles contra el mismo hash de features.
- El resultado de training declara `shadow_feature_set_ids`. El coordinador
  debe rechazar cualquier promoción que no declare exactamente ambos contratos
  V2, aunque los hashes internos sean coherentes.
- La corrección requiere worker `1.0.8` y una reconstrucción completa; no se
  reparan ni renombran bundles V1 y no se mezclan modelos individuales.
- Las versiones HA, worker y contrato ML son independientes. Su genealogía
  permanente vive en `docs/mushrooms/mushroom-ml-contract-versions-es.md` y no
  se elimina al compactar el contexto activo.
- La barrera se publica en HA `0.2.254`; `0.2.254` y `latest` comparten
  `sha256:bcc72af6fe60bffd0a75246c5ca6726ef42a9a1852c7fa8fabdcef81b9b8b362`
  con manifests `linux/amd64` y `linux/arm64`.
- Validación de producción completada: HA `0.2.254` y worker `1.0.8`
  reconstruyeron, entrenaron y promovieron conjuntamente altitude V2. M1 es el
  ejecutor ordinario. La RPi4 ejecutó una semana completa en 97,608 s, sin OOM,
  con máximo aproximado de 577 MiB y 46,25 °C; por tanto HA queda VIGENTE como
  fallback administrativo lento, no como ruta automática preferida.

# 2026-08-13 - [REEMPLAZADA] Worker 1.0.7 no necesitaba actualización

- La conclusión se basaba en que `1.0.7` anunciaba y ejecutaba rebuild y
training. La prueba real demostró que no incluía el contrato altitude V2 de
extremo a extremo. Queda reemplazada por la decisión anterior.

# 2026-08-23 - [VIGENTE] Dos únicos flujos ML y evidencia de benchmark no instalable

- El mantenimiento rutinario de las versiones instaladas es un único flujo:
  rebuild completo, ML v0 y entrenamiento multiversión se verifican y
  autopromocionan conjuntamente. No existen reconstrucciones operativas
  parciales ni promociones manuales aisladas.
- Un benchmark científico sirve para comparar contratos y conservar evidencia.
  Tras verificarse pasa inmediatamente a `evidence_only`; la UI mantiene
  Historial, Ver informe y Borrar, pero no prepara, activa ni revierte versiones.
- Las antiguas rutas de candidato desde benchmark, activación manual y rollback
  por versión, junto con `ml_models/candidates` y `promotion-history`, son
  legacy. El reconciliador solo las elimina tras validar identidad y nunca en
  modo `dry-run`.
- Los únicos batches protegidos permanentemente son los referenciados por una
  `installed_generation_id`. La instalación conserva rollback transaccional
  mientras está en curso y un único backup del rebuild completo después.
- Los resultados pesados de ejecuciones operativas fallidas, canceladas o
  interrumpidas se conservan 24 horas para diagnóstico; después queda el
  resumen ligero del job.
- Esta decisión fue desplegada en HA `0.2.266`. El reconciliador real ejecutó
  `mode=apply removed=74 errors=0` tras autorización del usuario y la cadena
  completa posterior instaló las cinco versiones con 636/636 ajustes y cero
  fallos. Esto no autoriza nuevas limpiezas manuales, builds ni releases.

# 2026-08-23 - [VIGENTE] Auditar deuda de código como entrega separada

- Tras cerrar e instalar la política de retención se hará una auditoría completa
  del source para localizar rutas legacy, flags sin consumidor, adaptadores
  monoversión, duplicaciones y parches acumulados.
- La auditoría empezará por referencias y call paths y no mezclará eliminaciones
  amplias con el despliegue actual de almacenamiento.

# 2026-08-26 - [VIGENTE] El selector operativo procede del registro instalado

- Las versiones disponibles para reconstrucción no se codifican como una lista
  fija en la UI ni en la cadena de jobs. Se derivan del registro activo y pueden
  seleccionarse como cualquier subconjunto instalado de V2, V3, V4, V5w y V6w.
- La selección atraviesa sin alterarse rebuild, ML v0, entrenamiento
  multiversión y promoción. Esto permite reentrenar solo una versión cuando sea
  necesario sin desinstalar las demás.
- `preferred_version_id` permanece separado: determina las vistas operativas
  normales, pero no restringe una comparación multiversión explícita.
- La regla quedó publicada en HA `0.2.266`; el ensayo local y la ejecución real
  completa reconocieron las cinco versiones.

# 2026-08-26 - [VIGENTE] Retención ML activa en HA real mediante el reconciliador

- El usuario habilitó **Apply ML storage retention**. La primera evidencia real
  registró 74 eliminaciones y cero errores, y Predictor y entrenamiento
  continuaron funcionando después.
- La caché TAR regenerable permanece fuera de `/share`, bajo `/media`, para no
  incorporarse al backup de HA. Los datos persistentes solo se eliminan por el
  plan auditado y las reglas de identidad; no se complementa con borrados
  manuales.
- El valor por defecto del producto sigue siendo `false`. La opción real activa
  no debe cambiarse sin decisión nueva del usuario.

# 2026-08-26 - [VIGENTE] Presupuesto de diez minutos y optimización transversal antes que C

- `Reconstruir y reentrenar operativo` debe tardar como máximo diez minutos
  extremo a extremo en el M1 Pro dentro de Docker, conservando hashes,
  trazabilidad, cancelación, retry, rollback y promoción atómica.
- La ejecución real tardó unos 37 minutos, pero los fits observados ocuparon
  solo 2–3. Los cuellos confirmados son microllamadas y `fsync` por artefacto,
  reescritura de una cola de 5,39 MB en cada tick, validaciones/rehashes
  repetidos y preparación secuencial sin telemetría suficiente.
- El orden vinculante es: instrumentar; compactar cola y telemetría; agrupar la
  transferencia de forma segura y reanudable; sellar/reutilizar verificación;
  compartir preparación; y solo entonces paralelizar de forma acotada.
- C, Cython, Numba o Rust solo se evaluarán si un perfil posterior demuestra un
  núcleo Python puro dominante. No se compila por intuición ni se debilita el
  contrato de seguridad para alcanzar el presupuesto.
## 2026-08-28 - [VIGENTE][RELEASE] Hotfix HA 0.2.273 publicado y cadena local validada

- HA `0.2.273` corrige el `NameError` de la verificación de
  `operational_scope_id`; el worker permanece en `1.0.22` porque su artefacto no
  necesitó cambios.
- `0.2.273` y `latest` comparten el índice OCI
  `sha256:6d1f21df2006df46888f6099cb1f135386ab25ce3a9d11497459c02aad374af1`
  con manifests `linux/amd64` y `linux/arm64`.
- La cadena local definitiva ejecutó el mismo scope sellado en V0 y V2–V6:
  ocho especies, cinco versiones, once perfiles y 636/636 fits sin fallos. La
  promoción atómica instaló todas las generaciones del lote y un Predictor frío
  posterior terminó con HTTP 200.
- La instalación y el inicio de la cadena real corresponden al usuario. La
  equivalencia local/remoto no queda demostrada hasta comparar esa ejecución.

## 2026-08-28 - [VIGENTE] El handoff operativo reutiliza los inputs exactos de ML v0

- Un `OperationalTrainingScope` identifica el contenido canónico completo de
  features y `known-sites`, no solo sus filas o especies. Dos representaciones
  con metadatos de rutas distintos no son el mismo input sellado.
- La cadena HA→worker debe capturar los bytes exactos y comprobar los digests
  del bundle de ML v0 antes de su limpieza normal. V2–V6 incorpora esas copias
  al snapshot y valida que reproducen íntegramente el scope certificado.
- No se admite reconstruir el input desde el candidato original, leer de nuevo
  `known-sites` vivo ni relajar la comparación del scope. La decisión conserva
  retención, gates, retry, rollback y promoción atómica.
- La primera cadena real de HA `0.2.273` reveló el defecto al fallar V2–V6 con
  `Operational preparation inputs do not match the sealed scope`; no hubo
  promoción. La corrección se publicó en HA `0.2.274`; `0.2.274` y `latest`
  comparten el índice OCI
  `sha256:899d45f797952218ea865e40d3293247ab14d8d6f3e6e53ea7f807595f0fd001`
  con manifests `linux/amd64` y `linux/arm64`. El worker permanece en `1.0.22`.

## 2026-08-28 - [VIGENTE] Un resultado calculado espera al coordinador sin reentrenar

- Los fallos transitorios de telemetría de un job remoto no invalidan ni
  detienen su cálculo local. Los rechazos de contrato, integridad o autorización
  siguen siendo errores terminales.
- Una vez generado el resultado de reconstrucción, ML v0 o V2–V6, el worker lo
  conserva y reintenta la entrega sin plazo hasta recuperar comunicación con el
  coordinador o recibir una cancelación normal/forzada.
- El alcance se limita a telemetría y entrega final. No cambia claim, descarga
  de inputs, inicio, retención ni promoción; tampoco introduce una cola o un
  estado persistente nuevos.
- Motiva la decisión el fallo real de V2–V6 de HA `0.2.274` al 90 % con
  `<urlopen error timed out>` después de completar el trabajo costoso.
- Una segunda ejecución llegó también al 90 % y falló con `HTTP Error 409:
  Conflict`: una respuesta perdida permitió que HA conservara un fichero, pero
  el retry era rechazado solo porque la ruta ya existía. HA `0.2.275` acepta el
  mismo tamaño y SHA-256 como reentrega idempotente y rechaza contenido distinto.
- Worker `1.0.24` ejecuta control/progreso en un único intercambio de fondo,
  conserva el último estado coalescido y usa una cadencia normal de 10 s. El
  callback científico no espera la latencia del coordinador; cancelación y
  errores terminales se propagan en el siguiente punto de control.
- HA `0.2.275` y `latest` se publicaron con el índice OCI
  `sha256:64f0cbda06a3b0addcb507bf0efac494d98e14d725f73e50d37c6075840e1e6b`
  y manifests `linux/amd64` y `linux/arm64`. El worker no se publica: se
  reconstruyó localmente como `1.0.24`, conservando identidad, volumen y cachés.

## 2026-08-28 - [VIGENTE] Duración integral y progreso global no se infieren de fases

- La lista de trabajos debe mostrar por separado duración integral de la cadena,
  preparación en HA, espera/claim, ejecución remota, transferencia, verificación
  y duración de la fase actual. Cambiar de `created_at` a `started_at` no puede
  ocultar tiempo ya consumido.
- El progreso total debe ser monótono. Un porcentaje interno de una fase no se
  presenta como total: la validación real mostró una bajada visible de `81 %` a
  `20 %` al pasar de reutilización de inputs a construcción de V3.
- Control y progreso son observabilidad y no forman parte del coste científico.
  Deben conservar cancelación y el último estado útil sin bloquear el cálculo
  local durante el timeout de cada petición al coordinador.
- Hasta implementar y validar estas reglas, la columna de porcentaje no sirve
  para estimar avance o ETA y la duración de cada fila solo describe el intervalo
  que su ancla actual cubre, no el tiempo total desde la acción del usuario.

## 2026-08-31 - [REEMPLAZADA][RELEASE] HA 0.2.284 estabilizó coordinación, pero no completó el E2E

- HA `0.2.284` separó la materialización pesada del heartbeat y amplió a 15 s
  la presencia para un heartbeat de 5 s. La UI Workers volvió a responder con
  rapidez y el worker dejó de alternar normalmente entre espera y desconectado.
- El primer precálculo real reveló una incompatibilidad de fecha entre HA en
  Europe/Madrid y el worker UTC, además de control/progreso síncronos en el
  callback científico. La release queda reemplazada por `0.2.285`.

## 2026-08-31 - [REEMPLAZADA][RELEASE] La semana usa issue_date y la telemetría remota no bloquea cálculo

- La cobertura semanal se deriva exclusivamente del `issue_date` normalizado y
  sellado en la petición; nunca del calendario local del proceso que ejecuta.
- Control y progreso del precálculo remoto se coalescen en un intercambio de
  fondo con cadencia normal de 10 s. Se conserva cancelación y el último estado,
  pero la latencia del coordinador no bloquea cada callback científico.
- El progreso admite fracciones dentro de cada uno de los 143 grupos y los jobs
  remotos abren el mismo detalle persistido que los locales.
- HA `0.2.285` y `latest` comparten el índice OCI
  `sha256:aa4a1d39bffd501288b0ffb630d85bb8907818cdce3fc25bef3759c87c0c2333`
  con manifests `linux/amd64` y `linux/arm64`. El worker privado se reconstruyó
  como `1.0.32`, conservando identidad, volumen y cachés.

## 2026-08-31 - [VIGENTE][RELEASE] Todo cálculo sellado usa issue_date y un fallo de revisión es terminal

- No basta con anclar la vista semanal: consulta por área, comparaciones,
  prewarm y retargeting deben consumir el `issue_date` normalizado de la
  petición. El calendario local del proceso solo puede proporcionar el valor
  por defecto antes de sellar la petición.
- Un job fallido o cancelado que coincide con `(revision, artifact_id)` es el
  estado terminal de esa revisión. Se muestra con su error y el reconciliador
  no lo vuelve a planificar después de un reinicio. Un nuevo intento explícito
  crea una revisión nueva.
- HA `0.2.286` y `latest` comparten el índice OCI
  `sha256:57783c36e1a6f6f8fe577f6066676a1a3e2983a80f9df2ddc7639755edfdbc37`
  con manifests `linux/amd64` y `linux/arm64`. El worker privado se reconstruyó
  como `1.0.33`, healthy/idle y conservando identidad, volumen y cachés.

## 2026-08-31 - [VIGENTE][RELEASE] HA 0.2.287 y worker privado 1.0.34

- HA `0.2.287` publica la jerarquía clara de progreso, feedback al lanzar jobs,
  enlaces de entrenamiento, duración integral y separación entre espera y
  ejecución. También elimina reconciliaciones repetidas entre trabajos
  encadenados y conserva los estados reales del precálculo local/remoto.
- `/share` conserva fuentes y datos propios; los derivados reconstruibles
  nuevos se alojan en `/media`, con transición verificada, no destructiva y
  recuperable si `/media` vuelve vacío.
- El worker `1.0.34` añade trazas locales de espera hasta el claim y tiempos por
  fase del precálculo sin añadir llamadas a HA ni escrituras por predicción. Se
  reconstruyó conservando identidad, volumen y cachés y quedó healthy/idle.
- `0.2.287` y `latest` comparten el índice OCI
  `sha256:e72606a9fe95667252f45c864a921989bfa2e95c14d1adff5a1e26fb2d79569c`,
  con manifests `linux/amd64` y `linux/arm64`. HA real no se instaló.

## 2026-08-31 - [REEMPLAZADA] El modal de precálculo necesita una jerarquía de progreso comprensible

- La ejecución real de HA `0.2.286` ya muestra progreso fino y trazabilidad,
  pero combina una fracción decimal sobre 143, progreso total, progreso del
  paso, etapa 1/3 y dos ETA sin explicar cómo se relacionan.
- Queda por decidir el contrato visual. Debe distinguir avance global, etapa de
  cálculo/publicación y subpaso científico; la especie y el área pueden quedar
  como trazabilidad secundaria. No se elimina telemetría antes de definir qué
  magnitud representa cada indicador.

## 2026-08-31 - [VIGENTE] El progreso distingue total, etapa y subpaso científico

- El porcentaje principal representa el avance global del trabajo completo.
  La etapa describe cálculo, publicación/activación HA y activación de la copia
  del worker; no se presenta su porcentaje como otro total equivalente.
- La fracción sobre 143 se identifica como unidades científicas y muestra su
  propio porcentaje sólo dentro del detalle de cálculo. Especie, área y vista
  quedan como trazabilidad secundaria.
- La fase y el mensaje internos permanecen disponibles como detalle técnico.
  Las dos ETA de fase se ocultan en el precálculo porque no son comparables con
  la ETA global y producían una jerarquía engañosa.

## 2026-08-31 - [VIGENTE] `/share` conserva fuentes; `/media` aloja derivados reconstruibles

- Meteorología, observaciones, fotos/vídeos, perfiles, catálogos, zonas,
  mappings, credenciales, cola de trabajos y registro de versiones permanecen
  en `/share/rainmapper` y forman parte del backup.
- Artefactos de reconstrucción, modelos ML, bundles, resultados privados y
  cuerpos pesados de Predictor viven bajo
  `/media/rainmapper/mushroom-derived`. Precálculo, GIS/SoilGrids y caché TAR
  continúan en sus rutas existentes de `/media`.
- La primera transición copia únicamente ficheros ausentes, verifica tamaño y
  SHA-256, rechaza symlinks y no sobrescribe un destino diferente. No elimina
  la copia legacy. Un recibo versionado en `/media` hace los reinicios
  posteriores constantes; al perder `/media` se pierde también el recibo y se
  vuelve a evaluar la recuperación.
- La aplicación debe arrancar con `/media` vacío. Conserva los datos maestros,
  muestra que no hay modelos instalados y permite reconstruirlos después; un
  backup de `/share` no depende de binarios derivados para poder restaurarse.
- La retirada de copias legacy de `/share` es una acción separada, verificable
  y explícitamente autorizada. Este cambio no modifica retención ni borra datos.

## 2026-09-01 - [REEMPLAZADA] El selector multiversión usa el inventario vivo, no el catálogo del resultado

- El catálogo embebido en una respuesta precalculada describe el resultado,
  pero no es la fuente de verdad para saber qué versiones están instaladas.
- `Esta semana`, `Por especie` y `Consultar fecha` dibujan sus opciones desde el
  registro y los manifests locales vigentes. El SQLite sigue siendo la fuente
  del resultado y no se ejecuta inferencia para construir el selector.
- Si una vista operativa no recibe `mvv`, convierte la versión preferida vigente
  en su selección explícita. Cambiar la preferida no recalcula ni invalida el
  precálculo, pero la navegación posterior deja de heredar implícitamente la
  preferida antigua que estuviera dentro de la respuesta almacenada.
- El control visual son cinco casillas compactas con los nombres cortos; el
  detalle largo permanece accesible sin ocupar espacio permanente.

## 2026-09-01 - [REEMPLAZADA] «Todas las áreas» respeta la selección multiversión

- `Consultar fecha` aplica las versiones marcadas tanto a un área concreta como
  al agregado de todas las áreas. El agregado se compone con los miembros
  operativos ya presentes en el SQLite semanal; no ejecuta inferencia adicional.
- Abrir una fila del agregado conserva `mvv`, por lo que el detalle no vuelve de
  forma implícita a V4 ni a la versión preferida.
- El historial continúa evaluando una sola versión, la operativa preferida,
  pero la resuelve como una selección multiversión explícita y calcula cada
  episodio con el mismo selector operativo que fecha, semana y especie. Se
  elimina así la divergencia con el comparador heredado de preferida que podía
  producir abstenciones distintas a las del Predictor vigente.
- Si todas las filas del historial son abstenciones, el acierto se muestra como
  no disponible (`—`): no existe un denominador evaluable y `0%` sería una
  cifra falsa. Los casos favorables sin recomendación siguen contabilizados
  como no detectados.
- Las cuatro tarjetas resumen del historial conservan su función de filtro y
  añaden una ayuda contextual compacta. La ayuda define el total de episodios,
  el denominador evaluable del acierto y la diferencia entre no detectados y
  falsas alarmas sin ampliar las tarjetas.

## 2026-09-03 - [VIGENTE] El Predictor compara siempre todo el inventario operativo instalado

- Rainmapper mantiene una única instalación del Predictor. Sus vistas no
  ofrecen selección manual de versiones ni una versión preferida.
- El conjunto se obtiene dinámicamente del registro: participa toda versión
  instalada con al menos un perfil `operational_eligible`. Añadir o retirar
  versiones instaladas cambia el conjunto sin modificar una lista fija en UI.
- `Esta semana`, `Por especie`, `Consultar fecha` e `Historial` envían esa
  selección completa y consumen el ganador sellado por el selector fiable.
  Los parámetros históricos `mv`, `mvv` y `preferred_version_id` no pueden
  reducir el conjunto desde la navegación ordinaria.
- La evidencia visible se mantiene separada en área y especie. En los rankings
  semanales se resume en tres líneas —área, especie y ámbito decisor— y la
  columna se ensancha para evitar filas artificialmente altas.
- Esta decisión sustituye las decisiones del 2026-09-01 que declaraban vigente
  la selección mediante casillas o el puntero de versión preferida.

## 2026-09-01 - [VIGENTE] Historial separa validación hold-out y auditoría retrospectiva

- Las tarjetas anteriores de episodios, acierto, no detectados y falsas
  alarmas quedan reemplazadas: resumían el listado retrospectivo y no podían
  interpretarse como fiabilidad fuera de muestra.
- El catálogo de calidad `1.1` guarda por referencia exacta de modelo los
  aciertos y errores favorables/desfavorables calculados exclusivamente sobre
  filas hold-out con los cortes operativos 0,60/0,40.
- Historial agrega una sola vez cada modelo operativo usado para la especie y
  muestra cinco tarjetas compactas: casos probados, favorables acertados,
  favorables encontrados, desfavorables acertados y desfavorables encontrados.
  Las cuatro razones incluyen porcentaje y fracción, y su ayuda explica el
  denominador. Los resultados inciertos reducen `encontrados`, pero no se hacen
  pasar por un aviso favorable o desfavorable.
- El listado de episodios observado continúa debajo como revisión
  retrospectiva separada y ya no queda enlazado ni filtrado por las tarjetas
  hold-out.
