# Mapa en la Raspberry Pi 4 · Rainmapper HA 0.2.346

29 de diciembre de 2026 · Europe/Madrid · Worker 1.1.10 en el Mac

**El tráfico en reposo pasó de 36 a 12 conexiones por minuto** entre el worker
y la Pi, una reducción de aproximadamente el 67 %. Después de consultar un
punto con Worker y dejar la ficha abierta, el tráfico volvió a ese nivel.

## Comparación con el mismo worker

| HA en la Pi | Intervalo de observación | Aperturas TCP | Patrón observado |
|---|---|---:|---|
| 0.2.345 | 60,19 s desde las 23:16:52 | 36 | 12 grupos de tres |
| 0.2.346, antes de abrir | 120,10 s desde las 23:36:30 | 24 | Una cada 5,09 s de media |
| 0.2.346, tras la consulta | De 23:41:34 a 23:42:34 | 12 | Dos por tramo de diez segundos |

La [medición de referencia](release-ha-0.2.346-2026-12-29.md#transición-en-el-mac)
se tomó con el worker actualizado y HA aún en 0.2.345. En la primera toma
con 0.2.346 hubo 12 aperturas en el primer minuto y 11 en el segundo.
La última llegó a los 120,097 s, justo antes del cierre del recuento.

Los registros de la Pi `diagnostics/runtime_state.json` y
`diagnostics/runtime_summary.jsonl` sitúan el arranque de 0.2.346 a las
23:34:55. El worker registró la recuperación del latido y su endpoint local
`/health` informó de dos canales libres y caché válida. Antes y después de
la prueba, los 50 trabajos de `mushroom-data/mushroom_worker_jobs.json`
figuraban como completados.

## Apertura, consulta y reposo

La segunda toma duró 260 segundos y registró 188 aperturas. Las horas de la
tabla se muestran al segundo. Las fases se deducen del ritmo observado y de
la prueba del usuario.

| Hora | Fase | Aperturas por tramos de 10 s | Total |
|---|---|---|---:|
| 23:38:34 – 23:38:54 | Antes de abrir | 2 · 2 | 4 |
| 23:38:54 – 23:39:34 | Apertura y consulta | 6 · 11 · 12 · 9 | 38 |
| 23:39:34 – 23:40:34 | Mapa activo | 12 · 11 · 12 · 12 · 11 · 12 | 70 |
| 23:40:34 – 23:41:34 | Fin del sondeo rápido y reintento | 12 · 11 · 12 · 12 · 8 · 5 | 60 |
| 23:41:34 – 23:42:34 | Reposo | 2 · 2 · 2 · 2 · 2 · 2 | 12 |
| 23:42:34 – 23:42:54 | Continuación del reposo | 2 · 2 | 4 |

La ficha de Olvan mostró **5,27 s de consulta y 4,17 s de cálculo** con Worker.
Los 1,10 s restantes incluyen espera y comunicación. El [visor](../../rainmapper_core/viewers/prediction-map/prediction-mode.js#L478-L523)
empieza a medir justo antes de enviar la consulta. La captura anterior
corresponde a otro punto, por lo que estos tiempos no permiten atribuir
una variación de velocidad al cambio de versión.

El sondeo por segundo apareció hacia las 23:39:00 y cesó hacia las 23:41:29.
Entre dos aperturas transcurrieron 4,204 s, desde el segundo 55,461 hasta
el 59,665 de la toma. El intervalo es compatible con el cálculo. La vuelta al
reposo concuerda con los [120 s de actividad que renueva una petición Worker](../../rainmapper_core/mushroom_map_queries.py#L97-L132).

El registro de Docker del worker mostró un `URLError` en el canal del mapa
a las 23:41:24,880, después de entregar la ficha. El canal se recuperó a
las 23:41:26,905 tras un intento fallido. Se desconoce la causa. A las
23:42:24, la última entrada en `diagnostics/runtime_anomalies.jsonl`
era anterior a la prueba.

## Alcance

Se contaron en el Mac las aperturas TCP hacia el puerto 8100 de la Pi.
Se excluyeron retransmisiones por puerto de origen y secuencia. Solo se
leyeron cabeceras, sin guardar paquetes. El recuento excluye las peticiones
del navegador, el coordinador local y los demás servicios de la Pi. Quedan
sin medir los GET de estado del visor y la latencia exacta desde la apertura.
La reducción de conexiones no cuantifica un ahorro de CPU, RAM o E/S física.

El [ciclo programado de las 23:50](ciclo-ha-0.2.346.md) permitió comprobar
la entrega del siguiente trabajo y medir los recursos de la Pi.
