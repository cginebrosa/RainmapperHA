# Diseño del predictor de floradas de setas

Versión del documento: borrador 0.1 (motor y UI implementados; ver estado por fase abajo)

**Estado de implementacion (2026-08-04):**
- Fase 1 (features pipeline): DONE — `mushroom_observation_features.py`, ventana 30d, 39 features.
- Fase 2 (trainer): DONE — `mushroom_ml_trainer.py`, LR+RF, joblib por especie.
- Fase 3 (predictor engine): DONE — `mushroom_ml_predictor.py`, 4 modos de consulta.
- Fase 4 (UI): DONE — `mushroom_predictor_ui.py`, 4 vistas (semana, especie, fecha, historial).
- Worker job `ml_train_v0`: DONE — entrenamiento via worker externo con promocion manual.
- Backtest B. aereus: 59% accuracy (22/37 episodios). B. pinophilus: 36% (overfitting, pocos datos).
- Pendiente: revisar 254 obs en estado `review` en HA para ampliar el dataset de entrenamiento.
- Planificado: review mode + multi-algoritmo — ver seccion "Proximos pasos: review mode y multi-algoritmo" al final.

Ficheros relacionados:

- `mushroom_profiles.json`
- `mushroom_reference_catalogs.json`
- `mushroom_gis_mappings.json`
- `mushroom_observations.json`
- `docs/mushrooms/mushroom-local-observation-lab-es.md`
- `docs/mushrooms/mushroom-ml-training-plan-es.md`

Direccion ML acordada 2026-07-11: el modelo aprendido v0 actual sigue siendo
descriptivo y no debe confundirse con machine learning. El plan concreto de
dataset, variables meteorologicas diarias, entrenamiento y validacion empieza
con `boletus_aereus` y se define en
`docs/mushrooms/mushroom-ml-training-plan-es.md`.

## 0. Incidente P0: consumo de memoria del Predictor en RPi4

### 0.1 Estado y regla operativa

Estado a 2026-08-07: **`0.2.226` INSTALADA PERO INSUFICIENTE; `0.2.227`
PUBLICADA Y PENDIENTE DE INSTALACIÓN/VALIDACIÓN EN RPi4**.

Síntoma observado en HA real: después de abrir Predictor, HA o la RPi4 pueden
dejar de responder al cabo de un rato. Al ocurrir remotamente se pierde la
conexión y ha sido necesario cortar y restaurar la alimentación con el enchufe
inteligente para recuperar el host.

El usuario confirma que no ha abierto Predictor después de instalar `0.2.226`.
Debe permanecer cerrado: esa versión añadió el filtro espacial, pero el artefacto
meteorológico existente conserva un único row group y Arrow todavía puede leerlo
completo antes de aplicar el filtro. `0.2.227` corrige el formato y falla de forma
segura ante el artefacto antiguo; aún faltan instalación y prueba en RPi4.

No se ha capturado todavía un log del kernel/Supervisor que confirme OOM o un
exit 137. Por tanto, OOM queda como hipótesis principal con evidencia fuerte,
no como confirmación forense cerrada.

### 0.2 Evidencia reproducible

Dataset medido en la copia local fresca de HA:

- `docker-data/Data/weather_daily.parquet`: 3,5 MiB en disco;
- 622.069 filas, 14 columnas y un solo row group;
- `load_daily_weather_parquet()` construye 1.948 estaciones y 622.033 objetos
  `DailyWeatherRecord`.

Medición en proceso aislado con `.venv/bin/python`:

- `ru_maxrss` antes de cargar: 95.731.712 bytes;
- `ru_maxrss` después de cargar: 929.153.024 bytes;
- incremento de pico: 833.421.312 bytes, aproximadamente 795 MiB;
- `tracemalloc` después de `gc`: 259.303.098 bytes actuales y 499.807.486 bytes
  de pico. Estas cifras solo cubren asignaciones trazadas por Python y no toda
  la memoria nativa de pandas/Arrow ni memoria retenida por allocators.

Los tres `.joblib` live ocupan menos de 1 MiB en total. El coste dominante no
son los modelos, sino expandir todo el parquet a objetos Python.

Medición adicional sobre la copia local de 625.434 filas (2026-08-07):

- el filtro de 100 estaciones sobre el Parquet antiguo de un row group alcanzó
  318,2 MiB de RSS máximo (baseline 98,7 MiB);
- el mismo filtro sobre un Parquet ordenado con row groups de 512 filas cargó
  70.490 registros/100 estaciones y alcanzó 236,1 MiB de RSS máximo;
- por tanto, el filtro lógico era necesario pero no suficiente: el layout físico
  del Parquet también forma parte del arreglo.

La medición local no reproduce exactamente el allocator ni la arquitectura de
la RPi4, pero demuestra que el tamaño comprimido del parquet no representa su
coste en RAM. Un pico cercano a 1 GB dentro de una RPi4 de 4 GB compartida con
Home Assistant, Supervisor y otros add-ons es operacionalmente inaceptable.

### 0.3 Causa en el diseño publicado hasta 0.2.226

Al abrir la vista predeterminada, `_render_recommender()` recorre todas las
especies entrenadas. La primera predicción llama a
`_get_shared_weather_stations()`, que usa `load_daily_weather_parquet()` para:

1. leer las 622k filas completas con pandas;
2. crear columnas y copias temporales del DataFrame;
3. convertir cada fila útil en un `DailyWeatherRecord` Python;
4. construir diccionarios `records_by_day` por estación;
5. conservar el diccionario completo en `_shared_weather_stations`.

La UI se sirve con `auto_refresh=False` y no deja un cálculo periódico en
segundo plano. Salir de Predictor no cancela nada porque el cálculo inicial ya
acabó, pero tampoco libera la memoria: `_shared_weather_stations`, cada
`MushroomMLPredictor._weather_stations` y `_predictor_cache` mantienen las
referencias hasta que se reinicia el add-on.

Riesgos secundarios detectados:

- el servidor usa `ThreadingHTTPServer` y la carga fría no tiene un lock
  single-flight; dos peticiones concurrentes pueden materializar el histórico
  a la vez y multiplicar el pico;
- una instancia con `_weather_stations` ya asignado no vuelve a consultar el
  mtime. Si otra instancia carga un parquet nuevo, pueden coexistir referencias
  al diccionario antiguo y al nuevo, además de servir datos obsoletos;
- si falta el parquet, el fallback interactivo a los CSV vuelve a introducir
  la ruta más cara y no debe considerarse segura para la RPi.

### 0.4 Arreglo local implementado (2026-08-07; no publicado)

Objetivo: hacer que la memoria sea proporcional a las estaciones relevantes y
evitar cualquier fallback interactivo capaz de leer las 625k filas. La cifra de
~40 MiB es una estimación de los objetos retenidos, no del RSS máximo total; la
validación real debe usar RSS del proceso y una RPi4.

#### Diseño simplificado: filtro espacial por micro-área

En lugar de chunks por ventana de fechas o LRU, el arreglo mínimo efectivo es:

1. Generar un `weather_stations_catalog.parquet` ligero (~100 KB) con una fila
   por estación: `(station_code, lat, lon, altitud, source)`.
2. Al inicializar el predictor, calcular las top-5 estaciones a ≤15 km de cada
   micro-área del modelo.
3. Ordenar el Parquet por fuente/estación/fecha y escribir row groups de 512
   filas para que Arrow pueda descartar físicamente los grupos no solicitados.
4. Filtrar `weather_daily.parquet` a solo esos códigos antes de materializar el
   DataFrame y rechazar de forma segura el layout monolítico antiguo.

**Mediciones reales (docker-data, 2026-08-06):**

| Variante | Estaciones | Filas | Estimación RAM |
|---|---|---|---|
| Actual (todas) | 1.932 | 625.434 | ~358 MiB |
| Top-5 ≤15 km / micro-área | 100 | 70.490 (11%) | ~40 MiB |

Las 46 micro-áreas del modelo quedan cubiertas (4-5 estaciones cada una).
Ninguna micro-área queda sin candidatos. Radio máximo al candidato más lejano:
15 km.

No se introduce LRU, chunking por fechas ni particionado por directorios. Sí se
introducen row groups pequeños dentro del mismo fichero Parquet. La caché
`_shared_weather_stations` con invalidación por mtime ya implementada en 0.2.225
se mantiene; ahora guarda ~100 estaciones en lugar de 1.932.

#### Cambios concretos

**1. `rainmapper_core/rainmapper.py`**

El generador ordena por `(source, station_code, local_date)`, escribe el fichero
de forma atómica con row groups de 512 filas y después genera también
`weather_stations_catalog.parquet`: una fila por estación, solo columnas de
coordenadas y metadatos. El catálogo se extrae en streaming y puede recrearse
automáticamente si falta o está obsoleto.

