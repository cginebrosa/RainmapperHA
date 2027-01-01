# Requisitos del asistente del mapa

[Inicio](README.md) · [Diseño](design.md) · [Tareas y pruebas](tasks.md)

**Acordado con el usuario.** Acceso desde el mapa de Rainmapper, Qwen4 local
sin entrenamiento, texto, comandos de voz, compatibilidad Android, acceso
voluntario a la posición del dispositivo y respuestas habladas cuando sea
posible. Los controles, criterios de cálculo y fases siguientes son propuestas
para validar en el prototipo.

## Uso en el campo

### R01 · El mapa es la pantalla principal

- El usuario autorizado abre **Asistente** en la barra del mapa de lluvias. El
  panel aparece abajo en móvil y al lado en escritorio. Puede reducirlo,
  consultar una ficha y volver sin perder los datos de la conversación.
- Abrir, escribir o dictar conserva periodo meteorológico, capas, filtros,
  orientación, zoom y selección. Solo una acción de encuadre cambia la cámara.
  Cerrar retira las marcas temporales del asistente. Ningún gesto crea una observación.
- Debe funcionar en Chrome para Android, Safari para iPhone y Safari en Mac.
  Comprobar también el mapa integrado en Home Assistant en ambos móviles.
  Mostrar qué capacidades faltan en cada entorno. Probar teclado virtual,
  rotación, pantalla estrecha, foco, lector de pantalla y botones táctiles.

### R02 · Preguntas y correcciones

El usuario puede alternar voz y teclado, castellano y catalán, incluso en un
mismo diálogo. Puede pedir una recomendación, comparar zonas, entender un
resultado y controlar la vista. Las respuestas siguen el idioma de la consulta
o el elegido expresamente. Los nombres locales se conservan.

| Lo que dice el usuario | Acción esperada |
|---|---|
| «¿Dónde irías mañana a buscar camagrocs?» | Pedir el origen. Conservar fecha y especie. Ofrecer un radio editable. |
| «Manresa», tras «¿Desde dónde sales?» | Resolver el municipio y proponerlo como salida. |
| «Manresa», tras «¿En qué zona busco?» | Resolverlo como destino. Conservar la salida, si la hay. |
| «Manresa», sin contexto | Preguntar si es salida, zona de búsqueda o lugar a centrar. |
| «Sortim de Vic, però volem buscar al Berguedà» | Mantener salida y destino separados. Advertir si falta delimitación o cobertura. |
| «Cerca de Vic» | Centrar la búsqueda en Vic. No atribuir al usuario una posición actual. |
| «Y a 20 km como máximo», «quita el límite» | Cambiar solo el radio. Pedir acotar la zona si queda una búsqueda excesiva. |
| «Demà passat», «millor diumenge» | Resolver en el calendario del Predictor, mostrar fecha absoluta y comprobar cobertura. |
| «Mejor rovellons», «cualquier seta» | Sustituir especie o quitar el filtro. No confundir “bolets” con una especie. |
| «Compara las dos primeras», «¿por qué la segunda?» | Referirse a la lista visible de la consulta actual. Pedir aclaración si ha cambiado. |
| «Enséñame la primera», «acerca el mapa», «vuelve a la vista anterior» | Ejecutar la acción visual permitida, sin recalcular la predicción. |
| «Llegeix el resum», «para», «repite» | Controlar la lectura durante un turno de voz o con botones. |
| «Empieza de nuevo» | Limpiar filtros conversacionales, referencias, posición y resultados temporales. |
| «Borra mis observaciones» | Informar del alcance de consulta. No escribir ni ejecutar órdenes externas. |

### R03 · Posición del dispositivo y punto elegido

- «Cerca de mí» o «aquí» ofrece **Usar mi ubicación**, **Marcar en el mapa**
  y **Escribir o decir un lugar**. Pedir permiso para una sola lectura al tocar
  el control. El GPS del teléfono puede intervenir según el sistema. No pedir
  permisos al cargar, deducir ubicación desde la IP ni seguir al usuario en segundo plano.
