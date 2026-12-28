# Asistente local de Rainmapper con Qwen4

> **Piloto histórico.** Se ha descartado entrenar Qwen para el asistente.
> El [plan del mapa](../../../docs/map-assistant/README.md) usa el modelo
> original. Las instrucciones de reproducción solo documentan el experimento.

## Para qué lo queremos

Al preguntar desde Rainmapper «¿dónde irías mañana a buscar camagrocs?», el asistente
debería pedir un punto de partida si hace falta, reconocer la especie y la fecha,
comparar los setales con datos vigentes y explicar los resultados. El usuario debería
poder cambiar la distancia o la fecha sin repetir el resto de datos.

El Mac ejecuta Qwen. Rainmapper conserva la autoridad sobre catálogo, lugares,
predicciones, cobertura y límites. La fecha, la ubicación compartida voluntariamente
y los datos del predictor se aportan en cada consulta. No guardar en los pesos
localizaciones privadas o predicciones que cambian a diario.

## Piloto del 28/12/2026

**Experimental. No activar en el chat general.** Este ensayo modifica cómo Qwen puntúa
cuatro letras al decidir la siguiente acción. No enseña a generar una respuesta completa.
Las clases son pedir origen (A), consultar una predicción con lugar (B), explicar un
concepto (C) y otros asuntos (D). Presupone un primer turno sin GPS ni historial.
El experimento impone la elección entre esas cuatro letras. No ejecuta herramientas.

Con el servidor local de llama.cpp b13368, el modelo Q3_K y 32 GiB físicos, se ha
usado la plantilla y el tokenizador del puerto 9931. El proceso de prueba independiente
ha abierto los dos archivos originales mediante mmap, con carga diferida y cuatro hilos CPU.
La salida previa a la proyección de vocabulario tiene 2.048 componentes. El código
lee `result_norm` después del mezclador final. El [código de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/src/models/qwen4exp.cpp)
aplica la proyección mediante `build_lora_mm`. El piloto comprueba la salida efectiva
después de activar el adaptador y después de recargarlo en otro proceso.

Se ajusta una matriz A por regresión con regularización L2 sobre la corrección de las
cuatro puntuaciones del modelo original. B es fija, con una fila activa por clase.
La diferencia sobre `output.weight` es BA, rango máximo cuatro. Se exporta un GGUF
independiente de 4.006.304 bytes. No hay retropropagación por los bloques del modelo,
descargas ni cambios en el servidor. No aplicar este adaptador a texto libre, ya que
también alteraría las letras A/B/C/D en otros contextos.

| Prueba | Original | Con ajuste |
|---|---:|---:|
| Solicitar origen cuando falta | 4/4 | 3/4 |
| Reconocer consultas con lugar | 1/4 | 3/4 |
| Consultas conceptuales | 4/4 | 4/4 |
| Otros asuntos | 3/4 | 3/4 |
| Total de preguntas separadas | 12/16 | 13/16 |

Las 32 preguntas de ajuste se clasificaron correctamente después del ajuste. En las
16 distintas hubo dos mejoras y un retroceso. En otra reformulación posterior sobre
salir de Vic, fuera de la tabla, pidió el origen pese a tenerlo. La muestra es pequeña,
con preguntas preparadas a mano y sin conversación. No se acepta para automatizar.
La práctica de 304 ejemplos que se verificó con el tokenizador tiene otro propósito
y no interviene en esta prueba.

Evidencia local en `assistant/runtime/local/qwen4-intent/pilot-sglfsgyr/` con entradas,
puntuaciones, resultados antes y después y adaptador. El visor de
`assistant/runtime/local/llama-cpp/visor.html` muestra el ensayo completado más reciente.
La sección «¿Qué entendió Qwen?» permite revisar pregunta por pregunta.

## Cómo reproducirlo en este Mac

Desde la raíz, con el mismo servidor local, Python con NumPy, las cabeceras Homebrew
instaladas de llama.cpp y ggml y el backend de CPU del M1. La segunda orden de Python
vuelve a ejecutar el entrenamiento en una nueva carpeta privada.

```sh
python3 -B -m unittest assistant.training.qwen4.test_intent assistant.rag.test_llama_cpp
mkdir -p assistant/runtime/local/qwen4-intent
clang++ -std=c++17 -O2 -Wall -Wextra -I/opt/homebrew/opt/llama.cpp/include -I/opt/homebrew/opt/ggml/include -L/opt/homebrew/opt/llama.cpp/lib -L/opt/homebrew/opt/ggml/lib assistant/training/qwen4/probe.cpp -lllama -lggml -lggml-base -o assistant/runtime/local/qwen4-intent/probe
python3 -B assistant/training/qwen4/intent.py --train
python3 -B assistant/rag/visor.py
```

Para clasificar una sola pregunta con el piloto guardado se puede ejecutar

```sh
python3 -B assistant/training/qwen4/intent.py --ask '¿Dónde irías mañana a buscar camagrocs saliendo de Vic?' --run assistant/runtime/local/qwen4-intent/pilot-sglfsgyr
```

## Consulta histórica con datos de Rainmapper

Esta segunda prueba evalúa por separado la explicación del modelo original sin
el adaptador y sin apuntes. El cliente reconoce una fecha ISO, una especie del
catálogo y dos nombres de área. Lee en modo de solo lectura el precálculo local,
valida recibo y fecha y entrega a Qwen los dos resultados resumidos. Se limita al
archivo del Mac y a fechas pasadas. Ejemplo verificado con la semana 7–13/11/2026

```sh
python3 -B assistant/rag/llama_cpp.py replay '¿Dónde habría sido más favorable buscar Boletus edulis el 2026-11-08, en Bagà o en Sant Joan?'
```

Resultado guardado en `assistant/runtime/local/llama-cpp/replay-ab4mzeq5/`. Bagà
99 frente a Sant Joan 41, con confianza moderada y apoyo limitado. Son índices
de área para la fecha del ejercicio. La respuesta no localiza setales ni da consejo
actual. Se comprobó el rechazo de un día fuera de cobertura y de camagrocs ausentes
del archivo. Una abstención se mantiene como ausencia aunque otro lugar tenga IFF 0.

## Integración desde el mapa

El [plan de trabajo y aceptación](../../../docs/map-assistant/tasks.md)
recoge los pasos vigentes, incluida la conversación por voz con ubicación del móvil.