**2. `rainmapper_core/mushroom_observation_context.py`**

- Nueva función `load_stations_catalog(data_dir)` → lee el catálogo ligero.
- Nueva función `nearest_station_codes(catalog, lat, lon, max_km=15, top_n=5)`
  → devuelve hasta 5 códigos de estación dentro del radio.
- `load_daily_weather_parquet()` acepta parámetro opcional
  `station_filter: set[tuple[str, str]] | None`; si se pasa, aplica filtros DNF
  por fuente/código antes de materializar filas.
- Un filtro vacío, un Parquet ausente o un Parquet monolítico grande fallan de
  forma acotada en la ruta interactiva; nunca se cargan todos los CSV como fallback.

**3. `rainmapper_core/mushroom_ml_predictor.py`**

- Nueva caché módulo-nivel `_shared_stations_catalog` con invalidación por mtime
  del catálogo (mismo patrón que `_shared_weather_stations`).
- Al inicializar `MushroomMLPredictor`, calcular las estaciones necesarias desde
  el catálogo y las coordenadas de las micro-áreas del modelo.
- Pasar el conjunto de códigos a `load_daily_weather_parquet()`.
- Incluir el filtro normalizado en la clave de caché y serializar las cargas
  frías de catálogo/histórico con locks single-flight.

**4. `mushroom_observation_context.py` — fallback en `select_station()`**

`select_station()` limita la decisión a las cinco estaciones más cercanas y
elige la de mayor cobertura en la ventana de features ya definida de 30 días;
la distancia desempata. No se inventa un umbral numérico adicional y se evita
elegir una estación casi vacía solo por ser la más próxima.

#### Lo que NO cambia

- El parquet diario con invalidación por mtime (ya implementado en 0.2.225).
- El parquet completo `weather_daily.parquet` como fuente canónica.
- El contrato del worker de entrenamiento. El próximo rebuild/retrain sí debe
  ejecutarse para que los modelos promovidos incorporen la misma selección por
  cobertura que usa serving.
- Las features del modelo (ventana de 30 días, mismas columnas).

#### Opciones consideradas y descartadas para esta fase

- **Chunks de 120 días por ventana temporal:** reduce RAM en parte, pero si las
  1.932 estaciones siguen presentes los últimos 120 días contienen 124.938 filas
  y 1.765 estaciones. Sin el filtro espacial el beneficio es menor del 80%.
- **LRU de ventanas:** útil como segunda optimización, no como primera; añade
  complejidad sin ser necesaria para el objetivo de ≤50 MiB.
- **Particionar por directorios/estación:** añade muchos artefactos y cambios de
  lectores. Los row groups ordenados consiguen predicate pushdown conservando
  un único fichero canónico.

### 0.5 Opciones descartadas como arreglo principal

- **Comprimir más el parquet:** reduce disco e I/O, no los objetos expandidos.
- **Vaciar la caché al salir de la página:** el servidor no sabe con fiabilidad
  cuándo el navegador abandona la vista y no elimina el pico inicial.
- **Cargar el parquet en un DataFrame global:** reduce objetos Python respecto
  al diseño actual, pero sigue haciendo la RAM proporcional a todo el histórico.
- **Añadir swap o aumentar límites:** puede retrasar el fallo y empeorar el
  bloqueo por thrashing; no corrige el diseño.
- **Mover la predicción al worker externo:** podría ser una evolución futura,
  pero haría depender una consulta interactiva del worker y no elimina la
  necesidad de un acceso meteorológico acotado.

### 0.6 Validación exigida antes de reabrir Predictor remotamente

1. [x] Tests de filtro físico, filtro vacío fail-safe, ausencia de Parquet sin
   fallback CSV, row groups nuevos y rechazo previo del layout monolítico.
2. [x] Test de concurrencia: dos primeras peticiones idénticas producen una sola
   carga física.
3. [x] Tests de invalidación por mtime/filtro y de reenganche de una instancia
   ya creada al nuevo histórico.
4. [x] Test de paridad del constructor de features: selección por cobertura y
   filtro de lluvia duplicada idénticos al pipeline compartido.
5. [ ] PARCIAL: medición local sobre 625.434 filas realizada para una carga filtrada;
   falta repetir varias vistas y medir memoria retenida.
6. [ ] Prueba dentro de la imagen HA arm64 y ensayo controlado en RPi4 con
   monitorización de memoria.
7. [ ] Verificar Recomendador, semana, consulta e historial con fixtures/UI y
   confirmar en logs que no hay OOM, exit 137 ni crecimiento acumulativo.
8. [ ] Test de navegación e Historial/backtest con episodios separados por años.

La implementación publicada cubre el núcleo y sus regresiones unitarias. El P0 no se
considera cerrado hasta instalar `0.2.227`, regenerar el Parquet en HA y completar los
puntos 5–8 sin abrir previamente Predictor con `0.2.226`.

### 0.7 Optimización temporal posterior al cierre del P0 (2026-08-08)

Los ensayos A–C en `0.2.228` cerraron el P0 monousuario, pero el Ensayo B todavía
materializó 79.931 registros de 115 estaciones. La segunda optimización conserva
el filtro espacial y añade predicate pushdown por `local_date`:

- vistas actuales: una sola ventana de 96 días (90 de lookback hasta el objetivo
  y 6 futuros para completar la semana);
- fecha fuera de la ventana: carga bajo demanda que sustituye y libera la
  anterior, sin LRU ni acumulación ilimitada;
- Historial/backtest: una sola carga del intervalo mínimo que cubre todos sus
  episodios y su lookback, evitando una lectura física por episodio; al volver a
  presente, ese intervalo se sustituye por los 96 días normales.

Con 115 estaciones, el techo de la ventana normal es 11.040 registros frente a
los 79.931 del Ensayo B. La ganancia de latencia no se da por supuesta: la caja
negra v2 registra rango, filas y tiempos para medirla en la RPi4, separando
lectura meteorológica, inferencia/render del servidor e iframe/navegador.

Este documento propone una primera arquitectura funcional para el predictor de floradas de setas de Rainmapper. No define todavía un algoritmo cerrado ni un contrato definitivo de schema. Su objetivo es ordenar las decisiones antes de modificar el modelo de datos o implementar el motor predictivo.

La propuesta se ha contrastado con literatura científica identificada sobre productividad micológica, fructificación, fenología y modelos de distribución de hongos, pero no todos los artículos están disponibles como texto completo local. Por tanto, este documento distingue entre evidencia documental verificable, deducción prudente de diseño y trabajo pendiente. El dataset actual debe seguir considerándose un modelo inicial mantenible y explicable, no un modelo científico calibrado localmente.

Nota de vigencia 2026-07-05: las referencias antiguas a
`docker-data/mushroom-lab/working/` describen fases historicas. El modelo v0
operativo, sus features y su estado viven ahora en `mushroom-data/`
(`docker-data/mushroom-data/` en local, `/share/rainmapper/mushroom-data/` en
HA). `tmp/mushroom-lab/` queda para pruebas explicitas/QGIS.

Regla crítica:

```text
No fijar umbrales, pesos ni parámetros específicos del motor predictivo por intuición.
Cada valor debe estar soportado por fuente documental verificable o por observaciones locales trazables.
Si sólo existe una deducción general, debe documentarse como tal y no convertirse en número.
No asumir que una fuente contiene un dato si no se ha podido leer el contenido real.
No presentar como hecho una hipótesis que no se pueda demostrar con documentación, código fuente o datos locales.
```

## 1. Conclusión de diseño

El predictor no debería ser un único cálculo meteorológico del tipo "ha llovido X en 7 o 15 días". Las fuentes revisadas apuntan a un modelo híbrido con tres capas:

1. Aptitud estática del sitio.
2. Disparo meteorológico y fenológico.
3. Calibración local mediante observaciones reales.

La primera capa responde a:

```text
¿Puede esta especie fructificar razonablemente en esta celda?
```

La segunda capa responde a:

```text
¿Hay condiciones recientes para que fructifique ahora?
```

La tercera capa responde a:

```text
¿Qué nos dicen las observaciones locales sobre cómo corregir el modelo base?
```

Esta separación es importante porque un sitio ecológicamente perfecto puede no estar en momento de florada, y una semana meteorológicamente favorable no debería producir predicción alta si la especie no encaja con el hábitat, el árbol huésped, el suelo, la altitud o la orientación.

### 1.1 Dirección v0 acordada: señales amplias, no modelo hiperparametrizado

La v0 operativa debe empezar con un predictor más simple y explicable que el
modelo completo descrito en este documento. La literatura práctica y las guías
de campo suelen describir las especies con categorías amplias:

- bosques o árboles asociados;
- suelos ácidos/silíceos, calcáreos/básicos, arenosos, húmedos, yesíferos o
  variables;
- altitud o piso aproximado;
- temporada;
- hábitats sencillos como ribera, bosque montano, encinar, robledal, pinar,
  hayedo o prados/bordes.

Por tanto, las capas GIS deben ayudar a clasificar cada punto del mapa en esas
características internas. DEM aporta altitud/topografía; MVC50 aporta
vegetación, hábitat y sustrato; geología puede aportar una tendencia edáfica
cuando no hay una capa de suelo mejor. La geología detallada no debe convertirse
en el eje del predictor inicial: una roca como pizarra puede traducirse a
tendencia silícea/ácida, pero no debe crear una preferencia específica de especie
por `lith_slate` salvo fuente verificable.

La meteorología histórica de los incrementales de Rainmapper se aplicará después
como capa dinámica sobre esa aptitud estática del punto. Con pocas observaciones,
el resultado correcto puede ser todavía "apto por hábitat, meteorología
insuficientemente calibrada" o "datos insuficientes", no una puntuación
aparentemente precisa.

El modelo rico descrito en versiones previas de este documento queda como una
arquitectura futura de enriquecimiento avanzado, no como objetivo de cierre de
la v0. La v0 no debe intentar rellenar todos los campos actuales de
`mushroom_profiles.json`, ni usar pesos, ventanas meteorológicas o litologías
finas por especie como si fueran verdad productiva. Esos campos pueden
mantenerse por compatibilidad de datos, UI y exploración. Los valores efectivos
de la v0 deben salir de una proyección mínima y trazable del perfil mantenido,
documentada en `docs/mushrooms/mushroom-profiles-v0-operational-contract-es.md`
y en `rainmapper_core/mushroom_profile_v0.py`, enriquecida después con la fuente
estructurada revisada y observaciones locales contrastadas cuando existan
suficientes datos.

Esta decisión evita reiniciar el mantenimiento desde cero: `mushroom_profiles.json`,
`mushroom_reference_catalogs.json`, `mushroom_gis_mappings.json` y la UI rica
actual se conservan. La futura UI v0 debe usar la misma base de mantenimiento,
pero mostrar solo los campos activos de v0 y aparcar los bloques ricos como vista
avanzada/futura.

### 1.2 Modelo aprendido v0 desde observaciones locales

El primer `mushroom_model_v0.json` generado por
`mushroom_learned_model_v0_build.sh` no es todavia el predictor operativo. Es
una capa descriptiva y auditable que resume que dicen las observaciones locales
ya reconstruidas sobre cada especie.

Entrada actual:

- `docker-data/mushroom-lab/working/features/observation_features_v0.json`;
- observaciones incluidas para calibracion local y con estado valido;
- contexto de campo declarado por el observador, cuando exista, empezando por
  hosts observados;
- contexto GIS v0 por observacion: hosts, bosques, suelos, habitat y altitud;
- meteorologia reconstruida por observacion: lluvia 1/7/14/21/30/60/90,
  temperatura 7/14/21/30 y humedad 7/14/21/30;
- gaps meteorologicos, GIS o de feature conservados como datos de calidad;
- procedencia por valor en las features categoricas cuando sea posible:
  `field` para evidencia declarada por el observador y `gis` para evidencia
  reconstruida desde GIS/DEM.

Salida actual:

- un bloque por especie;
- numero de episodios usados (unidad `species_id + micro_area_id + fecha`), no
  observaciones brutas; varias fotos de la misma salida cuentan como un episodio;
- separacion entre episodios favorables y desfavorables segun el objetivo
  operativo derivado de la florada;
- soporte de variables categoricas: cuantos episodios favorables/desfavorables
  contienen cada host, bosque, suelo o rasgo de habitat; los hosts de distintas
  observaciones del mismo episodio se unen antes de contar;
- ratios favorable/desfavorable cuando hay datos suficientes; un ratio calculado
  sobre soporte 1 no es interpretable — hay que revisar siempre el soporte;
- rangos numericos observados en favorables y desfavorables: minimo, maximo y media
  para altitud, lluvia, temperatura y humedad;
- gaps agregados por especie;
- `excluded_no_area`: observaciones excluidas por no tener `micro_area_id`
  asignada; sin area no hay clave de episodio.

El objetivo se materializa en los artefactos como `prediction_target`, pero la
fuente de verdad continua siendo `flush_abundance`. La correspondencia se lee
del entero `prediction_favorable` de
`catalogs.observation_flush_abundance`; no esta codificada en el modelo. Cada
reconstruccion conserva el mapping exacto y su huella para que un cambio futuro
del catalogo no altere silenciosamente la interpretacion de un modelo ya
generado.

Lo que hace:

- permite auditar si los valores declarados en `mushroom_profiles.json` estan
  apoyados por observaciones locales;
- permite diferenciar si el soporte de un valor viene de campo, de GIS/DEM o de
  ambos, sin mezclarlo como si tuviera la misma naturaleza;
- muestra candidatos o contradicciones potenciales, por ejemplo un host
  observado que no esta declarado o un suelo declarado que no aparece en ninguna
  observacion;
- permite comparar favorables contra desfavorables cuando existan suficientes
  observaciones de florada escasa, muy escasa o inexistente;
- sirve como base para generar candidatos revisables por especie.

Lo que no hace todavia:

- no predice floradas por celda ni por fecha;
- no calcula un score operativo;
- no modifica `mushroom_profiles.json`;
- no promociona automaticamente hosts, suelos, habitats, altitudes, meses ni
  rangos meteorologicos;
- no fija pesos, umbrales ni ventanas meteorologicas por especie;
- no debe interpretarse como evidencia fuerte si solo hay pocas observaciones o
  si solo hay favorables y ninguna desfavorable.

La pantalla `Evidencia > Modelo aprendido` es por tanto un detalle tecnico de
auditoria. Para que sea realmente util en mantenimiento, esa informacion debe
aparecer junto al dato que se esta revisando:

- en `Parametros`, al lado de hosts, bosques, suelos, habitat, altitud,
  fenologia y metricas meteorologicas v0;
- en `Especies > General`, como resumen compacto de observaciones usadas,
  gaps, contradicciones principales y estado de aprendizaje;
- en `Especies > Ecologia`, junto a cada host/bosque/suelo/habitat declarado o
  candidato;
- en `Especies > Fenologia y Topografia`, comparando meses y rango altitudinal
  declarados con lo observado;
- en meteorologia, como rangos observados y alertas de calidad de datos, no
  como parametros productivos aprobados automaticamente.

El flujo correcto sigue siendo no destructivo:

```text
observacion aprobada
  -> GIS/DEM y meteorologia reconstruidos
  -> features v0 reconstruidas con procedencia Campo/GIS
  -> modelo aprendido descriptivo
  -> evidencia v0 y valores emergentes visibles junto al parametro
  -> decision humana o candidato revisable
  -> promocion manual y trazable si procede
```

Esta capa puede evolucionar hacia un modelo estadistico o ML sencillo, pero debe
mantener explicabilidad y trazabilidad. El primer uso no debe ser "aprobar pesos
a mano", sino ayudar a detectar relaciones observadas y discrepancias entre el
perfil base y los datos reales.

Variantes futuras posibles, sin implementarlas todavia:

- estadistica descriptiva actual: soportes, ratios, rangos y gaps por especie;
- scoring explicable semi-automatico: convertir candidatos revisados en pesos o
  reglas simples, manteniendo trazabilidad;
- modelos clasicos ligeros cuando haya mas datos: regresion logistica, arboles
  pequenos o random forest limitado para comparar variables, siempre mostrando
  importancia/soporte y evitando una caja negra;
- evaluacion por especie con pocos datos: entrenar desde pocas observaciones es
  posible como experimento, pero la UI debe mostrar incertidumbre y no venderlo
  como verdad productiva.

No se recomienda deep learning ni modelos complejos en esta fase. El valor
inmediato esta en comparar el perfil base con lo que se observa localmente, y en
hacer visibles los calculos junto a cada parametro revisable.

## 2. Fuentes fiables usadas como referencia

Se han priorizado papers científicos y fuentes primarias. Las aplicaciones comerciales o páginas de pronóstico sin metodología pública no se consideran base suficiente para el diseño.

La biblioteca operativa de fuentes vive en `docs/mushrooms/literature/README.md`. Ese manifiesto indica qué artículos tienen acceso abierto detectable, cuáles están bloqueados para descarga automática desde terminal y cuáles quedan como `DOI-only`.

### 2.1 Modelos de rendimiento forestal y productividad micológica

