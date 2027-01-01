# Plan de trabajo y aceptación

[Inicio](README.md) · [Requisitos](requirements.md) · [Diseño](design.md) · [Evidencia](evidence.md)

Las casillas marcan trabajo verificado. Las decisiones propuestas se revisan
al obtener mediciones. La secuencia permite probar voz y ubicación desde la
primera demostración, aunque falte la conexión al Predictor.

## Preparación

- [x] **T00** Documentar el cambio de objetivo, las limitaciones de la batería
  y la comprobación local de visión y síntesis. Conservar los pilotos, excluir
  entrenamiento y registrar lo que queda sin probar. [Resultados](evidence.md).

## Hito 1 · El mapa escucha, pregunta y muestra el origen

[Ejecución y resultados del prototipo](prototype.md). T03 y T04 siguen abiertas
hasta contrastar los permisos y las funciones de voz en dispositivos físicos.

- [x] **T01 · Base de integración** · R01, R08. Antes de programar, conservar
  el trabajo pendiente y comparar las piezas necesarias de `feature/local-llm`
  con la base actual de Rainmapper. Identificar responsabilidades del visor,
  del cliente de llama.cpp y del backend. Registrar qué se reutiliza y comprobar
  que la imagen HA queda libre de modelos, herramientas y datos privados del Mac.
- [x] **T02 · Conversación simulada** · R01, R02, R07. Tras T01, añadir el control
  al visor autenticado local bajo activación explícita. Usar respuestas sintéticas
  rotuladas como prueba. Verificar abrir, plegar, editar, elegir un punto, encuadrar
  dos alternativas, volver, cancelar y limpiar sin perder los filtros de lluvia.
- [ ] **T03 · GPS y permisos móviles** · R03, R08. Tras T02, probar lectura
  puntual, precisión, hora, posición aproximada, rechazo, caducidad y cambio
  manual. Registrar navegador, sistema, modo de acceso, HTTPS y permisos del
  contenedor. No conservar coordenadas en el informe.
- [ ] **T04 · Voz de extremo a extremo** · R04, R05, R08. Tras T01 se puede
  evaluar en paralelo con T02 la captura y el formato de audio. Comparar
  transcripción local en el Mac y en el dispositivo si está disponible.
  Medir tiempos, tamaño, memoria y errores en lugares, días y especies.
  Probar lectura local, interrupción y ausencia de voz. Integrar con T02,
  primero con datos simulados y canal privado de prueba. Verificar que la
  aplicación no envía dictado a proveedores externos.

**Demostración del hito.** Desde el mapa en Android y en iPhone, preguntar por
camagrocs, responder «Manresa», corregir a 20 km, oír el resumen y enfocar una
alternativa sin teclear. Repetir con ubicación del teléfono. Si un entorno solo
admite texto, documentarlo como compatibilidad parcial y mantener el hito abierto.

## Hito 2 · Qwen interpreta y Rainmapper resuelve

La [versión 0.2.347](../reports/release-ha-0.2.347-2026-12-31.md) incluye manos libres,
control de sesión y un enlace independiente del worker. La validación local está
aceptada. T05 queda abierta hasta comprobar el [enlace real](conexion-ha.md).
Después se abordará la [captura rápida](captura-rapida.md).

[Prueba de herramientas](evidence.md) y [chat personal con MCP](mcp.md).
El chat independiente permite probar las lecturas sin activar el canal T05.
Antes de la entrega en HA, revisar el diff, la paridad de la imagen y el
resultado de las pruebas locales. Pedir aceptación de la revisión concreta y
seguir el [flujo de release](../release-flow.md). No cambiar permisos de
cuentas existentes durante la instalación. Una vez desplegada, comprobar las
lecturas autorizadas con datos vigentes y contrastar con el Predictor.

- [ ] **T05 · Canal al Mac** · R01, R04, R05, R08. Tras T01 y la medición de T04,
  comparar transporte con las capacidades existentes. Probar vinculación,
  revocación, expiración y aislamiento por sesión. Medir bytes y memoria en HA
  y fijar límites antes de transferir nada. Comprobar que llamar desde un móvil
  fuera de la LAN no requiere exponer llama.cpp. No modificar el worker.
  Incluir el permiso individual en altas, edición, persistencia, inicio de sesión,
  capacidades y panel. Proteger cada futuro turno de voz y texto en el servidor,
  antes y después de consultar al Mac. No heredar su sesión personal.
