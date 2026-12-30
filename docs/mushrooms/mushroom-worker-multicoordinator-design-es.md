# Worker multicoordinador

## Recogida de trabajos · HA 0.2.346 y worker 1.1.10

El latido de cada coordinador incluye en su respuesta `claim_lanes`. El valor
es una lista de cero a dos nombres, `foreground` y `background`. Aumenta la
respuesta JSON entre 19 y 45 bytes con el formato de `send_json`. No contiene
identificadores de trabajo ni datos del mapa.

- En [HA](../../rainmapper-app/app/web_server.py#L12345), bajo `RUN_LOCK`,
  [una lectura de la cola](../../rainmapper_core/mushroom_worker_jobs.py#L2209)
  basta para procesar confirmaciones de limpieza y descarte e identificar los
  canales con trabajo para ese worker. Las confirmaciones se guardan juntas.
  Una reserva vencida sin inicio vuelve a anunciarse. Sólo `claim_next` puede
  devolverla a la cola y conceder una nueva reserva.
- En el [worker](../../rainmapper_core/mushroom_worker_service.py#L2951),
  cada canal libre pide trabajo a los destinos que lo anuncian en ese ciclo.
  Una lista vacía evita ambas peticiones. Un valor ausente o inválido conserva
  la consulta de los dos canales. Los resultados pendientes de entrega se
  reintentan aunque la lista esté vacía.
- Un trabajo que llega después de la lectura se anunciará en el siguiente
  latido. La espera depende de la cadencia configurada de cinco segundos,
  de la red, de los demás destinos y de si el canal está libre. El reposo
  y la reactivación del mapa conservan su propio mecanismo.

[Pruebas locales y publicación](../reports/release-ha-0.2.346-2026-12-29.md).
En la Pi se verificaron el [regreso a 12 conexiones por minuto en reposo](../reports/mapa-ha-0.2.346.md)
y la [entrega del precálculo del ciclo de las 23:50](../reports/ciclo-ha-0.2.346.md).

## Reposo del mapa en la Raspberry Pi 4 · HA 0.2.345 y worker 1.1.9

El propósito es que un mapa desocupado no añada peticiones periódicas a la Pi.
Rainmapper y el worker usan la petición de permisos que el visor ya hace
al abrirse. No se guarda un registro de usuarios activos.

1. Al arrancar, el worker anuncia `map_idle_v1` en la petición normal del mapa.
   Rainmapper comprueba que ya tiene los datos correctos y que no hay consultas
   pendientes. Concede el reposo con `map_idle: true`.
2. El worker deja de enviar `poll` y `busy` al mapa de ese coordinador. En sus
   latidos habituales indica que el hilo sigue vivo y en reposo. Este indicador
   booleano añade 18 bytes al JSON con espacios y 16 al compacto. El coordinador
   contrasta en memoria las dos huellas de las publicaciones con las de la
   última consulta válida. No abre ficheros para esta comprobación.
3. Una apertura autorizada de predicción o histórico, o una consulta dirigida
   al worker, activa un único plazo de 120 s compartido por los usuarios. En el
   próximo latido se omite el permiso de reposo y el worker reanuda el sondeo.
   Un cambio de publicación también lo despierta para sincronizar. El latido
   se configura cada 5 s en Compose. El transporte y otros destinos pueden
   añadir demora.
4. Mientras se usa el mapa, el worker espera un segundo entre vueltas. Cuando
   vence el plazo y no queda trabajo del mapa, vuelve al reposo. Un cambio de
   datos por sí solo no abre la ventana de uso interactivo.

El worker vuelve a comprobar el mapa si pasan 10 s sin confirmación. Un hilo
que lleva 3 s sin actualizar su estado deja de acreditar reposo. Se mantiene la
caducidad de 15 s del coordinador y la espera progresiva por errores. Con una
versión antigua en cualquiera de los extremos se conserva el sondeo anterior.
Las comprobaciones de publicaciones, los latidos y las peticiones de trabajos
generales siguen funcionando. El reposo se limita al canal del mapa.

### Visor, cola y ficheros

- [El visor](../../rainmapper_core/viewers/prediction-map/prediction-mode.js)
  usa el mismo GET de estado con `?wait=1` (7 bytes de URL). Predicción,
  detalle de aplicabilidad e histórico conservan el retardo inicial y el plazo
  global. La [cola](../../rainmapper_core/mushroom_map_queries.py) admite una
  espera de hasta 8 s por consulta, con un máximo de ocho. Al recibir resultado,
  error o cancelación despierta sólo a quien espera esa consulta. También
  despierta al caducar o cerrar. Cada espera ocupa un hilo HTTP y no mantiene
  el bloqueo de la cola. Las peticiones antiguas siguen contestándose al momento.
  El [manejador](../../rainmapper-app/app/mushroom_prediction_map_ui.py)
  comprueba titular y permisos antes y después de esperar.
- Con Worker seleccionado, un rechazo muestra el motivo sin repetir el cálculo
  en la Pi. Un worker preparado pero con su turno ocupado puede aceptar cola.
  Si se llenan los ocho huecos, se rechaza la siguiente petición con HTTP 429.
  La opción Local sigue disponible y se respetan las preferencias guardadas.
  Esta decisión corresponde al visor actualizado. Un cliente antiguo puede
  seguir solicitando Local explícitamente al servidor.
- Las publicaciones del mapa y de geografía revisan sus entradas cada 10 s
  en reposo y cada 2 s con actividad. Pasar a activo interrumpe la espera.
  Una referencia solicitada sigue comprobando los ficheros al momento y
  rechaza datos pendientes de actualizar. El hilo de ejecución local se
  despierta por evento, por el plazo del lector o para limpiar cada 10 s.
- Tras el runner, el [coordinador](../../rainmapper-app/app/web_server.py)
  prepara las áreas y después revisa el histórico en el mismo hilo de fondo,
  incluso si falla el primer plan. Las peticiones manuales conservan la
  planificación asíncrona anterior. El [plan de áreas](../../rainmapper-app/app/mushroom_predictor_ui.py)
  usa una lectura común sin retener predictores por especie y respeta las
  respuestas ya preparadas. El módulo numérico se mantiene idéntico porque
  su contenido forma parte de la revisión del histórico.

### Ensayo local del 29/12/2026

Se reconstruyeron `rainmapperha:adaptive-lab` y `rainmapper-worker:adaptive-lab`
en el mismo árbol. En dos contenedores sin acceso a la LAN se compararon
13 archivos de HA y 7 del worker, además de las rutas y huellas de los módulos
importados. Se usaron el servidor HTTP y el servicio del worker con identidad,
perfil y cálculo de prueba. Se aisló la cola de trabajos generales. La prueba
[de reposo](../../tests/test_mushroom_map_queries.py#L226) cubre una hora con
reloj simulado y el segundo coordinador sin la extensión.

En tres intervalos estables de latido se contaron cero sondeos completos.
Tras cambiar el perfil de prueba se comprobó la resincronización. Al abrir
el mapa, la primera petición de recogida llegó a los 5,812 s y el resultado
se entregó con HTTP 200. Las dos vueltas siguientes fueron de 1,010 y 1,008 s.
Los cinco segundos de latido no garantizan la espera máxima.

Con un worker y ocho peticiones de predicción distintas a la vez se midió
la misma API primero con GET cada 400 ms y luego con espera acotada. Los
clientes HTTP de prueba compartieron identidad y enviaron identificadores
distintos. La [prueba de cola](../../tests/test_mushroom_map_queries.py#L323)
usa ocho titulares distintos y comprueba la cancelación y el aislamiento.

| Métrica del ensayo | GET inmediato | GET con espera |
|---|---:|---:|
| Respuestas entregadas | 8 | 8 |
| Novena solicitud con la cola llena | 429 | 429 |
| GET de estado | 89 | 8 |
| Última entrega desde el inicio de la tanda | 8,155 s | 7,947 s |
| CPU del proceso de ensayo, clientes incluidos | 193,2 ms | 54,1 ms |
| Incremento de RssAnon al terminar | 276 KiB | 116 KiB |
| Incremento de write_bytes del proceso | 0 | 0 |

Una tanda por modalidad en el mismo proceso. La CPU incluye el generador de
peticiones y los contadores de escritura son del proceso. La prueba mide el
tráfico de espera y el límite de la cola, sin medir la capacidad de cálculo
científico ni el desgaste del SSD de la Raspberry.

En otra prueba de planificación se utilizó una CPU, límite de 768 MiB y
datos locales de solo lectura con el manifiesto ya publicado. Se comparó
`rainmapperha:postrun-lab` con la candidata. En dos vueltas de cada una
coincidieron las huellas SHA-256 de identidad y áreas (10 especies, 141 pares)
y de especificación y dependencias del histórico. En la primera vuelta,
el incremento de memoria anónima fue de 71,76 y 38,64 MiB, el tiempo de
2,095 y 1,277 s y los predictores retenidos pasaron de 10 a 0. En la
segunda, el incremento acumulado desde el arranque fue de 76,26 y 55,80 MiB.
Se ensayaron los dos planes con dos hilos y con uno. En las imágenes se
probaron también el contrato de áreas, lotes sintéticos y publicación en
dos fases. Se ejecutaron 11 pruebas dentro de la imagen del worker y dos
dentro de HA. `tests/prediction_map_browser_check.mjs` terminó en Chrome
con 69 peticiones de demostración y 16 de histórico. El smoke final de
`scripts/smoke-test.sh` registró 2.222 pruebas, 55 omitidas y cero fallos.
Se verificaron los dos destinos y la identidad del worker en uso antes y
después del ensayo. El contenedor siguió en 1.1.7 sin reinicio.

### Ciclo operativo local del 29/12/2026

Tras el ensayo aislado, el usuario autorizó ejecutar una actualización en el
Mac con datos descargados de la Pi. Se verificaron los dos destinos del worker
M1 Personal 1.1.9 y la paridad de 18 archivos de HA local y 12 del worker con
la rama `fix/worker-map-backoff`. Las horas siguientes corresponden a Madrid.

| Etapa | Inicio | Fin | Resultado |
|---|---|---|---|
| Actualización meteorológica | 22:03:41 | 22:05:43 | Código 0. Wunderground actualizó 108 de 113 estaciones. |
| Precálculo semanal | 22:05:45 | 22:08:39 | Revisión 1008 activa del 29/12 al 04/01. |
| Selección y comparación | 22:08:40 | 22:12:06 | Se añadió K=2 y se conservó K=4. Sin pendientes. |

Los tiempos de los trabajos excluyen la espera en cola. Los dos terminaron al
100 % y completaron la limpieza. Se contrastaron los recibos con los archivos
activos y se verificó el estado en `/api/mushrooms/workers/status`. Los datos
proceden de cuatro archivos de `docker-data` del Mac, `last_run.log`,
`diagnostics/runtime_summary.jsonl`,
`mushroom-data/mushroom_worker_jobs.json` y `mushroom-data/prediction-competing-control.json`.

A las 22:22 HA real seguía en 0.2.344 según `diagnostics/runtime_state.json`.
Tras la aceptación se [publicó 0.2.345 en GHCR](../reports/release-ha-0.2.345-2026-12-29.md).
El usuario instaló 0.2.345. Se observaron 36 conexiones por minuto en reposo
y una consulta en Olvan de 4,54 s con 4,19 s de cálculo.

## Antecedentes

**Ensayo local del 29/12/2026.** El candidato 1.1.8 introduce esperas por
coordinador en el canal de mapas. Durante la espera se omiten tanto el sondeo
como el aviso de ocupado. El primer fallo, los recordatorios cada cinco
minutos como máximo y la recuperación se registran por separado para cada
destino. [Validación y límites](../reports/rpi4-worker-y-memoria-2026-12-29.md).

**Actualización de diseño 09/12/2026:** el aislamiento y los presupuestos de la
caché histórica se concretan en [4.1](#41-retención-histórica-por-coordinador--09122026).
Corrección instalada en el worker 1.1.7 con paridad y pruebas en su imagen. Las
referencias de versiones/despliegue de la introducción son históricas.

Estado: **runtime multicoordinador implementado y probado; administración CLI
incompleta y pendiente de versionado/despliegue**

Fecha: 2026-08-17
Actualizado: 2026-09-15 (reparto de canales; contexto de despliegue anterior histórico)

Este documento define la evolución del worker externo para que una misma
instalación física pueda permanecer emparejada simultáneamente con varios
coordinadores Rainmapper. El primer caso de uso es el worker M1 atendiendo al HA
real de la RPi4 y al HA local de laboratorio sin cambiar su URL persistida, sin
reemparejarlo en cada prueba y sin crear un worker o volumen temporal.

El worker publicado `1.0.41` sigue siendo monocoordinador. La implementación
multicoordinador está en prueba local con la imagen separada
`rainmapper-worker:multicoordinator-test`; todavía no es una release. Nada de lo
descrito aquí autoriza a modificar las URLs o credenciales de un worker ni a
desplegarlo en HA real.

## 0. Relación con los demás documentos

Este es el documento principal de arquitectura, operación, emparejamiento y
validación del **worker multicoordinador**. No debe confundirse con
`mushroom-ml-multiversion-runtime-spec-es.md`, que define la convivencia de las
versiones científicas V2--V6 dentro del Predictor. El transporte y el contrato
histórico del worker externo se describen en
`mushroom-v0-external-worker-design-es.md`.

Por tanto son dos dimensiones independientes:

- **multicoordinador**: un mismo proceso worker atiende a varios HAs;
- **multiversión**: un mismo runtime Predictor contiene y compara varias
  versiones científicas.

El worker multicoordinador ejecuta trabajos multiversión, pero el número de
coordinadores no cambia los perfiles, modelos ni reglas científicas.

## 1. Decisiones vinculantes

1. Una instalación conserva un único `worker_id`, un único volumen persistente
   y una única caché de datasets, aunque atienda a varios coordinadores.
2. Cada coordinador tiene URL, token, estado y referencia de secreto propios.
   Un token nunca se comparte entre coordinadores.
3. El worker inicia todas las conexiones y mantiene heartbeat y consulta de
   jobs independientes con cada coordinador activo. No se abre una UI ni un
   puerto de administración en el worker.
4. Se conservan dos carriles como recursos globales del worker. Desde el
   incremento local del 15/09/2026, reconstrucción, entrenamiento base,
   entrenamiento multiversión (operativo o benchmark) y precálculo comparten
   **background**. **Online/foreground** atiende predicción interactiva y el
   mapa; sus sondas de diagnóstico conservan el canal anterior. Como máximo
   puede ejecutarse un trabajo por carril en toda la instalación, aunque haya
   varios coordinadores. Un entrenamiento y un precálculo esperan turno en
   background; el mapa puede calcular mientras uno de ellos se ejecuta.
5. Cuando un carril queda libre, el worker consulta coordinadores aptos con una
   política justa y determinista, inicialmente round-robin por carril. La
   indisponibilidad de uno no bloquea a los demás.
6. Todo job queda ligado a su coordinador de origen. Snapshot, progreso,
   control, resultado, receipt y limpieza solo se intercambian con ese origen.
7. La actualización completa mantiene tres jobs enlazados —reconstrucción, ML
   v0 y V2–V6— y una única promoción de la generación completa en el
   coordinador de origen.
8. Emparejar un coordinador nuevo **añade** una entrada; no sustituye ni
   modifica las existentes. La migración desde el formato actual debe conservar
   exactamente la URL y el token ya instalados, sin exigir pairing nuevo.

## Reparto de canales — incremento del 15/09/2026

`mushroom_worker_jobs.claim_next` selecciona por tipo de trabajo al reclamar:
`worker_candidate_rebuild`, `worker_ml_train_v0`, `worker_ml_multiversion_v1` y
`worker_predictor_precompute_v1` van a background. No añade manifiestos, hashes,
archivos de caché ni transporte. Los trabajos en cola adoptan la regla nueva
sin migración; el historial y los trabajos ya iniciados no se reescriben.

Tras completar reconstrucción o entrenamiento base, el siguiente sondeo del
mismo carril prefiere el coordinador de esa cadena. Se conservan las dependencias:
reconstrucción → ML base → ML multiversión; HA verifica los resultados y realiza
la promoción conjunta. No se añade un cuarto trabajo de promoción al worker.
La preferencia de coordinador no reserva background durante la preparación del
sucesor ni altera el orden de la cola: otro trabajo apto puede tomar ese turno.
El siguiente intento se realiza en el sondeo habitual cuando el carril esté libre.

La decisión de asignación reside en **HA/coordinador**. Actualizar solo el worker
no cambia las asignaciones de un HA antiguo: hasta actualizarlo puede seguir
entregando entrenamiento en foreground. La preferencia de cadena respeta el
carril recibido también durante esa transición. No se modifica ni redirige su URL.

Pruebas dirigidas: API de claim, cola con los tres tipos pesados y benchmark,
Predictor reclamable mientras background está ocupado, precálculo en background,
servicio real con HTTP simulado que conserva el coordinador entre pasos, y pruebas
existentes de exclusión del slot online del mapa. El fixture del servicio sustituye
transporte y procesos científicos; no entrena ni prepara una semana real. El
circuito científico completo para release sigue pendiente de aceptación explícita.

## 2. Límite configurable

El límite no está ligado a dos coordinadores. La configuración
persistente del worker tendrá el parámetro local `max_coordinators`, con valor
predeterminado **4** y rango permitido de **1 a 16**. Se cambia explícitamente
con `config set-limit --max-coordinators N` o al arrancar mediante
`--max-coordinators N`.

El límite cuenta coordinadores activos o temporalmente inaccesibles que aún
conserven credencial. Las entradas revocadas y eliminadas no cuentan. Intentar
añadir otra cuando se alcance el límite falla antes de persistir cambios y
explica que hay que revocar u olvidar una asociación existente, o ampliar de
forma explícita `max_coordinators`.

Reducir `max_coordinators` por debajo del número de asociaciones que aún
conservan credencial también se rechaza de forma atómica. El worker mantiene el
valor anterior y no elige, elimina ni desactiva coordinadores por su cuenta; el
mensaje indica el recuento actual y cuántas asociaciones deben revocarse u
olvidarse antes de repetir el cambio.

Con dos coordinadores el coste de heartbeat y polling es despreciable frente al
cálculo. El límite sigue siendo útil para acotar credenciales, tráfico,
diagnóstico y errores de configuración; no es un límite de rendimiento ni de
jobs concurrentes.

## 3. Configuración y secretos

Para reducir el riesgo sobre el coordinador real ya instalado, su configuración
actual no se migra ni se reescribe. Continúa en `config/coordinator.json` y su
credencial en `secrets/coordinator-token`. Los coordinadores adicionales se
guardan en `config/additional-coordinators.json`:

```text
max_coordinators: 4
coordinators:
  - coordinator_id
    label
    rainmapper_url
    # el token no aparece aquí
```

Cada token adicional se guarda por separado en
`secrets/coordinators/<coordinator_id>.token`, con permisos restrictivos; no
aparecerán en el JSON de metadatos, argumentos, health, logs o Git.
`coordinator_id` será una identidad local estable y no dependerá del hostname,
la etiqueta humana ni la posición en una lista.

Las escrituras de la colección adicional deben ser atómicas. Un fallo de
validación no puede modificar los ficheros monocoordinador válidos ni dejar una
entrada adicional parcialmente utilizable. No se crean copias de seguridad ni
directorios de recuperación. En especial, la URL actual del HA real no se
normaliza hacia otra dirección ni se reemplaza por la del laboratorio.

## 4. Planificación y aislamiento de jobs

- El supervisor mantiene heartbeats de todos los coordinadores activos incluso
  mientras hay jobs en ejecución.
- Solo intenta claims cuando el carril correspondiente está libre. Si varios
  coordinadores ofrecen trabajo para ese carril, el turno round-robin evita
  prioridad permanente por orden de configuración o latencia.
- Tras completar una fase enlazada de una actualización completa, el siguiente
  claim `foreground` prioriza ese coordinador. Cada job conserva en todo caso
  su coordinador de origen y el otro carril sigue disponible para precálculo.
- El estado privado y los temporales se nombran por
  `(coordinator_id, job_id)`. Dos HAs pueden generar el mismo `job_id` sin
  colisión.
- El lease y el token de claim pertenecen exclusivamente al coordinador de
  origen. Nunca se reenvían a otro.
- Un error de red de un coordinador queda aislado. No cancela un job de otro ni
  invalida sus credenciales.
- La caché GIS/DEM puede compartirse únicamente por manifests y hashes
  verificados. Snapshots vivos, resultados y candidatos no se comparten entre
  coordinadores.

### 4.1 Retención histórica por coordinador — 09/12/2026

La caché de selección/comparación se ubica bajo
`/var/lib/rainmapper-worker/competing-history/`: el primario conserva la raíz
legacy y cada adicional utiliza `<storage_coordinator_id>/`. Las bases
`units.sqlite` y `comparison.sqlite`, sus diarios y la limpieza pertenecen
exclusivamente a ese ámbito. Compartir worker físico no autoriza a compartir
ajustes históricos ni a retirar referencias de otro coordinador.

Se retienen como máximo dos historias: última completada y preparación actual;
en reposo, las dos últimas completadas. La reanudación conserva las unidades
anotadas de la misma revisión. El límite por defecto de modelos comprimidos es
128 MiB **por coordinador**, configurable a 64 mediante
`RAINMAPPER_HISTORY_FIT_CACHE_MIB`; esa variable tiene un único valor de proceso
aplicado separadamente a cada caché. Permanecen 256 MiB para `units.sqlite` y
96 MiB para `comparison.sqlite`, también por coordinador. No equivalen a un
presupuesto global del volumen ni a una reserva de RAM.

Los 128 MiB son un sublímite dentro de los 256 MiB de `units.sqlite`, no un
presupuesto adicional. Los dos archivos principales admiten hasta **352 MiB por
coordinador** en conjunto; diarios transaccionales y demás datos van aparte.

La retirada ocurre en el trabajo de selección, con referencias verificadas y
transacción entre las dos bases; nunca por timeout, revocación, heartbeat o al
abrir el mapa. No altera URL/token, estado v0, modelos instalados ni resultados
publicados en HA. No se modifica la planificación de carriles.
Actualización del 09/12: ambos destinos y hashes de configuración permanecen
idénticos. El check de HA real pasa; el adicional HA local rechaza la credencial
conservada. No se cambian credenciales ni se lanza selección para verificarlo.
[Contrato completo, migración, límites y aceptación](mushroom-v0-external-worker-design-es.md#85-caché-de-selección-histórica--09122026).

## 5. Revocación y olvido

### Revocación iniciada en un coordinador

1. HA elimina su credencial server-side y deja de considerar disponible al
   worker en ese coordinador.
2. En el siguiente heartbeat o consulta autenticada, ese HA rechaza esa
   credencial y únicamente esa conexión queda no disponible.
3. El worker no borra ni sustituye automáticamente ninguna asociación por una
   respuesta de red. El olvido local es una acción explícita con
   `config forget --coordinator-id ID`; la asociación primaria está protegida
   frente a ese comando.

Un `401`, timeout, error DNS, desconexión, HTTP `5xx` u otro fallo nunca
autoriza a borrar credenciales automáticamente.

Para no dejar un resultado sin destino, el coordinador rechazará con `409` una
revocación mientras ese worker tenga un job suyo activo, salvo que antes se
cancele o finalice siguiendo el protocolo normal. La revocación no puede
promocionar, descartar ni redirigir resultados implícitamente.

### Olvido local de un coordinador inaccesible

Como el worker no tiene UI, el CLI permite `config list` para listar
asociaciones sin secretos y `config forget --coordinator-id ID` para olvidar
una asociación adicional.
Esta operación borra solo la credencial local y advertirá que el coordinador
remoto puede conservar su hash hasta que se revoque también desde su propia UI.

## 6. Emparejamiento y administración

El flujo normal continúa empezando en `Workers y trabajos` del coordinador:
genera un código de un uso y el usuario lo introduce en el arranque/CLI del
worker junto con la URL de ese HA. `config add`, o el arranque con
`--add-coordinator URL` y `--pairing-code-stdin`, añade el coordinador a la
colección en vez de sustituir el anterior. El arranque usa `config check-all`:
un coordinador caído no impide iniciar si al menos otro responde.

Cada HA solo ve y administra su propia relación con el worker. No recibe la
lista de otros coordinadores, sus URLs, labels ni estados. Desde la UI de HA se
puede revocar la credencial de ese HA; desde el CLI local se resuelven la
recuperación y el olvido cuando dicho HA ya no es accesible.

### 6.1 Estado actual del CLI

El worker no tiene UI. Existen dos capas de CLI:

1. `mushroom_worker_start.sh`, que construye, configura y arranca el contenedor;
2. `manage-mushroom-worker-config.py`, disponible dentro de la imagen como
   subcomando `config`, que administra el volumen persistente.

La capa interna ya ofrece `list`, `check-all`, `pair`, `add`, `forget` y
`set-limit`. Sin embargo, el script público de arranque solo expone bien el alta
de secundarios y el límite:

- `--rainmapper-url`, `--token-stdin`, `--token-file`, `--clear-token` y el
  pairing sin `--add-coordinator` actúan sobre la asociación primaria;
- `--add-coordinator URL` con `--pairing-code-stdin` añade o renueva por URL una
  asociación secundaria;
- `--coordinator-label` solo etiqueta ese alta;
- no hay todavía opciones públicas para listar, seleccionar, reemparejar,
  cambiar de URL, limpiar el token u olvidar un coordinador concreto.

Esto significa que el runtime es multicoordinador, pero la administración
pública aún no es completa ni suficientemente explícita. Hasta corregirla, no
se debe presentar `mushroom_worker_start.sh` como gestor integral de
coordinadores.

### 6.2 Interfaz administrativa que falta

La interfaz pública debe expresar la acción y el destino sin depender de un
principal implícito:

```text
--list-coordinators
--check-coordinators
--pair-primary URL
--add-coordinator URL
--repair-coordinator ID
--replace-coordinator ID URL
--clear-coordinator-token ID
--forget-coordinator ID
```

Las operaciones sobre una asociación existente deben exigir su
`coordinator_id`. Cambiar una URL o una credencial no puede alterar otra
asociación, y una operación fallida debe conservar intacta la configuración
anterior. El principal seguirá protegido frente a un olvido accidental: su
sustitución deberá ser una acción distinta y explícita.

Después de modificar asociaciones hay que reiniciar el servicio cuando no haya
jobs activos, porque la lista se carga al iniciar el proceso. La comprobación
posterior debe verificar la lista sin secretos, la conectividad independiente y
que las URLs no afectadas conservan exactamente sus valores previos.

## 7. Compatibilidad y despliegue

- Un worker migrado con una sola entrada debe comportarse igual que el runtime
  actual.
- Un HA anterior que use el protocolo vigente debe poder seguir siendo uno de
  los coordinadores; la evolución no depende de que conozca a los demás.
- La migración y el supervisor multicoordinador requieren una nueva versión del
  worker. Los cambios de HA se limitarán a las señales de revocación y a las
  protecciones de job activo que resulten necesarias tras revisar el protocolo
  existente.
- La entrega se prueba con coordinadores locales aislados y datos sintéticos.
  No se cambia la asociación del M1 real para validar la migración.

## 8. Criterios de aceptación

- Migración sin reemparejar y sin modificar los bytes de URL/token existentes.
- Alta de un segundo coordinador y reinicio conservando ambos.
- Heartbeat visible en dos HAs con un único `worker_id`.
- Un solo job global por carril, arbitraje justo y ausencia de doble claim en
  cada carril.
- Entrenamiento `foreground` y precálculo `background` simultáneos, incluso si
  proceden de coordinadores diferentes.
- Enrutado de progreso, control, resultado y receipt al origen correcto.
- Aislamiento ante caída de uno de los HAs.
- Colisión deliberada de `job_id` entre coordinadores sin mezclar temporales.
- Un rechazo, timeout, DNS y `5xx` dejan aislada esa conexión y conservan las
  credenciales hasta una acción local explícita.
- Rechazo `409` de revocación con job activo.
- Límite `max_coordinators` configurable, persistente y validado, incluido el
  rechazo no destructivo de un alta que lo exceda.
- Reducción del límite por debajo del recuento actual rechazada sin modificar
  el límite previo ni ninguna asociación.
- Los tres jobs completos se encadenan y solo el coordinador de origen realiza
  una promoción final.
- Ningún secreto ni dato de otro coordinador aparece en UI, logs o respuestas.

## 9. Implementación y validación local del 6 de septiembre de 2026

- La asociación primaria conserva sin cambios
  `config/coordinator.json` y `secrets/coordinator-token`; las adicionales son
  aditivas y usan secretos separados.
- El planificador acepta cualquier cardinalidad dentro del límite configurado,
  mantiene un slot global por carril y aplica round-robin por carril.
- Los temporales mutables de coordinadores adicionales se aíslan bajo
  `coordinators/<coordinator_id>/`; las cachés inmutables verificadas continúan
  deduplicadas y compartidas.
- El estado de caché y runtime, que implica acceso a disco, se calcula una sola
  vez por ciclo de heartbeat y se reutiliza para todos los coordinadores. No se
  multiplica ese trabajo por el número de HAs.
- Una prueba funcional levantó tres coordinadores aislados, dejó uno no
  disponible y ejecutó a la vez un job `foreground` de uno y un job
  `background` de otro. Verificó tokens separados, respuesta al origen,
  ocultación del `job_id` ajeno y conservación byte a byte de la configuración
  primaria.
- La suite completa terminó con **1305 pruebas correctas**. Además se construyó
  una imagen local separada `rainmapper-worker:multicoordinator-test`, cuyo
  manifest fue
  `sha256:8604bcd4178be495fdf0bcb8d7039d579e8a6184f7c85e26b901ee9ea92e8258`,
  y se comprobó dentro de ella el límite configurable.
- Después se recreó el contenedor de prueba con esa imagen y, conservando la
  asociación primaria, se añadió HA local como segundo coordinador. Ambos HAs
  mostraron el mismo `worker_id` y el entrenamiento solicitado desde HA local
  completó correctamente sus tres jobs encadenados.
- El contenedor de prueba seguía saludable y declaraba dos coordinadores al
  comenzar la reproducción del precálculo. El tag `1.0.41` continuaba siendo la
  release anterior, no el código que ejecutaba el contenedor de prueba.

## 10. Reproducción del fallo de precálculo de HA real

El 6 de septiembre de 2026, HA local encoló el job
`worker_job_MR1tD64I514P` contra el mismo worker multicoordinador usado por HA
real. El job utilizó la generación entrenada
`operational_20260906T210610Z`, ocho especies, 72 pares especie/área, siete días,
cinco versiones y 420 ganadores esperados.

El worker reclamó el job a las `21:33:19Z`, sincronizó el runtime en 0,439 s y
calculó durante aproximadamente 6 min 30 s. Falló antes del upload con el mismo
síntoma observado en HA real:

```text
Artifact coverage counters do not match identity:
{'species': 8, 'areas': 72, 'days': 7, 'versions': 5, 'members': 0}
!=
{'species': 8, 'areas': 72, 'days': 7, 'versions': 5, 'members': 420}
```

Una ejecución diagnóstica mínima sobre el runtime exacto reprodujo la causa en
una sola especie y área: las siete fechas devolvieron
`multiversion_runtime_error` con `UnicodeDecodeError` al encontrar los bytes
`0x1f 0x8b`, cabecera de gzip. El catálogo de calidad de la generación está
comprimido, pero `_load_quality_catalog()` en
`mushroom_ml_multiversion_comparison.py` verifica sus bytes y los pasa
directamente a `json.loads()` sin descomprimirlos. La ruta usada para resolver
el plan operativo sí admite `.gz`; la ruta que ejecuta las comparaciones no.

La excepción queda convertida en una comparación no disponible, por lo que las
respuestas no contienen miembros. El escritor SQLite solo detecta la pérdida al
validar al final los cero miembros materializados frente a los 420 declarados.
El porcentaje cercano al 65 % es, por tanto, el punto visible donde termina el
cálculo y aflora la incoherencia; no es por sí mismo la causa.

Esta reproducción demuestra dos cosas distintas:

1. el enrutado multicoordinador lleva el trabajo local al mismo circuito del
   worker que usa HA real;
2. el fallo pertenece al lector del catálogo comprimido del precálculo, no al
   emparejamiento ni a una diferencia entre HA local y HA real.

La corrección pendiente debe enseñar a ese lector a validar y descomprimir
`.gz`, añadir una prueba con un catálogo realmente comprimido y ejecutar un
precálculo completo local antes de preparar una release. No se debe ocultar el
problema aceptando `members: 0` ni rebajando el contrato de cobertura.

## 11. Fuera de alcance de esta fase

- Ejecutar más de un job por carril o más de dos jobs totales en paralelo.
- Añadir una interfaz web o puerto entrante al worker.
- Compartir snapshots, modelos candidatos o datos vivos entre coordinadores.
- Descubrimiento automático de coordinadores o fallback silencioso.
- Cambiar URLs persistidas, usar Tailscale desde Codex o modificar producción.
- Preparar o publicar una release sin autorización explícita posterior.
