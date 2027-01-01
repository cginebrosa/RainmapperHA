# Consultar Rainmapper desde Llama Chat en el Mac

[Inicio](README.md) · [Diseño](design.md) · [Vista previa del mapa](prototype.md)

El chat de llama.cpp sirve para consultar la API de Rainmapper con una sesión
personal del Mac. El mapa tiene su propio flujo de autenticación. Nunca
utiliza el token del chat. El prototipo del mapa sigue simulando dos zonas,
aunque Llama Chat ya consulte observaciones reales.

Para comprobar la conversación completa, consulta las [pruebas directas con Qwen](qwen-chat-real.md).
Consulta las [descripciones del MCP y sus variantes largas](mcp-tools.md)
y la [comparación de llamadas por API](mcp-dialogues.md). La pantalla de
herramientas muestra el catálogo del servidor, que puede diferir del enviado
en una petición de prueba.

## Usar Cherry Studio y Llama Chat a la vez

En Finder, abre [cherry_start.command](../../cherry_start.command) una sola vez.
Espera a que Qwen esté listo, deja abierta la terminal y entra en
[Llama Chat](http://127.0.0.1:9931/). El servidor ya incluye el MCP de
Rainmapper con la copia del Mac. Comprueba **Rainmapper 8/8** en **Tools**
en una conversación nueva. Cherry gestiona su propia conexión al MCP.
Cherry, Llama Chat y el mapa comparten dos turnos y un total de 65.536 tokens
de contexto. Si los dos turnos están ocupados, el mapa puede pedirte que esperes.
Si el Mac está vinculado, el enlace de HA arranca con Qwen y termina con él.
Deja abierta la terminal aunque cierres VS Code.

El servidor conserva el modelo ISTA, la visión, los 65.536 tokens de contexto
y el modo `--offline`. Limita la caché de conversaciones a 2 GiB y activa
el proxy MCP para destinos públicos como el dominio HTTPS de Home Assistant.
Puedes comprobar el arranque compartido con
`./cherry_start.command --check`.

Desde Terminal, `./cherry_start.sh --llama-chat` inicia el mismo servidor
sin abrir Cherry y `./cherry_start.sh` inicia solo la API. Cerrar Cherry
deja el servidor en ejecución. Todos los lanzadores usan el puerto 9931.
Para cambiar de modo pulsa **Ctrl+C** en la terminal antes de arrancar otro.

## Probar la copia local desde Finder con Llama Chat

Desde el 31/12/2026, el arranque sin argumentos de los dos atajos usa la
[copia local](api-local.md) del Mac. El MCP de Rainmapper abre una sesión
temporal con permisos de prueba y sirve lecturas del catálogo, registros,
meteorología y Predictor mediante el servidor HTTP local. Al iniciar se
comprueba el catálogo. Si falla, se cancela el arranque. No se recurre a
la cuenta de HA como alternativa. Los datos no se sincronizan con HA y la
cobertura del Predictor puede caducar. El MCP de Home Assistant configurado
por separado en el navegador conserva su propia conexión.

Si el servidor está parado, haz doble clic en [`llama_chat_start.command`](../../llama_chat_start.command)
desde Finder. Deja abierta la ventana de Terminal que se inicia. Puedes cerrar
VS Code. Para detener Qwen, pulsa **Ctrl+C** en esa ventana.

El acceso de Finder ejecuta el mismo [`llama_chat_start.sh`](../../llama_chat_start.sh)
que puedes iniciar desde cualquier carpeta en Terminal.

```bash
~/Developer/RainmapperHA/llama_chat_start.sh
```

Sin argumentos equivale a `--vision --ui-mcp-proxy --local`. Si indicas
opciones, el atajo pasa solo esas opciones al lanzador Python. Incluye
`--local` para mantener la copia local, por ejemplo `./llama_chat_start.sh --vision --local`
para usar visión sin proxy. Omitir `--local` al dar opciones selecciona
la sesión de HA por Tailscale. Reserva ese modo para una instalación que
ya ofrezca las rutas de lectura. Para cambiar de modalidad hay que detener
el servidor en Terminal y volver a arrancarlo.

1. Abre [Llama Chat](http://127.0.0.1:9931/) en el Mac. Si ya estaba abierto,
   recarga con **⌘R** y abre un chat nuevo. Comprueba en **Tools** que aparece
   **rainmapper 8/8**. Comprueba que `rainmapper_condiciones` admite
   `detalle` y `rainmapper_observaciones` admite `fechas`.
   Una conversación anterior puede conservar sus propias
   herramientas y respuestas. No hace falta introducir de nuevo la contraseña.
2. Prueba «Según Rainmapper, ¿cuántas observaciones reales de camagrocs hay y
   cómo se reparten por meses?». Si aparece **Allow once**, comprueba que pide
   `rainmapper_registros` con la especie correcta. Es la confirmación del chat
   para esa lectura. Comprueba en el resultado que la fuente indica
   «Rainmapper local (copia del Mac)».
3. Abre el detalle de la herramienta y contrasta las cifras con el texto de
   Qwen. Si la herramienta no se ejecutó o devolvió un error, descarta cualquier
   cifra que el modelo presente como actual. Pide una operación por turno.

**Comprobación del 31/12/2026.** Tras ejecutar el archivo `.command` se verificaron
las siete herramientas de lectura en `GET /tools`. Al llamar directamente
desde `POST /tools` en la versión 13368, el calendario para hoy devolvió
siete especies principales y seis secundarias. El Predictor para Barcelona
a 50 km devolvió `sin_candidatos`. Es una comprobación del servidor de
Llama Chat, independiente de la elección de herramientas que haga Qwen.

**Conexión a HA.** El adaptador de esta rama requiere las nuevas rutas
de Rainmapper para consultas con filtros, fichas, municipios, meteorología
y recomendaciones. La [verificación local](api-local.md) cubrió el MCP por
stdio en el Mac y el servidor HTTP dentro de la imagen de HA reconstruida.
Ver [pruebas de elección de herramientas y respuesta final de Qwen](qwen-api-local.md).
No actualizar el adaptador de uso diario por separado si la instalación
todavía carece de esas rutas.

## Qué instrucciones recibe Qwen

En Llama Chat `b13368-7b923e60a`, usa **Settings → System message** para
las reglas generales que quieras incluir en chats nuevos. Hay un
[texto editable para el chat](Rainmapper-Qwen.txt). Comprueba aparte que
**Tools** indica **8/8** si quieres consultar Rainmapper con el catálogo actual.

[Rainmapper](../../assistant/map/mcp_server.py#L8) anuncia sus propias
[instrucciones](../../assistant/map/guidance.py#L3) al conectar. Una sesión
local por `stdio` devolvió los 784 caracteres exactos en `initialize`.
El `GET /tools` de llama-server entregó las siete definiciones sin el campo
`instructions`. El [protocolo MCP](https://modelcontextprotocol.io/specification/2025-11-25/schema#initializeresult)
deja al cliente decidir si incorpora ese campo al mensaje de sistema.

El 31/12/2026 se enviaron dos turnos iguales desde Safari en chats nuevos
con Rainmapper y Exa activos. Un intermediario local temporal reenvió la
petición original al mismo Qwen y comparó `/v1/chat/completions` con el
texto de `/apply-template` para ese cuerpo. Ambos turnos incluyeron las
siete descripciones de Rainmapper y las dos herramientas de Exa. Ninguno
incluyó los tres fragmentos buscados en las instrucciones generales de
Exa, visibles en su ficha. Con **System message** vacío solo se envió el
mensaje de usuario. Al pegar el texto de `guidance.py` con una marca de
control, el texto completo y la marca aparecieron una vez tanto en la
petición como en la plantilla. Esta prueba verifica la entrega. Para evaluar
si Qwen sigue las instrucciones hacen falta preguntas con lecturas reales.

## Modelo local y consultas web

El lanzador usa el GGUF del Mac y conserva `--offline`. Esta opción de
[llama.cpp 13368](https://github.com/ggml-org/llama.cpp/blob/7b923e60a/tools/server/README.md)
fuerza el uso de caché en la descarga de recursos. El navegador y los
procesos MCP tienen sus propias conexiones. El proxy de MCP permite
conectar servidores MCP compatibles. La búsqueda se configura en el
navegador, por separado del lanzador. El proveedor recibe los términos
de búsqueda y las URL que se le envíen. Evitar datos privados del mapa
y de la casa. Para pruebas públicas, usar una conversación nueva.

En Safari, abrir **MCP → Add MCP server** y usar el
[acceso sin cuenta de Tavily](https://docs.tavily.com/documentation/keyless).
Configurar `https://mcp.tavily.com/mcp/`, nombre `Tavily`, cabecera
`X-Tavily-Access-Mode` con valor `keyless`, autenticación desactivada
y **Use llama-server proxy** activado. El 31/12/2026 se mostraron cinco
herramientas en Safari. Dejar activas solo `tavily_search` y `tavily_extract`.
Para desconectar la búsqueda, desactivar el grupo Tavily en MCP. Se dejó
desactivado tras la prueba del 31/12. Tanto la búsqueda como la lectura
respondieron `monthly_cap_reached_bonus_eligible`. Qwen ejecutó ocho scripts
adicionales y terminó reconociendo que no podía verificar el dato. En este
caso conviene detener la consulta al agotarse la cuota.

Llama Chat también sugiere [Exa](https://exa.ai/docs/get-started/exa-mcp).
Al comparar los esquemas públicos de búsqueda y lectura con `tools/list`,
Exa ofreció 3 y 4 parámetros respectivamente, y Tavily 17 y 7. El tamaño
del esquema por sí solo no mide la latencia ni la calidad de las fuentes.

Para repetir con Exa, elegir **MCP → Add MCP server → Exa** en Safari.
La URL sugerida fue `https://mcp.exa.ai/mcp`. Funcionó la conexión sin
cuenta, clave ni proxy. Comprobar que aparecen `web_search_exa` y
`web_fetch_exa`. La primera busca páginas por su contenido y la segunda
lee una o varias URL. El acceso gratuito tiene límites. Para explorar
filtros por dominio y fecha se puede añadir `web_search_advanced_exa`
mediante el parámetro `tools` de la URL. La definición de esa herramienta
añadiría 20 parámetros. Se consultó su esquema sin activarla.

En **New → + → Tools** se elige la configuración de los chats futuros.
Dentro de una conversación los cambios solo afectan a esa conversación.
En el primer intento de comparar Exa se había desactivado Tavily solo
en el chat anterior y Qwen volvió a elegirlo. Se descartó ese turno.
Con solo las dos herramientas de Exa activas, Qwen hizo dos búsquedas
para el inicio de la primavera de 2027. Indicó el 20 de marzo a las 21:25
peninsulares, coincidente con el [IGN](https://astronomia.ign.es/es/inicio-estaciones/primavera).
El chat mostró 1 min 28 s en total y 19 s de generación. No consta una
lectura separada de la página. Después se restauraron los grupos originales
con Exa activo y Tavily desactivado en la configuración de futuros chats.

Al repetir en otro chat con solo Exa se añadió a la pregunta «Haz una única
búsqueda con numResults=2. Lee la fuente oficial con query y maxCharacters=900.»
Se vieron dos resultados y una lectura de la página del IGN que confirmó la
misma fecha y hora. Duración total 32 s, generación 14 s. En ambos casos
el chat indicó 16,28 tokens/s. El contexto previo podía reutilizarse en
la segunda medición. La comparación no separa ese efecto del volumen de
resultados. Los límites solo se pidieron en ese mensaje de prueba.

Para evaluar conversaciones, hacer las pruebas en Llama Chat y conservar
los turnos visibles. Registrar los argumentos, la respuesta de cada
herramienta y la contestación de Qwen. Contrastar los datos con la fuente
original. Las pruebas directas de la API sirven para aislar fallos.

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
.venv/bin/python -B -m assistant.map.llama_chat --vision --ui-mcp-proxy --local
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
| «¿Cuáles son los meses principales y los árboles asociados a los camagrocs?» | `rainmapper_especies` | Perfiles y catálogos de la instalación. Sesión válida. |
| «Localitza Manresa al catàleg municipal. Quina referència utilitza?» | `rainmapper_municipio` | Capa IGN de Rainmapper. Sesión válida. |
| «¿Qué hábitat consta en la última observación de camagrocs?» | `rainmapper_registros` | **Observation map access**. Fechas, recuentos y hasta cinco fichas por defecto. |
| «Sin Predictor, ¿dónde ha llovido en bosques compatibles con las especies de temporada?» | `rainmapper_condiciones` | **Observation map access** e **Historical map access**. [Alcance del cruce](investigacion.md). |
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

En **Rainmapper → Users**, edita la cuenta que inició sesión desde el Mac.
No existe una casilla específica para el MCP. Para el Predictor activa
**Prediction access** y **Observation map access**. Para meteorología con fecha
final explícita activa **Historical map access**. Guarda con **Save user**.
El rol `free` admite estos permisos. Los cambios afectan también al uso de
esa cuenta en el mapa. Comprueba los permisos con `rainmapper_permisos`.
Esta rama requiere las rutas `/read/` de la tabla inferior.
Activar permisos no instala esas rutas.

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
sin secretos. Se restringe a `127.0.0.1:9931`, dos ranuras, el origen local
del chat y el servidor MCP de Rainmapper por entrada y salida estándar.
No habilita herramientas de archivos, consola ni agente. El lanzador Python
activa el proxy solo con `--ui-mcp-proxy`, opción que incluye el atajo
de shell cuando se ejecuta sin argumentos. Ver la [guía de llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#mcp-servers).

Comprobar `curl -fsS http://127.0.0.1:9931/tools`. Debe mostrar las ocho
herramientas anteriores con `type=mcp` y `permissions.write=false`.
El [proceso MCP](../../assistant/map/mcp_server.py) usa entrada y salida
estándar. llama.cpp lo inicia para descubrir las herramientas y al utilizarlas.
No necesita un puerto MCP abierto. Que aparezcan en la lista solo confirma
el registro, no una sesión válida ni acceso a datos.

## Límites de la API

El [cliente de lectura](../../assistant/map/rainmapper_read.py) acepta nueve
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
| `/read/seasons` | 8 KiB | Sesión válida. Calendario de la instalación. Con `species` devuelve también hospedadores y bosques principales. |
| `/read/municipality` | 8 KiB | Sesión válida. `place` admite el nombre oficial o código IGN de once cifras. |
| `/read/observations` | 8 KiB | Permiso de observaciones. Recuentos por especie con `year`, `month` y el par `place` y `radius` opcionales. Con `dates=1`, total y hasta diez fechas distintas recientes en lugar del desglose por especie. |
| `/read/records` | 8 KiB | Mismo permiso y filtros. Añade `species` obligatorio y `detail=1` para hasta cinco fichas con posición por página (`page`, desde 1). El MCP solicita detalle salvo `ficha=false`. Los recuentos mensuales cubren el conjunto filtrado. |
| `/read/conditions` | 8 KiB | Observaciones e histórico. De 1 a 30 días en `days`, `end` inclusivo hasta ayer, `page` desde 1, `species` y par `place` y `radius` opcionales. |
| `/read/weather` | 8 KiB | Sesión válida. `place`, entre 1 y 60 días completos en `days`, `end` opcional e inclusivo con permiso de histórico. |
| `/read/forecast` | 8 KiB | `place` y `radius` de 1 a 200 km juntos u omitir ambos. `date` admite today, tomorrow o fecha ISO. Por defecto hoy. `species` opcional. Doble permiso. |

El MCP traduce `observaciones(fechas=true)` a `dates=1`. En el Mac,
`registros(ultima=true)` limita la respuesta a la última observación con
posición y su alcance. `condiciones` muestra dos ejemplos en la primera página.
Para ver los siguientes, repetir desde la página 1 con `detalle=true` y seguir
`siguiente_pagina`. Así se conservan los ejemplos tercero a quinto.

El [adaptador](../../assistant/map/queries.py) realiza un GET por consulta
válida. Rainmapper comprueba la sesión y los permisos al atenderlo. Resuelve
nombres, calcula distancias y resume los registros sobre una misma revisión.
La respuesta de registros contiene hasta diez fechas y abundancias. Excluye
identificadores, coordenadas privadas, observadores, fotos y nombres de setales.
Un filtro de radio excluye los registros sin posición. El recuento global
incluye también esos registros.

Las [nuevas rutas](../../rainmapper_core/mushroom_map_read.py) comparten un
bloqueo sin cola y contrato `map_read_v1`. Rechazan parámetros repetidos o
desconocidos. El modelo recibe un máximo de cinco estaciones a 15 km o cinco
pares de área y especie en el ranking. El resumen por especie puede añadir
un ejemplo favorable para cada una de hasta cinco especies fuera del corte.
Los días de lluvia, la última lluvia y las mínimas bajo cero se calculan sobre
días medidos. Los extremos de temperatura y humedad y la lluvia
acumulada incluyen días con datos por variable. Cero es un valor válido.
No sumar estaciones ni confundir una estación con una interpolación.
El [lector semanal](../../rainmapper_core/mushroom_read_forecast.py) distingue
publicación caducada, falta de cobertura, especie sin modelo, fuera de temporada,
abstención, resultados parciales y empates. El IFF va de 0 a 100 y no expresa
un porcentaje de éxito. Nunca recomendar a partir de datos caducados.

En `recomendaciones`, `fecha` identifica el único día que se ha contado.
`inicio` y `fin` delimitan la publicación semanal. Cada especie y área cuenta
como un par, incluso cuando otra especie comparte el área. `desglose_dia` suma
todos los pares del ámbito antes de recortar el ranking. Separa inciertas,
desfavorables, abstenciones en la selección del modelo, abstenciones del
dictamen, falta de geometría y falta de resultado. Una abstención por selección
de modelo no identifica la meteorología como causa. Si la API anterior omite
este desglose, el MCP conserva los recuentos disponibles sin inventar el motivo.
Para contrastar un nombre ambiguo, `especies()` devuelve las listas
`especies` y `nombres_comunes` en el mismo orden.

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
no confirma que la aplicación responda. También las consultas de perfiles y municipios necesitan esa conexión.
No se amplía el plazo ni se repiten llamadas automáticamente.

Las [pruebas locales](../../tests/test_map_assistant_mcp.py) sustituyen la red
por el controlador de Rainmapper, con un usuario y observaciones ficticios.
No crean cuentas, dispositivos o trabajos en HA real.
Ver [evidencia y límites](evidence.md).