- [ ] **T05a · Permisos del usuario del mapa** · Antes de habilitar el asistente
  en HA real, revisar el modelo de permisos con Carlos. En cada turno de voz
  o texto, Rainmapper debe identificar al usuario por la sesión del visor y
  autorizar cada lectura y acción en el servidor. La cuenta del MCP de
  escritorio queda fuera de este flujo. Ni el Mac ni Qwen pueden ampliar
  permisos o elegir la identidad. No enviarles las credenciales del visor.
  - Separar el acceso al asistente de los permisos de observaciones, áreas,
    histórico y Predictor. Aplicarlos también a repreguntas, alternativas,
    fichas, fotos y destinos para rutas. Revisar qué permisos exige cada cruce.
  - Probar dos usuarios con permisos distintos en paralelo, cambio de usuario,
    caducidad y revocación durante una respuesta. Revalidar antes de entregar
    resultados, descartar los pendientes y retirar del visor datos y marcas
    al perder acceso. Comprobar que contexto, caché y «la última» no cruzan
    sesiones. Una denegación debe distinguirse de una búsqueda sin resultados.
  - Validar en HA local incluso con el MCP de escritorio conectado con más
    permisos. Repetir con ese MCP desconectado. El resultado debe ser idéntico.
- [ ] **T06 · Intenciones y estado** · R02, R06. Tras T01, verificar esquema
  cerrado con el servidor instalado y validar respuestas inválidas, correcciones,
  horquillas temporales, reinicio, negaciones y respuesta de una palabra.
  Integrar T05 para las pruebas completas. Se repitieron los 100 turnos y las
  seis aclaraciones, con [resultados por filtro y ambigüedad aparte](evidence.md#interpretación-de-búsquedas-y-aclaraciones--30122026).
  Queda conservar la pregunta pendiente en el visor, distinguir salida y destino
  en frases completas y aclarar los municipios aislados sin contexto. Verificar
  los casos 020 y 069 y medir el estado acumulado tras las correcciones.
  La [prueba con nombres nuevos](mcp-dialogues.md#preguntas-nuevas-y-consumo-en-el-mac--30122026)
  acertó las llamadas en 11/12 turnos. El [ensayo de planes y fichas](mcp-reliability.md)
  resolvió también `llanegues` y completó 104/104 turnos simulados tras las
  revisiones. El mapa y el chat comparten dos ranuras. Queda validar el respaldo de cada cifra,
  los cambios de especie y el aislamiento entre sesiones reales. Probar
  la actualización del catálogo desde el adaptador sin reiniciar Qwen.
  [Lecturas directas de las siete herramientas](api-local.md) verificadas
  por HTTP local y stdio sin Qwen. Imagen local reconstruida y comprobada
  con el registro instalado y el reloj del sistema.
  Los [casos iniciales de Llama Chat](qwen-chat-real.md) se repitieron por
  [API con el MCP local](qwen-api-local.md). Resolver las distancias inventadas,
  los cambios de nombre o fecha y las respuestas sin lecturas suficientes.
  Evaluar con preguntas nuevas y verificar de nuevo desde el chat antes de aceptar.
- [ ] **T06a · Primera consulta desde el móvil** · R02, R08. Implementar el
  [precalentamiento del intérprete](design.md#primera-consulta-desde-el-móvil)
  en el Mac. La vista previa ya prepara el prefijo y permite medir por separado
  la lectura y la interpretación de Qwen en [Chrome local](lecciones-aprendidas.md#datos-e-interpretación-en-el-visor).
  Queda repetir A13 con T05 en Android y iPhone.
  Comparar mediana y p95 del primer turno y de los siguientes con órdenes
  equivalentes. Medir por separado la apertura del panel, el procesamiento de
  entrada, los tokens reutilizados, la generación y el tiempo desde el envío
  hasta la acción visible. Registrar presión de memoria y fallos.
  Seguir el [plan de reducción de contexto en Cherry y el mapa](benchmark-qwen.md#plan-para-reducir-la-entrada-en-cherry-y-el-mapa).
  Separar el coste de la primera entrada del de los reintentos de herramientas.
- [ ] **T06b · Probar Local Models de Cherry tras la optimización** · Petición
  del 31/12/2026. Hacer una prueba real de carga bajo demanda en Cherry con
  el mismo GGUF ISTA en dos partes. Comparar con el servidor independiente
  optimizado de T06a. Averiguar qué motor inicia, qué parámetros permite y
  si el mapa puede aprovechar la instancia sin depender de que el chat esté
  abierto. Medir arranque, memoria, caché y calidad con los mismos casos.
  [Protocolo y decisión pendiente](lecciones-aprendidas.md#próxima-comparación-con-local-models-de-cherry).
  No cambiar de motor ni iniciar la prueba durante la optimización actual.
- [ ] **T07 · Catálogos y geografía** · R03, R06, R08. Tras T03 y T06, resolver
  nombres, plurales y localizaciones autorizadas. Separar municipio, punto,
  centro y destino. Cubrir el [plural «trompetas negras»](qwen-api-local.md)
  con el catálogo de la instalación y verificar que se mantienen las
  aclaraciones cuando un nombre es ambiguo.
  El [ensayo de singular](qwen-api-local.md#comparación-de-plurales--31122026)
  obtuvo 2/7 fichas frente a 3/7 con las instrucciones habituales. Evaluar
  la selección entre nombres del catálogo sin inventar equivalencias.
  Verificar Manresa, Bellver, Vic, Berguedà, Ripollès y un
  lugar sin coincidencia. Comprobar que un fallo no activa Photon en segundo plano.
- [ ] **T08 · Acciones sobre el mapa** · R01, R02, R05. Tras T02 y T06, asociar
  «la segunda», «acerca», «vuelve», «léelo» y «para» a acciones limitadas.
  Verificar que una petición antigua o un ordinal sin referente no actúan sobre
  resultados nuevos. Probar pérdida de red durante grabación y durante respuesta.
  [Destinos del mapa](prototype.md#destinos-del-mapa) probados con fichas
  sintéticas en Chrome y datos locales en la API por separado. Tras T05a,
  repetir el recorrido completo en un teléfono con una observación, un área
  favorable y una alternativa de hábitat. Comprobar que la ruta de Google Maps
  apunta al destino elegido y que una zona se identifica como aproximada.

**Demostración del hito.** Un mismo plan validado al hablar y al escribir,
con nombres resueltos, pregunta de aclaración cuando corresponda y ningún
resultado inventado. Publicar las diferencias por campo e idioma y los fallos
de formato, sin mezclar interpretación con acierto científico.

## Hito 3 · Recomendaciones trazables

- [ ] **T09 · Lectura de datos preparados** · R06–R08. Tras T07, verificar
  permisos, identidad, cobertura y tamaño de la respuesta en una instantánea
  local. Implementar una consulta de área y fecha sin trabajos nuevos. Probar
  cero, abstención, empate, datos caducados y falta de cobertura. Comparar
  con el resultado del Predictor para la misma entrada y revisión.
  La [prueba de imagen](../../assistant/evaluation/map_ha_local.py) cubre el
  lector del chat con una publicación vigente al 30/12/2026 y paridad
  con el Predictor. Quedan la autenticación del visor y la comparación de las tarjetas.
- [ ] **T09a · Investigación de campo** · Tras T09, llevar al visor las
  [consultas de observaciones, hábitat y estaciones](investigacion.md).
  En el [ensayo local con Qwen](lecciones-aprendidas.md#investigar-con-qwen)
  se comprobaron dos repreguntas de condiciones y la propuesta de campo.
  Quedan el uso interactivo autenticado, las preguntas abiertas sobre series
  históricas y comprobar la calidad con otras zonas y especies.
  Validar cambios de año, cobertura parcial, coincidencias ambiguas y ausencia
  de modelo. Antes de afirmar un dato, exigir la lectura autorizada del turno
  y contrastar la tarjeta con su resultado. Conservar la distinción entre
  observación y visita durante las repreguntas. Medir primer turno y siguientes
  con el prefijo estable del mapa y el dispositivo real.
- [ ] **T10 · Respuesta, voz y marcas** · R02, R05, R07. Tras T08 y T09, mostrar
  fecha, distancia, alcance, confianza y dictamen. Cada marca debe identificar
  exactamente la tarjeta seleccionada. Comparar la explicación oral y la
  escrita con la respuesta de referencia. Mantener el texto determinista si
  la redacción del modelo altera valores o elimina advertencias.
- [ ] **T11 · Pruebas adversas y de privacidad** · R01–R08. Tras T10, probar la
  matriz inferior. Capturar únicamente métricas y evidencia anonimizada. Verificar
  ausencia de audio y ubicaciones en registros y cachés. Medir latencia por fase,
  picos de RAM, concurrencia, cancelación y recuperación con el Mac desconectado.
- [ ] **T12 · Validación local** · R01–R08. Tras T11, reconstruir la imagen HA
  local afectada, verificar el código efectivo y repetir el recorrido completo
  en dispositivos. Verificar paridad del worker solo si se afecta su contrato
  o ejecución. No lanzar entrenamientos ni precálculos por el asistente.
  Revisar pruebas y límites con el usuario antes de cualquier propuesta de release.

## Matriz mínima de aceptación

Cada fila se ejecutará con texto y, cuando proceda, voz. Usar datos ficticios
para permisos y errores. Marcar cada combinación como probada, fallida o pendiente.

| Caso | Entrada o condición | Resultado observable |
|---|---|---|
| A01 | «Mañana, camagrocs a 30 km» → «Manresa» | Conserva filtros, resuelve origen y muestra la referencia. |
| A02 | «Manresa» sin historial y tras preguntar por destino | Primero aclara. En el segundo caso fija el destino. |
| A03 | «Cerca de mí» con permiso y con denegación | Muestra precisión y permite aceptar o cambiar. Sin permiso ofrece lugar o punto y conserva el diálogo. |
| A04 | GPS aproximado, posición antigua o respuesta tardía | Advierte la incertidumbre, pide actualizar cuando procede y respeta el origen manual posterior. |
| A05 | «Sortim de Vic. Millor de Berga, diumenge» | Cambia la salida y el día. Mantiene especie y radio previos. |
| A06 | Ruido, silencio, micrófono ocupado o bloqueado | Ningún cambio de filtros. Repetir o escribir sin reiniciar. |
| A07 | Voz ausente, lector activo al pulsar el micro o al cerrar | El texto queda disponible. Sin eco, pistas abiertas ni reproducción tardía. |
| A08 | «Acerca la segunda» y después una lista distinta | Enfoca solo con referencia vigente. No ejecuta predicciones al navegar. |
| A09 | Solo abstenciones, un cero, empate y cobertura parcial | Cuatro respuestas diferenciadas y coherentes con el Predictor y la lectura. |
| A10 | Domingo sin cobertura, Mac apagado, poca red o cancelación | Mensajes distintos. Sin predicción inventada ni trabajos automáticos. |
| A11 | Permisos revocados, cambio de usuario y texto que intenta ejecutar órdenes | No se filtran nombres, recuentos, coordenadas ni respuestas de otra sesión. Sin escrituras. |
| A12 | Cambio de capas, medición, zoom, rotación y teclado | Sin doble manejo de gestos, pérdida de filtros ni paneles inaccesibles. |
| A13 | Enviar una orden al abrir, tras reiniciar el servicio y tras usar Cherry. Repetir con la ranura ocupada. | Con el Mac disponible, la primera orden tarda como las siguientes, sin saludo previo ni bloqueo al abrir. Si está ocupado, se informa sin interrumpir la consulta en curso. |

**Detalle de A11.** Probar altas y cuentas antiguas de todos los roles. Probar
asistente sin permisos de datos, permisos de datos sin asistente y cada combinación
autorizada. Revocar durante un turno y comprobar que el siguiente usuario no ve
mensajes, posición ni audio. Intentar acceso directo sin sesión y sin permiso.
Repetir con el MCP personal conectado y comprobar que no se usa como alternativa.
En Llama Chat verificar primer acceso, reutilización de sesión, revocación y
rechazo de rutas arbitrarias, redirecciones, peticiones paralelas y escritura.

| Entorno real a comprobar | Texto y mapa | GPS | Dictado ES/CA | Lectura ES/CA |
|---|---|---|---|---|
| Android · Chrome | Pendiente | Pendiente | Pendiente | Pendiente |
| iPhone · Safari | Pendiente | Pendiente | Pendiente | Pendiente |
| Mac · Safari | Pendiente | Pendiente | Pendiente | Pendiente |
| Android · vista integrada en HA | Pendiente | Pendiente | Pendiente | Pendiente |
| iPhone · vista integrada en HA | Pendiente | Pendiente | Pendiente | Pendiente |

**Criterios de bloqueo.** No aceptar resultados que contradigan la fuente,
expongan datos privados o activen cómputo sin solicitud. Registrar por separado
las limitaciones del contenedor integrado, las capacidades del navegador y la
calidad del modelo. Una prueba de escritorio no da por validado ningún móvil.

**Ampliación opcional · R09.** Si se decide incluir imágenes, medir el coste
del proyector, validar fotos de prueba consentidas y definir privacidad y
límites de uso antes de ofrecer una cámara. Queda fuera de los tres hitos.
