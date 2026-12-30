# Release HA 0.2.344 — 29/12/2026

## Alcance

Carlos autorizó publicar la imagen en GHCR y se reserva la instalación
en HA real. Se partió de `inicial` en `73eac492`, en un árbol separado del
asistente. La base ya incluye los cambios de retención histórica de
`177d8783` (worker 1.1.7). Se conserva Python 3.11.

El coordinador cierra los lectores locales del mapa tras 60 segundos sin
consultas locales. El plazo cuenta desde que termina la preparación o la
última consulta. Los sondeos del worker no lo reinician. Tras el cierre, el
histórico vuelve a abrir solo meteorología. La predicción puede necesitar
también geografía y modelo. Se liberan los lectores si la preparación inicial
falla. Se mantienen los contratos, el worker, el entrenamiento y el precálculo.
El worker existente conservó su contenedor, hora de arranque y destinos.

[Ensayo inicial, comparación de intérpretes y tiempos históricos](rpi4-lectores-2026-12-29.md).
Queda [pendiente revisar el minuto](../todo.md#L275) con datos de la Pi.

## Validación de HA local

- `./scripts/smoke-test.sh` con el intérprete de la `.venv` del proyecto terminó con
  `Smoke test passed`. La suite Python registró 2.206 pruebas en 134,597 s,
  con 55 omitidas. Después solo se actualizaron la versión, el changelog,
  los seis sufijos de los visores y la documentación.
- Versión 0.2.344 comprobada en `config.yaml`, LABEL y ENV del Dockerfile y
  en los dos visores. Se reconstruyó y recreó `rainmapper-ha-ui` con Compose
  en un proyecto aislado sin red externa, puertos publicados ni programación.
  Se montaron geografía, histórico y modelos locales de solo lectura y se
  utilizó un directorio temporal para los datos mutables. Solo en la copia de
  prueba se ajustó el registro al lote disponible `operational_20260928T005344Z`.
- Imagen local `sha256:c83a8e5c7e7355e21d66e304a6d9d9b7b6cd907b6546041b0dd0bb984e61ea88`.
  Python 3.11.16. Dentro del contenedor coincidieron con el árbol los SHA-256
  de `mushroom_map_queries.py`, `mushroom_map_execution.py`, `web_server.py`,
  `mushroom_prediction_map_ui.py` y los dos `index.html`.
  El SHA-256 del primer módulo fue
  `34a5e74339a70b9ac24b5d2bef480f437995cf3823b586b74c4834ad48ba9889`.
- Prueba HTTP basada en `tests/prediction_map_container_check.py`, adaptada
  al modo local con usuario temporal. Al recrear la imagen, el primer intento
  recibió `ConnectionRefusedError` durante el arranque. Se esperó a que
  `GET /` respondiera 200 y se repitió sobre el mismo contenedor, sin editar
  código. Se comprobaron la autorización, el rechazo de coordenadas inválidas,
  el worker no disponible y la limpieza del usuario de prueba.

| Consulta o estado | Tiempo | Lectores | Memoria anónima (MiB) |
|---|---:|---|---:|
| Preparación finalizada | — | 3 | 557,41 |
| Predicción inicial y repetición | 2,052 s y 1,434 s | 3 | 704,68 |
| Inactividad con consulta de disponibilidad | 60,23 s | 0 | 306,77 |
| Histórico de siete días, 32 filas | 0,818 s | 1 | 453,52 |
| Predicción tras el histórico | 4,045 s | 3 | 770,81 |

Las tres predicciones locales dieron los mismos datos para tres especies,
excluyendo identificadores y medidas de ejecución. Se comprobaron los PID
antes y después. El cliente de prueba estaba dentro del contenedor. La
diferencia de 397,91 MiB en `anon` de `/sys/fs/cgroup/memory.stat` tras consultar
el mapa incluye el efecto del uso previo. El ahorro tras la preparación sin
consultas se midió en un ensayo separado. Falta medir RAM disponible,
intercambio comprimido y tiempos en la Pi. Se desconoce el efecto sobre los
cortes de HA durante una actualización meteorológica.

Tras la última predicción y la salida del cliente de prueba, una segunda
lectura del contenedor a las 18:13:01 CET mostró cero procesos lectores y
184,80 MiB de memoria anónima.

## Observación independiente sobre las conexiones HTTP

En la instalación anterior (0.2.343), el registro Docker situó dos cierres
remotos de conexión unos 136 s después del final correcto de un run. La excepción
`ConnectionResetError` ocurrió al leer la primera línea HTTP. Se reprodujo
en el contenedor local aislado al interrumpir una conexión antes de enviar
la petición. `GET /` devolvió 200 antes y después. Se desconoce la causa de
los cortes reales. Se consultaron registros y estado en modo lectura. Esta
versión no modifica la gestión de errores HTTP.

## Publicación

`./scripts/build-push-ha-image.sh` finalizó con código 0. Se compararon las
dos salidas de `docker buildx imagetools inspect` en GHCR para
`ghcr.io/cginebrosa/rainmapperha`. Los tags `0.2.344` y `latest` coinciden.

| Objeto | SHA-256 |
|---|---|
| Índice | `sha256:7d1c16431e42f06af8509ac685d40fd814784f0b275faa14131d07f23d657901` |
| linux/arm64 | `sha256:a12e738faf04f0742615a0d629db801a4924e9f5698aed19fae92439beb25d84` |
| linux/amd64 | `sha256:8233d72d7faadb437004543587c816b3259943baea17038464479517759bfe00` |

La instalación de 0.2.344 en la Pi queda a cargo del usuario.
