# Consultar Rainmapper desde Llama Chat en el Mac

[Inicio](README.md) · [Diseño](design.md) · [Vista previa del mapa](prototype.md)

El chat de llama.cpp sirve para consultar la API de Rainmapper con una sesión
personal del Mac. El mapa tiene su propio flujo de autenticación. Nunca
utiliza el token del chat. El prototipo del mapa sigue simulando dos zonas,
aunque Llama Chat ya consulte observaciones reales.

## Para empezar con la sesión guardada

Si el servidor está parado, ejecuta [`llama_chat_start.sh`](../../llama_chat_start.sh)
desde cualquier carpeta en Terminal y deja la ventana abierta.

```bash
~/Developer/RainmapperHA/llama_chat_start.sh
```

Sin argumentos, el atajo arranca Qwen con visión, el MCP de Rainmapper y
el proxy para conectar HA desde Llama Chat. Para usar visión sin proxy,
ejecuta `~/Developer/RainmapperHA/llama_chat_start.sh --vision`.
Si indicas opciones, el atajo pasa solo esas opciones al lanzador Python.

1. Abre [Llama Chat](http://127.0.0.1:9931/) en el Mac. Si ya estaba abierto,
   recarga con **⌘R** y abre un chat nuevo. Comprueba en **Tools** que aparece
   **rainmapper 7/7**. Una conversación anterior puede conservar sus propias
   herramientas y respuestas. No hace falta introducir de nuevo la contraseña.
2. Prueba «Según Rainmapper, ¿cuántas observaciones reales de camagrocs hay y
   cómo se reparten por meses?». Si aparece **Allow once**, comprueba que pide
   `rainmapper_registros` con la especie correcta. Es la confirmación del chat
   para esa lectura. La autenticación de la API se hace por separado.
3. Abre el detalle de la herramienta y contrasta las cifras con el texto de
   Qwen. Si la herramienta no se ejecutó o devolvió un error, descarta cualquier
   cifra que el modelo presente como actual. Pide una operación por turno.

**Estado a 29/12/2026.** La cuenta de prueba del Mac tiene acceso a observaciones.
Las dos últimas herramientas requieren rutas que solo se han validado en HA
local. Conceder permisos ahora no instala esas rutas en la Raspberry.

## Consultas de la casa y consultas del mapa

El mismo modelo puede usar varios servidores MCP. En
[Llama Chat b13368](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/ui/apps/chat/README.md#extensions-srclibextensions)
el menú **+ → Tools** permite elegir grupos y herramientas en la conversación.
Por ejemplo, para buscar setas basta el grupo Rainmapper. Para investigar
la Raspberry se puede habilitar Home Assistant si se ha conectado en ese
cliente. Una consulta que necesite ambos puede tener ambos activos.
Es una preferencia del chat, no un límite de autorización del servidor.

Codex en el Mac está limitado a seis lecturas para diagnóstico. Esa lista
solo se aplica a Codex. La [URL principal de HA](https://www.home-assistant.io/integrations/mcp_server/#configuration-options)
aplica la opción de solo lectura y puede exponer estados y registros privados.
Cada cliente necesita su propia autorización. El usuario confirmó la conexión
en Llama Chat. Queda por comprobar en ChatGPT. No trasladar cuentas
administradoras ni credenciales de HA al asistente del mapa.

### Conectar Home Assistant a Llama Chat en el Mac

Es opcional. Para usar Rainmapper basta el arranque habitual. Si HA rechaza
el origen de Safari con un 403 en la petición previa `OPTIONS`, se puede usar
el proxy experimental de llama.cpp. Con el puerto libre, ejecutar
`./llama_chat_start.sh` desde la raíz del proyecto equivale a

```bash
.venv/bin/python -B -m assistant.map.llama_chat --vision --ui-mcp-proxy
```

El proxy admite destinos públicos, incluido el dominio HTTPS de HA.
No está limitado a ese dominio. Mantén el servidor en el Mac, en
`127.0.0.1`, sin habilitar el acceso a destinos privados ni el modo agente.
Para desactivar el proxy en el siguiente arranque, omite `--ui-mcp-proxy`.

1. Abre o recarga [Llama Chat](http://127.0.0.1:9931/). En **MCP → Add MCP
   server** introduce la URL principal HTTPS de HA terminada en `/api/mcp` y
   el nombre **HA**. Mantén **Read-only** en la configuración de HA.
2. Activa **Authentication** y **Use llama-server proxy**. Deja **Bearer**
   y **Custom Headers** vacíos. Si el proxy sigue en gris, comprueba
   `curl -fsS http://127.0.0.1:9931/props | jq '.cors_proxy_enabled'`.
3. Pulsa **Sign in**. Si pide **Client ID**, usa la URL base del chat
   `http://127.0.0.1:9931/` cuando lo hayas abierto en esa dirección.
   Deja **Client secret** vacío y vuelve a pulsar **Sign in**.
   [Home Assistant exige que coincidan el origen del cliente y el de retorno](https://www.home-assistant.io/integrations/mcp_server/#troubleshooting).
4. Comprueba el dominio, la cuenta y los permisos en la pantalla de HA.
   Con el grupo **Home Assistant** hace falta una cuenta administradora.
   Tras autorizar, pulsa **Add** en Llama Chat. En **+ → Tools** selecciona
   solo las lecturas que vayas a utilizar. Para probar, pregunta
   «¿Qué versión de Home Assistant Core tengo?» y revisa la llamada.

[Llama Chat guarda los tokens de cada servidor en el navegador](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/ui/apps/chat/README.md#extensions-srclibextensions).
Usa un perfil de confianza. En la [prueba de conexión](evidence.md#conexión-del-mcp-de-ha-desde-llama-chat)
Llama Chat mostró HA con sesión iniciada, 31 herramientas y un prompt,
y Rainmapper con siete herramientas. El proxy registró peticiones a HA y
se [contrastó el listado de complementos](evidence.md#consultas-de-ha-y-desconexión-del-2912-por-la-tarde)
con una lectura independiente. Comprueba los recuentos y la hora de las
medidas antes de sacar conclusiones.

## Qué puede preguntar el usuario

| Ejemplo | Herramienta en Llama Chat | Fuente y permiso |
|---|---|---|
| «¿Qué permisos de datos tengo en Rainmapper?» | `rainmapper_permisos` | HA, sesión válida. |
| «¿Qué tres especies tienen más observaciones?» | `rainmapper_observaciones` | HA, **Observation map access**. |
| «¿Cuáles son los meses principales y los árboles asociados a los camagrocs?» | `rainmapper_especies` | Catálogo del Mac. Sin sesión. |
| «Localitza Manresa al catàleg municipal. Quina referència utilitza?» | `rainmapper_municipio` | Publicación IGN del Mac. Sin sesión. |
| «¿Qué hábitat consta en la última observación de camagrocs?» | `rainmapper_registros` | HA, **Observation map access**. Fechas, recuentos y ficha opcional. |
| «¿Cuánta lluvia se ha registrado cerca de Berga los últimos 7 días?» | `rainmapper_meteorologia` | Nueva API. Sesión válida para periodos hasta ayer. **Historical map access** si se fija fecha final. |
| «¿Dónde buscarías camagrocs mañana a 30 km en línea recta desde Manresa según el Predictor?» | `rainmapper_recomendaciones` | Nueva API. **Prediction access** y **Observation map access** para áreas privadas. Requiere publicación vigente y cobertura. |

El catálogo describe ecología. Los registros pueden incluir ausencias y solo
son «favorables» si la categoría de abundancia lo indica. Ninguno de estos
datos acredita comestibilidad, condiciones óptimas ni una predicción futura.
La salida del Predictor compara áreas. No hay herramientas para enviar trabajos,
editar, descargar fotos, localizar setales exactos o controlar la cámara del mapa.

## Primera conexión del chat personal

El inicio de sesión crea un dispositivo de Rainmapper. Requiere una plaza
disponible y una cuenta con los permisos deseados. Si solo se necesitan
recuentos, basta el permiso de observaciones. Usar una cuenta de mínimo acceso.
La sesión puede tener más permisos que las herramientas del MCP.

Si no recuerdas la contraseña del mapa y administras Rainmapper en HA, puedes
reservar una cuenta para el chat sin cambiar tu cuenta habitual. En la 0.2.343
abre **Rainmapper → Users → Create user**. Como ejemplo, elige `mcp-mac`,
contraseña propia, rol `free`, **Enabled**, **Max devices** en 1 y solo
**Observation map access**. Guarda con **Create user**. La cuenta también
permite entrar en la capa de observaciones del mapa. El MCP filtra los campos
que recibe Qwen. La propia sesión conserva los permisos de la cuenta.

Para cambiar la contraseña de una cuenta existente, **Security → Set password**
permite fijar una nueva. **Reset password** exige conocer la anterior al entrar.
Ambas acciones eliminan los dispositivos registrados de esa cuenta. Ver
[gestión de contraseñas](../../rainmapper-app/app/web_server.py#L20508).

1. Comprueba que Tailscale está conectado al equipo `homeassistant` de confianza.
   El adaptador de este Mac comprueba un único equipo en línea con ese nombre.
   Al iniciar sesión comprueba que la dirección mostrada corresponde a tu HA.
2. En **Terminal**, ejecuta una vez lo siguiente en el Mac de pruebas.

   ```bash
   cd ~/Developer/RainmapperHA && .venv/bin/python -B -m assistant.map.connect
   ```

   Introduce el usuario y la contraseña del **mapa de Rainmapper**. No
   verás caracteres al escribir la contraseña. Pulsa Intro. No compartas
   estos datos en el chat, Git, archivos de configuración ni variables del shell.
   Si aparece «Permiso de observaciones: no», abre **Rainmapper → Users**,
   despliega la cuenta y activa **Permissions → Observation map access**.
   Pulsa **Save user** y confirma. Mantén el rol `free` y los demás permisos
   desactivados para esta prueba. Repite la pregunta en el chat. La misma
   sesión recoge los nuevos permisos en la siguiente petición. El permiso del
   asistente del visor es independiente.
3. Abre o recarga [Llama Chat](http://127.0.0.1:9931/). Comprueba que el
   servidor `rainmapper` aparece en la sección MCP y elige sus herramientas
   para la conversación. Prueba las preguntas de observaciones. Si el cliente
   solicita confirmar una herramienta, revisa su nombre antes de aceptarla.

El [asistente de conexión](../../assistant/map/connect.py) se ejecuta fuera
del modelo y hace el alta mediante `POST /auth/login`. Reutiliza el dispositivo
al renovar. El archivo privado `~/Library/Application Support/Rainmapper/map-assistant/session.json`
contiene el identificador de equipo de Tailscale, el dispositivo y un token
de sesión, sin contraseña. Es un archivo local sin cifrado propio, con permisos
`0600`. Tratarlo como secreto. No se guarda dentro del repositorio. La
comprobación de sesión no requiere reiniciar Qwen.

Con una sesión válida no hay que repetir el acceso al reabrir el chat. En caso
de revocación, revisar el dispositivo y ejecutar la misma orden de conexión.
Para retirar el acceso, revocar el dispositivo en Rainmapper y eliminar el
archivo local. Perder el archivo no revoca la sesión en el servidor. Usar el
chat solo en un Mac de confianza. Otras aplicaciones locales con acceso al
servidor de llama.cpp podrían invocar las mismas lecturas. El historial de
Llama Chat puede conservar respuestas anteriores.

## Arranque de llama.cpp

El [lanzador](../../assistant/map/llama_chat.py) está adaptado al Qwen4
35B-A3B GSQ-RCO Q3_K del Mac y al entorno local de MCP. Desde la raíz, si no
está activo llama.cpp en el puerto 9931, ejecutar en Terminal

```bash
.venv/bin/python -B -m assistant.map.llama_chat
```

Para arrancar con imágenes y el mismo MCP, utiliza esta variante en lugar de la
orden anterior. El archivo `mmproj-Qwen4-35B-A3B-BF16.gguf` debe estar junto
a las dos partes GGUF. El lanzador Python sin argumentos arranca en modo texto.

```bash
cd ~/Developer/RainmapperHA && .venv/bin/python -B -m assistant.map.llama_chat --vision
```

Si el lanzador avisa de puerto ocupado o aparece `couldn't bind HTTP server socket`, comprueba primero
`lsof -nP -iTCP:9931 -sTCP:LISTEN`. Si ya sirve Qwen, reutilízalo. Para cambiar
de modalidad, espera al fin del turno y detén solo ese servidor con **Ctrl+C**
en su terminal antes de arrancar la variante elegida. No lances dos servidores
en el mismo puerto. Deja abierto el proceso mientras uses el chat.

```bash
curl -fsS http://127.0.0.1:9931/health
curl -fsS http://127.0.0.1:9931/props | jq '.modalities'
curl -fsS http://127.0.0.1:9931/tools | jq 'map([.tool, .permissions.write])'
```

Si aparece «Images require a vision-capable model», comprueba que
`modalities.vision` vale `true`, recarga el navegador y abre un chat nuevo.
En esta compilación `mmproj_path` puede ser nulo incluso con visión activa.
El dictado y la lectura del mapa siguen siendo funciones independientes.

En este equipo ya existe `mcp/.venv` con el SDK Python `mcp==2.3.0`.
El entorno es local y no se distribuye con el repositorio. El lanzador usa
`--mcp-servers-json` con el comando del proceso Python y su directorio,
sin secretos. Se restringe a `127.0.0.1:9931`, una ranura, el origen local
del chat y el servidor MCP de Rainmapper por entrada y salida estándar.
No habilita herramientas de archivos, consola ni agente. El lanzador Python
activa el proxy solo con `--ui-mcp-proxy`, opción que incluye el atajo
de shell cuando se ejecuta sin argumentos. Ver la [guía de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#mcp-servers).

Comprobar `curl -fsS http://127.0.0.1:9931/tools`. Debe mostrar las siete
herramientas anteriores con `type=mcp` y `permissions.write=false`.
El [proceso MCP](../../assistant/map/mcp_server.py) usa entrada y salida
estándar. llama.cpp lo inicia para descubrir las herramientas y al utilizarlas.
No necesita un puerto MCP abierto. Que aparezcan en la lista solo confirma
el registro, no una sesión válida ni acceso a datos.

## Límites de la API

El [cliente de lectura](../../assistant/map/rainmapper_read.py) acepta seis
rutas fijas en el puerto web 8099 sobre Tailscale. Qwen aporta filtros
tipados. El adaptador determina la ruta, las credenciales y el destino.
No hay redirecciones,
proxies, reintentos, lectura de carpetas compartidas ni acceso al coordinador
del worker. Solo se admite una consulta simultánea por archivo de sesión.
Hasta tres GET por operación con un presupuesto de ocho segundos para
iniciarlos y hasta seis segundos por conexión. El servidor MCP del lanzador
tiene un límite de doce segundos. Las rutas relativas siguientes parten de
`/api/mushrooms/prediction-map`, salvo `/auth/session`.

| Ruta GET | Límite del cliente | Condición |
|---|---|---|
| `/auth/session` | 4 KiB | Sesión válida. El MCP extrae solo los tres permisos de datos, aunque estén todos desactivados. |
| `/observations/species` | 16 KiB | Permiso de observaciones. Hasta 128 especies y 10.000 registros agregados según el contrato. |
| `/observations/points` | 64 KiB | Mismo permiso, especie y revisión. Una página completa de hasta 200 puntos. |
| `/observations/detail` | 8 KiB | Mismo permiso y revisión. Solo si se solicita ficha del último registro seleccionado. |
| `/read/weather` | 8 KiB | Nueva. `place` es un código IGN de once cifras. `days` admite 7, 15, 30 o 60 días. `end` opcional e inclusivo, con permiso de histórico. |
| `/read/forecast` | 8 KiB | Nueva. `place`, `radius` de 1 a 200 km, `date` como today, tomorrow o fecha ISO y `species` opcional. Doble permiso. |

El [adaptador](../../assistant/map/queries.py) distingue el total global de
los registros con posición. Puede filtrar estos últimos en el Mac por año,
mes y radio municipal. Entrega recuentos, hasta diez fechas y abundancias,
y opcionalmente altitud, hospedadores y bosque. El Mac procesa coordenadas
e identificadores de la respuesta autenticada. Los excluye junto con
observador, fotos y nombres de setales antes de contestar al modelo.
Si cambia la revisión entre lecturas o falta una página, rechaza el resultado.

Las [nuevas rutas](../../rainmapper_core/mushroom_map_read.py) comparten un
bloqueo sin cola y contrato `map_read_v1`. Rechazan parámetros repetidos o
desconocidos. El modelo recibe un máximo de cinco estaciones a 15 km o cinco
pares de área y especie. Los extremos de temperatura y humedad y la lluvia
acumulada incluyen días con datos por variable. Cero es un valor válido.
No sumar estaciones ni confundir una estación con una interpolación.
El [lector semanal](../../rainmapper_core/mushroom_read_forecast.py) distingue
publicación caducada, falta de cobertura, especie sin modelo, fuera de temporada,
abstención, resultados parciales y empates. El IFF va de 0 a 100 y no expresa
un porcentaje de éxito. Nunca recomendar a partir de datos caducados.

En la versión 0.2.343, `/api/mushrooms/prediction-map/capabilities` puede
responder 403 cuando la cuenta carece de los tres permisos. Por eso el
diagnóstico usa `/auth/session` y omite nombre, correo e identificador.
El servidor sigue verificando la autorización al leer observaciones.

Si no hay sesión, cambia el equipo, falta un permiso o la respuesta es
inválida, devolver error sin datos previos. Cada lectura autenticada actualiza
la última conexión del dispositivo en el [servidor](../../rainmapper-app/app/web_server.py#L20960).
La cuenta personal de Llama Chat usa los permisos de las API ya existentes.
El permiso del **asistente del mapa** protege la integración en el visor y
sus futuros turnos. No restringe por sí mismo el acceso normal del usuario a
las API que ya tenía autorizadas.

Si aparece «No se ha podido contactar con Rainmapper en HA por Tailscale»,
la lectura no terminó. No interpretes el error como cero observaciones ni
cambies la contraseña. Comprueba la conexión al equipo con
`tailscale ping --c 1 --timeout 5s homeassistant` y vuelve a preguntar por
los permisos cuando se recupere. Que Tailscale muestre el equipo conectado
no confirma que la aplicación responda. La consulta de perfiles del catálogo
y la resolución de municipios pueden seguir funcionando sin esa conexión.
No se amplía el plazo ni se repiten llamadas automáticamente.

Las [pruebas locales](../../tests/test_map_assistant_mcp.py) sustituyen la red
por el controlador de Rainmapper, con un usuario y observaciones ficticios.
No crean cuentas, dispositivos o trabajos en HA real.
Ver [evidencia y límites](evidence.md).
