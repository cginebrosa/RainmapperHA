# Comprobaciones y límites del prototipo

[Inicio](README.md) · [Diseño](design.md) · [Pruebas pendientes](tasks.md)

**28/12/2026 · Mac local.** Revisión documental de Rainmapper en `inicial`
(`b3d11db11`) y del trabajo separado en `feature/local-llm` (`c20d3c6da`).
Las mediciones de Qwen, archivos y síntesis son del Mac. No acreditan una
instalación de la función en HA, Safari ni Android.

## Capacidades comprobadas

| Función | Resultado y fuente |
|---|---|
| Servidor activo | `GET /health` en `127.0.0.1:9931` devolvió `ok`. `GET /props` informó `b13368-7b923e60a`, con `vision`, `video` y `audio` desactivados. `GET /v1/models` declaró texto de entrada y salida. `GET /lora-adapters` devolvió una lista vacía. |
| Modelo | `Qwen4-35B-A3B-GSQ-RCO-Q3_K`, contexto de 65.536 tokens en el servidor. `lsof` confirmó los dos archivos abiertos, de 16.614.736.160 y 40.960.917.696 bytes. |
| Componente visual | `mmproj-Qwen4-35B-A3B-BF16.gguf` ya existía, 902.822.048 bytes. Su cabecera GGUF declara `general.type=mmproj`, `clip.has_vision_encoder=true` y `clip.projector_type=qwen3vl_merger`. |
| Visión en proceso aislado | Dos pruebas con el modelo y ese proyector, ambas correctas. El servidor de chat mantuvo su PID, configuración y modalidades. El resultado no implica que la interfaz actual admita subir una foto. |
| Voz de entrada | El servidor consultado no anuncia entrada de audio. No se verificó un transcriptor ni se usó el micrófono. Evaluar reconocimiento local separado. |
| Voz de salida | El servidor anuncia salida de texto. El sintetizador de macOS produjo muestras con sonido en castellano y catalán. La disponibilidad de voces en cada móvil sigue pendiente. |
| GPS | No se leyó ninguna ubicación personal. El ejemplo de cliente en la rama separada permite estudiar permisos, precisión y errores. Falta validar en el mapa y en teléfonos. |

La [ficha del GGUF de ISTA-DASLab](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF#images)
documenta la entrada de imágenes. La [guía multimodal de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/multimodal.md)
describe el uso del proyector. Los marcadores de audio de una plantilla de chat
no acreditan soporte de audio. Las capacidades observadas corresponden a esta
configuración.

## Prueba de visión

Se fijaron los colores, figuras y posiciones antes de generar respuestas.
Dos PNG sintéticos de 384 × 256 sin texto. Nombres de archivo neutros, misma
pregunta sobre el color y la forma a cada lado. Se usó `llama-mtmd-cli`
1.2.0, build 13368, sin red, con los archivos del Mac. Parámetros relevantes
`--mmproj`, `--load-mode mmap`, `--lazy-mode on`, `--no-warmup`, `-ngl 0`,
`--no-mmproj-offload`, `--device none`, `-c 2048`, `-t 4`, `--temp 0`,
`-n 120` y `--jinja`.

| Prueba | Figura izquierda | Figura derecha | Resultado | Codificación visual |
|---|---|---|---|---:|
| A | Círculo rojo | Cuadrado azul | Ambas correctas | 39,527 s |
| B | Cuadrado verde | Círculo naranja | Ambas correctas | 39,567 s |

La herramienta avisó de que el ajuste automático de memoria no encontró una
configuración y de tensores sin usar. Las dos ejecuciones terminaron con código
0. Los tiempos corresponden solo a la codificación en CPU. No son una medida
de rendimiento con Metal ni del chat. No se probó identificación de setas.

## Prueba de voz

`say -v '?'` enumeró las voces. La primera ejecución restringida generó
archivos vacíos. Con acceso al sintetizador de macOS se usó `say -v` con salida
a archivo para una pregunta de ubicación en cada idioma. `afinfo` y la lectura
de muestras PCM confirmaron audio no silencioso. No se reprodujo ni se evaluó
la pronunciación.

| Voz | Idioma | Duración | Datos de audio |
|---|---|---:|---:|
| Mónica | Castellano | 3,84 s | 169.278 bytes |
| Montse | Catalán | 3,49 s | 154.020 bytes |

Evidencia privada fuera de Git en `local/evidence/map-assistant-20261228.6P1TyH/`.
Los archivos válidos son `voz-es.aiff` y `veu-ca.aiff`. Las imágenes, salidas
finales y registros de visión usan los prefijos `a` y `b`.

## Por qué cambiamos de enfoque

La prueba textual previa, guardada en
`assistant/runtime/local/qwen4-extraction/run-2n286rlr/`, tiene 100 turnos en
82 conversaciones. Se revisaron `summary.json`, `breves.json` y la explicación
de `assistant/evaluation/qwen4-campo.md` del espacio local. Solo cinco respuestas
cumplían directamente el formato. Al retirar un bloque Markdown se obtuvieron
87/100 turnos correctos. Acertó los 16 del piloto y 71 de los 84 nuevos.
Estos últimos incluyen 58/66 primeros turnos y 13/18 continuaciones.
Aceptar también los días en catalán recuperó seis turnos en un análisis posterior.
La mediana de 5,25 s mide el intercambio con el modelo de texto.

En las nueve frases con «Manresa» acertó el papel del lugar, aunque dos fallaron
en otros campos. También acertó las seis aclaraciones de una palabra con pregunta
previa. Sin contexto, interpretó «Manresa» como destino. La ubicación se debe resolver
con el contexto y el catálogo. Las sustituciones de «camagrocs» y el arrastre
de errores a turnos posteriores justifican validar nombres antes de conservarlos.
La batería no mide el acierto de una recomendación ni la calidad de la voz.

## Reutilización y compatibilidad por comprobar

- El cliente experimental `assistant/rag/llama_cpp.py` consulta llama.cpp por
  loopback. `assistant/rag/replay.py` es un ejemplo de lectura histórica.
  Los pilotos se conservan en `feature/map-assistant`. Los datos de ejecución
  permanecen fuera del repositorio.
- `git show feature/local-llm:mcp/README.md`, líneas 53–65, describe las
  herramientas de resolución y consulta. `mcp/docs/composable-queries.md`
  en esa rama distingue búsquedas geográficas, paginación y predicciones que
  pueden ejecutar trabajo. No se da por verificada su compatibilidad actual.
- `git show feature/local-llm:mcp/examples/device-location.mjs`, líneas 57–102,
  contiene el ejemplo de ubicación del dispositivo. El usuario controla la lectura.
- El manifiesto de esa rama indica HA 0.2.338 y el de la base revisada indica
  0.2.343. El visor y el servidor han cambiado. Reconciliar contratos antes de
  conectar componentes, preservando la [separación de ramas](../repository-branches.md).
- Comprobar en móvil la [ubicación aproximada o precisa de Android](https://developer.android.com/develop/sensors-and-location/location/permissions),
  el permiso de micrófono en la vista integrada y las voces locales disponibles.
  Para transcripción en el Mac, [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
  es candidato. El [vocabulario de idiomas de Whisper](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py)
  incluye castellano y catalán. La calidad con topónimos y nombres de setas
  debe medirse con ejemplos del proyecto.
