# Registrar un hallazgo en el monte

La [primera versión](../reports/release-ha-0.2.350-2027-01-01.md) y los [cambios de la 351](../reports/release-ha-0.2.351-2027-01-01.md) están documentados por separado. Lo que sigue describe el objetivo de campo.

**Propuesta.** Debe funcionar desde el mapa aunque el Mac esté apagado, sin abrir el chat y sin conocimientos de GIS. Objetivo de 10 segundos para una observación habitual con GPS disponible. La prueba de aceptación requiere que los dos compañeros consigan guardarla sin ayuda en menos de un minuto cada uno.

## Una pantalla, un botón para guardar

1. Tocar **Añadir observación**. Abrir la ficha sin esperar al mapa base, al GIS ni a la red.
2. Elegir **Especie** en la lista de especies registradas, con las recientes primero. Marcar **Abundancia** con botones grandes, etiquetas del catálogo y una opción explícita para ausencia. No preseleccionar una respuesta.
3. Revisar la línea de lugar y fecha. Para un registro en el momento, usar la hora y el GPS del dispositivo, con indicación de precisión. Permitir **Cambiar punto** y **Cambiar fecha**. Si falta ubicación, ofrecer marcar el punto o conservar un borrador incompleto.
4. Tocar **Guardar** una vez. Mostrar **Guardada en este dispositivo · Pendiente de envío** o **Recibida en Rainmapper** solo tras confirmar la escritura correspondiente. Dejar visible el número de pendientes y permitir abrirlos.

La foto es opcional. **Hacer foto** abre la cámara y **Elegir de Fotos** permite adjuntar una ya tomada. En el ordenador se podrá elegir un archivo. Quien quiera conservar el original en Fotos podrá hacer la foto con la cámara del teléfono y elegirla después. Verificar en iOS si la captura dentro del visor permite guardar también una copia y ofrecer una acción explícita si hace falta.

En una foto antigua proponer la fecha de captura y las coordenadas EXIF, indicando su procedencia. Respetar correcciones manuales. Si faltan metadatos o hay discrepancias, pedir solo el dato dudoso. Nunca situar en casa una observación del monte por usar automáticamente el GPS del dispositivo que importa la imagen.

## Sin cobertura y sin duplicados

- Preparar de antemano el formulario y los catálogos mínimos al entrar con cobertura. Permitir abrirlo sin red tras cerrar el navegador. Avisar si falta la preparación sin conexión.
- Guardar ficha y foto en una transacción local por cuenta, con un identificador de captura estable. Comprobar espacio antes de confirmar. Si falta espacio, conservar los datos introducidos y ofrecer guardar sin foto. Explicar el riesgo de borrar los datos del navegador antes de sincronizar.
- Reintentar al recuperar conexión y al reabrir el mapa. Ofrecer **Enviar pendientes**. No depender de ejecución en segundo plano de iOS. El servidor deduplicará por autor e identificador, incluso si se pierde la respuesta. Retirar la copia pendiente solo tras confirmar también los adjuntos.
- Un cambio de cuenta no debe mostrar ni enviar datos ajenos. Si caduca la sesión o se revoca el permiso, mantener el pendiente privado y explicar qué falta para enviarlo.

## Permisos y elaboración en Rainmapper

Proponer permisos independientes, desactivados de partida, para **registrar observaciones propias**, **adjuntar fotos** y **revisar capturas**. El primero permite consultar el estado de los envíos propios. Ver otros registros y administrar catálogos siguen siendo capacidades separadas. Comprobar usuario y permisos en el servidor al sincronizar y al revisar.

Aceptar una ficha válida sin área conocida. Enriquecer en lotes acotados con área, altitud y GIS tras la recepción. Si no hay área, hay varias posibles o faltan datos, marcar **Pendiente de revisión** sin pedir al usuario que resuelva la cartografía. Guardar la procedencia de los datos y respetar los cambios del revisor. Separar recepción, revisión e incorporación al Predictor.

## Privacidad de la consulta personal propuesta

En la 351 el registro no incluye consulta personal. Para **Mis observaciones**, la propuesta es usar el permiso de registro y limitar en el servidor cada listado, recuento, punto, ficha y foto a la cuenta autora. El nombre visible del observador se puede editar. Comprobar la autoría antes de devolver datos.

El registro debe mantener privadas las áreas y microáreas incluso cuando la revisión haya asignado una. Omitir nombres, identificadores, geometrías, enlaces y datos derivados que permitan reconocerlas. Mostrar únicamente el punto propio y los datos del hallazgo. Conservar separado el acceso al mapa general.

## Prueba de campo

Cronometrar por separado a cada compañero desde el mapa hasta la confirmación local, sin instrucciones verbales. Repetir con modo avión, cerrar y abrir, volver a conectar y confirmar una única observación y una única foto. Probar también una imagen antigua sin GPS desde el ordenador, un punto sin área, espacio insuficiente y una cuenta que pierda permisos. Registrar dónde dudan y simplificar la pantalla antes de añadir más campos.