- Mostrar procedencia, hora y precisión en metros sobre el mapa. Permitir
  aceptar, actualizar, sustituir o retirar la posición. Si llega una lectura
  tardía tras escoger otro origen, ignorarla. El permiso de micrófono es independiente.
- Si la posición es aproximada, advertirlo. Si la incertidumbre afecta al
  límite del radio, señalar los casos fronterizos y ofrecer corregir el punto.
  Al caducar la lectura se pide actualizarla antes de volver a usar «donde estoy».
- Si se deniega el permiso, se agota el plazo o falta GPS, continuar el mismo
  diálogo con municipio, coordenadas o punto marcado. Arrastrar el mapa conserva
  el origen. «Busca en esta vista» usa expresamente el área visible.
- Si solo se conoce un polígono municipal, mostrar la referencia propuesta y
  permitir ajustarla. Una coincidencia de nombre por sí sola no fija el punto de salida.

### R04 · Hablar sin escribir

- Pulsar para hablar, indicar cuándo escucha, pulsar para terminar o cancelar.
  Mostrar la transcripción y dejar corregir por voz o teclado. Con dictado
  inequívoco se puede continuar sin teclear. Si hay duda entre dos lugares,
  especies, cifras o fechas, ofrecer alternativas y aceptar una respuesta oral.
- Aceptar peticiones completas y frases breves. Simular ruido de campo, silencio,
  interrupción, doble pulsación y pérdida de red. Cancelar descarta la toma y
  deja intacto el estado anterior. Sin permiso o transcripción disponible, conservar el texto.
- El usuario debe saber si el audio se transcribe en el dispositivo o en su Mac.
  No enviar audio a un servicio de terceros. No escuchar continuamente.

### R05 · Escuchar la respuesta

- Siempre mostrar la respuesta escrita. Incluir **Escuchar**, **Detener**,
  **Repetir** y la opción de leer automáticamente tras una consulta hablada.
  La lectura automática empieza desactivada. Si el navegador requiere un gesto,
  ofrecer reproducción manual.
- La voz lee un resumen breve del resultado visible en el idioma seleccionado.
  Conservar fecha, alcance, incertidumbre, ausencia de datos y abstención cuando
  correspondan. Omitir coordenadas exactas, identificadores y nombres privados
  de setales en la lectura automática.
- Detener la lectura al pulsar el micrófono, cancelar, cerrar, salir de la página
  o recibir una nueva consulta. Para decir «para» se pulsa primero el micrófono.
  El botón de parar actúa de inmediato, sin pasar por Qwen. Si falta voz local,
  conservar texto y ofrecer solo alternativas locales disponibles.

## Resultados fiables

### R06 · Comprender y validar

El usuario habla libremente. Qwen propone una herramienta y sus argumentos
según la conversación. Los ejemplos de R02 son casos de prueba, no frases
obligatorias. Rainmapper valida la propuesta antes de actuar. Una sola operación
por turno y una petición activa cada vez en el asistente del Mac. Si está
ocupado, avisar sin encolar. Al cancelar, cerrar o cambiar de sesión, ignorar
las respuestas pendientes. Nunca pasar al simulador en silencio si falla Qwen.

Distinguir salida, centro del radio, destinos, especie, fecha y distancia.
Conservar el texto original de los nombres. Resolver alias y plurales contra el
catálogo. Un valor desconocido o ambiguo requiere aclaración. Si Qwen escribe
«camarocs» y se dijo «camagrocs», verificar el original antes de avanzar.
En una búsqueda general se admiten varias especies o ningún filtro de especie.

El calendario se toma del servicio y se muestra la fecha efectiva. No sustituir
silenciosamente una fecha fuera de cobertura por hoy. Los radios se expresan
en kilómetros en línea recta. No convertir duración de viaje, desnivel o altitud
en distancia. Si el usuario pide minutos de coche, explicar la limitación.