Fuentes principales:

- Martínez-Peña et al. 2012, *Yield models for ectomycorrhizal mushrooms in Pinus sylvestris forests with special focus on Boletus edulis and Lactarius group deliciosus*: https://doi.org/10.1016/j.foreco.2012.06.034
- Taye et al. 2016, *Meteorological conditions and site characteristics driving edible mushroom production in Pinus pinaster forests of Central Spain*: https://doi.org/10.1016/j.funeco.2016.05.008
- Bonet et al. 2008, *Empirical models for predicting the production of wild mushrooms in Scots pine forests in the Central Pyrenees*: https://doi.org/10.1051/forest:2007089

Qué aportan al diseño:

- La productividad micológica depende de características del sitio y de la masa forestal, no sólo del tiempo reciente.
- Las variables de bosque, hospedante, altitud, orientación, edad/estructura forestal y clima aparecen como predictores relevantes.
- Justifican que Rainmapper mantenga una capa ecológica por especie y no sólo umbrales de lluvia/temperatura.

### 2.2 Modelos de fructificación, fenología y clima

Fuentes principales:

- Kauserud et al. 2012, *Warming-induced shift in European mushroom fruiting phenology*: https://doi.org/10.1073/pnas.1200789109
- Andrew et al. 2018, *Explaining European fungal fruiting phenology with climate variability*: https://doi.org/10.1002/ecy.2237
- Büntgen et al. 2015, *Drought-induced changes in the phenology, productivity and diversity of Spanish fungi*: https://doi.org/10.1016/j.funeco.2015.03.008
- Krebs et al. 2008, *Mushroom crops in relation to weather in the southwestern Yukon*: https://doi.org/10.1139/b08-094

Qué aportan al diseño:

- La fenología cambia con temperatura, precipitación, altitud y variabilidad climática.
- La sequía y el estrés hídrico afectan productividad, diversidad y calendario de fructificación.
- La lluvia útil puede operar en ventanas más largas que 7 o 15 días.
- En algunos contextos se observan efectos de memoria o condiciones acumuladas que no encajan en una ventana corta única.

### 2.3 Modelos de distribución y aptitud de hábitat

Fuente principal:

- Nepote Valentin et al. 2023, *Modeling geographic distribution of arbuscular mycorrhizal fungi from molecular evidence in soils using a maximum entropy approach*: https://doi.org/10.7717/peerj.14651

Qué aporta al diseño:

- Los modelos de distribución de especies usan ocurrencias y variables ambientales como clima, suelo, vegetación, elevación y uso/cobertura del suelo.
- Esto justifica una capa GIS traducida a un vocabulario interno estable.
- La predicción espacial necesita separar datos GIS crudos de conceptos ecológicos usados por el motor.

## 3. Papel de `mushroom_gis_mappings.json`

`mushroom_gis_mappings.json` sí tiene sentido si Rainmapper quiere predecir por celda/mapa.

No es estrictamente necesario para:

- editar especies;
- registrar observaciones;
- calcular un score manual de una observación concreta con coordenadas ya conocidas;
- desarrollar pantallas de mantenimiento.

Sí es necesario para:

- convertir capas externas de vegetación, bosque, suelo o geología a IDs internos;
- comparar una celda GIS con las afinidades de `mushroom_profiles.json`;
- mantener el predictor independiente de nombres crudos de capas externas;
- validar impacto cuando cambian catálogos o perfiles;
- explicar por qué una celda sube o baja de aptitud para una especie.

La regla conceptual debería ser:

```text
Las capas GIS describen el territorio con códigos externos.
Los perfiles de especie describen ecología con IDs internos.
mushroom_gis_mappings.json traduce entre ambos mundos.
```

Por tanto, no conviene eliminarlo. Lo prudente es mantenerlo como fichero versionado y validable, pero no invertir todavía en una UI compleja hasta elegir fuentes GIS definitivas.

### 3.1 Uso durante la predicción

Durante la predicción, `mushroom_gis_mappings.json` no debería actuar como una lista decorativa. Su función será transformar atributos externos de capas GIS en señales internas que el motor pueda comparar contra los perfiles de especie.

Ejemplo conceptual:

```text
coordenada -> capa externa de vegetación -> código externo -> mapping -> host_taxa/forest_types/habitat_features -> score de hábitat
coordenada -> capa geológica -> código externo -> mapping -> lithology_types/soil_types -> score de suelo/litología
coordenada -> DEM -> altitud/orientación/pendiente -> topography_score
```

Reglas de diseño:

- El predictor no debe depender de textos crudos de una capa externa.
- Cada mapping debe indicar de qué fuente/capa/campo procede.
- Si una capa cambia códigos, se debe arreglar el mapping sin tocar perfiles de especie.
- Si un código externo no tiene mapping, el motor debe reportarlo como gap de GIS, no inventar una afinidad.
- La UI de catalogos debe poder enseñar impacto y referencias, pero la edición completa de mappings puede esperar hasta elegir fuentes definitivas.

### 3.2 Relación con fuentes GIS candidatas

Las fuentes candidatas para Catalunya y España son oficiales, pero todavía deben verificarse capa por capa antes de convertirlas en contrato del motor:

- ICGC/ICC:
  - DEM/elevaciones;
  - cubiertas del suelo;
  - vegetación/hábitats;
  - geología/litología;
  - suelos si hay atributos útiles.
- IGN/CNIG:
  - MDT/DEM;
  - SIOSE u ocupación/cobertura del suelo;
  - servicios y descargas nacionales útiles para zonas fuera de Catalunya.

Preferencia:

- DEM: raster local o WCS/descarga reproducible.
- Vegetación, hábitat, litología y suelo: vector local, WFS o descarga con atributos.
- WMS: válido para inspección visual, no como fuente primaria del cálculo porque devuelve imagen.

Antes de implementar un extractor hay que documentar URL/servicio, licencia, cobertura, resolución, sistema de referencia, campos usados y mapping interno.

## 4. Modelo funcional propuesto

### 4.1 Entradas estáticas de celda

Estas variables describen el lugar:

- altitud DEM;
- orientación;
- pendiente, si está disponible;
- posición topográfica o proxy de humedad, si puede derivarse;
- vegetación dominante;
- árboles o grupos de árboles;
- tipo de bosque;
- litología/geología;
- suelo o tendencia de suelo;
- rasgos de microhábitat inferibles, si la fuente GIS lo permite.

Estas entradas deberían convertirse a IDs internos mediante `mushroom_gis_mappings.json` cuando procedan de capas externas.

### 4.2 Entradas dinámicas meteorológicas

Estas variables describen el momento:

- lluvia acumulada ya disponible en Rainmapper, actualmente 1, 7, 14, 21, 30, 60 y 90 días;
- lluvia diaria desde incrementales cuando haga falta reconstruir ventanas o episodios;
- días desde lluvia significativa;
- intensidad del último episodio de lluvia;
- días secos consecutivos;
- temperatura mínima y máxima reciente;
- temperatura media o grados-día, si se decide usar suma térmica;
- heladas recientes;
- calor extremo reciente;
- humedad relativa;
- VPD o estrés evaporativo, si se puede calcular;
- viento medio y rachas;
- proxy de humedad de suelo;
- nieve/deshielo para especies de montaña o primavera.

No todas estas variables tienen que estar en `mushroom_profiles.json`. En particular, las ventanas de lluvia largas ya existen en Rainmapper o pueden derivarse desde incrementales diarios. El trabajo pendiente no es "crear más datos meteorológicos", sino seleccionar qué variables usa el motor, cómo las transforma y cómo las explica.

Principio de diseño:

```text
Los datos meteorológicos base viven en Rainmapper.
El motor calcula features predictivas a partir de esos datos.
Los perfiles de especie sólo guardan parámetros humanos si hay fuente fiable o calibración local.
```

### 4.3 Entradas de especie

Estas variables ya pertenecen al perfil de especie:

- modo trófico;
- afinidades de hospedador;
- afinidades de bosque;
- afinidades de suelo;
- afinidades de litología;
- rasgos de hábitat;
- meses principales y secundarios;
- patrones de temporada;
- retraso tras lluvia;
- rango altitudinal;
- orientaciones preferidas;
- umbrales meteorológicos;
- pesos de scoring;
- confianza y prioridad de calibración.

#### Barrera fenológica del Predictor (implementada 2026-08-10)

La temporada es una precondición biológica, no una probabilidad que el modelo
deba descubrir únicamente desde observaciones escasas. Antes de cargar modelos
o meteorología, el Predictor clasifica la fecha consultada contra
`phenology.main_months` y `phenology.secondary_months` del perfil:

- mes principal: ejecuta la predicción y conserva `season_phase=main`;
- mes secundario: ejecuta la predicción y conserva
  `season_phase=secondary`;
- fuera de ambas listas: no ejecuta LR/RF ni carga meteorología, devuelve
  `out_of_season` sin probabilidad y excluye la especie del recomendador;
- perfil sin fenología utilizable: conserva `unknown` como compatibilidad
  explícita, sin inventar meses ni ausencias.

La regla se aplica en el núcleo compartido a recomendador, semana, consulta de
fecha e historial. El campo numérico `month` se mantiene como feature dentro de
la temporada para aprender diferencias entre inicio, máximo y final, pero ya no
puede habilitar por sí solo una especie fuera de su ventana configurada.

### 4.4 Entradas de observación

Las observaciones deben servir para calibrar, no sólo para guardar histórico. Deben aportar:

- especie;
- fecha;
- coordenadas;
- altitud observada o recuperada;
- abundancia/florada;
- ausencia explícita si se registra;
- calidad de origen;
- validación;
- uso para calibración;
- observador/origen;
- notas de hábitat y hospedador.

La observación debe poder ponderarse por calidad, estado de validación y uso de calibración.

## 5. Scoring conceptual

El motor debería producir varias puntuaciones parciales antes de una puntuación final:

```text
habitat_static_score
host_score
soil_lithology_score
topography_score
phenology_score
moisture_trigger_score
temperature_score
desiccation_penalty
calibration_adjustment
```

La puntuación final no debería presentarse inicialmente como probabilidad estadística estricta si no hay calibración suficiente. Es más honesto tratarla como:

```text
índice de aptitud de florada
```

o:

```text
score relativo explicable
```

Cuando haya suficientes observaciones, se podrá calibrar hacia probabilidad o clases de confianza.

## 6. Comparación contra el schema actual

| Familia de variables | Estado actual | Evaluación | Acción recomendada |
| --- | --- | --- | --- |
| Especie e identidad | Cubierto en `mushroom_profiles.json` | Correcto | Mantener |
| Modo trófico | Cubierto por catálogo | Correcto | Mantener |
| Hospedadores | Cubierto por afinidades y catálogo | Importante para ectomicorrícicas | Mantener |
| Bosque/hábitat | Cubierto por afinidades | Correcto | Mantener |
| Suelos | Cubierto por catálogo | Útil, pero dependerá de calidad de fuente GIS | Mantener |
| Litología | Cubierto por catálogo | Útil como proxy, no sustituye mapa de suelo | Mantener |
| Rasgos de hábitat | Cubierto | Útil pero difícil de inferir por GIS | Mantener como afinidad manual |
| Altitud | Cubierto | Muy relevante | Mantener |
| Orientación | Cubierto | Relevante para humedad/insolación | Mantener |
| Pendiente | Mencionada en docs, no perfilada por especie | Puede ayudar a drenaje/humedad | Derivar desde DEM antes de añadir parámetros por especie |
| Meses principales/secundarios | Cubierto | Correcto | Mantener |
| Patrones de temporada | Cubierto por catálogo | Correcto | Mantener |
| Retraso tras lluvia | Cubierto | Muy útil | Mantener |
| Lluvia 1/7/14/21/30/60/90 días | Disponible en Rainmapper GeoJSON | Base suficiente para explorar ventanas largas | Seleccionar ventanas predictivas en el motor, no duplicarlas en perfiles |
| Incrementales diarios de lluvia | Disponible en Rainmapper | Permite reconstruir episodios y rachas secas | Usar para features derivadas |
| Días desde lluvia significativa | Derivable desde incrementales | Muy relevante operacionalmente | Calcular en el motor, con umbral global inicialmente |
| Periodo seco acumulado | Derivable desde incrementales | Relevante para sequía | Calcular en el motor, sin umbral por especie inicialmente |
| Humedad relativa | Cubierto 7 días | Útil pero limitado | Mantener y evaluar VPD |
| VPD / estrés evaporativo | No cubierto | Puede ser mejor que humedad aislada | Derivar si hay datos suficientes |
| Temperatura reciente | Cubierto 7 días | Correcto | Mantener |
| Suma térmica / grados-día | No cubierto | Puede ayudar en primavera/deshielo | Evaluar más adelante |
| Helada/calor | Cubierto como penalización | Correcto | Mantener |
| Viento seco | Cubierto | Correcto para desecación | Mantener |
| Nieve/deshielo | Cubierto como caso especial | Tiene sentido para especies concretas | Mantener como modificador, no como regla general |
| Edad/estructura forestal | No cubierto | Aparece en literatura | Futuro, sólo si hay GIS fiable |
| Observaciones | Cubierto como base inicial | Clave para calibración | Diseñar calibración real |

## 7. Lluvia más allá de 14/15 días

La pregunta no debería ser sólo si añadimos un campo `rain_30d_min_mm` al perfil. Además, Rainmapper ya tiene acumulados de lluvia a 1, 7, 14, 21, 30, 60 y 90 días, y también dispone de detalle diario en incrementales. Por tanto, el problema no es la falta de datos base.

Hay dos fenómenos distintos:

1. Lluvia detonante reciente.
2. Humedad antecedente o estrés hídrico acumulado.

El primer fenómeno encaja bien con 7/15 días y retraso tras lluvia.

El segundo puede evaluarse con ventanas largas o índices derivados:

- lluvia acumulada 21/30/60/90 días ya existente;
- días secos consecutivos;
- días desde lluvia significativa;
- balance simple lluvia-evapotranspiración;
- proxy de humedad de suelo.

Recomendación:

```text
No añadir de entrada muchos umbrales manuales por especie.
Primero seleccionar features a partir de acumulados/incrementales ya disponibles.
Registrar esas features en explicaciones/debug.
Después, con fuentes específicas u observaciones, decidir qué especies necesitan sensibilidad propia.
```

Esto mantiene el perfil de especie mantenible y evita convertirlo en una tabla de parámetros difícil de calibrar manualmente.

## 8. ¿Sobran datos en el perfil de especie?

No parece que sobren datos para un modelo explicable. La mayoría de campos actuales corresponden a variables que aparecen en la literatura o son necesarias para explicar decisiones al usuario.

El riesgo no es tener demasiadas familias de datos, sino:

- intentar calibrarlas manualmente sin observaciones;
- confundir proxies débiles con datos directos;
- añadir más umbrales meteorológicos por especie antes de tener motor y validación;
- mezclar valores calculados automáticamente con parámetros mantenidos por humanos.

La estrategia recomendada es:

```text
Mantener los perfiles como conocimiento experto editable.
Calcular variables meteorológicas y GIS derivadas en el motor.
Usar observaciones para ajustar pesos y umbrales.
```

## 9. Deducciones aplicables desde la literatura

Esta sección no pretende fijar valores exactos para cada especie. Resume qué se puede deducir razonablemente de las fuentes identificadas y qué uso práctico tiene para Rainmapper. Donde no haya texto completo local o una fuente específica de especie, las conclusiones deben tratarse como hipótesis de diseño pendientes de validación, no como parámetros calibrados.

Regla de seguridad:

```text
No se deben inventar pesos o umbrales por especie.
Un parámetro específico de especie necesita fuente documental verificable o calibración local.
La revisión humana puede aprobar una hipótesis, pero debe quedar marcada como no calibrada si no hay evidencia.
```

### 9.1 Ectomicorrícicas de pinar y planifolios

Especies actuales afectadas:

- `boletus_pinophilus`
- `boletus_edulis`
- `boletus_aereus`
- `lactarius_sanguifluus`
- `lactarius_vinosus`
- `hygrophorus_marzuolus`
- `hygrophorus_latitabundus`
- `cantharellus_cibarius_sl`

Deducciones con soporte:

- El árbol huésped y el tipo de bosque importan mucho en la aptitud estática.
- La edad/estructura de la masa forestal aparece en modelos publicados, pero Rainmapper no debería pedirla como parámetro manual hasta tener una fuente GIS fiable.
- Altitud y orientación aparecen como variables relevantes en estudios forestales y de fenología.
- Temperatura, precipitación y sequía afectan productividad y calendario.
- La lluvia reciente no basta: la humedad antecedente y el estrés hídrico acumulado deben poder entrar en el motor.

Aplicación a nuestro schema:

- Mantener afinidades de hospedador, bosque, suelo, litología, altitud y orientación.
- Usar `mushroom_gis_mappings.json` para traducir bosque/vegetación/suelo/geología a IDs internos.
- No añadir todavía pesos por especie para cada ventana de lluvia.
- Calcular y mostrar variables de 21/30/60/90 días como contexto del score.

Fuentes especialmente relevantes:

