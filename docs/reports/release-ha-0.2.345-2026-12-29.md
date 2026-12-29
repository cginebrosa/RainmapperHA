# Rainmapper HA 0.2.345 · 29/12/2026

## Cambios para la Raspberry Pi 4

El worker 1.1.9 puede suspender los sondeos del mapa después de dos minutos
sin actividad con los datos sincronizados. La apertura autorizada del mapa,
una consulta o una publicación nueva permiten reanudarlos en el siguiente
latido. Siguen activos los latidos generales y la recogida de trabajos.
Los extremos antiguos conservan el sondeo anterior.

El visor espera hasta ocho segundos por consulta de estado y conserva el
ejecutor elegido. Si el worker rechaza la consulta, el visor muestra el motivo
y permite elegir Local. Tras el ciclo meteorológico, el coordinador prepara
las áreas y revisa el histórico de forma secuencial. Se mantiene la actualización
automática de «Selección y comparación», pendiente de revisión con el usuario.

## Validación antes de publicar

La base de publicación fue `inicial` en `13465e75`. El trabajo se preparó en
`fix/worker-map-backoff`, separado de `feature/map-assistant`. Se reconstruyeron
los dos componentes y se comprobó el código efectivo de HA local y del worker
privado 1.1.9. Coincidieron 18 y 12 archivos respectivamente, incluidas las
rutas de los módulos comprobados. Se conservaron los dos destinos del worker.

- El [ensayo del mapa](../mushrooms/mushroom-worker-multicoordinator-design-es.md#ensayo-local-del-29122026)
  entregó ocho resultados con ocho consultas de estado frente a las 89 del
  ensayo anterior. Se midieron 5,812 s hasta la primera recogida al despertar.
- El [ciclo operativo local](../mushrooms/mushroom-worker-multicoordinator-design-es.md#ciclo-operativo-local-del-29122026)
  terminó con código 0 y cinco estaciones Wunderground sin actualizar de 113.
  Se verificaron la revisión semanal 1008 y las comparaciones de K=2 y K=4.
- `scripts/smoke-test.sh` terminó correctamente con 2.222 pruebas, 55 omitidas.
  Tras la aceptación se verificaron los tres campos de versión y las seis
  referencias de recursos de los visores. El código ejecutable probado se mantuvo.

## Publicación y seguimiento

`scripts/build-push-ha-image.sh` terminó con código 0. En GHCR,
`docker buildx imagetools inspect` devolvió el mismo índice y los mismos
manifiestos para `ghcr.io/cginebrosa/rainmapperha:0.2.345` y `latest`.

| Objeto | SHA-256 |
|---|---|
| Índice | `sha256:95159c5d7b0c7c97a3a1bdb1a1e6ad5c11f90520f22d3bc5d0b9566d25ff0c1c` |
| linux/arm64 | `sha256:b628af6c064ec498c17f7cfa9774e36b08c717d89bc4295aa76a1c66622e57ba` |
| linux/amd64 | `sha256:d112df0c53b517e2cd8f310710e9aac65596149c627ad56e83c8f3409cda6c4d` |

La instalación de la aplicación en HA real queda en manos del usuario.
Tras instalar y recargar el visor, medir en la Pi el tráfico en reposo,
la primera consulta, el uso de memoria y los tiempos durante un ciclo normal.
Las mediciones del Mac son referencias de laboratorio.
