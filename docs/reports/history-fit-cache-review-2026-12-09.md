# Selección histórica y aviso v0 — revisión del 09/12/2026

## Resultado

Las últimas observaciones están persistidas en HA real. Hay dos estados distintos:

- El aviso «Modelo v0 desactualizado · 7 especies» corresponde a cambios de
  observaciones pendientes de incorporar a una reconstrucción de v0.
- «Selección y comparación» falló al necesitar un modelo histórico que no pudo
  quedar disponible en su caché. La caché del worker para HA real tiene
  **63,9444 MiB de modelos frente a un límite de 64 MiB**.

El precálculo semanal de la captura terminó correctamente. El fallo no acredita
pérdida de observaciones ni fallo de ese precálculo. No se han modificado datos
de HA, borrado cachés, aumentado límites, reiniciado el worker ni lanzado trabajos.

## Fuentes y alcance

- Rama `inicial`, HEAD `a58cbb67` (HA 0.2.343). Cambios documentales previos de
  la renovación AEMET conservados.
- Recurso SMB ya montado por el usuario: `//Carlos@100.111.77.48/share`, en
  `/Volumes/share`. Se comprobó el origen antes de leer
  `/Volumes/share/rainmapper/mushroom-data/`. No se montaron recursos ni se usó SSH.
- Worker local existente `rainmapper-worker`, imagen declarada
  `rainmapper-worker:1.1.6`, saludable al consultar Docker.
- Coordenadas de conexión persistidas: primario `http://100.111.77.48:8100`
  (HA real), adicional `http://rainmapper-ha-ui:8100` (local). No se modificaron.
  `coordinator_storage_id` conserva la ruta sin sufijo para el primario y separa
  el adicional; por ello la caché diagnosticada corresponde a HA real.
- Paridad SHA-256 comprobada entre el worktree y cinco archivos efectivos del
  worker: `mushroom_competing_fits.py`, `mushroom_competing_fit_scheduler.py`,
  `mushroom_competing_panels.py`, `mushroom_worker_service.py` y
  `scripts/run-mushroom-competing-history.py`.

## Observaciones y aviso rojo

`mushroom_observations.json` contiene **603 observaciones**. Las ocho últimas
entradas están presentes, incluidas las observaciones recientes de
`lactarius_deliciosus` y `lactarius_sanguifluus`; sus estados son `valid`/`include`.
Esto comprueba su persistencia, no la corrección científica de su identificación.

`mushroom_model_v0_state.json` declara:

- `pending_rebuild_reason: observations_changed`.
- Siete especies: `amanita_caesarea`, `boletus_aereus`, `boletus_edulis`,
  `cantharellus_lutescens`, `hygrophorus_latitabundus`, `lactarius_deliciosus` y
  `lactarius_sanguifluus`.
- Actualización del estado: 09/12/2026 a las **01:26:38**, Europe/Madrid.

El formulario llama a `mushroom_model_state.mark_species_pending` después de que
`store.replace` guarde correctamente una observación. El aviso se construye con
ese estado en `RainmapperHandler.render_mushroom_profiles`; no se construye con
el error del trabajo de selección histórica. Las especies pendientes se acumulan,
por lo que el contador no equivale al número de observaciones recién añadidas.

## Trabajo fallido y trabajos completados

Datos de `mushroom_worker_jobs.json`, horas convertidas a Europe/Madrid:

| Trabajo | Resultado | Inicio–fin de ejecución |
| --- | --- | --- |
| `worker_job_tu6UspWC27x-kLjh` — selección anterior | Completo | 08/12, 23:28:29–23:30:03 |
| `worker_job_CBTOxPLniq5w` — precálculo semanal | Completo, revisión 845, recibo de activación | 09/12, 01:55:09–01:59:50 |
| `worker_job_nxCtwuB4FHcZfZG_` — selección nueva | Fallido | 09/12, 01:59:54–02:01:11 |

El trabajo fallido se creó a las 01:55:52: **4 min 2 s de espera y 1 min 17 s
de ejecución**, sumando los 5 min 19 s de la pantalla. Su error persistido es
`history_fit_cache_budget: cannot defer historical models within the cache limit`.

`prediction-competing-control.json` mantiene `status=failed`, con revisión deseada
`6623a36053e0f648d47ef23d54554048e532e59a5057c40892341651655866d1`, distinta de
la activa anterior `18134fca1435d5ff9142e8ecb08f1f2c520ad8bc7ff8fbb826f9478ab8f6d24a`.
La nueva selección no llegó a sustituir a la anterior.

## Caché y mecanismo del fallo

