# Guía de herramientas MCP de Rainmapper

[Decisiones y pruebas](mcp-dialogues.md) · [Llama Chat](mcp.md)

Generado con `mcp/.venv/bin/python -B -m assistant.evaluation.mcp_dialogues --describe`.
El primer texto de cada herramienta procede del MCP. La variante larga y las ayudas de parámetros solo se usan en pruebas. El cliente decide si
incluye las instrucciones generales en cada conversación.

## Instrucciones generales

Eres el asistente de Rainmapper. Responde brevemente en el idioma de la pregunta. Para afirmar datos de Rainmapper necesitas resultados de herramientas. Nunca inventes cifras ni predicciones. Consulta una herramienta por vez. Revisa qué partes de la pregunta quedan pendientes y usa otra solo si hace falta. Evita repetir consultas. Si faltan datos obligatorios o el lugar es ambiguo, pregunta antes de consultar. Conserva los filtros explícitos. Para salidas sin especie usa observaciones con fechas=true. Para última salida por una especie usa registros con ultima=true. Di «última observación». Distingue campo de zona. Sin Predictor usa condiciones y cita hábitat y cobertura por estación. No copies kilómetros en días. Identifica fuentes, fechas y límites. Distingue registros, catálogo y predicción. Puede haber ausencias. Sin permiso o cobertura, explica el límite sin extrapolar ni reutilizar resultados anteriores. Nunca pidas credenciales ni deduzcas comestibilidad o coordenadas privadas.

## `rainmapper_permisos`

Permisos de la sesión de Rainmapper conectada. No acreditan datos ni cobertura de una fecha.

**Variante larga en evaluación**

Consulta los accesos de la sesión a predicción, histórico y observaciones. Úsala si preguntan por permisos, evita ejecutarla antes de cada lectura. Un permiso concedido no garantiza cobertura.

Sin parámetros.

## `rainmapper_observaciones`

Recuento por especie, incluidas ausencias. Para salidas sin especie usa fechas=true (10 fechas recientes). Año y mes opcionales. Municipio y radio explícito juntos u omite ambos.

**Variante larga en evaluación**

Recuentos por especie con filtros opcionales de año, mes, municipio y radio. Sin filtros da el total global. Para fechas de una especie usa registros.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `municipio` | string | No | `""` | Municipio de referencia por nombre oficial o código IGN de 11 dígitos. |
| `radio_km` | integer | No | `0` | Radio en línea recta de 1 a 200 km enteros, nunca minutos de coche. |
| `anio` | integer | No | `0` | Año de observación de 1900 a 2100. Omite para todos. |
| `mes` | integer | No | `0` | Mes del 1 al 12. Omite para todos. |
| `fechas` | boolean | No | `false` | Diez días recientes con observaciones en lugar del desglose por especie. |

## `rainmapper_especies`

Qué setas están en temporada. Usa mes (1-12) o fecha (hoy, mañana, avui, demà o AAAA-MM-DD), sin municipio ni radio. Con especie da sus meses y hábitat. Sin filtros solo lista nombres. Para saber dónde ir usa recomendaciones.

**Variante larga en evaluación**

Temporadas de Rainmapper por mes o fecha sin pedir municipio. Con especie da meses, árboles y bosques. Sin filtros solo lista nombres. Para comparar con observaciones consulta también registros.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `especie` | string | No | `""` | Nombre literal del usuario, sin traducir ni cambiar el plural. |
| `mes` | integer | No | `0` | Mes del 1 al 12, alternativo a fecha. |
| `fecha` | string | No | `""` | Hoy, mañana, avui, demà o AAAA-MM-DD. Omite si hay mes. |

## `rainmapper_municipio`

Solo para localizar un municipio español en el IGN. Para buscar setas usa directamente recomendaciones, que ya localiza el municipio.

**Variante larga en evaluación**

Localiza un municipio español en el IGN y devuelve código y referencia aproximada. La referencia es el centro de la envolvente municipal. No equivale al GPS. Registros, meteorologia y recomendaciones ya localizan el municipio internamente.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `nombre` | string | Sí | — | Municipio de referencia por nombre oficial o código IGN de 11 dígitos. |

## `rainmapper_registros`

Para última salida usa ultima=true. Para analizar usa desglose_mensual de todos los registros. Distingue presencia de valoración favorable para recolectar. Para las cinco fichas siguientes conserva los filtros y usa siguiente_pagina en pagina.