- Martínez-Peña et al. 2012: modelos para *Boletus edulis* y grupo *Lactarius deliciosus* en `Pinus sylvestris`.
- Bonet et al. 2004/2008/2010: producción de esporocarpos, edad/orientación y modelos en pinares del Pirineo central.
- Taye et al. 2016: meteorología y características de sitio en `Pinus pinaster` del centro de España.

### 9.2 Boletus y Lactarius

Deducciones con soporte más directo:

- Hay literatura específica para *Boletus edulis* y grupo *Lactarius deliciosus*.
- Las fuentes relacionan producción con masas de pino, variables de sitio y meteorología.
- Para `lactarius_sanguifluus` y `lactarius_vinosus`, la extrapolación desde grupo *Lactarius deliciosus* debe tratarse como aproximación, no como valor calibrado.
- Para `boletus_pinophilus` y `boletus_aereus`, la extrapolación desde *Boletus edulis* debe tratarse como familiar/ecológica, no específica.

Uso recomendado:

- Revisar primero perfiles de Boletus/Lactarius con esta literatura.
- Documentar en cada especie qué parámetros son específicos y cuáles son extrapolados.
- Priorizar observaciones reales para separar especies próximas.

### 9.3 Cantharellus

Deducciones con soporte parcial:

- *Cantharellus cibarius* es ectomicorrícica y su productividad depende de hábitat/árboles y condiciones ambientales.
- Hay fuentes monográficas y estudios de productividad/ecología, pero no se ha localizado todavía una tabla simple de umbrales meteorológicos transferibles a Cataluña.

Uso recomendado:

- Mantenerlo como `sensu lato` operativo.
- No afinar umbrales meteorológicos específicos sin fuente adicional o observaciones.
- Priorizar observaciones locales para diferenciar comportamiento real en encinares, hayedos, pinares u otros bosques.

Fuente candidata:

- CABI Compendium, *Cantharellus cibarius (golden chanterelle)*: https://doi.org/10.1079/cabicompendium.33373661

### 9.4 Morchella, Hygrophorus marzuolus y especies de primavera/deshielo

Deducciones prudentes:

- El deshielo y la dinámica térmica de primavera pueden ser relevantes para especies de montaña o primavera.
- `snowmelt_bonus` debe seguir siendo un modificador específico, no una regla general.
- No hay que interpretar nieve/deshielo como equivalente directo a lluvia.

Uso recomendado:

- Mantener `snowmelt_bonus` sólo en especies donde tenga sentido ecológico.
- Calcular variables de temperatura/deshielo como features del motor si hay datos disponibles.
- No añadir más parámetros manuales hasta tener fuentes específicas o observaciones locales.

### 9.5 Especies faltantes frecuentes en Cataluña

La lista actual cubre especies habituales de recolección, pero no es completa. Candidatas futuras:

- seta de cardo, *Pleurotus eryngii*;
- níscalos adicionales o complejos locales si se decide separarlos;
- otras especies locales de interés operativo.

Para introducir nuevas especies, el flujo recomendado es:

1. Buscar fuente específica de ecología/fructificación.
2. Añadir vocabulario necesario al catálogo si falta.
3. Crear perfil conservador con campos mínimos.
4. Marcar confianza/calibración como baja o pendiente.
5. Calibrar con observaciones reales antes de afinar umbrales.

## 10. Biblioteca de fuentes a conservar

Estas fuentes deben tratarse como material de referencia para revisar especies existentes o introducir especies nuevas.

El [inventario de fuentes](literature/README.md) y el [índice de fenología y floradas](literature/fruiting-phenology/README.md) recogen las copias locales consultadas y las referencias pendientes de obtener.