Consultas SQLite de solo lectura, sin extraer ni deserializar los modelos:

| Medida | Valor |
| --- | ---: |
| Modelos en `historical_fits` | 2.083 |
| Payload acumulado | 67.050.541 bytes |
| Límite de payload (`Fits.MAX_BYTES`) | 67.108.864 bytes, 64 MiB |
| Margen restante | 58.323 bytes, unos 57 KiB |
| Mayor paquete ya almacenado | 215.044 bytes |
| Archivo `units.sqlite` | 167.653.376 bytes |
| Generaciones de comparación conservadas | 51 |
| Recetas `panel_fits` conservadas | 4.062 |

Ruta: `/var/lib/rainmapper-worker/competing-history/units.sqlite`. La caché local
del coordinador adicional es otra: contiene 1.419 modelos y 44.254.753 bytes de
payload; no se ha confundido con la de HA real.

### Qué representan los 2.083 modelos

El número cuenta ajustes históricos serializados, no versiones operativas
distintas. Desglose de las recetas JSON de `panel_fits`, sin cargar modelos:

- **5 versiones:** altitude v2 y biology v3, v4, v5 y v6.
- **11 identificadores de estimador**, combinados con perfiles de variables,
  contratos temporales y ámbito por especie o compartido.
- **266 referencias distintas** de modelo en esas combinaciones.
- **2.083 claves de ajuste**, reutilizadas por **4.062 recetas** de evaluación.
  El bucle histórico ajusta por particiones anuales; la clave también depende de
  las entradas de entrenamiento y del productor/entorno numérico. Por ello una
  referencia puede tener varios ajustes conservados.
- **51 revisiones de comparación** conservadas en `generations`; no confundirlas
  con generaciones de entrenamiento operativo. Las referencias consultadas
  apuntan a un único lote operativo `operational_20260928T033636Z`.

| Versión | Ajustes conservados |
| --- | ---: |
| Altitude v2 | 342 |
| Biology v3 | 590 |
| Biology v4 | 546 |
| Biology v5 | 182 |
| Biology v6 | 423 |

Las recetas conservadas referencian los 2.083 ajustes: **cero ajustes sin referencia
y cero claves referenciadas ausentes**. Una limpieza que sólo busque modelos
huérfanos no liberaría espacio ahora. Primero hay que decidir qué generaciones y
recetas siguen siendo necesarias y liberar sus dependencias de forma coherente.
No se ha determinado aún cuántos ajustes requiere exclusivamente la revisión
activa más la siguiente; el recuento actual no demuestra por sí solo cuántas
configuraciones científicas conviene mantener.

`Fits.write` rechaza memorizar un modelo si supera los límites de serialización,
paquete, payload agregado o presupuesto de SQLite. En ese caso contabiliza
`fits_not_cached`, pero no registra la causa concreta ni el tamaño rechazado.
`Builder.defer` requiere que el modelo exista en esa caché; el scheduler y el
camino secuencial abortan si no pueden diferir su uso. Es una protección deliberada
para evitar reconstrucciones masivas de semanas como alternativa al fallo.

**Hecho comprobado:** presupuesto agregado prácticamente agotado y error de
modelo no disponible para diferir. **Inferencia principal:** un modelo nuevo no
cabe en los 58.323 bytes restantes. El registro conservado no permite identificar
el tamaño del modelo rechazado ni excluir otra guarda de `Fits.write`; no se ha
recalculado para averiguarlo. El código de escritura acumula modelos y no contiene
una política de expulsión de entradas antiguas.

## Corrección propuesta, aún no implementada

1. Añadir diagnóstico acotado del rechazo: causa, bytes usados/libres, tamaño del
   paquete cuando exista, clave y fase; nunca volcar el modelo al log.
2. Definir retención por generaciones y dependencias: proteger modelos necesarios
   para la generación activa y la que se prepara, y retirar sólo referencias y
   entradas antiguas que ya no sean necesarias. No borrar `units.sqlite` completo.
3. Propuesta inicial sustituida por la revisión de opciones siguiente: el usuario
   autoriza ampliar el presupuesto si hace falta. Se combina retención con
   128 MiB de modelos, dentro del techo de 256 MiB de `units.sqlite`, y la prohibición
   de una expansión cartesiana de semanas como fallback. El procesamiento por
   bloques queda como opción futura si el conjunto imprescindible supera esos
   presupuestos, no como trabajo iniciado.
4. Probar presión de caché, reanudación, generaciones sucesivas y referencias
   activas. La corrección afectará al worker: reconstrucción/paridad y validación
   local aplicables antes de una eventual release. El usuario lanzará los
   trabajos operativos necesarios.
