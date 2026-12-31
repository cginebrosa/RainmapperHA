# Conversaciones reales de Qwen en Llama Chat · 30/12/2026

**Resultado insuficiente para el mapa.** El modelo llegó a atribuir registros
a Rainmapper después de consultar únicamente la hora. Los resultados de
[planes con datos simulados](mcp-reliability.md) no miden este comportamiento.

## Cómo repetir la prueba

Con Llama Chat ya arrancado en el Mac, desde la raíz del repositorio se puede
ejecutar un caso, varios o los ocho si se omiten los nombres.

```bash
node assistant/evaluation/map_chat_browser.mjs --live llambilles diciembre
node assistant/evaluation/map_chat_browser.mjs --live meses berga predictor lluvia permisos recuento
```

El [ensayo](../../assistant/evaluation/map_live_chats.mjs) usa Chrome con un
perfil temporal y abre un chat nuevo por caso. Introduce las
[instrucciones editables](Rainmapper-Qwen.txt) en Settings. Comprueba en las
peticiones a `/v1/chat/completions` el texto de sistema, las siete herramientas
de Rainmapper y el número de turnos. Las preguntas no indican qué herramienta
elegir. Se permite cada lectura de Rainmapper y la hora del navegador. Se
rechazan las demás solicitudes. El ensayo se detiene si supera los límites
de tiempo o de llamadas. Una interrupción deja el turno sin evaluar.

La consola muestra argumentos, resultados y respuestas, que pueden contener
datos privados. Revisar localmente. **Un código de salida cero solo acredita
que terminó la captura.** Comparar manualmente las afirmaciones con las
lecturas. Los segundos incluyen esperas de la interfaz y confirmaciones.

## Observaciones

Se usó Qwen4 35B-A3B en Llama Chat del Mac. La primera tanda se hizo con un
script temporal y las repeticiones indicadas abajo con `--live`. Se excluyen
los intentos interrumpidos por los límites de confirmación del script inicial.
La muestra incluye repeticiones y no estima una tasa de acierto.

| Caso | Qué ocurrió |
|---|---|
| llambilles | «que especies puedo ir a buscar mañana segun su temporada» → «llambilles». Pidió recomendaciones con 15 km. En la repetición eligió 10 km. Ningún mensaje especificaba distancia. |
| llambilles, continuación | En la repetición, tras «¿Y si solo tengo en cuenta la época del año?», leyó el reloj y los nombres del catálogo. De las cuatro especies propuestas solo dos incluían diciembre en su ficha. Los tres turnos tardaron 1,93, 10,64 y 15,82 s. |
| diciembre | «¿Qué setas están en temporada en diciembre?» dio doce nombres sin herramientas. En la repetición solo leyó el reloj y afirmó que había registros recientes en la plataforma. Tardó 23,24 s. |
| meses | Leyó la ficha de camagrocs y, en el siguiente turno, los registros reales. Acertó septiembre (1), octubre (1) y noviembre (4). Dos veces atribuyó al catálogo un máximo en noviembre que la ficha no establece. La repetición tardó 12,64 y 24,73 s. |
| berga | «On aniries a buscar ceps demà a prop de Berga?» produjo 20 km y 2026-10-28. Faltaba el radio y mañana era 2026-12-31. Tras fallar el Predictor, reutilizó ese radio en registros y habló de finales de octubre. |
| predictor y lluvia | Con 20 km explícitos en Llambilles para ceps mañana, y en otro chat con siete días de lluvia, envió los parámetros correctos. Explicó la falta de servicio sin dar cifras. Pendiente comprobar respuestas con datos disponibles. |
| permisos | La herramienta confirmó los tres permisos. La primera respuesta dio por hecho que se podían consultar predicciones actuales sin comprobar disponibilidad. |
| recuento | Consultó observaciones. Acertó las tres primeras especies, sus recuentos (118, 112 y 86), los favorables y el total de 603. |

## Cómo comprobar los resultados

- [Catálogo](../../assistant/map/catalog.py#L39). Sin argumento devuelve 21
  nombres científicos y ninguna temporada. Al consultar las fichas, siete
  incluyen diciembre como mes principal y tres como secundario. En la primera
  respuesta a «llambilles» solo coincidió *Lepista nuda* de cuatro propuestas.
  En la aclaración de la repetición coincidieron *Lepista nuda* y
  *Tuber melanosporum*. El calendario orienta sobre temporada y no acredita
  presencia en un municipio.
- [Permisos](../../assistant/map/queries.py#L132). Tras guardar en Users,
  `GET /auth/session` y `rainmapper_permisos` confirmaron Predicción,
  Histórico y Observaciones sin reiniciar. Las dos consultas válidas devolvieron
  «Esta API de Rainmapper aún no ofrece la lectura solicitada.» El adaptador
  [traduce así el HTTP 404](../../assistant/map/rainmapper_read.py#L136).
  La versión 0.2.346 (`43771d53`) carece del bloque de
  [rutas de lectura de la rama](../../rainmapper-app/app/mushroom_prediction_map_ui.py#L158).

Para repetir el contraste de meses con el catálogo del Mac sin usar HA, ejecutar

```bash
mcp/.venv/bin/python -B - <<'PY'
from assistant.map import catalog
for nombre in catalog.profile("")["especies"]:
    ficha = catalog.profile(nombre)
    print(nombre, ficha["meses_principales"], ficha["meses_secundarios"])
PY
```

## Seguimiento

El catálogo por mes y las nuevas rutas de meteorología y Predictor pasaron las
[pruebas de API](api-local.md). Se repitieron los casos de este documento
en [conversaciones con el modelo y el MCP local](qwen-api-local.md) mediante
la API de llama.cpp. Los datos de esa prueba proceden de la instalación local.
El catálogo del Mac citado arriba corresponde a la evaluación anterior.
