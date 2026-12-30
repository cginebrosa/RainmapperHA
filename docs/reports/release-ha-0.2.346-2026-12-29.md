# Rainmapper HA 0.2.346 · 29/12/2026

## Coste en reposo

Cada cinco segundos el worker 1.1.10 recibe en el latido los canales con
trabajo pendiente. Sólo entonces pide una reserva. El intervalo se mantiene
para que el mapa y los trabajos se puedan reactivar en el siguiente ciclo.
[Protocolo y compatibilidad](../mushrooms/mushroom-worker-multicoordinator-design-es.md).

La tabla resume los primeros 60 segundos de dos ensayos aislados con Docker.
Se usó la misma configuración en ambos, con una cola vacía y sin un ejecutor
de mapa conectado. Se contaron los puertos de origen en el servidor HTTP,
las llamadas a `load_queue` y las escrituras mediante `_write_atomic`.

| Por minuto y coordinador | Código 0.2.345 y worker 1.1.9 | 0.2.346 y worker 1.1.10 |
|---|---:|---:|
| Latidos | 12 | 12 |
| Solicitudes de reserva sin trabajo | 24 | 0 |
| Conexiones TCP | 36 | 12 |
| Lecturas lógicas de la cola | 48 | 12 |
| Escrituras de la cola | 0 | 0 |

La imagen de referencia local llevaba la etiqueta interna 0.2.344. Sus tres
módulos de HA y los tres del worker usados para la comparación coincidieron
por SHA-256 con el código de `2dea2cce`. Las lecturas de la cola son llamadas
del programa. El ahorro de CPU, RAM y E/S física en la Pi queda por medir.

## Asignación y respuesta

Tras el minuto en reposo se encolaron dos pruebas de transporte
`worker_claim_probe` en la pareja aislada, con la API disponible sólo en
loopback. En la segunda se incluyó temporalmente ese tipo de prueba en
`BACKGROUND_JOB_TYPES` dentro del proceso desechable del coordinador para
recorrer el canal de fondo sin lanzar cálculos científicos. El worker usó el
servicio de asignación normal. Los tiempos se midieron en HA desde la primera
respuesta HTTP con el reloj monotónico.

| Canal | Encolado (s) | Reserva (s) | Espera (s) | Fin confirmado (s) |
|---|---:|---:|---:|---:|
| Interactivo | 60,453 | 65,160 | 4,707 | 67,214 |
| Fondo | 67,215 | 70,177 | 2,962 | 72,253 |

Cada prueba generó una reserva y quedó guardada como `complete` al 100 %,
con inicio y fin. El worker registró ambas confirmaciones de entrega y los dos
latidos siguientes volvieron a indicar cola vacía. La demora observada
corresponde a esos trabajos de prueba. No mide la latencia de consultar el mapa.

## Paridad y pruebas

El trabajo se preparó en `fix/worker-heartbeat-claims` a partir de `inicial`
en `2dea2cce`, separado de `feature/map-assistant`. La autorización del usuario
para publicar estaba condicionada al éxito local.

- 121 pruebas dirigidas de cola, servicio, empaquetado, API y mapa. El smoke
  completo de `scripts/smoke-test.sh` terminó correctamente con 2.226 pruebas,
  55 omitidas. Se comprobaron los tres campos de versión y las seis referencias
  de los dos visores tras actualizar los metadatos.
- Se reconstruyeron HA y el worker y se comprobó la imagen en ejecución, la
  ruta de los módulos y su SHA-256 en los contenedores aislados y habituales.
  Coincidieron `mushroom_worker_jobs`, `mushroom_worker_service`,
  `mushroom_worker_config`, `mushroom_worker_registry`, `mushroom_map_worker`
  y `mushroom_map_queries` en los dos, además de `web_server` y
  `mushroom_prediction_map_ui` en HA.
- Las pruebas de servicio cubrieron destinos mixtos, respuestas inválidas
  y entregas pendientes con cola vacía. Las de cola verificaron reservas
  caducadas, exclusión de trabajos ya iniciados, aislamiento por worker y
  confirmaciones de limpieza y descarte en una escritura.
- El cambio se limita a anunciar y recoger trabajos. Se probó esa etapa y el
  retorno sin repetir entrenamiento, precálculo ni un ciclo meteorológico.
  Los datos científicos y sus contratos se mantienen.

## Transición en el Mac

Se recrearon la UI local y el worker privado en ese orden. El endpoint local
`/api/mushrooms/workers/status` mostró primero 1.1.9 y después 1.1.10.
Se conservaron los volúmenes, límites de recursos, red, identidad y las huellas
de las dos configuraciones de destino. `/health` informó de ambos canales libres
y caché válida. Ambos coordinadores autenticaron el GET
`/api/mushrooms/workers/ping`.

Con el mismo worker 1.1.10 y las colas sin trabajos activos, se observaron
12 conexiones a HA local en 60,02 s (tabla TCP del servidor, desde las
23:16:39 CET). Hacia la Pi con 0.2.345 hubo 36 aperturas en 60,19 s,
en 12 grupos de tres (desde las 23:16:52 CET, cabeceras TCP salientes del
worker sin retransmisiones). El fichero `diagnostics/runtime_state.json`
de la Pi indicaba 0.2.345. Es el comportamiento previsto con un coordinador
que todavía no anuncia los canales. No se modificaron ficheros en la Pi.

La ficha de Olvan aportada por el usuario con HA 0.2.345 y worker 1.1.9
mostró 4,54 s de consulta, con 4,19 s de cálculo. La observación anterior
de 36 aperturas en un minuto en reposo a las 23:01 CET concuerda con la
medición durante la transición.

## Publicación y seguimiento

`scripts/build-push-ha-image.sh` terminó con código 0. Se compararon los
dos resultados de `docker buildx imagetools inspect` en GHCR para
`ghcr.io/cginebrosa/rainmapperha:0.2.346` y `latest`.

| Objeto | SHA-256 común |
|---|---|
| Índice | `sha256:baec9d7e07d700e0e4c421867864ff1331fa88b1160bc0b94061e94ea437e0b3` |
| linux/arm64 | `sha256:8caab674fb5346c7539c1f20f2089079a1e35789d9d7db9cb51c033898aa4606` |
| linux/amd64 | `sha256:9f06e85ce7540d7abe3737cc7a58eec5e80650cecb04ed7e57d291b85f063595` |

## Verificación en la Raspberry Pi 4 · 29–30/12/2026

HA 0.2.346 arrancó a las 23:34:55 del 29/12. El mismo worker 1.1.10 pasó
de 36 a 12 conexiones por minuto en reposo. La [prueba del mapa](mapa-ha-0.2.346.md)
confirmó el despertar, la consulta en Olvan y el regreso al reposo con la
ficha abierta. Quedan pendientes el recuento de GET del visor y una prueba
con Local elegido expresamente en HA real.

El [ciclo programado de las 23:50](ciclo-ha-0.2.346.md) terminó con código 0.
El worker recogió el precálculo un segundo después de entrar en cola.
Se verificaron la activación de la revisión 1008, la limpieza y las mediciones
de recursos del ciclo. Una sola ejecución no permite cuantificar el ahorro
de CPU o memoria.