5. Tratar aparte la reconstrucción v0 pendiente y su aviso. No limpiar sus siete
   marcas sólo para ocultar el indicador ni asumir que ejecutar selección las borra.

## Validación de esta revisión

Dos pruebas existentes dirigidas, ejecutadas con `.venv/bin/python -m unittest`:
`test_fit_budget_does_not_remove_units_and_corruption_is_rejected` y
`test_cache_pressure_cannot_trigger_a_cartesian_week_rebuild`, ambas de
`tests.test_mushroom_competing_fits.FitReuseTests`. **2 pruebas, 0,169 s, OK**.
Validan las guardas actuales con fixtures temporales; no arreglan ni reproducen
todo el trabajo real. No se ejecutó el smoke completo para este trabajo documental.

Recibo privado, sin credenciales ni modelos:
`local/evidence/history-cache-review-20261209/diagnosis.json`. Incluye los metadatos
consultados, tres trabajos, el estado v0, los recuentos y las huellas efectivas.
Los temporales de las pruebas se eliminaron automáticamente.

## Opciones y corrección local — revisión posterior del 09/12

El usuario acepta corregir la retención y permite ampliar los 64 MiB si es
necesario. Lectura adicional del worker a las 03:15 CET, sin entrenar, recalcular,
deserializar modelos ni modificar sus bases de datos. Se verificaron los hashes
de las tres generaciones leídas y se consultaron sólo claves/tamaños de modelos.
Recibo: `local/evidence/history-cache-review-20261209/retention-options.json`.

### Medición y decisión

- 51 historias guardadas; 2.083 modelos, **67.050.541 bytes / 63,9444 MiB**.
- La última historia `527cd910…ff1f` declara como evidencia la revisión activa
  `18134fca…24a` de HA. Necesita **1.617 modelos / 48.976.409 bytes / 46,7075 MiB**.
  Todas sus unidades y modelos existen; ninguna referencia ausente.
- Las tres últimas historias tienen exactamente el mismo conjunto de modelos.
  Fuera de él quedan **466 modelos / 18.074.132 bytes / 17,2368 MiB**.
  No se concluye que esos 466 sean inútiles para cualquier petición futura;
  pertenecen a la caché que se puede retirar al dejar de conservar sus historias.
- `units.sqlite` mide **167.653.376 bytes**: los modelos no son todo el fichero.
  Las 5.345 unidades suman 67.972.595 bytes de payload y los inputs meteorológicos
  24.032.940 bytes. Las 1.617 unidades de la última historia suman 12.033.963 bytes.
  Retirar registros libera páginas para reutilización; no reduce el tamaño físico
  del archivo sin compactarlo. No se ejecuta `VACUUM`.

| Opción | Valoración |
| --- | --- |
| Retención y mantener 64 MiB | El conjunto actual cabe, pero deja unos 17,29 MiB para un reemplazo mientras se conserva el anterior. |
| Subir a 128 MiB sin retención | Aplaza la acumulación; no corrige su causa. Descartada. |
| **Retención y 128 MiB** | Elegida: dos conjuntos disjuntos del tamaño actual sumarían **93,415 MiB**, dejando unos 34,59 MiB. |
| 256 MiB de modelos o sin límite | No justificado; competiría con unidades e inputs dentro del techo de `units.sqlite`. |
| Procesamiento por bloques | Rediseño posible si los conjuntos necesarios superan el presupuesto; no hace falta introducirlo en esta corrección. |

Los 93,415 MiB son una **estimación de transición**, no el tamaño medido de la
selección fallida ni una garantía para cualquier dataset futuro. Los modelos
compartidos se cuentan una sola vez. Los 128 MiB limitan bytes comprimidos en
disco del worker; no reservan 128 MiB de RAM ni aumentan límites de HA real.

**Aclaración de límites:** los 128 MiB están incluidos en los **256 MiB de
`units.sqlite`**, no se suman a ellos. Existe otra base, `comparison.sqlite`,
con **96 MiB** de límite independiente. Son **352 MiB entre los dos archivos
principales por coordinador**; no es el límite de todo el volumen del worker ni
incluye diarios transaccionales y otros datasets. La expresión anterior «límite
total SQLite de 256 MiB» era imprecisa: ese techo corresponde sólo a `units.sqlite`.

### Implementación preparada

