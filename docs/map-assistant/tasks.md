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
- [ ] **T06 · Intenciones y estado** · R02, R06. Tras T01, verificar esquema
  cerrado con el servidor instalado y validar respuestas inválidas, correcciones,
  horquillas temporales, reinicio, negaciones y respuesta de una palabra.
  Integrar T05 para las pruebas completas. Repetir los 100 turnos y las seis
  aclaraciones. Etiquetar aparte los casos ambiguos sin cambiar la nota histórica.
  Se ha probado una llamada de herramienta por turno. Queda corregir la
  confusión entre salida y destino y medir los argumentos por separado.
- [ ] **T07 · Catálogos y geografía** · R03, R06, R08. Tras T03 y T06, resolver
  nombres, plurales y localizaciones autorizadas. Separar municipio, punto,
  centro y destino. Verificar Manresa, Bellver, Vic, Berguedà, Ripollès y un
  lugar sin coincidencia. Comprobar que un fallo no activa Photon en segundo plano.
- [ ] **T08 · Acciones sobre el mapa** · R01, R02, R05. Tras T02 y T06, asociar
  «la segunda», «acerca», «vuelve», «léelo» y «para» a acciones limitadas.
  Verificar que una petición antigua o un ordinal sin referente no actúan sobre
  resultados nuevos. Probar pérdida de red durante grabación y durante respuesta.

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
  lector del chat y una reproducción histórica. Quedan la autenticación del
  visor, la comparación de las tarjetas y la prueba con publicación vigente.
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
