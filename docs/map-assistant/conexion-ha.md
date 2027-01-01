# Asistente del mapa en Home Assistant

[Volver al asistente](README.md) · [Flujo de publicación](../release-flow.md)

Esta guía corresponde a [Rainmapper HA 0.2.349](../reports/release-ha-0.2.349-2027-01-01.md).

## Actualizar desde 0.2.348 con el Mac vinculado

1. Detener con Ctrl+C el enlace manual y Qwen si siguen en ejecución.
2. Instalar 0.2.349 en HA. En el Mac actualizado, abrir `cherry_start.command` una vez.
   El [lanzador común](../../assistant/map/llama_chat.py) inicia Qwen con dos turnos y
   arranca automáticamente el enlace si ya existe la vinculación. Mantener abierta
   esa terminal. VS Code puede cerrarse. Ctrl+C detiene Qwen y el enlace.
3. Recargar el mapa. Preguntar «observaciones de rovellon cerca de Solsona»,
   responder «20» cuando pida la distancia y confirmar la especie si lo solicita.
   Para empezar otra búsqueda, pulsar **Nueva consulta**.

Al reiniciar HA o Rainmapper, el enlace reintenta la conexión mientras Qwen sigue
en marcha. Si la clave deja de ser válida, revisar la vinculación en Terminal.
La ubicación denegada desde el icono de inicio del iPhone sigue pendiente de
diagnóstico. Se puede usar **Marcar punto** mientras tanto.

## Actualizar desde 0.2.347 con el Mac vinculado

1. Instalar 0.2.348 en HA y esperar a que arranque Rainmapper.
2. Detener solo el enlace con Ctrl+C en la terminal de `asistente_ha.command`.
   Abrir de nuevo ese lanzador desde el proyecto actualizado. Reutiliza la clave de
   `local/runtime/map-assistant/ha-bridge.json`. Mantener Qwen, Cherry y el worker como están.
3. Volver a abrir el mapa en Safari y confirmar **Mi ubicación**. Preguntar por
   las observaciones de 2026 a 100 km desde esa ubicación. Comprobar el año,
   el radio y el resumen por especies. El recuento depende del origen y los datos de HA.
4. Probar con un nombre dictado dudoso. Revisar la especie propuesta antes de confirmar.

## Qué usa cada visor

- **Copia del Mac** identifica el visor privado de pruebas. Usa la copia local y una cuenta de prueba. Recargar esa página no la convierte en HA.
- **Home Assistant** identifica el mapa protegido de la instalación con el enlace configurado. Rainmapper en HA resuelve cada lectura contra sus datos. El Mac aporta Qwen y el dictado en castellano. El móvil hace la lectura en voz alta. El chat de Cherry y su sesión MCP son independientes.
- **Manos libres** empieza desactivado. Al tocar el micrófono se inicia un dictado de hasta 12 segundos. Activado, envía al terminar y lee la respuesta si hay una voz local disponible. Desactivado, permite revisar y editar antes de enviar. La preferencia queda en el navegador. No hay escucha continua.
- Para buscar hallazgos cercanos, confirmar **Mi ubicación** o **Marcar punto** y preguntar por especie y radio. El GPS caduca a los dos minutos. Las coordenadas del origen se envían a Rainmapper por POST, fuera de la llamada al modelo. Al preguntar por zonas se toma una presencia por área y se muestran hasta cinco, ordenadas por distancia en línea recta al hallazgo más cercano. Sin origen se priorizan las más recientes. Se cuentan aparte los registros sin área. Una presencia muy escasa puede no ser favorable para recolectar.

## Vinculación privada tras instalar

1. En el Mac, tener Tailscale conectado y el equipo `homeassistant` accesible por su IP de Tailscale al puerto web 8099. El enlace comprueba la identidad del equipo. No publicar llama.cpp ni reenviar puertos desde Internet.
2. Iniciar Qwen con `cherry_start.command` si todavía no está activo. La comprobación de modelo se hace en `127.0.0.1:9931/v1/models`. El dictado requiere el entorno local de Whisper y `ggml-small.bin` en `local/runtime/map-assistant/`.
3. Para vincular por primera vez, abrir `asistente_ha.command`. Pulsar Intro para generar una clave aleatoria. Pegarla desde el portapapeles en la opción `map_assistant_token` de Rainmapper, vaciar el portapapeles, guardar y reiniciar la aplicación de Rainmapper. Volver a Terminal y pulsar Intro. Mantener el enlace y Qwen activos. Al terminar esta primera sesión, cerrar ambos con Ctrl+C. En arranques posteriores basta con `cherry_start.command`.
4. En el perfil deseado activar **Map assistant access**. Está desactivado inicialmente para todos los roles. Para consultar fichas y zonas se requiere además el permiso de observaciones, para condiciones también histórico y para el Predictor también predicción. Para ver las observaciones en móvil comprobar `maplibre_observations_mobile_enabled`. Volver a abrir el mapa protegido con la cuenta elegida.
5. Para desconectar temporalmente, interrumpir el enlace con Ctrl+C. Para deshabilitarlo en HA, vaciar la clave y reiniciar Rainmapper. Para renovar la clave, revocar primero la anterior y retirar el fichero privado `local/runtime/map-assistant/ha-bridge.json` del Mac antes de repetir la vinculación. Evitar copiar la clave en registros, capturas, Git o mensajes.

## Operación y prueba

En HA, si el enlace deja de estar disponible, el botón cambia a **Asistente · Sin conexión** y toma un color marrón. Al abrirlo se muestra un aviso. El botón vuelve a su aspecto habitual al recuperar la conexión. **Sin acceso** indica un problema de sesión o permisos. El aviso de conexión por sí solo no distingue entre un problema de red, el Mac apagado, el enlace cerrado o Qwen detenido.

El mapa comprueba el estado al cargar, al volver a primer plano, al abrir el asistente y cada 30 segundos mientras la página está visible. Consulta el enlace existente sin iniciar una inferencia ni actualizar la última actividad del dispositivo. Puede haber un desfase hasta que caduque la espera del Mac y se haga la siguiente comprobación. En la copia del Mac el propio visor depende del Mac y no hay enlace con HA que comprobar.

El Mac inicia una espera de hasta ocho segundos, renovable mientras responde el modelo. HA acepta un turno a la vez, sin cola persistente. Si se pierde el enlace en espera, el Mac tiene tres segundos para acusar recibo. Una petición ya aceptada puede agotar el límite de 30 segundos. No se usa el estado del worker. La caída del enlace no debe interrumpir el mapa. El estado puede cambiar entre abrir el panel y enviar.

El Mac vinculado es de confianza. Recibe texto, audio cuando se dicta y los datos acotados requeridos para interpretar o explicar el turno. Los permisos se revalidan en HA antes de entregar las lecturas y los resultados. El enlace nunca recibe la clave de sesión del usuario. La configuración privada se conserva fuera de Git.

La [prueba del enlace](../../assistant/evaluation/map_bridge_check.py) usa una imagen local reconstruida, dos cuentas desechables, conexión de bucle local, un secreto efímero y datos montados en solo lectura. Ejecutar tras la [prueba de imagen](../../assistant/evaluation/map_ha_local.py) con Qwen disponible. Pasar como argumento opcional la grabación de prueba de camagrocs en WAV mono PCM de 16 bits a 16 kHz. Esta prueba no valida la ruta de red de la instalación real ni las políticas de audio de Safari.