### R07 · Recomendaciones y mapa sincronizados

- Preguntar solo por información necesaria. Una comparación entre zonas concretas
  puede resolverse sin GPS. En búsquedas abiertas ofrecer alcance antes de consultar.
- Mostrar áreas autorizadas con datos disponibles y su distancia de referencia
  cuando proceda. Una tarjeta y su marca comparten identidad. Tocar una destaca
  la otra. Se puede explorar el resto sin iniciar trabajos nuevos.
- Distinguir área, setal y punto. Un índice de área no acredita el valor de cada
  setal. Respetar dictamen, confianza, motivos y orden de Rainmapper. El IFF
  no garantiza encontrar setas ni se presenta como porcentaje de éxito.
- Diferenciar cero, abstención, datos caducados, especie fuera de temporada,
  ausencia de candidatos y cobertura parcial. Si no hay señales favorables,
  decirlo. Si solo se han evaluado algunas zonas, explicitar cuántas y evitar
  proclamar un ganador global. Con empate, mostrarlo.

### R08 · Permisos, privacidad y disponibilidad

En **Usuarios**, incorporar el permiso individual **Usar el asistente del mapa**
(`can_use_map_assistant`). Desactivado para altas y cuentas existentes sin el
campo, incluido el administrador. No cambiar el resto de permisos. Al habilitarlo
se puede conversar y navegar. Para cada dato se necesita además su permiso
específico, por ejemplo, predicciones, históricos u observaciones. Un permiso
de datos por sí solo tampoco habilita el asistente.

El mapa reutiliza la sesión de Rainmapper del usuario actual. No pide una segunda
contraseña ni usa una cuenta compartida. Verificar el permiso en el servidor
antes de enviar texto o audio al Mac y antes de devolver resultados. Si se
revoca, bloquear nuevas consultas y descartar el turno, el audio y las marcas
en curso al detectar el cambio. Una petición directa debe respetar las mismas
reglas que el botón. El dictado y el GPS requieren además consentimiento en el
dispositivo.

El [MCP de Llama Chat](mcp.md) sirve para pruebas personales en el Mac, separado
del mapa. La sesión de ese cliente se establece una vez fuera del chat. No
pedir la contraseña por consulta. Si deja de ser válida, detener la consulta.
No trasladar su autoridad al visor, a otro usuario ni al modelo.
Separar las referencias del Mac (perfiles y municipios), las observaciones de
la sesión en HA y los resultados publicados del Predictor. Si una versión de
HA carece de una ruta, comunicarlo. Nunca sustituirla por la copia de prueba.
Limitar el servidor a `127.0.0.1` con dos ranuras de contexto compartido. La visión se activa
de forma explícita en el lanzador y no concede permisos sobre fotos de HA.

Comprobar la sesión y los permisos aplicables en el servidor antes de consultar
o mostrar datos. Quien carezca de acceso a setales privados tampoco debe
descubrirlos por chat, voz, recuentos, errores ni marcadores. Cambiar de usuario
debe vaciar el estado. No persistir por defecto audio, transcripciones, GPS o historial.

Si se apaga el Mac, se pierde la red o falla el modelo, indicar qué función falta.
El mapa y sus controles siguen disponibles en la medida en que funcionen por sí
mismos. Cancelar e ignorar respuestas antiguas. No cambiar de proveedor, activar
el worker, pedir más permisos ni arrancar cálculos para suplir un fallo.

### R09 · Fuera del primer prototipo

Quedan para una revisión posterior las fotos, la identificación visual, las rutas
por carretera, el uso sin conexión, la escucha permanente y cualquier escritura
en Rainmapper. No se contempla entrenar Qwen ni modificar el predictor científico.
La [verificación de visión](evidence.md) solo determina viabilidad técnica.
