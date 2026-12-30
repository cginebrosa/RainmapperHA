# Asistente del mapa de Rainmapper

**29/12/2026 · [Llama Chat en el Mac](mcp.md) · [Prototipo local en el mapa](prototype.md)**

Para consultar los registros reales abre [Llama Chat](http://127.0.0.1:9931/)
con el MCP de Rainmapper. Prueba «¿En qué meses se han registrado camagrocs?».
Las herramientas de meteorología y recomendaciones dependen de dos rutas
probadas en HA local, pendientes de publicación. Ver [pruebas](evidence.md).

En el Mac, Qwen4 ya elige una herramienta por turno y Whisper admite dictado.
Las dos zonas del mapa son ficticias. Siguen pendientes los teléfonos físicos,
el canal autenticado entre HA y el Mac y las recomendaciones del Predictor.

Desde el mapa de lluvias, una persona puede preguntar por voz o por escrito dónde
buscar setas, corregir la consulta y explorar las zonas propuestas sin salir del
mapa. El móvil puede aportar la posición y leer la respuesta. El usuario elige
cuándo usar cada función.

**Decisión vigente.** Integrar el Qwen4 original del Mac mediante llama.cpp.
Se abandona el entrenamiento del asistente. Los experimentos se conservan como
referencia. La selección de modelos, los índices y las predicciones científicas
siguen bajo control de Rainmapper.

| Documento | Para qué sirve |
|---|---|
| [Requisitos](requirements.md) | Recorridos, comandos de voz y criterios de aceptación |
| [Diseño](design.md) | Visor, sesión, conexión al Mac, permisos, voz, GPS y predicciones |
| [Tareas](tasks.md) | Orden de implementación, dependencias y pruebas de aceptación |
| [Evidencia](evidence.md) | Qué se ha comprobado en el Mac, fuentes y límites de las pruebas |
| [Prototipo local](prototype.md) | Arranque, uso, límites, privacidad y validación del visor |
| [MCP de Llama Chat](mcp.md) | Sesión del Mac, herramientas de lectura y diferencia con el mapa |

## Primera experiencia que queremos probar

1. En el móvil, abro **Asistente** en la barra del mapa y pulso el micrófono.
2. Digo «¿Dónde buscarías camagrocs mañana a menos de 30 km?».
3. Veo la transcripción. El asistente me pregunta «¿Desde dónde sales?».
   Puedo decir «Manresa», tocar **Usar mi ubicación** o elegir un punto del mapa.
4. Si digo «Manresa», veo la referencia geográfica que se usará. Puedo cambiarla.
   El mapa muestra el radio y las áreas autorizadas con datos válidos para mañana.
   Cada resultado distingue la fecha, la distancia y la confianza disponible.
5. Digo «Mejor el domingo, y solo a 20 kilómetros». Se conservan la especie y el
   origen. Si el domingo queda fuera de cobertura, el mapa me lo dice.
6. Si hay varias alternativas, digo «Muéstrame la segunda» y después «Léeme el
   resumen». El mapa encuadra esa alternativa y la voz describe la misma
   información que veo, incluidos los límites de la predicción. Siempre puedo detenerla.

El ejemplo describe el comportamiento deseado. No presupone áreas favorables,
una segunda opción disponible ni una predicción vigente para Manresa.

## Alcance del primer prototipo

El prototipo debe completar dentro del mapa una consulta hablada y otra escrita,
con lectura opcional, en Android y en iPhone. Primero se usan datos sintéticos
para comprobar la experiencia. Después se contrasta con el Predictor local, en
solo lectura. La primera entrega técnica se define en [T01–T04](tasks.md).
La visión ya se puede activar en Llama Chat. Su uso en el visor queda fuera
del primer prototipo.

Esta carpeta reúne el contrato del producto que afecta al visor y al servicio.
El código experimental de IA continúa separado según la
[organización del repositorio](../repository-branches.md). La especificación
no activa servicios ni autoriza cambios en HA real.
