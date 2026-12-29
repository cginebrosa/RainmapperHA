# Raspberry Pi 4 y worker del mapa · 29 de diciembre de 2026

**Ensayo previo a la [publicación de 0.2.345](release-ha-0.2.345-2026-12-29.md).** En esta fase se decidió mantener Rainmapper HA 0.2.344, Python 3.11 y los 60 s de
inactividad. El candidato local 1.1.8 reduce los avisos del worker del Mac. La
optimización del uso de RAM sigue siendo un ensayo de laboratorio. No se ha
instalado en la Raspberry ni se ha publicado otra imagen de HA.

## 1. Por qué el worker enviaba miles de avisos

En la base `13465e75`, durante la espera tras fallar un sondeo el worker aún
enviaba `busy` cada vuelta. Si fallaba esa petición, volvía a aplazar el
siguiente sondeo. En el log de Docker del worker 1.1.7 entre las 18:24:30 y
las 18:45:30 CET hubo 1.101 avisos de la asociación secundaria y 14 del
destino principal. Son distintos de los `ConnectionResetError` de la captura
del servidor HTTP de HA. Estos últimos quedan fuera de este cambio.

El [bucle de mapas](../../rainmapper_core/mushroom_map_worker.py#L90)
ahora omite el destino en espera antes de reservar el turno. Espera 2, 4,
8, 16 y después 30 s entre intentos fallidos por destino. Registra el primer
error, un recordatorio como máximo cada 300 s y el recuento al recuperarse.
Conserva el reintento idéntico de la entrega final. El sondeo sigue siendo
secuencial y una conexión lenta todavía puede retrasar la vuelta. El
`timeout` HTTP sigue en 5 s. Tras 15 s sin noticias el
[coordinador](../../rainmapper_core/mushroom_map_queries.py#L59) puede
retirar temporalmente ese worker hasta que vuelva a responder.

| Una hora simulada de fallo inmediato | 1.1.7 | 1.1.8 |
|---|---:|---:|
| Peticiones al coordinador caído | 3.600 | 123 |
| De ellas, avisos de ocupado | 3.599 | 0 |
| Líneas de advertencia | 3.600 | 12 |
| Sondeos del otro coordinador | 3.600 | 3.600 |

Prueba con reloj simulado, transporte sintético y las dos imágenes locales.
Los avisos se redujeron un 99,67 % en este escenario. El número real depende
del tiempo de respuesta y del número de cortes.

- [Pruebas de regresión](../../tests/test_mushroom_map_queries.py#L109)
  sobre espera, recuperación estando ocupado o libre, error de preparación y entrega.
  En el Mac, 38 pruebas dirigidas correctas. En la imagen del worker, 31.
  El smoke completo terminó con 2.210 pruebas, 55 omitidas y código de salida 0.
- Dos servidores HTTP de bucle local, uno devolviendo 503 en los instantes
  simulados 0, 2 y 6. Se recuperó en el 14. Hubo un aviso inicial y otro de
  recuperación. El otro servidor recibió 18 de 18 sondeos.
- Se reconstruyeron `rainmapperha:postrun-lab` y `rainmapper-worker:1.1.8`.
  Dos contenedores efímeros sin acceso a la LAN compartieron solamente el bucle
  local. Con un destino cerrado, el otro procesó `poll` y `finish` con HTTP 200
  mediante [serve_worker_api](../../rainmapper-app/app/mushroom_prediction_map_ui.py#L54).
  Consulta, autenticación y resultado de prueba. Se liberó el turno.
  Coincidieron con el árbol los SHA-256 de los módulos del protocolo, cola y
  worker. La huella del módulo de reintentos en ambas imágenes fue
  `8b27d17d86689c856cfce28d9c5fb978b30d9b97b133f6c17122935c5dcb0eff`.
- El worker operativo continuó en 1.1.7. La hora de arranque y las dos
  huellas de URL persistidas se conservaron. Docker limita sus logs a tres
  archivos de 10 MiB según `docker inspect`. Pendiente la aceptación del
  resultado para activar 1.1.8 y comprobar los avisos reales.

## 2. Qué ocurrió en la Raspberry

Las horas son CET. Las lecturas salen de las diferencias entre contadores de
bloque del host y de cada grupo de control. Los tamaños están en base 1024.
Se usaron las muestras guardadas de ambos runs, los eventos de
`runtime_metrics.jsonl` y `runtime_summary.jsonl`, y el log horario del worker.
En el Mac se conserva el informe en `tmp/rpi4-20261229-1825/informe.html` del
árbol principal y el desglose de 637 muestras en
`tmp/rpi4-20261229-1825/seguimiento/memoria-e-io.csv`. Las columnas de
lecturas y escrituras por grupo son acumuladas. Las celdas vacías indican
mediciones ausentes. Los datos se tomaron antes de la actualización de Core
anunciada por Carlos.

| Medida | 15:14 · 0.2.343 | 18:25 · 0.2.344 |
|---|---:|---:|
| RAM disponible justo antes | 1.066 MiB | 1.671 MiB |
| Intercambio libre justo antes | 0,08 MiB | 467,9 MiB |
| Procesos Python de Rainmapper antes | 4 | 1 |
| Duración de la acción y código de salida | 23 min 07 s · 2 | 9 min 14,5 s · 0 |
| Lectura de disco del host durante la acción | 148,23 GiB | 0,99 GiB |
| Lectura de Rainmapper | 8,41 GiB | 0,31 GiB |
| Lectura de InfluxDB | 57,08 GiB | 0,25 GiB |
| Páginas de archivo recuperadas por InfluxDB tras su expulsión | 14.961.856 | 66.338 |
| PSI de E/S del host, tiempo con alguna tarea esperando | 60,03 % | 0,52 % |
| PSI de memoria del host, misma métrica | 18,03 % | 0,12 % |
| CPU ocupada / espera de E/S | 35,9 % / 42,7 % | 31,6 % / 0,37 % |
| Máximo de tareas bloqueadas | 44 | 1 |
| Procesos terminados por falta de memoria durante la acción | 0 | 0 |

El intervalo con muestras dentro de cada acción es ligeramente menor que
su duración. Para comparar periodos parecidos, en los primeros 545 y 543 s
muestreados, InfluxDB leyó 23,06 y 0,25 GiB, respectivamente. Ya había leído
475,4 MiB entre las 15:12:49 y las 15:14:05, antes del primer lanzamiento
manual. El contador de Node-RED dejó de estar disponible a las 15:22:35
y el de Core retrocedió durante ese run. No se pueden sumar con fiabilidad
todos los servicios en ese tramo. Los 148 GiB corresponden a lecturas del
host y no miden el tamaño de los Parquet. En el primer run Meteocat quedó
en `STALE` y Meteoclimatic en `OK`. En el segundo, las cuatro fuentes quedaron
en `OK`.

**Interpretación.** Las esperas de disco coinciden con la pérdida de respuesta.
La actividad previa y los contadores de InfluxDB son compatibles con lecturas
repetidas bajo presión de memoria. Las muestras no identifican qué consulta
o tarea interna inició esas lecturas. El cambio de versión y el distinto
estado de partida impiden aislar una única causa. Mantener InfluxDB y
Node-RED sin cambios durante la siguiente comparación.

### Los porcentajes de InfluxDB y el margen real

Entre las 18:25:27 y las 18:45:15, InfluxDB pasó de 674,5 a 570,4 MiB de
`memory.current`, mientras la cifra ajustada al restar `inactive_file` pasó
de 417,2 a 569,9 MiB. La parte de archivos inactivos bajó de 257,3 a 0,5 MiB.
La memoria anónima subió de 324,9 a 357,8 MiB. Mirar únicamente el valor
ajustado habría exagerado el aumento de memoria anónima.

En el mismo intervalo, el intercambio libre del host cayó de 467,9 a 27,1 MiB.
`memory.swap.current` aumentó 307,8 MiB en Core, 64,1 en MariaDB y 12,2
en Rainmapper. En InfluxDB bajó 10,3 MiB. La memoria física usada por
`Zswap` subió de 218,5 a 381,7 MiB. No sumar los datos lógicos de intercambio
a la RAM física. Los incrementos de `pswpin`, `pswpout`, `zswpwb` y
`oom_kill` fueron cero. La mediana de uso de RAM del último minuto era
54,07 %. Este porcentaje por sí solo no mide la capacidad de absorber otro pico.

## 3. Qué quedó en Rainmapper al terminar

La memoria anónima del grupo pasó de 166,2 MiB a las 18:25:27 a 193,5 MiB
a las 18:34:41. La acción terminó a las 18:34:44. A las 18:35:16 llegó a
286,1 MiB y a las 18:45:15 quedaban 254,2 MiB, unos 88 MiB adicionales.
En ese tramo posterior se observó un solo proceso Python. La memoria
residente del proceso del servidor registrada por Rainmapper pasó de 245,1 MiB
al acabar a 313,8 MiB al minuto y 306,2 MiB a los diez minutos. La memoria
residente del proceso y la memoria anónima del grupo son métricas distintas.

El registro de Docker del Mac muestra que el worker aceptó el precálculo a
las 18:35:20, empezó el cálculo a las 18:36:10 y confirmó la entrega a las
18:39:25. En ese instante recibió el histórico y confirmó el cierre a las
18:41:00. El aumento inicial en la Pi precedió a la recepción del primer trabajo.

El [servidor](../../rainmapper-app/app/web_server.py#L10959) puede solicitar
el precálculo al terminar. La [solicitud](../../rainmapper-app/app/web_server.py#L13959)
lanza en otro hilo la revisión del histórico y prepara el plan de áreas.
El [plan](../../rainmapper-app/app/web_server.py#L13136) obtiene las áreas
[por especie](../../rainmapper-app/app/mushroom_predictor_ui.py#L370).
La revisión del [histórico](../../rainmapper_core/mushroom_competing_inputs.py#L89)
consulta la generación meteorológica y su caché. Rainmapper ya
[limpia los predictores y ejecuta el recolector](../../rainmapper-app/app/mushroom_predictor_ui.py#L221)
[antes de un run](../../rainmapper-app/app/web_server.py#L10598).

### Ensayo local de preparación

En Docker con una CPU, límite de 768 MiB y sin red, se reutilizó el manifiesto
local de 871 ficheros. Se usó el registro archivado correspondiente a los modelos
disponibles. Se montaron los datos del Mac en solo lectura y se copió la pequeña
caché de revisiones a un temporal. Se midió `RssAnon` del proceso antes y al
terminar las dos planificaciones. No hubo descargas, generación de runtime,
entrenamiento, envío de trabajos ni precálculo operativo.

| Variante de ensayo | Subida tras la primera preparación | Predictores en caché | Mediana de 3 tiempos |
|---|---:|---:|---:|
| Dos hilos, lectura por especie | 71,77 MiB | 10 | 1,902 s |
| Dos hilos, perfiles compartidos para la consulta | 50,76 MiB | 0 | 1,048 s |
| Un hilo, lectura por especie | 37,01 MiB | 10 | 1,903 s |
| Un hilo, perfiles compartidos para la consulta | 33,54 MiB | 0 | 1,020 s |

En la primera variante, vaciar la caché y ejecutar el recolector dejó todavía
51,84 MiB adicionales. En la cuarta quedaron 29,60 MiB. En la tercera vuelta
las subidas respecto al arranque fueron 92,33 y 41,82 MiB, respectivamente,
antes de vaciar la caché. Estas series cortas no demuestran una fuga ni una
estabilización a largo plazo.

Se verificaron por separado la identidad y las 141 parejas de área y especie
para 10 especies, y la especificación y dependencias del histórico para 5
especies, 1.027 candidatos y 266 referencias. En las dos variantes extremas
coincidieron las huellas SHA-256 de ambas salidas en dos vueltas y en una
repetición independiente con semilla de hash fija. El histórico ocupa 231.105
bytes en su representación canónica local. Se puede repetir la comparación
desde el árbol principal del Mac con
`bash tmp/rpi4-20261229-1825/seguimiento/repetir.sh` usando las imágenes
locales guardadas. Los datos y las huellas pueden variar con el día y los
ficheros disponibles.

**Hipótesis.** Parte de la memoria posterior es compatible con el trabajo que
hace el coordinador antes de delegar. Los ensayos no permiten atribuir los
88 MiB completos ni predecir el ahorro en la Pi. La alternativa de un hilo
reutiliza el mismo hilo para ambas fases. Simplemente impedir que se solapen
en dos hilos distintos podría tener otro resultado. El prototipo de lectura
única se limita al ensayo y queda pendiente validar las rutas de predictores
ya preparados y la concurrencia del servicio.

## 4. Próxima comprobación

Tras la actualización de Core, verificar versión y estabilidad, tomar una
referencia en reposo y comparar un run normal con el entorno previo. Registrar
RAM disponible, intercambio libre y comprimido, PSI de memoria y disco, lecturas
y recuperaciones de páginas por servicio, latencia HTTP y tiempos de cada fase.
Separar el final de la acción del momento en que concluyen las entregas del
worker. Comparar de nuevo al minuto y a los diez minutos. Si la presión ya es
alta antes del run, revisar primero el intervalo de actividad de InfluxDB y
evitar superponer otra carga. No usar la caída de RAM en reposo como única
prueba de estabilidad.
