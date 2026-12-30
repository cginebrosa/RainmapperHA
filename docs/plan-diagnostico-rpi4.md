# Por qué deja de responder Home Assistant durante algunos runs de Rainmapper

**Investigación del 29/12/2026 · Europe/Madrid (CET)**

**Resultado del run manual.** El sistema operativo siguió activo. La portada
de HA dejó de responder a tiempo durante la actualización de datos. El
Supervisor acabó reiniciando Core. En el primer fallo medido dominaba la
espera de entrada/salida (E/S), con un aumento previo de la memoria de
Rainmapper y una caída de la caché del host. Falta aislar qué provocó el
volumen de lecturas. No se debe repetir el fallo a propósito en HA real.

[Ver la gráfica interactiva del run y la recuperación](reports/rpi4-2026-12-29.html)
· [Medición y fuentes](#run-manual-en-la-raspberry-pi-4)
· [Reparto de la RAM en reposo](#reparto-de-la-ram-en-reposo)
· [Siguiente comprobación](#cómo-aislar-la-causa)

El objetivo es mantener Core y los servicios de la casa disponibles durante
toda la ejecución. El estado final de Rainmapper y la disponibilidad de HA se
evalúan por separado.

## Run manual en la Raspberry Pi 4

Carlos lanzó una sola acción completa en la instalación existente. El
diagnóstico leyó contadores del host por SSH y guardó las muestras en el Mac.
No se instaló software, se cambió la configuración ni se ordenaron reinicios
desde el diagnóstico. No se hizo otra ejecución de prueba.

**Resultado de Rainmapper.** De 15:14:08 a 15:37:15, **23 min 7 s**.
La acción terminó en estado `degraded`, con código 2. Los tres intentos de
obtener el viento diario de Meteocat fallaron al resolver el nombre del
servidor (`NameResolutionError`). Se reutilizaron 33.549 filas previas.
Ese fallo fue posterior a la pérdida de respuesta de HA. No identifica
por sí solo el origen del problema de DNS.

| Fase | Inicio y fin CET | Observación |
|---|---|---|
| AEMET | 15:14:21–15:15:29 | El proceso de actualización pasó de 170 MiB de memoria residente a las 15:14:27 a 415 MiB a las 15:14:48. |
| Meteoclimatic | 15:15:29–15:23:09 | El primer fallo web se produjo en `build_current`, después de la descarga y antes del intervalo largo analizado abajo. |
| Meteocat | 15:23:09–15:27:06 | Se perdió la segunda respuesta de Core. Se usaron datos anteriores de Meteocat. |
| Wunderground | 15:27:06–15:31:19 | La fase `scrape` duró 236,5 s. Incluye 165,5 s en `api_key`. La fuente terminó en estado `OK` con cinco estaciones fallidas en el log. |
| Archivado posterior | 15:31:20–15:35:33 | Core volvió a figurar en marcha durante esta fase. |
| Mapas | 15:35:33–15:36:28 | 54,6 s en total, con 4,7 s en el mapa de siete días. A las 14:00 habían sido 327 s y 257,5 s. |
| Fin y recuperación | 15:37:15–15:47:15 | Los diagnósticos de Rainmapper registraron 1.217 MiB disponibles al acabar, 1.229 MiB a los 60 s y 1.292 MiB a los 600 s. |

### Dónde se perdieron seis minutos

De 15:16:30,317 a 15:22:48,832 transcurrieron **378,515 s** entre el fin
de `station_incremental_update` y el inicio de `write_observations`.
La mediana de ese intervalo en las 156 acciones de referencia fue **4,57 s**.
A las 14:00 del mismo día tardó 5,51 s. Ambos runs informaron de 138.776
filas y 990 estaciones para Meteoclimatic. Esta cifra describe el resultado
de la fuente y no indica cuántas filas se escribieron en el lote pendiente.
El proceso de actualización acumuló 6,416 s de CPU de usuario y 4,460 s de
sistema entre las dos marcas. El resto del tiempo puede incluir espera de
E/S, del planificador o de otros recursos.

En el [código local entre las dos marcas](../rainmapper_core/rainmapper.py#L1441)
se restablece el índice, se deduplican y cruzan claves de estación y fecha,
y se llama a [la captura de filas recientes](../rainmapper_core/weather_history_capture.py#L40).
Si está habilitada la historia particionada y hay filas, la captura
[protege las coordenadas](../rainmapper_core/weather_coordinates.py#L278) y
[construye el lote pendiente](../rainmapper_core/weather_history_pending.py#L260).
El intervalo incluye también el coste de registrar la marca anterior. La
escritura de observaciones que le sigue duró 5,5 s. No hay un cronómetro
interno que permita asignar los 378,5 s a una sola operación. Se ha
contrastado el código del repositorio con los nombres de las fases del ZIP,
sin verificar igualdad binaria con la instalación.

El primer fallo web **precedió en unos 40 s** al inicio de ese intervalo.
La espera prolongada en Meteoclimatic ayuda a localizar dónde sufrió
Rainmapper la congestión. No basta para atribuirle el inicio del corte.

### Qué precedió al fallo

1. De 15:14:00 a 15:15:21, la memoria anónima del contenedor Rainmapper
   (`memory.stat anon`) subió de **304 a 710 MiB**. En el mismo intervalo,
   `Cached` del host bajó de **988 a 582 MiB** y `MemAvailable` pasó de
   1.041 a 623 MiB. La memoria anónima de Core pasó de 736 a 735 MiB y la de
   InfluxDB de 335 a 332 MiB. La coincidencia de las variaciones no demuestra
   que todas las páginas desplazadas fueran de un servicio concreto.
2. La portada por LAN tardó 12 ms a las 15:14:19, 292 ms a las 15:14:49
   y 681 ms a las 15:15:20. En la consulta de las **15:15:50** se abrió la
   conexión TCP en 8 ms, pero no llegó el primer byte en tres segundos.
   El ping contestó. La comprobación externa también agotó sus tres segundos.
   Se suspendió el sondeo web periódico. No se conoce la duración exacta del
   corte ni se midió el WebSocket del panel.
3. El primer fallo de comunicación del worker dentro del run llegó a las
   15:16:41. A las 15:17:20 había **44 tareas bloqueadas** en el host.
   Hubo 14 entradas con `memory pressure` entre 15:17:55 y 15:29:02.
4. El Supervisor anotó una respuesta perdida de Core a las 15:22:18 y
   **ordenó reiniciarlo a las 15:25:58** tras dos fallos seguidos.
   Docker registra el inicio del contenedor a las 15:30:41 y el Supervisor
   lo declaró en marcha a las 15:31:56. Entre las 15:22:45 y las 15:30:34
   también volvieron a arrancar Node-RED, Samba, Cloudflared, Zigbee2MQTT,
   Mosquitto y Tailscale. El contador de tiempo en marcha del host avanzó
   sin reiniciarse. Supervisor, InfluxDB y Rainmapper conservaron su arranque
   del 26/12.
5. A las 15:37:58 la portada devolvió HTTP 200 en 35 ms por LAN y
   200 ms por el dominio externo. La disponibilidad de la portada por sí
   sola no acredita que todas las automatizaciones funcionaran. A las
   15:46:26 los diez contenedores comprobados figuraban en marcha.

**Otra señal que conviene separar.** El registro del worker para el
coordinador `primary` muestra 16 avisos `heartbeat_failed` y dos
`claim_failed` dentro del run. También hubo un aviso a las 15:12:50, antes
del run, y otros a las 15:41:21, 15:43:51 y 15:45:36. El siguiente
`heartbeat_restored` se registró a los 5, 16, 5 y 5 segundos, respectivamente.
En torno a los tres últimos la PSI de E/S media fue inferior al 1 %.
Estos avisos acreditan esperas agotadas al contactar con el coordinador,
sin demostrar otra caída de Core. Se cuentan entradas del registro. El
[worker agrupa errores repetidos](../rainmapper_core/mushroom_worker_service.py#L2854)
y la distancia entre mensajes no mide el tiempo exacto sin servicio.
Al cerrar la captura hubo otro aviso a las 15:48:24, después de exportar
los diagnósticos. A las 15:48:26 la portada respondió con HTTP 200 en
15 ms por LAN y 166 ms desde fuera. A las 15:48:29 el worker registró
recuperación.

### Recursos del host

| Ventana CET | CPU ocupada | PSI memoria | PSI E/S | PSI E/S completa | Lectura media | Escritura media | RAM disponible mínima |
|---|---:|---:|---:|---:|---:|---:|---:|
| 15:13:20–15:14:00 · antes | 8,0 % | 0,3 % | 1,6 % | 1,5 % | 10,83 MiB/s | 0,08 MiB/s | 1.041 MiB |
| 15:15:46–15:16:02 · primer fallo web | 19,5 % | 8,1 % | 87,9 % | 73,8 % | 86,48 MiB/s | 0,31 MiB/s | 787 MiB |
| 15:16:44–15:22:35 · antes del reinicio de Node-RED | 27,7 % | 30,8 % | 96,4 % | 70,5 % | 157,82 MiB/s | 0,13 MiB/s | 582 MiB |
| 15:24:09–15:25:46 · antes de la orden de reinicio de Core | 30,0 % | 32,9 % | 96,8 % | 70,1 % | 190,54 MiB/s | 0,40 MiB/s | 619 MiB |
| 15:35:38–15:36:23 · dentro de mapas | 39,3 % | 0,8 % | 2,3 % | 1,5 % | 27,61 MiB/s | 0,93 MiB/s | 892 MiB |
| 15:37:19–15:47:13 · recuperación | 11,3 % | 0,2 % | 1,1 % | 1,0 % | 5,93 MiB/s | 0,21 MiB/s | 1.170 MiB |

El [indicador PSI de Linux](https://docs.kernel.org/accounting/psi.html)
mide la fracción del tiempo durante la que al menos una tarea tuvo que esperar
(`some`). La columna de E/S completa indica cuándo todas las tareas activas
estuvieron bloqueadas por E/S (`full`). Los porcentajes se solapan. La CPU
ocupada excluye el tiempo inactivo y de espera de E/S. En la ventana de
350,5 s el núcleo más ocupado promedió un 28,6 %. El pico de CPU llegó
más tarde, con un 86 % de media entre 15:30:20 y 15:30:51 durante los
reinicios. La referencia previa de 40 s es corta.

Entre las 15:14:10 y las 15:37:14 el dispositivo leyó **148,23 GiB**,
de los que 57,08 GiB se cargaron al grupo de InfluxDB y 8,41 GiB al
de Rainmapper. En 749 de los 1.383 segundos medidos dentro del run, la
PSI de E/S media del intervalo de muestreo fue de al menos el 80 %.
El mínimo de memoria disponible del host se midió a las 15:21:36.

### Quién leía y quién esperaba

Entre **15:16:44 y 15:22:35** el dispositivo de datos registró **54,03 GiB
leídos** y **44,79 MiB escritos**. El tiempo acumulado de las lecturas
dividido por las operaciones de lectura completadas pasó de 12,9 ms en la
referencia a 99,4 ms. El contador `workingset_refault_file` del host
aumentó en 17.397.369 y `pgscan_direct` en 475.016. Son indicios de
recuperación y reutilización de páginas de archivos desalojadas. El volumen
leído incluye lecturas repetidas.

| Contenedor | Lectura media | PSI de E/S del contenedor |
|---|---:|---:|
| InfluxDB | 49,6 MiB/s | 81,8 % |
| Node-RED | 15,7 MiB/s | 62,2 % |
| Rainmapper | 11,0 MiB/s | 61,3 % |
| Core | 1,9 MiB/s | 42,4 % |
| MariaDB | 1,9 MiB/s | 36,9 % |
| Supervisor | 0,4 MiB/s | 26,3 % |

Los seis contenedores explican alrededor del **51 %** de las lecturas en
esa ventana. InfluxDB fue el mayor lector de los seis. Entre 15:24:09
y 15:25:46 siguió leyendo a 89,6 MiB/s mientras Rainmapper bajó a
0,8 MiB/s. No se pudo distinguir entre consultas, tareas internas de la
base de datos y relecturas provocadas por pérdida de caché. Los registros
de Docker de InfluxDB no devolvieron líneas en la consulta acotada.

Como control posterior se tomaron dos lecturas de `io.stat` en los grupos
de servicios y contenedores del host, a las 15:42:52 y 15:43:51. En 59,3 s,
el disco leyó 77,88 MiB (1,31 MiB/s). Los mayores lectores fueron InfluxDB
(39,46 MiB), el servicio Docker (11,45 MiB), el servicio SSH Dropbear
(10,88 MiB), Samba (7,86 MiB) y el DNS de HA (6,50 MiB). La propia medición
usa SSH y Docker. No se puede extrapolar el reparto de ese minuto al corte.

### Relación con InfluxDB y Node-RED

Los contadores de los tres contenedores corresponden al mismo dispositivo
de datos. La coincidencia de lecturas demuestra que comparten almacenamiento.
No se ha identificado una llamada directa entre Rainmapper y esos servicios.
Se buscaron referencias a InfluxDB, Node-RED, MQTT, webhooks y sus puertos
habituales en `rainmapper_core`, `rainmapper-app` y `rainmapper-worker`.
En la comprobación de HA de las 17:31, el `flows.json` de Node-RED no contenía
referencias literales a Rainmapper, su identificador de complemento o el
puerto 8099. La lista `influxdb.include.entities` de `configuration.yaml`
tampoco nombraba Rainmapper. En `automations.yaml`, líneas 1631–1638,
hay un arranque del complemento desde HA y una espera de cambio de estado de
`binary_sensor.rainmapper_running`. Estas comprobaciones no excluyen enlaces
indirectos, nombres generados o cambios de configuración entre mediciones.

### Parquet y comparación con el run programado de las 17:00

Los **148,23 GiB** corresponden a lecturas del dispositivo completo durante
el run manual. Las escrituras del dispositivo fueron **1,16 GiB**. Al grupo
de Rainmapper se atribuyeron 8,41 GiB de lectura y 0,77 GiB de escritura.
Por diferencias de contadores entre las muestras de 15:14:10 y 15:31:16,
**140,70 GiB (94,9 %)** ya se habían leído antes de empezar el archivado
posterior a las 15:31:20. Entre las muestras interiores de 15:31:21 y
15:35:33 se leyeron 4,92 GiB en el dispositivo y 0,64 GiB en Rainmapper.

El programa también [prepara lotes Parquet durante la actualización](../rainmapper_core/weather_history_pending.py#L295).
En el archivado posterior el [escritor de particiones](../rainmapper_core/weather_history_writer.py#L477)
registró tres particiones de 2026 con `reused=false`, 1.600 filas modificadas
y 13.419.636 bytes de salida. El tamaño final de esos archivos excluye el
tráfico de lectura, las escrituras temporales, los CSV y otros trabajos.

| Medida | Manual 15:14 | Programado 17:00 |
|---|---:|---:|
| Resultado y duración | Degradado · 23 min 7 s | Correcto · 9 min 29 s |
| Tiempo entre marcas del paso `update` | 1.024,7 s | 224,1 s |
| Intervalo de Meteoclimatic entre estaciones y escritura | 378,5 s | 4,7 s |
| Archivado posterior | 253,0 s | 242,3 s |
| Particiones reescritas | AEMET, Meteoclimatic, Wunderground | AEMET, Meteoclimatic, Meteocat |
| Tamaño de salida de esas particiones | 12,80 MiB | 12,85 MiB |
| RAM disponible mínima en el resumen de la acción | 592 MiB | 727 MiB |
| Memoria máxima del contenedor en ese resumen | 1.091 MiB | 1.095 MiB |

Se usaron `runtime_summary.jsonl`, `runtime_metrics.jsonl` y `last_run.log`
del ZIP manual y del directorio compartido de Rainmapper para el run de
las 17:00. Ambos archivados registraron `committed=true`. Los tiempos de
inicio de `docker inspect` consultados a las 17:32 indican que Core,
Node-RED e InfluxDB siguieron en marcha sin reiniciarse en el run de las
17:00. El registro del worker entre 17:00:00 y 17:09:31 tuvo tres avisos
de espera agotada, cada uno seguido de recuperación cinco segundos después.
No hubo muestreo equivalente de PSI o de la portada en ese run. El mero
hecho de tener activos ambos servicios y actualizar Parquet no explica la
diferencia. Antes de parar servicios conviene comparar sus tasas de lectura
en ejecuciones ordinarias con la misma instrumentación.

### Memoria, intercambio y temperatura

Antes del run, a las 15:09:59, quedaban 8 KiB libres de intercambio de
1.280.216 KiB. En `/proc/meminfo`, `Zswapped` marcaba 1.195.444 KiB y
`Zswap`, 355.436 KiB. [Zswap](https://docs.kernel.org/admin-guide/mm/zswap.html)
conserva páginas comprimidas en RAM. Tener el espacio de intercambio
prácticamente lleno no mide cuántos bytes se están leyendo del disco.

Durante el incidente los contadores `pswpin`, `pswpout`, `zswpwb` y
`oom_kill` del kernel permanecieron a cero. Hubo actividad de compresión
y descompresión. No hay evidencia de intercambio al disco ni de procesos
eliminados por falta de RAM. Sí se observó espera de memoria. El máximo
de temperatura de la serie SSH fue de 58,9 °C. El resumen de actualización
registró 59,4 °C. Con las frecuencias distintas de muestreo, los extremos
pueden no coincidir.

A las 15:10:29 el grupo de Rainmapper tenía 601 MiB lógicos de intercambio
y 222 MiB contabilizados en `memory.zswap.current`. Unos segundos después,
`VmSwap` del proceso web era de unos 362 MiB y el de los tres
[lectores locales](../rainmapper_core/mushroom_map_execution.py#L123)
sumaba unos 239 MiB. Los contadores de tiempo de CPU de los lectores se
mantuvieron constantes durante el run. No se deben sumar esas cifras al
consumo físico ni prometer un ahorro equivalente por cerrar los lectores.

### Reparto de la RAM en reposo

A las **17:37:39 CET**, con cero operaciones pendientes en `runtime_state.json`,
el host tenía **3.786,08 MiB** de RAM utilizable y **1.104,13 MiB** disponibles.
La diferencia era **2.681,95 MiB (70,84 %)**. En `docker ps` había 14 apps,
Core y seis contenedores auxiliares. La pantalla de Apps solo recoge el primer
grupo. Las otras 13 apps, aparte de Rainmapper, sumaban 940 MiB.

| Grupo o servicio | MiB estimados | % de la RAM | % acumulado |
|---|---:|---:|---:|
| Rainmapper | 509,85 | 13,47 | 13,47 |
| InfluxDB | 373,50 | 9,87 | 23,33 |
| MariaDB | 176,36 | 4,66 | 27,99 |
| Zigbee2MQTT | 113,22 | 2,99 | 30,98 |
| Node-RED | 74,77 | 1,97 | 32,96 |
| Otras nueve apps activas | 202,41 | 5,35 | **38,30** |
| Home Assistant Core | 840,62 | 22,20 | **60,50** |
| Supervisor y otros cinco auxiliares de HA | 112,17 | 2,96 | 63,47 |
| 19 servicios del host, incluidos containerd y Docker | 236,46 | 6,25 | **69,71** |
| Diferencia neta entre métodos | 42,59 | 1,12 | **70,84** |

Acumulados calculados antes de redondear. Por SSH se identificaron los
contenedores con `docker ps` y se leyeron los grupos hermanos `docker-*.scope`
y `*.service` de `/sys/fs/cgroup/system.slice`. A cada `memory.current` se
le restó `inactive_file` de `memory.stat`, siguiendo el criterio de
[Docker en cgroup v2](https://docs.docker.com/reference/cli/docker/container/stats/).
La última fila es una conciliación contable y varía entre muestras.

- En los 40 grupos se midieron 3.536,50 MiB brutos y se descontaron
  897,13 MiB de archivos inactivos. El resultado fue 2.639,37 MiB.
- En [`/proc/meminfo`](https://docs.kernel.org/filesystems/proc.html)
  se midieron 3.738,67 MiB ocupados (`MemTotal - MemFree`). El kernel
  estimaba que podía recuperar 1.056,71 MiB (`MemAvailable - MemFree`).
  Así se obtienen los 2.681,95 MiB de uso global. La diferencia bruta de
  202,17 MiB entre ambas coberturas se reduce en 159,59 MiB por el distinto
  descuento de memoria recuperable. No cabe asignar el saldo a una app.

**Presión en reposo.** Entre las 17:36:27 y las 17:37:39 (71,6 s de
`/proc/uptime`), la CPU ocupada fue del 10,7 %, la PSI de memoria del
0,13 % y la de E/S del 0,16 % (`some`). Se leyeron 2,17 MiB/s del dispositivo.
En ambos extremos `oom_kill`, `pswpin`, `pswpout` y `zswpwb` valían cero.
El uso observado era compatible con poca espera en esa ventana. El host
tenía 403 MiB de RAM dedicada a zswap y solo 16 KiB de intercambio lógico
libre al final. No se puede contar todo el margen disponible como RAM vacía.

**Qué mantiene Rainmapper.** De sus 510 MiB, unos 229 MiB correspondían a
memoria anónima, 252 MiB a páginas comprimidas en zswap y 29 MiB al resto.
La RAM comprimida está incluida en esa cuenta. A las 17:35:04 la misma
fórmula daba 515 MiB (13,6 %). A las 17:39:07, `cgroup.procs` y
`/proc/<pid>/status` mostraban el inicializador, el servidor web (235 MiB
residentes) y los tres lectores de predicción local. No quedaba un proceso
de actualización. El servidor y los lectores conservaban sus PID y marcas
de arranque de las 15:12:49. Hasta las 17:39:44 los tres lectores seguían
con los mismos contadores de CPU de usuario y sistema (215, 387 y 1.225
ticks sumados por lector). Sus 239 MiB de intercambio lógico no permiten
calcular cuánto liberarían al cerrarlos.

**Comprobación de errores meteorológicos.** En el run manual, `last_run.log`
registró los seis patrones de Meteoclimatic con datos. La descarga terminó
a las 15:15:44, antes del primer fallo web a las 15:15:50. Los reintentos
fallidos de Meteocat llegaron después. Durante su fase, las 22 muestras de
latido de `runner_update` indicaron entre 438 y 444 MiB residentes.
En el ZIP de las 14:48:16 UTC se cruzaron por `operation_id` las 159 acciones
`all` de la versión 0.2.343 con su muestra `recovery_600s`. A los diez
minutos, la mediana de `cgroup_memory_current_mib` fue de 672 MiB en 149
acciones correctas y de 669 MiB en 10 degradadas. Es una medida bruta con
caché. En este conjunto no aparece más retención típica tras errores.
Meteoclimatic figuraba como `OK` en las 159, así que falta un caso con
fallo total de esa fuente para comprobar esa hipótesis concreta.

Se contrastaron por SHA-256 los ficheros instalados de
[lectores](../rainmapper_core/mushroom_map_execution.py#L32),
[bucle de patrones](../rainmapper_core/rainmapper.py#L1910) y
[cliente](../rainmapper_core/sources/meteoclimatic_local/client.py#L50).
Coincidían con la copia local. El cliente llama a `urlopen` sin timeout
explícito y lee la respuesta completa. Conviene ensayar en local una
respuesta lenta o fallida. El `web_server.py` instalado difería del local.
En el instalado se verificaron directamente `Popen` y `wait` en las
líneas 10706 y 10722.

**Siguiente prueba local propuesta.** Medir el servidor web recién
arrancado, tras un uso de predicción y después de un periodo sin consultas.
Comparar con un cierre controlado de los lectores inactivos, midiendo
memoria anónima, zswap y latencia de la primera consulta posterior. Separar
ese coste de la subida de RAM durante la actualización de AEMET.

### Procedencia y límites de la captura

- El exportador `/diagnostics/download` devolvió un único ZIP de 2.219.777
  bytes a las 14:48:16 UTC. Se comprobó su integridad con `ZipFile.testzip()`.
  En `runtime_summary.jsonl` se seleccionó `runner_action` de la versión
  `0.2.343`, acción `all`, origen `web`, y se enlazó `runner_update` por
  `parent_operation_id`. Para el intervalo de Meteoclimatic se restó
  `finished_at` de la primera fase a `started_at` de la siguiente en
  `details.sources.Meteoclimatic.phase_intervals`. Las marcas de CPU y
  recuperación proceden de `runtime_metrics.jsonl` y los errores y tiempos
  por mapa de `last_run.log`. Las horas de los registros UTC se presentan
  con una hora añadida.
- Se recibieron **397 muestras** de 15:12:49 a 15:48:13. Entre ellas hubo
  siete intervalos de más de ocho segundos, el mayor de 10,2 s. El tiempo
  de lectura de los contadores tuvo una mediana de 20 ms y un máximo de
  630 ms. La monitorización tiene coste y faltó un control largo previo.
  La recuperación se produjo después de reinicios, con otro reparto de
  memoria. No es una comparación experimental en condiciones idénticas.
- Se usó una sesión SSH con lecturas cada cinco segundos y comprobación de
  `runtime_state.json` cada seis muestras. Las medidas provienen de
  `/proc/uptime`, `/proc/stat`, `/proc/meminfo`, `/proc/vmstat`,
  `/proc/pressure/*`, `/proc/<pid>/stat`, `/sys/block/sda/stat`,
  `/sys/class/thermal/thermal_zone0/temp` y los grupos de Docker en
  `/sys/fs/cgroup/system.slice`. Para PSI se dividió el incremento de
  `total` por el tiempo real transcurrido en microsegundos. Para el disco
  se convirtieron sectores de 512 bytes a MiB. Para cada contenedor se
  usaron los incrementos de `rbytes` de `io.stat` del dispositivo `8:0`.
  Ver [estadísticas del dispositivo](https://docs.kernel.org/admin-guide/iostats.html)
  y [grupos de control](https://docs.kernel.org/admin-guide/cgroup-v2.html).
- Se excluyeron los intervalos con datos ausentes o contadores reiniciados
  de las tasas del servicio afectado. El grupo original de Node-RED dejó de
  dar datos a las 15:22:40. Core tiene una muestra ausente a las 15:30:41.
  La gráfica contiene valores derivados sin credenciales ni datos domésticos.
  Los registros originales se conservaron fuera del repositorio.
- El horario de las pruebas de red se tomó de `curl` y `ping` en el Mac.
  Para el worker se usó `docker logs --timestamps --since 2026-12-29T15:12:40+01:00 --tail 2000 rainmapper-worker`.
  En HAOS se contrastaron `docker inspect` y
  `docker logs --timestamps --since 2026-12-29T14:12:30Z --until 2026-12-29T14:32:00Z --tail 350 hassio_supervisor`.
  Los tiempos de los avisos corresponden al mensaje del Supervisor cuando
  está disponible. Se usó la ventana 14:10–14:38 UTC con `--tail 1200`
  para el contenedor de InfluxDB.
- Entre 14:12:30 y 14:38 UTC se filtró `journalctl -k -b` para buscar
  problemas de tensión, temperatura, OOM, E/S, USB, sistema de archivos
  y tareas bloqueadas. No hubo coincidencias con los patrones consultados.
  Se contó aparte `journalctl -b --grep="memory pressure"` en el mismo
  intervalo. La ausencia de avisos del kernel no certifica el estado físico
  del dispositivo o de la alimentación.

### Cómo aislar la causa

**Hipótesis prioritaria.** La actualización aumenta la memoria de trabajo
de Rainmapper. Con menos sitio para caché, varios servicios vuelven a leer
archivos que antes tenían en RAM. La cola de disco crece, Core pierde
capacidad de respuesta y los reinicios añaden carga. La secuencia medida
encaja con esta hipótesis. También puede haber un lector independiente que
genere demanda al mismo tiempo. No está demostrada una avería del disco ni
la responsabilidad exclusiva de Rainmapper, InfluxDB o un proveedor.

1. Ampliar el control de 59 s a una ventana ordinaria sin run y contrastarlo
   con un run ya programado. Medir diferencias de `io.stat` en los grupos
   de servicios, incluidos los del host, sin sumar dos veces padres e hijos.
   Contrastar los lectores con los horarios
   de consultas de InfluxDB y flujos de Node-RED. Evitar volcar datos de la
   casa o activar trazas detalladas en la Pi.
2. En la copia local, usar entradas ya guardadas para medir la memoria de
   cada fuente y la que se mantiene viva al pasar de una a otra. El
   [lanzador](../rainmapper-app/run.sh#L313) ejecuta el módulo que
   [envía las tareas y recoge sus resultados](../rainmapper_core/rainmapper.py#L3314).
   Empezar por [la lectura y combinación de datos horarios de AEMET](../rainmapper_core/create_aemet.py#L1074)
   y [la construcción de datos diarios](../rainmapper_core/create_aemet.py#L1133),
   que son candidatos a medir en la primera subida de RAM. Separar luego
   la unión de claves, la preparación del lote y la sincronización de
   archivos en el tramo largo de Meteoclimatic. Medir memoria anónima,
   lecturas, fallos de caché, CPU y latencia. Exigir resultados equivalentes
   con las mismas entradas antes de dar por buena una mejora.
3. Tratar el archivo y los mapas como fases independientes. Una mejora
   solo de mapas no habría evitado el primer corte medido en esta ejecución.
   Priorizar la reducción del pico observado y verificar el servicio de HA
   en la validación local. No usar la Pi para provocar otra caída.

## Evidencia de partida

| Medida | Referencia anterior | 11:00 | 14:00 |
|---|---:|---:|---:|
| Acción programada completa | 9 min 31 s | 19 min 54 s | 30 min 22 s |
| Estado final de Rainmapper | 148 correctas, 8 degradadas | Degradada | Correcta |
| Tiempo transcurrido del hijo de actualización | 227 s | 824 s | 1.124 s |
| Tiempo de CPU de ese proceso, usuario y sistema | 141 s | 131 s | 174 s |
| Meteocat | 35 s | 138 s | 404 s |
| Wunderground | 63 s | 527 s | 584 s |
| Fase de mapas | 54–59 s en las siete anteriores a las 14:00 | 56 s | 327 s |
| Producto de siete días, dentro de mapas | Sin serie histórica completa | 5,3 s | 257,5 s |
| Memoria disponible mínima del host, muestreada | 893 MiB | 532 MiB | 551 MiB |
| Máximo muestreado de memoria en el contenedor | 1.023 MiB | 1.068 MiB | 1.037 MiB |
| Incremento de `oom_kill` del contenedor | 0 en las 156 | 0 | 0 |

Salvo indicación expresa, la referencia es la mediana de 156 acciones anteriores
a las 11:00 del día 29. Los tiempos se solapan y se redondean por separado.
La duración completa procede del campo `duration`. La CPU del proceso de
actualización no representa la CPU de la máquina ni sus procesos hijos.

**Pista principal.** Al ordenar esas 156 acciones por su mínimo de
`MemAvailable`, las 14 de al menos 15 minutos caen en el cuarto con menos
memoria disponible (39 acciones, 418–691 MiB). Otras 25 del mismo cuarto
tardaron menos de 15 minutos. El corte de 15 minutos es descriptivo. Una
ejecución larga también tiene más oportunidades de registrar un mínimo bajo.
Los avisos de memoria y los contadores de procesos eliminados por falta de
memoria (OOM) son señales diferentes.

**Comprobación de las 156 acciones por duración.** En las 142 de menos de
15 minutos, la mediana del mínimo de RAM disponible fue de 914 MiB.
En las 14 restantes fue de 482 MiB. En cambio, la mediana del máximo de
memoria residente muestreada del proceso de actualización fue de 506 y
463 MiB respectivamente. El pico del proceso por sí solo no separa los
dos grupos. El desglose `runner_update.details.sources` muestra que, en
las 14 largas, Wunderground superó cinco minutos en 9, Meteocat en 4,
Meteoclimatic en 4 y AEMET en 3. Una acción puede aparecer en varias
cuentas. Ninguna fuente superó cinco minutos en las 142 cortas.

### Dos intervalos distintos en el run de las 14:00

| Hora local | Hechos observados |
|---|---|
| 13:30–14:00 | Cinco fallos de comunicación del worker en la media hora previa. Hay que medir también fuera de los runs. |
| 14:00:13–14:19:09 | Arranca la acción. El mínimo acumulado de 551 MiB ya figura a las 14:02:15. El primer fallo del worker durante el run llega a las 14:03:56. Entre las 14:06:04 y las 14:18:41 hay 26 avisos del host con `memory pressure`. |
| 14:07:07 y 14:16:38 | El Supervisor pierde respuestas de Core. Desde las 14:08:04 ordena reinicios de Mosquitto, Samba, Cloudflared, Tailscale, Node-RED y Zigbee2MQTT. Hay esperas de arranque superiores a 120 s. |
| 14:19:10–14:23:54 | Archivado posterior a la actualización. Cero avisos de fallo del worker en esa fase. |
| 14:23:54–14:29:21 | Mapas. Hay 15 avisos de fallo del worker, el primero a las 14:24:23. Entre las 14:25:30 y las 14:26:36 aparecen otros cinco avisos de presión. La Raspberry responde al ping y acepta TCP por LAN, pero la portada de HA agota el tiempo de espera. A las 14:28:39 comienzan nuevas órdenes de reinicio de cuatro complementos. |
| 14:29:34–14:30:35 | Ambas portadas vuelven a responder con HTTP 200. Hay otro aviso del worker a las 14:30:02 y recuperación a las 14:30:09. La acción termina a las 14:30:35 con 1.013 MiB disponibles. |
| 14:32:10–14:33:06 | Un fallo más del worker seguido de recuperación seis segundos después. A las 14:33:06 los seis complementos afectados figuran iniciados. |
| 14:34:23–14:35:00 | Otro aviso del worker y recuperación a las 14:34:45. A las 14:35 ambas portadas devuelven HTTP 200 en 0,015 s por LAN y 0,178 s desde fuera. |

El identificador de arranque del kernel coincide en las muestras de ambos
runs. Los latidos internos del coordinador, previstos cada diez segundos,
presentan huecos de hasta 84 s a las 14:00 y de 40 s durante mapas. La falta de
muestras limita la interpretación de los extremos. Entre las 14:25 y las 14:30
HA registró CPU media del 34,9 % y máxima del 86 %, y RAM media del 78,8 % y
máxima del 80,8 %. Esos agregados no descartan picos breves ni un núcleo saturado.

## Método previsto y controles pendientes

### 1. Reconstruir cada episodio en el Mac

- Conservar los dos diagnósticos fuera del repositorio. Normalizar a UTC y
  presentar en hora local. Alinear acciones, hijos, fases, latidos, avisos
  del kernel, Supervisor, Core, DNS y worker. Distinguir la hora del aviso
  de la hora en que empezó una espera. Marcar los huecos como desconocidos.
- Completar la revisión acotada del host en las dos ventanas. Buscar errores
  de almacenamiento, bloqueos de tareas, OOM, baja tensión, limitación térmica,
  fallos de resolución y reinicios. Revisar la coincidencia con copias, bases
  de datos, tareas de HA y peticiones externas, incluidas las de diagnóstico.
  Registrar si los logs ya han rotado.
- Emparejar ejecuciones rápidas y lentas de la misma versión, horario, volumen
  y tiempo desde arranque cuando haya datos. Incluir el run de las 08:00 y
  franjas sin ejecución. Comparar tasas por minuto con cobertura conocida.
  Un fallo del worker solo acredita un fallo al contactar con su coordinador.

### 2. Observar una ejecución habitual sin forzar otra

**Para las próximas observaciones.** Aprovechar un run que ya esté programado, sin
lanzar trabajos manuales, abrir el Predictor, consultar por MCP o arrancar
Glances durante la ventana. Desde diez minutos antes hasta diez minutos
después, conservar en el Mac las horas de fallo y recuperación del worker.
Si se habilita la observación externa, hacer una comprobación
ligera de la portada LAN cada 30 s, sin credenciales, en serie, con tope de
tres segundos y sin reintentos. Comparar con una ventana igual sin run.
Ante un fallo, contrastar una vez ping y acceso externo, suspender las
lecturas activas y mantener solo la observación pasiva. Anotar por separado
si el panel pierde su conexión interactiva.

**Después de recuperar el servicio.** Esperar a que quede registrada la
muestra de recuperación de 600 s y obtener una sola exportación. Cruzarla
con registros filtrados por intervalo y las estadísticas de HA. El ZIP de
las 14:30:48 aún tenía pendientes las muestras a 60 y 600 s. Evitar exportar
durante la incidencia porque [el exportador comprime en memoria](../rainmapper_core/runtime_diagnostics.py#L1563).

### 3. Distinguir el recurso y el proceso responsables

Primero comprobar qué contadores se ven desde el entorno autorizado y si
representan al host o solo al contenedor. Si faltan, registrar esa limitación.
Para una segunda pasada con instrumentación validada en local, se propone
tomar diferencias de contadores cada 5 s, agruparlas en memoria y aprovechar
el latido existente para guardar resúmenes acotados. Medir antes la sobrecarga
de CPU, RAM, bytes y escrituras. Descartar los intervalos con reinicios o
contadores reiniciados. Conservar el tiempo real entre muestras.

| Hipótesis | Qué medir antes del fallo | Qué la distinguiría |
|---|---|---|
| Presión de memoria compartida | `MemAvailable`, PSI de memoria, recuperación directa de páginas, intercambio si existe, fallos mayores, `memory.current`, `memory.stat` y `memory.events` por servicio visible | Aumentan las esperas y la recuperación de páginas antes de perder Core. Identificar quién crece y cuánto recupera al terminar. |
| CPU o limitación térmica | CPU por núcleo, cola de tareas, PSI de CPU, segundos de CPU por proceso, frecuencia, temperatura, restricciones y alimentación | Tareas listas que esperan CPU, un núcleo ocupado o reducción de frecuencia antes del retraso. Separar consumo global del de cada proceso. |
| Esperas de almacenamiento | PSI de E/S, tiempos y operaciones completadas del dispositivo, cola, escritura pendiente y errores del kernel | Aumenta la espera al archivar, guardar mapas, escribir diagnósticos o durante actividad de otras bases de datos. El espacio libre no mide esa latencia. |
| Red o proveedores | Latencias LAN y externa, DNS, tiempos de conexión y lectura por proveedor, reintentos | Un proveedor lento con Core y LAN sanos explica retraso en la descarga. Si se bloquean también operaciones locales, investigar qué comparten. |
| Servicio bloqueado o reinicios en cadena | Primer aviso de Core, temporizadores del Supervisor, servicios reiniciados, duración de arranque y recursos antes y después | Separar el primer fallo de la carga que añaden los reinicios. Con recursos normales, investigar esperas internas y bloqueos del proceso afectado. |

PSI indica tiempo de espera por recursos. Comparar el incremento de `total`
con los microsegundos transcurridos y usar `some` y, donde corresponda,
`full`. Referencias del kernel sobre [presión](https://docs.kernel.org/accounting/psi.html),
[contadores de memoria](https://docs.kernel.org/admin-guide/cgroup-v2.html)
y [estadísticas de disco](https://docs.kernel.org/admin-guide/iostats.html).

### 4. Aislar el problema y validar una corrección

1. Separar Meteocat y Wunderground de las tareas locales. El log de las 14:00
   registra un timeout de Meteocat y seis usos de la ruta alternativa de
   Wunderground. Medir descarga, espera, transformación y escritura sin
   volver a consultar a los proveedores para reproducir el incidente.
2. En la copia local, cronometrar por separado filtrado, agrupación, unión y
   escritura de cada periodo de [Tomap](../rainmapper_core/tomap.py#L662).
   Comparar tiempo real con CPU y memoria usando la misma entrada guardada.
   Las cargas de las 11:00 y las 14:00 leyeron 187.741 y 187.744 filas en
   total. El cronómetro de siete días engloba las cuatro operaciones. Falta
   saber en cuál se detuvo y si coincide por posición en la secuencia.
3. Variar una sola condición por prueba en local. Comparar salidas, tiempos,
   recursos y disponibilidad. Si el primer indicio es de E/S, probar primero
   esa hipótesis. Si es presión de memoria, medir los procesos simultáneos
   antes de reducir concurrencia. No desactivar el Supervisor como prueba.
4. Exigir que la señal preceda al fallo y se repita o que una prueba aislada
   reproduzca el mecanismo. Si no se logra, mantener la hipótesis abierta.
   Un cambio de software requiere reconstrucción y pruebas locales aplicables,
   y aceptación expresa antes de publicar o instalar en HA real.

**Criterio propuesto de cierre.** Tras una corrección validada, observar al
menos tres runs programados comparables, incluido uno del mismo horario, sin
pérdida de Core, desconexión del panel ni reinicios de servicios relacionados.
Comparar la latencia local, las esperas del recurso sospechoso, las salidas
y la recuperación a 60 y 600 s con los controles. Dada la intermitencia,
mantener seguimiento con los registros habituales y reabrir si reaparece.

## Fuentes y reproducción de la comparación

- ZIP de Rainmapper `0.2.343` exportados a las 12:13:25 y 13:30:48 UTC
  (2.216.766 y 2.216.066 bytes). Usar `runtime_summary.jsonl`, seleccionar
  `runner_action` de esa versión con `action=all` y `source=schedule`, ordenar
  por inicio y enlazar `runner_update` por `parent_operation_id`. Para la
  referencia, tomar las 156 anteriores al 29/12 a las 11:00. Usar
  `min_host_mem_available_mib` y `max_cgroup_memory_current_mib`. Para las
  fases usar `before_step` y `after_step` en `runtime_metrics.jsonl`. Comparar
  los dos `last_run.log` por separado. [Formato y retención](runtime-diagnostics.md).
- HA MCP de solo lectura, `hassio__get_logs` del host con filtro
  `memory pressure` de 13:50 a 14:29:30 y del Supervisor desde nivel
  `warning` de 14:00 a 14:31. `hassio__get_apps` a las 14:33:06.
  `history__get_history` con `period=5minute` de 13:55 a 14:30 para
  `sensor.processor_use`, `sensor.memory_use_percent` y
  `sensor.system_monitor_memory_free`.
- En el Mac, `docker logs --timestamps --since 2026-12-29T07:30:00+01:00 --tail 16000 rainmapper-worker`.
  Contar `heartbeat_failed` y `claim_failed` y contrastar con
  `heartbeat_restored`. El recorte no cubre toda la mañana. Usar
  [las comprobaciones de las 11:00](map-assistant/evidence.md#incidencia-de-conectividad-del-29122026)
  para ese incidente. Contrastar con `ping`, tiempos de `curl` y la captura
  del panel, sin dar por actuales los últimos valores de una pantalla desconectada.
