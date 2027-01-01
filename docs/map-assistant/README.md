# Asistente del mapa de Rainmapper

**31/12/2026 · [Llama Chat en el Mac](mcp.md) · [Prototipo local en el mapa](prototype.md)**

**[Rainmapper HA 0.2.349](../reports/release-ha-0.2.349-2027-01-01.md).** [Actualizar el enlace o conectar el Mac](conexion-ha.md).
La [captura rápida sin cobertura](captura-rapida.md) queda para la siguiente etapa.

Para ensayar en Safari con la copia del Mac, usar el [visor privado con
inicio de sesión](lecciones-aprendidas.md#visor-privado-del-mac). Mantiene
separadas las credenciales de prueba y las de la instalación original.

La sesión de Cherry comprobada el 31/12 usa `assistant.evaluation.map_read_local --stdio`
con la copia del Mac. El mapa de HA consulta los datos de su instalación y usa
un enlace independiente con Qwen. Ver [pruebas locales y
fuentes de datos](api-local.md). Las nuevas rutas pasaron la prueba HTTP
en la imagen de HA reconstruida. Las [conversaciones con Qwen y el MCP
local](qwen-api-local.md) muestran errores al completar filtros y al explicar
los resultados. La integración conversacional sigue en evaluación.

En el Mac, Qwen4 ya elige una herramienta por turno y Whisper admite dictado.
El [ensayo automatizado de campo](lecciones-aprendidas.md#datos-e-interpretación-en-el-visor)
mide la aparición de datos de la copia local y después la interpretación de Qwen.
La demo de navegación mantiene dos zonas ficticias. Por separado se han probado
las [referencias de áreas y observaciones](prototype.md#destinos-del-mapa)
del Predictor local y los enlaces del visor. El canal autenticado y los permisos
cuentan con una [prueba en contenedor local](../../assistant/evaluation/map_bridge_check.py).
Falta validar la conexión desde el teléfono físico a la instalación real. El usuario ya confirmó el
[dictado de Alinyà en el iPhone](lecciones-aprendidas.md#dictado-de-topónimos-en-el-iphone).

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
| [Lecciones aprendidas y receta para cambiar de modelo](lecciones-aprendidas.md) | Resultados, parámetros, prompts exactos, proxies y próxima comparación con Local Models de Cherry |
| [Requisitos](requirements.md) | Recorridos, comandos de voz y criterios de aceptación |
| [Diseño](design.md) | Visor, sesión, conexión al Mac, permisos, voz, GPS y predicciones |
| [Tareas](tasks.md) | Orden de implementación, dependencias y pruebas de aceptación |
| [Investigar con Rainmapper](investigacion.md) | Preguntas de campo, hábitat, estaciones, Predictor y datos que faltan |
| [Evidencia](evidence.md) | Qué se ha comprobado en el Mac, fuentes y límites de las pruebas |
| [Espera del primer token](benchmark-qwen.md) | Coste de la entrada, reutilización del prefijo y prueba con Docker abierto y cerrado |
| [Prototipo local](prototype.md) | Arranque, uso, límites, privacidad y validación del visor |
| [MCP de Llama Chat](mcp.md) | Sesión del Mac, herramientas de lectura y diferencia con el mapa |
| [Conversaciones con Qwen](mcp-dialogues.md) | Diseño del panel, acceso por API, pruebas de varias herramientas y límites |
| [Descripciones MCP](mcp-tools.md) | Texto del servidor, variante larga e instrucciones generales |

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
