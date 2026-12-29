# Lectores del mapa y memoria en reposo · 29/12/2026

**Decisión provisional.** Mantener **60 s** de inactividad local y revisar el
plazo al medir en la Raspberry Pi 4. La prueba se hizo en el Mac, en el árbol
`fix/rpi4-idle-readers` basado en `73eac492`. No se desplegó en HA.

## Comparaciones históricas en el repositorio

| Tarea | Mac M1 | Raspberry Pi | Cociente Pi/Mac | Alcance |
|---|---:|---:|---:|---|
| [Runner meteorológico](../mushrooms/prediction-map-specification-es.md#L1401) | ~1 min | ~6–7 min | ~6–7× | Observación de uso del 12/09, sin control del estado de caché o de los proveedores |
| [Reconstrucción completa](../mushrooms/mushroom-v0-external-worker-design-es.md#L81) | ~40 s | 284 s | ~7,1× | [Tiempos aportados por el usuario](../decisions.md#L4347) |
| [Predictor en HA 0.2.234](../mushrooms/mushroom-remote-predictor-design-es.md#L261) | 3,6 s | 40,2 s | ~11,2× | Misma entrada del Predictor, dos muestras en M1 y una en HA |

Un [Run all en la Pi](../runtime-diagnostics.md#L800) duró 362,690 s, de
los que 279,793 s correspondieron a la actualización. Tampoco es una medida
de arranque. El [informe del mapa de septiembre](map-worker-real-ha-2026-09-16.md)
recoge 6,76 s en local y 1,88 s totales por worker (0,85 s de cálculo).
No especifica identidad de consulta, caché ni fase de apertura. Ninguno de
estos cocientes permite predecir la penalización de reabrir los lectores.

## Qué se comprobó

El [coordinador](../../rainmapper_core/mushroom_map_queries.py#L203) conserva
la comprobación inicial de disponibilidad. El mismo hilo que atiende la cola
cierra los lectores al quedar libre un minuto. Cada consulta local terminada
reinicia el plazo. Los sondeos del worker no lo reinician. Un fallo inicial
libera también los procesos ya creados. La disponibilidad sigue indicando que
la inicialización fue satisfactoria, sin garantizar que cada proceso siga
residente. [ResidentReader.call](../../rainmapper_core/mushroom_map_execution.py#L70)
los vuelve a crear según la petición.

En un contenedor Linux ARM64 del Mac, con la imagen local reconstruida desde
`rainmapper-app/Dockerfile`, se importó el servidor web y se creó
`PublishedPointExecutor` con `GeographyPublication(start=False)` y `QueryBroker`.
No se inició el servicio completo, el planificador ni el worker. Una CPU, límite
de 768 MiB y 64 tareas, sin red, datos locales de solo lectura y temporales en
memoria. Se leyó `anon` de `/sys/fs/cgroup/memory.stat`, separado de la caché
de archivos. La copia local apuntaba a un lote ausente con sufijo `033636Z`.
Solo en el contenedor se preparó un registro de prueba en `/tmp` con las
referencias del manifiesto local `operational_20260928T005344Z`. No se validó
la equivalencia de estos modelos con los de producción.

- **Python 3.11.16 y dependencias del proyecto.** Tras la inicialización, los
  tres lectores preparados dejaban 395,92 MiB de memoria anónima en el grupo.
  Con sondeos de worker simulados y sin consultas locales, los tres PID
  terminaron y la cifra bajó a 140,79 MiB (−255,13 MiB). Volver a comprobar
  los tres lectores mediante `ready()` tardó 3,314 s y devolvió 395,91 MiB.
- **Consulta de histórico con el minuto real.** La primera prueba de consulta
  falló con `Resource temporarily unavailable` en el lector meteorológico.
  Para repetir se fijaron en 1 los hilos de OpenBLAS, OMP, MKL y NumExpr solo
  en el ensayo. Con el mismo límite de tareas, las cuatro lecturas locales
  devolvieron las mismas 32 filas de siete días a 05/12/2026. La primera
  tardó 0,219 s y la inmediata 0,123 s. Se observó el cierre a los 60,4 s.
  La siguiente tardó 0,773 s y abrió solo meteorología. La repetición tardó
  0,126 s. Se adelantó el reloj del coordinador para verificar el segundo
  cierre (256,14 a 141,29 MiB). No se midió una predicción completa en frío.

## Comparación exploratoria de Python

Una ejecución por configuración. Se adelantó el reloj de inactividad en las
variantes A y B para separar la espera del coste de preparar los lectores.
Los tres procesos incluyen geografía con el Python de GDAL de Debian. El
intérprete de la aplicación se aplica al servidor, meteorología y modelo.

| Python | Paquetes | Con lectores (MiB) | Tras cierre (MiB) | Pruebas dirigidas superadas |
|---|---|---:|---:|---:|
| 3.11.16 | Proyecto | 395,92 | 140,79 | 68/68 |
| 3.11.16 | A | 395,27 | 142,00 | 67/68 |
| 3.14.11 | A | 410,23 | 146,27 | 67/68 |
| 3.14.11 | B | 425,79 | 150,16 | 64/68 |
| 3.15.3 | B | 421,61 | 150,57 | 64/68 |

A mantiene NumPy 2.4.6, PyArrow 25.0.0, scikit-learn 1.9.0, SciPy 1.17.1
y Pillow 12.2.0, con pandas 2.3.3 y lxml 6.0.2. B usa NumPy 2.6.0, PyArrow
27.0.0, scikit-learn 1.10.0, SciPy 1.18.1, Pillow 13.0.0, pandas 3.1.2 y
lxml 6.2.1. Las imágenes 3.14 y 3.15 añadieron `legacy-cgi` solo para la prueba
por la [retirada de cgi](https://docs.python.org/3/library/cgi.html) que afecta
al [servidor](../../rainmapper-app/app/web_server.py#L7).

La selección de `unittest` cubrió la cola del mapa, registros, lector de modelos,
histórico Parquet, Tomap, Meteoclimatic y un adjunto multipart por bloques.
Con A falló el [redondeo de lluvia ausente](../../rainmapper_core/tomap.py#L491)
también en 3.11. Con B fallaron cuatro casos de [fechas de lluvia](../../rainmapper_core/tomap.py#L627)
tanto en 3.14 como en 3.15. El efecto observado depende de las bibliotecas.
No hay evidencia aquí de que migrar el intérprete reduzca la RAM en reposo.

El ahorro observado en Docker sin intercambio no se puede restar del consumo
de la Pi, donde parte de los lectores ya estaba comprimida. Sigue pendiente
[medir el efecto real](../todo.md#L275) y separar los picos del runner de la
memoria retenida en reposo.
