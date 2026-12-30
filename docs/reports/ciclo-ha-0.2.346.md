# Ciclo de las 23:50 en la Raspberry Pi 4

29–30 de diciembre de 2026 · Europe/Madrid · Rainmapper HA 0.2.346 · Worker 1.1.10

**El ciclo programado terminó con código 0 y la revisión 1008 quedó activa.**
Se usaron lecturas puntuales de los registros y metadatos de la Pi desde el Mac.
El planificador de HA inició el ciclo sin intervención manual.

| Hora local | Resultado |
|---|---|
| 23:50:15 | Arranque automático de `all` con origen `schedule`. Revisión anterior 1007. |
| 23:59:17 | Cierre correcto tras 9 min 2 s. Actualización 3 min 30 s, archivado posterior 3 min 58 s y mapas 51 s. |
| 23:59:23 | El ciclo encoló el precálculo semanal de la revisión 1008. |
| 23:59:24 | El worker lo reservó y lo inició. La espera registrada fue de 1 s. |
| 00:02:22 | Precálculo al 100 % tras 2 min 58 s de ejecución. Activación confirmada. |
| 00:09:37 | Limpieza completada, revisión activa igual a la solicitada y ninguna operación ni medición pendiente en el registro de diagnóstico. |

El recibo guardado en el trabajo coincidió con el recibo activo en revisión,
identificador de recibo, identificador de artefacto, SHA-256 declarado y tamaño.
El fichero activo medía 41.234.432 bytes, el tamaño esperado. Se consultó
su tamaño sin transferirlo ni recalcular la huella. La cobertura abarcaba
del 29/12/2026 al 04/01/2027.

La cola de la Pi solo registró el precálculo. El control de «Selección y
comparación» seguía en `ready`, con K=4 preparado y sin valores pendientes.

## Recursos observados

| Momento | RAM disponible en la Pi | Memoria del contenedor | Temperatura |
|---|---:|---:|---:|
| Extremos de los resúmenes durante el ciclo | 1.494,6 MiB mín. | 922,2 MiB máx. | 56,48 °C máx. |
| Al terminar el ciclo | 1.954,2 MiB | 607,4 MiB | — |
| Un minuto después | 1.926,6 MiB | 688,9 MiB | 55,02 °C |
| Diez minutos después | 1.898,9 MiB | 711,8 MiB | 50,15 °C |

Los extremos de las series de `runner_action` y `runner_update` pueden corresponder
a instantes distintos. Ambos resúmenes registraron cero eventos de falta de
memoria (OOM) y cero cierres de procesos por esa causa. El uso medio de CPU
equivale al 68,6 % de un núcleo para `runner_update` y al 3,3 % para
`runner_action`. Miden procesos e intervalos distintos y no representan la CPU
total del host. Un ciclo aislado no cuantifica un ahorro de CPU o memoria.

La telemetría del precálculo registró 146,49 s de cálculo en el worker y
22,29 s para la entrega y confirmación. Dentro de ese último intervalo, la
publicación en HA ocupó 19,98 s. El worker registró 3,85 s de activación.

Tras la entrega, a partir de las 00:04:20, el recuento pasivo del Mac mostró
12 aperturas TCP en 60,37 s, separadas por unos 5,08 s. El patrón de
[reposo del mapa](mapa-ha-0.2.346.md) se mantuvo tras el trabajo.

## Fuentes

- En el recurso compartido de Rainmapper, `last_run.log`, `diagnostics/runtime_state.json`, `diagnostics/runtime_summary.jsonl`, `diagnostics/runtime_metrics.jsonl` y `diagnostics/runtime_anomalies.jsonl`.
- En `mushroom-data`, `mushroom_worker_jobs.json` y `prediction-competing-control.json`.
- En el recurso multimedia, `results/predictor-precompute/desired.json`, `active-receipt.json` y tamaño de `active.sqlite3`.
- En el Mac, `/health`, estado del contenedor y recuento de aperturas al puerto 8100 de la Pi sin almacenar paquetes.
