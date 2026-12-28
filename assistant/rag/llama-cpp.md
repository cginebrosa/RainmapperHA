# Qwen4 con el curso de Rainmapper

> **Referencia experimental.** El [asistente del mapa](../../docs/map-assistant/README.md)
> usará el modelo original. El curso y sus ensayos se conservan para consulta.

El [piloto de adaptación para consultas de setas](../training/qwen4/README.md)
documenta el ajuste específico de cuatro acciones y la comparación histórica
de dos zonas con datos del predictor. Ambas pruebas se mantienen separadas.

La [batería de consultas de campo](../evaluation/qwen4-campo.md) permite comprobar
con el modelo original qué interpreta de cada pregunta, incluidos cambios de
origen, destino, fecha y radio en conversaciones de varios turnos.

Desde la raíz de RainmapperHA, abre el [visor de respuestas](../runtime/local/llama-cpp/visor.html)
en Safari. La primera consulta genera el archivo. Para verlo en directo, deja la página arriba.
Abre los apuntes o desplázate hacia abajo para pausar. Si lleva un minuto sin actividad, pulsa
**Actualizar** al comenzar otra prueba. Cada tarjeta conserva el texto original. El visor muestra
los últimos 24 turnos y los JSON anteriores se conservan en su carpeta.

```sh
python3 -B assistant/rag/llama_cpp.py status
python3 -B assistant/rag/llama_cpp.py ask '¿En qué se diferencian SMI e IFF?'
open -a Safari assistant/runtime/local/llama-cpp/visor.html
```

El conector usa el servidor que ya está arrancado en el Mac. Comprueba en el puerto 9931 de
127.0.0.1 que solo se anuncia el modelo de la captura, con nombre de archivo
`Qwen4-35B-A3B-GSQ-RCO-Q3_K-00001-of-00002.gguf`, sin adaptadores registrados. El identificador
completo se obtiene de `/v1/models`. Si cambia el puerto, pon `--port N` antes del subcomando.
Usa Python 3.10+ y la biblioteca estándar. No arranca procesos de servicio, no llama a HA
y no cambia el modelo cargado. Las preguntas y respuestas se guardan en local. Evita secretos.

## Comparar sin y con el curso

```sh
python3 -B assistant/rag/llama_cpp.py evaluate agua_indice --mode bare
python3 -B assistant/rag/llama_cpp.py evaluate agua_indice --mode direct
python3 -B assistant/rag/llama_cpp.py evaluate agua_indice --mode automatic
```

- `bare` conserva la instrucción general y las preguntas, sin adjuntar apuntes.
- `direct` usa los fragmentos elegidos para el caso. `automatic` reproduce la selección
  congelada del buscador anterior. No vuelve a ejecutar Nomic ni Chroma.
- `ask` permite una pregunta nueva. Busca por palabras y títulos en las tres lecciones,
  con hasta tres fragmentos. Puede omitir fuentes pertinentes. `ask --bare '…'` las omite todas.

Los datos de entrada son los tres JSON locales de la revisión 4 en
`assistant/runtime/local/rag-expanded-20261019-r4/`. Deben conservar las huellas de
`llama_cpp.py`. En otra máquina se necesita ese material además del código. El texto describe
el curso del 19/10/2026 y no permite inferir el estado actual de HA. Para revisar el caso
`seleccion_ausencia`, aplica `criteria-erratum.json` de esa misma carpeta.

Cada ejecución empieza una conversación nueva. Los seguimientos incluyen las respuestas
propias de Qwen. Las referencias [F1] y siguientes se numeran de nuevo en cada turno.
La salida máxima del ensayo es de 12.288 tokens. Se puede reducir con `--max-tokens N`
antes del subcomando. El conector comprueba la longitud de entrada mediante
`/apply-template` y `/tokenize`, y la contrasta con el recuento de `/v1/chat/completions`.
Un corte o una diferencia en el recuento detienen el diálogo. Los criterios de evaluación
y las respuestas de otros modelos quedan fuera del mensaje. Revisar la respuesta y sus
fuentes a mano. Son ejercicios de diagnóstico conocidos.

## Comprobación histórica del primer tema

```sh
python3 -B assistant/rag/llama_cpp.py check-practice
python3 -B -m unittest assistant.rag.test_llama_cpp
```

El primer comando lee con Git los ejemplos de `tema-01-v4` en la revisión local `c20d3c6d`
de `feature/local-llm`. Comprueba los turnos, la separación de las particiones y que la
plantilla de Qwen conserva los tokens del prefijo hasta la última respuesta. Crea una
carpeta privada `assistant/runtime/local/qwen4-tema01-…` con `train.jsonl`, `valid.jsonl`
y `check.json`. Los JSONL incluyen solo los mensajes. Los 304 ejercicios y las 16
validaciones conocidas cubren el primer tema. Los cálculos de SMI e IFF pertenecen a las
lecciones consultadas en las pruebas, fuera de estos ejercicios.

Esta comprobación no entrena pesos. El [entrenador experimental de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/examples/training/README.md)
documenta modelos FP32. El [modelo local](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF)
está cuantizado en Q3_K. El ensayo previo de Qwen3.5 está documentado en
`feature/local-llm:assistant/evaluation/concepts-v4-qwen.md`.