**Variante larga en evaluación**

Últimas observaciones y área de una especie. Incluye fichas con altitud, hábitat y coincidencias en fecha y microárea. Filtra por año, mes o municipio y radio juntos si lo piden.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `especie` | string | Sí | — | Nombre literal del usuario, sin traducir ni cambiar el plural. |
| `municipio` | string | No | `""` | Municipio de referencia por nombre oficial o código IGN de 11 dígitos. |
| `radio_km` | integer | No | `0` | Radio en línea recta de 1 a 200 km enteros, nunca minutos de coche. |
| `anio` | integer | No | `0` | Año de observación de 1900 a 2100. Omite para todos. |
| `mes` | integer | No | `0` | Mes del 1 al 12. Omite para todos. |
| `ficha` | boolean | No | `true` | Incluye hasta cinco fichas. Desactiva para obtener solo el resumen y las fechas. |
| `ultima` | boolean | No | `false` | Solo la observación más reciente de la especie, con área y cota si ficha está activa. |
| `pagina` | integer | No | `1` | Página de cinco fichas, desde 1. Conserva los filtros y los totales del conjunto. |

## `rainmapper_meteorologia`

Lluvia acumulada, última lluvia, días con mínima bajo cero y extremos de temperatura y humedad por estación. De 1 a 60 días hasta ayer. Para un día concreto usa dias=1 y hasta=AAAA-MM-DD inclusive. No sumes estaciones.

**Variante larga en evaluación**

Lluvia acumulada, temperatura y humedad observadas en estaciones próximas al municipio. Indica periodo y días con dato por estación. No sumes estaciones ni atribuyas sus mediciones a un setal. Si también piden dónde buscar setas, consulta recomendaciones con los filtros de la salida.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `municipio` | string | Sí | — | Municipio de referencia por nombre oficial o código IGN de 11 dígitos. |
| `dias` | integer | No | `7` | Duración de 1 a 60 días completos. |
| `hasta` | string | No | `""` | Último día incluido en AAAA-MM-DD. Omite para terminar ayer. |

## `rainmapper_recomendaciones`

Dónde ir según el Predictor semanal. Municipio y radio de 1 a 200 km juntos, omite ambos para búsqueda global. Revisa por_especie además de los cinco primeros. Sin favorables no recomiendes. Para hábitat y tiempo observado usa condiciones.

**Variante larga en evaluación**

Dónde buscar según el Predictor. Municipio y radio juntos u omite ambos para búsqueda global. Revisa el resumen por especie y los límites de cobertura.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `municipio` | string | No | `""` | Centro municipal del radio. Si hay salida y destino distintos, aclara el centro. |
| `radio_km` | integer | No | `0` | Radio en línea recta de 1 a 200 km enteros, nunca minutos de coche. |
| `fecha` | string | No | `"hoy"` | Día de la salida. Hoy, mañana, avui, demà o AAAA-MM-DD. |
| `especie` | string | No | `""` | Nombre literal del usuario, sin traducir ni cambiar el plural. |

## `rainmapper_condiciones`

Sin Predictor. Hábitat, cota, lluvia y heladas. Omite especie para todas en temporada. Municipio y radio juntos u omite ambos. Omite dias salvo periodo explícito (1–30 días, por defecto 15). Dos ejemplos o detalle=true para páginas de cinco.

**Variante larga en evaluación**

Explora las áreas con hábitat compatible y tiempo observado, sin Predictor. Cruza hospedadores, bosques, altitud y estaciones. Evita inferir presencia o éxito.

| Parámetro | Tipo | Obligatorio | Por defecto | Ayuda experimental |
|---|---|---|---|---|
| `municipio` | string | No | `""` | Centro IGN del radio. Omite ambos filtros para todas las áreas. |
| `radio_km` | integer | No | `0` | Radio en línea recta de 1 a 200 km. |
| `especie` | string | No | `""` | Opcional, omite para todas las de temporada. |
| `dias` | integer | No | `15` | De 1 a 30 días de observaciones meteorológicas. |
| `hasta` | string | No | `""` | Último día meteorológico incluido en AAAA-MM-DD. Por defecto ayer. |
| `pagina` | integer | No | `1` | Página de cinco ejemplos, desde 1. |
| `detalle` | boolean | No | `false` | Para recorrer todos los ejemplos activa el detalle desde la primera página. |