- `mushroom_competing_retention.py`: máximo dos historias privadas en reposo;
  durante una nueva preparación, última completada más preparación actual.
  Al reabrir el mismo trabajo, conserva las unidades publicadas en su diario.
  Un trabajo diferente retira el avance abandonado. Una unidad aún no anotada
  cuando se interrumpe puede necesitar repetirse al reanudar.
- La migración de cachés antiguas usa el orden de inserción de sus últimas
  historias guardadas, porque no tenían diario de finalización. Después se
  registra la finalización sólo tras validar comparación y salida. Esto acredita
  finalización **local**, no recepción/promoción en HA. La evidencia ya publicada
  en HA nunca se elimina; una historia privada retirada requerirá reconstrucción
  si se solicita otra vez. En esta inspección la historia más reciente coincide
  con la evidencia activa de HA.
- La retirada transaccional abarca generaciones, paneles, recetas, unidades,
  alias y modelos sin referencias conservadas; no borra SQLite completo. Primero
  valida los metadatos retenidos; no deserializa pesos. Conserva inputs de tiempo
  y sus límites existentes. Los paneles contabilizan páginas usadas y reutilizan
  las liberadas. El progreso informa recuentos y bytes liberados/retenidos.
- `mushroom_competing_fits.py`: default **128 MiB**; variable de entorno del
  contenedor `RAINMAPPER_HISTORY_FIT_CACHE_MIB=64` permite volver a 64. Sólo se
  aceptan 64 o 128. Compose propaga esa variable con default 128; no se ha
  recreado ningún contenedor. Se mantienen 32 MiB de modelo sin comprimir,
  8 MiB de paquete, 256 MiB de SQLite y reserva de 32 MiB para otros registros.
- El error distingue tamaño individual, serialización, suma de modelos y reserva
  de la base de datos, con tamaños y límites. No hay fallback a recrear todas las
  semanas. Se admite el procedimiento anterior de HA 0.2.343 para reutilizar
  unidades exactas; huella meteorológica idéntica entre worktree y worker:
  `f2031581c6ef56c751fe002d6c614a5c3ea237194a7964fe1c33f9a00a3b05f2`.

Al terminar la implementación, la corrección estaba sólo en el repositorio local,
pendiente de commit y del
circuito de reconstrucción/paridad/aceptación previo a publicación. No se ha
reconstruido ni reiniciado el worker, limpiado su caché, cambiado coordinadores,
relanzado la selección fallida ni actualizado HA real.

Validación del código definitivo: **142 pruebas** de `test_mushroom_competing*.py`,
incluidas nueve específicas de retención, en **15,336 s**, y **7 pruebas** de
`tests.test_mushroom_worker_packaging` en **0,015 s**; ambas ejecuciones OK.
No se ejecutó el smoke de release ni se presentó esta validación como aceptación
de imágenes reconstruidas. Temporales de los fixtures retirados automáticamente.

Consulta posterior sobre despliegue: **basta actualizar el worker**. El HA local
efectivo conserva el procedimiento `a8b31f5b7be370026a8d16fd3bf1e5ebf06071cd53c46e89091a52e826e70421`,
incluido en `COMPATIBLE_V2_JOB_PROCEDURES` del runner nuevo. No cambia el contrato
de resultados ni se necesita modificar el receptor HA. Prueba dirigida repetida:
`RunnerTests.test_parquet_inputs_temporal_fits_sqlite_reuse_and_bounded_delivery`,
1 prueba, 1,853 s, OK, incluyendo trabajo v2 del coordinador anterior sin refit.
En esa comprobación quedaba pendiente reconstruir y validar la imagen del worker;
todavía no se había actualizado ningún componente.

## Actualización autorizada del worker 1.1.7 — 09/12/2026

Tras «pues adelante» se reconstruyó la imagen canónica `rainmapper-worker:1.1.7`
y se recreó el servicio existente. No se creó otro worker, imagen auxiliar ni
volumen de prueba. HA local y HA real no se actualizaron.

- Imagen efectiva:
  `sha256:39290c6ab1295534842e304cfc037fdcb703549e15c351cab3d1a5ee47d403b0`.
- Procedimiento efectivo del worker:
  `d5b4fe66828d16d7677330ade5a2b74092b691503d965865747e8cfa12a5c772`.
- Paridad SHA-256 de los siete archivos de implementación afectados comprobada
  antes de arrancar el servicio y repetida en el contenedor final.
- Python 3.11.16, NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.0, PyArrow 25.0.0
  y pandas 2.2.2: versiones iguales a las del worker anterior.
- `RAINMAPPER_HISTORY_FIT_CACHE_MIB=128` efectivo. Se conservan cuatro CPU,
  8 GiB de memoria, red, puertos y ambos montajes originales.