| Fuente | Utilidad para Rainmapper |
| --- | --- |
| Kälin y Ayer (1983), [10.5169/seals-1036453](https://doi.org/10.5169/seals-1036453) | [Camagroc](literature/fruiting-phenology/cantharellus_lutescens.md). Distinguir aparición, crecimiento y persistencia individual al interpretar visitas repetidas. |
| Martínez-Peña et al. 2012, `10.1016/j.foreco.2012.06.034` | Base para Boletus/Lactarius, pinares, rendimiento y variables forestales |
| Bonet et al. 2004, `10.1016/j.foreco.2004.07.063` | Relación entre edad/orientación y producción en `Pinus sylvestris` |
| Bonet et al. 2008, `10.1051/forest:2007089` | Modelos empíricos de producción en pinares del Pirineo central |
| Bonet et al. 2010, `10.1139/X09-198` | Producción y riqueza de setas en pinares del Pirineo central |
| Taye et al. 2016, `10.1016/j.funeco.2016.05.008` | Meteorología y características de sitio en `Pinus pinaster` |
| Büntgen et al. 2015, `10.1016/j.funeco.2015.03.008` | Sequía, fenología y productividad de hongos en España |
| Kauserud et al. 2012, `10.1073/pnas.1200789109` | Cambio fenológico europeo y relación con clima |
| Andrew et al. 2018, `10.1002/ecy.2237` | Fenología fúngica explicada con variabilidad climática |
| Krebs et al. 2008, `10.1139/b08-094` | Ejemplo fuerte de memoria hídrica/lluvia en ventanas largas |
| Nepote Valentin et al. 2023, `10.7717/peerj.14651` | Justificación de modelos GIS/SDM con clima, suelo, vegetación y elevación |
| CABI, *Cantharellus cibarius*, `10.1079/cabicompendium.33373661` | Ficha monográfica para revisar Cantharellus sensu lato |

Las [revisiones por especie](literature/prediction/) documentan las fuentes y sus limitaciones. Convertir una cifra publicada en un parámetro predictivo requiere comprobar qué se midió y validar su aplicación local.

## 11. Cambios candidatos futuros

Estos cambios no deberían aplicarse automáticamente. Requieren diseño y validación:

1. Seleccionar features meteorológicas calculadas a partir de datos ya disponibles:
   - `rain_21d_total_mm`
   - `rain_30d_total_mm`
   - `rain_60d_total_mm`
   - `rain_90d_total_mm`
   - `days_since_significant_rain`
   - `dry_spell_days`
   - `soil_moisture_proxy`
   - `vpd_proxy`

2. Revisar `weather_model.rainfall`:
   - mantener 7/15 días como disparo reciente;
   - redefinir `rain_30d_saturation_penalty_mm` como penalización de exceso, no como sustituto de humedad antecedente;
   - no añadir `rain_30d_min_mm` por especie salvo fuente fiable o calibración local.

3. Revisar topografía:
   - tratar pendiente inicialmente como feature de celda, no como preferencia manual por especie;
   - evaluar un índice topográfico de humedad si el DEM lo permite.

4. Revisar nieve/deshielo:
   - mantenerlo como modificador específico para especies de primavera/montaña;
   - evitar que contamine especies donde no aplica.

5. Diseñar calibración:
   - definir cómo pesan abundancia, validación, calidad de origen y uso de calibración;
   - separar observaciones positivas, negativas y dudosas;
   - decidir si se ajustan pesos globales, umbrales por especie o correcciones por zona.

## 11.1 Engine experimental desde observaciones reales

El siguiente motor a construir no debe sobrescribir fichas. Debe reconstruir condiciones observadas y generar candidatos revisables.

Entradas:

- observaciones reales desde `mushroom_observations.json`;
- incrementales meteorológicos de Rainmapper;
- perfiles actuales;
- catálogos;
- mappings GIS;
- capas DEM/GIS locales cuando existan.

Salidas:

- features meteorológicas por observación;
- features GIS/topográficas por observación;
- resumen por especie;
- diferencias entre positivas y negativas;
- candidatos experimentales con trazabilidad;
- reporte humano.

Un candidato sólo puede pasar a ficha real mediante revisión manual. El motor debe indicar:

- observaciones usadas;
- calidad y estado de validación;
- si hay observaciones negativas comparables;
- valor actual;
- rango observado;
- candidato, si procede;
- confianza;
- campos sin datos suficientes.

Con pocas observaciones, el resultado correcto puede ser simplemente "datos insuficientes" más una tabla de condiciones reales observadas.

## 11.2 Estado UI que habilita el laboratorio

La UI actual de observaciones ya permite capturar datos reales de forma mucho más rápida que un flujo batch manual:

- alta y edición de observaciones;
- filtros por especie, fecha, resultado, estado y texto;
- selector de todas las especies;
- ordenación por cabeceras;
- selección de fila completa para ver detalle;
- archivado/restauración/borrado defensivo;
- importación de fotos EXIF con plantilla común;
- importación de una foto, varias fotos o carpeta;
- duplicado como plantilla sin guardar;
- duplicado con recuperación EXIF antes del guardado;
- preservación de filtros y panel de archivadas tras acciones.

Esta UI puede usarse en local contra `docker-data/` para capturar observaciones sin tocar HA. Cuando se decida publicar el flujo en HA, hay que recordar que los datos productivos de observaciones se guardan en `/share/rainmapper/mushroom-data/mushroom_observations.json`.

## 11.3 Subida futura desde MapLibre por colaboradores

Funcionalidad futura de prioridad media: permitir que los colaboradores actuales, no necesariamente los usuarios comerciales futuros, puedan subir fotos de observaciones desde el visor protegido MapLibre.

La forma preferida encaja con el patron de permisos/toggles de MapLibre ya existente para metricas, IDW y Heatmap: un permiso por usuario, por ejemplo `can_upload_mushroom_observations`, controla si el visor muestra o no la accion de subida de observaciones.

Objetivo:

- aumentar rapidamente el volumen de observaciones reales;
- aprovechar EXIF de fotos tomadas en campo;
- registrar automaticamente usuario/origen desde la sesion Rainmapper;
- dejar todo como pendiente de revision por el propietario antes de usarlo en calibracion.

Alcance propuesto:

- toggle/permiso en gestion de usuarios para activar subida de observaciones;
- boton o panel en MapLibre protegido para `Subir observacion`;
- seleccion de una o varias imagenes;
- validacion de que la imagen contiene EXIF util antes de crear observacion;
- extraccion EXIF de fecha, coordenadas y altitud con la misma logica que la WebUI de observaciones;
- `observer` y usuario tecnico derivados de la sesion autenticada;
- `source.type = photo_exif`;
- `source.label = nombre del fichero`;
- `validation_status = draft` o estado equivalente pendiente de revision;
- `calibration_use = review` o equivalente;
- la observacion no debe entrar automaticamente en calibracion hasta revision manual.

Compatibilidad y conversion de imagen:

- JPEG con EXIF debe ser el camino base para iPhone y Android.
- HEIC/HEIF no debe considerarse garantizado hasta validarlo en el contenedor real.
- Si se decide aceptar HEIC/HEIF, valorar una conversion server-side a JPEG durante la subida, preservando EXIF util antes de extraer fecha/GPS/altitud o almacenar metadata.
- La conversion no debe borrar ni alterar la informacion EXIF necesaria para la observacion.
- Si la imagen no tiene EXIF util, debe rechazarse o quedar como pendiente incompleta, nunca crear coordenadas por defecto.

Riesgos y decisiones pendientes:

- definir si los colaboradores pueden indicar especie/abundancia o si solo suben foto y comentario;
- evitar exponer coordenadas privadas a otros usuarios;
- limitar tamano, numero y tipo de ficheros;
- definir si se guardan imagenes originales, JPEG convertido o solo EXIF/metadata. Por privacidad y almacenamiento, la opcion preferida inicialmente es no persistir la imagen completa salvo decision explicita;
- validar compatibilidad Android/iPhone en HA real.

Regla importante: estas observaciones externas deben quedar separadas conceptualmente de observaciones validadas. Sirven para acelerar captura, no para modificar parametros sin revision humana.

## 12. Capacidades de consulta acordadas para el predictor (2026-08-03)

Este apartado documenta las consultas que el predictor debe ser capaz de
responder una vez que el modelo ML este entrenado. La UI necesitara una
pantalla nueva ("Predictor") separada de Observaciones.

### 12.1 Consultas principales

**Consulta por micro_area y fecha:**
```text
especie + micro_area_id + fecha -> probabilidad de florada favorable
```
Caso de uso principal. El modelo calcula las mismas features que se usaron en
entrenamiento (meteorologia desde historicos + GIS del setal) y devuelve la
prediccion con su probabilidad.

**Ranking de micro_areas para una fecha:**
```text
especie + fecha -> lista de micro_areas ordenadas por probabilidad
```
El usuario no elige setal: el predictor calcula la prediccion para todas las
micro_areas donde esa especie tiene historico y devuelve un ranking. Util para
decidir donde ir sin un setal concreto en mente.

**Prediccion a nivel de area:**
```text
especie + area_id + fecha -> prediccion agregada del area
```
Un area contiene varias micro_areas cercanas. La prediccion de area se deriva
agregando las predicciones de sus micro_areas (media, maximo o mayoria segun
se decida). Dado que las micro_areas de un area estan muy proximas y comparten
meteorologia, la agregacion es suficiente: no hace falta entrenar un modelo
separado a nivel de area.

**Ventana temporal (proxima semana):**
```text
especie + micro_area_id + ventana [fecha_inicio, fecha_fin]
  -> prediccion por dia de la ventana
```
Para responder "cual es el mejor dia de la semana que viene", el predictor
ejecuta la consulta por micro_area para cada dia de la ventana y devuelve
una vista de calendario.

**Qué significa un día favorable.** El objetivo V0 se deriva de la
[abundancia observada en la visita](mushroom-observations-schema-es.md).
Por ejemplo, encontrar muy pocos ejemplares (`very_scarce`) indica presencia
y sigue siendo un resultado desfavorable para la salida.

En el [estudio del camagroc](literature/fruiting-phenology/cantharellus_lutescens.md)
los ejemplares pudieron persistir varias semanas. Dos visitas favorables al
mismo setal pueden corresponder a una única florada. Acertar ambas fechas
no demuestra que el modelo haya aprendido cuándo aparecieron los ejemplares
ni qué lluvia desencadenó su aparición.

Para evaluar una predicción futura, distinguir qué parte de la ventana
meteorológica ya se conocía al emitirla. Por ejemplo, de los 30 días previos
a pasado mañana, solo 28 son días completos ya transcurridos.

### 12.2 Validacion retrospectiva (backtesting)

El usuario conoce las visitas reales y sus resultados. El predictor puede
ejecutarse sobre fechas y setales del pasado donde existen observaciones con
`prediction_target` conocido y comparar la prediccion con lo que realmente
ocurrio. Esto permite:

- estimar precision/recall reales en condiciones de uso (no solo en validacion
  de entrenamiento);
- detectar setales o periodos donde el modelo falla sistematicamente;
- ganar o perder confianza en el modelo antes de usarlo para planificar salidas.

La vista de backtesting muestra para cada episodio historico: la prediccion
que habria dado el modelo, el resultado real, y si acerto o no.

### 12.3 Lo que el modelo aprende (principio de diseno)

El modelo no recibe reglas del tipo "los boletus necesitan lluvia 21 dias antes".
Recibe series meteorologicas de 30 dias (lluvia, temperatura, humedad diarios),
acumulados de ventanas multiples (7/14/21/30 d) y features derivadas que
compactan patrones clave (sequia consecutiva, tendencia termica, lluvia
distribuida vs puntual). A partir de ahi aprende por si solo que ventanas y
que combinaciones de variables predicen mejor para cada especie en los setales
conocidos.

### 12.4 Limitaciones iniciales del predictor

- Solo funciona para micro_areas con historico de observaciones.
- Las predicciones para fechas futuras requieren forecast meteorologico
  (no disponible aun; trabajo futuro).
- Las metricas de confianza del modelo deben mostrarse siempre junto a la
  prediccion; no presentar resultados sin el contexto de cuantos episodios
  entrenaron el modelo y que precision tiene en validacion.
- Prediccion de setales nuevos (sin historico propio) es fase 2 y requiere
  que el modelo generalice desde variables GIS, lo que necesita mas datos.

## 12.5 Decisiones pendientes

- Elegir fuentes GIS reales y su granularidad.
- Decidir si `mushroom_gis_mappings.json` seguira siendo solo fichero o tendra mantenimiento visual.
- Definir el primer algoritmo de scoring explicable.
- Definir como se guardaran resultados/debug de prediccion para poder auditar el modelo.
- Definir el minimo de observaciones necesario antes de llamar a un resultado "calibrado". Base empirica disponible (2026-08-02): 22 observaciones (Morchella elata complex) es el limite con incertidumbre alta; 66+ (Hygrophorus marzuolus) es un punto de partida comodo. Se recomienda mayor o igual a 20 como criterio de entrada al modelo v1.
- Decidir si el output sera una clase ordinal, un score 0-1 o una probabilidad calibrada.
- Definir el diseno de la pantalla "Predictor" en la WebUI.

## 13. Recomendación inmediata

El siguiente paso recomendado no es cambiar todavía el schema de perfiles, sino construir primero un laboratorio local de observaciones reales. El diseño operativo vive en `docs/mushrooms/mushroom-local-observation-lab-es.md`.

Flujo recomendado:

1. Copiar historicos meteorologicos de HA a `tmp/mushroom-lab/input/ha-data/`.
2. Importar observaciones positivas y negativas desde fotos geolocalizadas o CSV manual.
3. Reconstruir condiciones meteorologicas previas a cada observacion desde incrementales.
4. Cruzar cada coordenada con DEM, cubierta/vegetacion y litologia/suelo.
5. Generar condiciones observadas por especie.
6. Proponer parametros candidatos marcados como experimentales.
7. Promocionar manualmente a fichas reales solo cuando haya evidencia suficiente.

Cuando exista ese laboratorio, diseñar el primer motor explicable:

1. Definir features estáticas de celda.
2. Seleccionar features meteorológicas desde acumulados e incrementales existentes.
3. Definir puntuaciones parciales.
4. Definir salida y explicación.
5. Ejecutar el motor contra especies actuales sin calibración.
6. Comparar predicciones con observaciones reales.
7. Sólo entonces decidir nuevos campos estructurales en `mushroom_profiles.json`.

Esto permite avanzar sin sobrecargar el mantenimiento manual de especies y evita que el schema crezca antes de saber qué variables aportan señal real en nuestro territorio.

---

## Proximos pasos: review mode y multi-algoritmo

Planificado 2026-08-04, revisado 2026-08-04. Las dos features se implementan en orden: A primero (independiente del schema), luego B (requiere cambios de schema que A usa).

### Feature A: Review mode en el Predictor

Antes de promover un modelo candidato, el operador puede previsualizar como se comportaria ese modelo en la pantalla Predictor — mismas 4 vistas pero cargando el candidato en vez del live.

**Ruta del candidato en review mode:**
`mushroom_worker_candidate_results_path() / f"ml.{job_id}" / "ml_models/"`
(la funcion `_ml_train_job_dir` en `mushroom_worker_results.py` ya construye esta ruta internamente; el web_server debe replicarla para pasarsela a la UI).

**Cambios de ficheros:**

| Fichero | Cambio |
|---------|--------|
| `mushroom_predictor_ui.py` | `_get_predictor()` acepta `models_dir: Path` opcional; cache keyed por `(species_id, str(models_dir))` — CRITICO: sin la key correcta el cache contamina el modelo live; banner de review mode con job_id y boton de promover; `trained_species_ids()` tambien acepta `models_dir` opcional |
| `web_server.py` | Handler GET `/mushrooms/predictor` lee `?review_job_id=...`; valida con `JOB_ID_PATTERN` antes de construir rutas (path traversal); comprueba que el directorio final existe y tiene `verification.json` con `status=verified`; pasa `candidate_models_dir` a la UI; tras promocion desde Predictor, redirige a `/mushrooms/predictor` sin `review_job_id` |
| `web_server.py` (cache) | Invalidar `_predictor_cache` de las especies afectadas al completar promocion, tanto desde Workers como desde el nuevo endpoint del Predictor — de lo contrario el modelo antiguo se sirve hasta que HA reinicie |
| `mushroom_workers_ui.py` | Enlace "Ver en Predictor" en tabla de jobs ML completados con `promotion_eligible=True` y `promotion_status` vacio |
| `mushroom_labels.json` | Labels: `ui.predictor_review_mode_banner`, `ui.predictor_review_mode_promote`, `ui.predictor_review_mode_exit` (en/es/ca) |

**Validacion del `review_job_id`:** usar `JOB_ID_PATTERN.fullmatch(job_id)` antes de construir cualquier path. Si falla, tratar como si no hubiera review mode (no error 400, solo modo normal).

**Sin cambios de schema.** El `.joblib` del candidato tiene el mismo formato que el live.

**Tests minimos en `test_web_server_auth.py`:**
- GET `/mushrooms/predictor?review_job_id=X` con candidato verificado → 200 con banner
- GET con job_id invalido (patron) → 200 sin banner (degradacion silenciosa)
- GET con job_id valido pero directorio no encontrado → 200 sin banner
- POST promote desde Predictor → mismo handler que Workers, redirige a Predictor sin review_job_id

**Tamano:** pequeno (~150-200 lineas netas).

### Feature B: Multiples algoritmos por job

El job `ml_train_v0` pasara de entrenar LR+RF hardcodeados a entrenar N algoritmos configurables (LR, RF, GradientBoosting, opcionalmente SVM), calcular metricas de CV por algoritmo, y guardar el mejor como `selected_algorithm`. La UI de review mostrara una tabla comparativa de metricas antes de promover.

**Cambios de ficheros:**

| Fichero | Cambio |
|---------|--------|
| `mushroom_ml_trainer.py` | `ALGORITHMS` dict configurable; bundle `.joblib` pasa a `schema_version: "0.2"`, `algorithms: {id: clf}`, `selected_algorithm: str` (mejor CV-AUC automatico) |
| `mushroom_ml_predictor.py` | Leer bundle v0.2 usando `selected_algorithm`; compatibilidad backwards: si no hay `schema_version`, leer `lr`/`rf` directos (bundle v0.1). Los campos `lr_probability` y `rf_probability` de `PredictionResult` se mantienen como aliases calculados para no romper la UI del Predictor (que los usa en las vistas de detalle por especie); se anade `algorithm_probabilities: dict[str, float]` como campo nuevo |
| `mushroom_worker_results.py` | Anadir `algorithm_metrics: {species_id: {algo_id: {cv_auc_mean, holdout_auc, accuracy, f1}}}` al manifest del candidato como campo aditivo |
| `mushroom_predictor_ui.py` | Seccion extra en review mode con tabla comparativa de metricas por algoritmo y especie; la vista de detalle de especie sustituye "LR / RF" por los algoritmos del bundle actual |
| `web_server.py` | `job_spec.json` incluye campo opcional `algorithms: list[str]`; al leer el manifest del candidato en review mode, pasar `algorithm_metrics` a la UI |
| `run-mushroom-ml-train-job.py` | Leer campo `algorithms` del job_spec si existe |
| `mushroom_labels.json` | Labels tabla comparativa |
| `tests/test_web_server_auth.py` | Tests review mode con metricas; tests bundle v0.1 y v0.2 en el predictor |

**Cambios de schema:**
- Bundle `.joblib`: `schema_version: "0.2"`, `algorithms: {id: clf}` (en vez de `lr`/`rf` directos), `selected_algorithm: str`.
- Report JSON del trainer: `schema_version: "0.2"`, `species_results[i].models` pasa a `{algo_id: metrics}`.
- Manifest candidato (`ml_train_result.json`): campo aditivo `algorithm_metrics`.
- `job_spec.json`: campo opcional `algorithms: list[str]`.

**Breaking change:** modelos live entrenados con el trainer antiguo son incompatibles con el predictor nuevo. Hay que forzar re-entrenamiento tras el deploy. El predictor detecta la ausencia de `schema_version` y degrada a bundle v0.1 (lee `lr` y `rf` directos). Durante la ventana entre el deploy y el primer re-entrenamiento, el Predictor funcionara en modo degradado (sin metricas comparativas, con los modelos live v0.1).

**Override de algoritmo por especie:** en v1 no se implementa. El operador puede aprobar o rechazar el candidato entero; el `selected_algorithm` lo elige el trainer automaticamente (mejor CV-AUC). Si en el futuro se quiere override por especie, requiere parchear el `.joblib` antes de copiar al directorio live — es un cambio no trivial que se pospone.

**Riesgos:**
- GradientBoosting es mas lento; con datasets pequenos no es problema, pero hay que ajustar el progress callback para N algoritmos en vez de 2.
- SVM con CV puede fallar en folds con una sola clase (datasets muy pequenos). El try/except existente en `cross_val_score` lo cubre.
- Si se promueve un candidato con `selected_algorithm="gb"` y despues se re-entrena con `selected_algorithm="rf"`, el operador no se da cuenta sin el review mode activo — esto hace que A sea imprescindible antes de B.
- `lr_probability` y `rf_probability` en la UI del Predictor: se mantienen como aliases para no romper las vistas existentes. Si en el futuro se elimina LR o RF del set de algoritmos, hay que revisar esos campos.

**`mushroom_model_state.py`:** este modulo rastrea que especies tienen rebuild pendiente. La promocion ML no toca el model state — es correcto, porque el model state es sobre el pipeline GIS/features, no sobre el modelo ML. No hay cambios necesarios.

**Tamano:** medio-grande (~300-400 lineas netas + tests).

### Orden de implementacion

1. Implementar y testear Feature A en local (sin cambios de schema).
2. Implementar Feature B en trainer/predictor (schema v0.2, sin UI aun).
3. Integrar tabla comparativa en el review mode de A.
4. Release conjunto en un unico bump de version para evitar que haya modelos live en schema v0.1 cuando llega B.
5. Tras el release, forzar re-entrenamiento inmediato para que el modelo live pase a schema v0.2.