**Validación.** `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` terminó OK:
2.204 pruebas Python en 108,189 s, 55 omitidas; también pasaron los validadores,
fixtures y comprobaciones de shell/diff del smoke. Dentro de la imagen reconstruida,
como UID 10001, pasaron **24 pruebas en 6,463 s** de
`tests.test_mushroom_competing_retention`, `tests.test_mushroom_competing_fits` y
`tests.test_mushroom_competing_runner`. Incluyen trabajo v2 del procedimiento
anterior de HA, reutilización de modelos y retención; usan fixtures temporales,
no las bases operativas. La copia temporal de tests desapareció al recrear el
servicio normal; se comprobó que `/app/tests` ya no existe.

**Destinos conservados.** Misma identidad `worker_1a9a232c20fe2ee2`; configuraciones
sin cambios antes/después, incluyendo sus credenciales:

| Configuración | Destino | SHA-256 del archivo |
| --- | --- | --- |
| Primaria | `http://100.111.77.48:8100` | `5a9d558d8237c843502ee8d19791e009f30707df972224fe6919fbc027a46b10` |
| Adicional HA local | `http://rainmapper-ha-ui:8100` | `22055bcf85d410f42a24e2d347467fd8f4e78499f47618f768dfeb26730cc5c0` |

El contenedor final se observó **healthy**, versión 1.1.7, ambos carriles libres.
`manage-mushroom-worker-config.py check-all` confirmó autenticación/acceso al
coordinador real. El coordinador adicional local respondió
`Rainmapper rejected the worker credentials.` No se cambió su credencial ni se
reemparejó. Su archivo local de credenciales conserva mtime del 17/08/2026 y el
procedimiento efectivo de HA local sigue siendo `a8b31f5b…0421`. Por tanto, la
compatibilidad de esta imagen con ese procedimiento está comprobada mediante
fixtures, pero **no se acredita un circuito operativo de recepción/promoción en
HA local en esta actualización**. La comprobación de conexión real no equivale
a haber repetido y completado la selección fallida.

**Aplicación de la retención.** Reiniciar el worker no limpia las bases. El
usuario inicia selección/comparación desde HA real; ese trabajo aplica
la retención y utiliza el presupuesto nuevo. Codex no lanzó reconstrucción,
entrenamiento, precálculo ni selección operativa. El aviso de siete especies v0
pendientes sigue siendo un asunto separado.

Recibos privados sin secretos en
`local/evidence/worker-1.1.7-20261209/{before,after}.json`. Overlay temporal de
validación retirado. Cambios del repositorio aún sin commit/push;
la imagen es local y no se publicó en un registro remoto.

## Resultado de la selección iniciada desde HA real

Durante el cierre apareció `worker_job_DWG-34L9MVocwiv-`, sin que Codex iniciara
ningún trabajo. Se siguió mediante metadatos ya persistidos y terminó
**complete, 100 %, sin error**. Tiempos del registro HA: inicio 03:30:24 y fin
03:32:31 CET del 09/12, **127 s**; el resultado comunica 124 s de cálculo.

`prediction-competing-control.json` de HA real confirma **ready**, revisión activa
igual a deseada `6623a36053e0f648d47ef23d54554048e532e59a5057c40892341655866d1`,
K=4 preparado y ninguna K pendiente. El recibo del mismo trabajo contiene
`artifact_sha256=ed083520c40865b7adb8a3f7334010643f84498b151b17c2b47efb3d4ebc1684`.
Esto comprueba recepción y activación mediante el coordinador existente.

El evento inicial de retención retiró **466 modelos / 18.074.132 bytes
(17,2368 MiB)**, conservando 1.617 modelos necesarios. Después de preparar la
historia nueva, la consulta SQLite de solo lectura confirma:

- **Dos historias** y dos entradas de finalización.
- **1.866 modelos / 59.890.431 bytes (57,1160 MiB)** frente a 128 MiB.
- `units.sqlite`: 167.653.376 bytes físicos, 14.552 páginas libres; ocupación
  de páginas **103,0430 MiB**. Se reutilizó espacio sin compactar el archivo.
- `comparison.sqlite`: 41.000.960 bytes físicos, 8.103 páginas libres;
  ocupación de páginas **7,4492 MiB**.

El trabajo que falló originalmente no se modifica ni se borra: el nuevo completa
la misma revisión deseada. Este resultado valida la corrección para la carga
actual, sin garantizar que toda carga futura quepa. Recibo privado:
`local/evidence/worker-1.1.7-20261209/operational-result.json`.
