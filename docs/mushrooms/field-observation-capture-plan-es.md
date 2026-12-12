# Alta rápida de observaciones desde el mapa de lluvias

Plan propuesto el 09/12/2026. **Pendiente de implementar**. Este documento no
autoriza publicación, cambios en HA real ni trabajos de entrenamiento/precálculo.

## Objetivo y recorrido

Registrar desde el móvil una observación de campo con foto, sin salir del mapa
de lluvias. El registro queda pendiente de revisión antes de utilizarlo en
calibración o entrenamiento.

1. Pulsar «Añadir observación» en el mapa.
2. Hacer una foto o elegirla de la galería.
3. Revisar una ficha corta con especie, ubicación, fecha y observador propuestos.
4. Confirmar el punto en el mapa y guardar.
5. Mostrar confirmación de guardado y acceso a la observación pendiente, sin
   perder el estado del mapa de lluvias.

## Datos y reglas de la primera versión

| Dato | Regla propuesta |
| --- | --- |
| Foto | Evidencia del alta rápida; una foto por alta inicialmente. |
| Especie | Obligatoria, elegida del catálogo. La identificación queda pendiente de revisión; no se promete identificación automática. |
| Ubicación | Coordenadas obligatorias al guardar, aunque se pueda empezar con los campos vacíos. |
| Fecha de observación | Obligatoria. Proponer fecha de captura o fecha actual del móvil; permitir elegir y corregir. Separarla de la fecha de envío. |
| Observador | Proponer el usuario conectado; permitir corregir si la observación pertenece a otra persona. Registrar aparte al usuario que la envía. |
| Microárea | Opcional. Proponer la que contiene el punto; permitir resolver solapamientos y guardar sin microárea. |
| Abundancia y notas | Opcionales para el alta rápida. No convertir una foto en una florada «Normal» ni inventar cantidad. |
| GIS/DEM | Enriquecimiento posterior o inmediato si está disponible; su demora o fallo no debe bloquear el alta con los mínimos válidos. |

Prioridad de ubicación: proponer GPS de la foto cuando exista; si falta, ofrecer
«Usar mi ubicación actual» o «Elegir en el mapa». No tomar automáticamente el GPS
actual como lugar de una foto antigua. Mostrar siempre el punto, su procedencia
y la precisión disponible; no usar `0, 0` como sustituto de datos ausentes.
El usuario puede corregir cualquiera de las propuestas.

La lectura de fecha y GPS debe ser independiente. Si sólo existe fecha en EXIF,
conservarla y pedir ubicación; si sólo existe GPS, conservarlo y pedir fecha.
Una foto sin metadatos también debe permitir completar ambos datos manualmente.
Si no se consigue ubicación, conservar la ficha abierta y explicar qué falta;
no crear una observación persistida incompleta en esta primera versión.

## Estado y revisión

Guardar como `validation_status=draft` y `calibration_use=review`, con procedencia
de los datos y autoría del envío. Verificar que ningún consumidor de calibración
o entrenamiento utiliza estas altas antes de su revisión: la etiqueta «Borrador»
por sí sola no debe considerarse garantía de exclusión.

La revisión se hará inicialmente desde Observaciones, con un filtro para estas
altas pendientes. El revisor podrá corregir especie, ubicación, fecha, abundancia
y evidencia, y decidir expresamente su uso. No se asignará una calidad alta al
origen ni experiencia al observador por el hecho de estar autenticado.

## Implementación por etapas

1. **Contrato y guardado.** Definir el permiso de alta para usuarios del mapa y
   la autoría persistida; mantener las operaciones de administración separadas.
   Reutilizar el guardado de observaciones/media y sus validaciones. Acordar cómo
   representar abundancia no informada en catálogo, esquema y consumidores,
   porque el formulario actual propone `normal`. Admitir reintentos sin crear
   duplicados y no dejar fotos huérfanas si falla el guardado.
2. **Metadatos y propuestas.** Adaptar la extracción EXIF a resultados parciales,
   integrar la ubicación del dispositivo con consentimiento y permitir fecha y
   punto manuales. Guardar la procedencia de cada dato confirmado. Mantener el
   comportamiento de las importaciones existentes mediante pruebas de regresión.
3. **Ficha móvil en el mapa.** Añadir el botón y la ficha con vista previa de la
   foto, selector de especie, fecha, observador y mapa de confirmación. Reutilizar
   búsqueda de lugares y coordenadas decimales/DMS. Mostrar errores junto al dato
   correspondiente y conservar lo introducido al reintentar.
4. **Revisión y enriquecimiento.** Identificar las altas pendientes en
   Observaciones. Resolver microárea y GIS/DEM sin cambiar evidencia manual ni
   aplicar respuestas de un punto anterior. Un fallo de enriquecimiento queda
   visible y reintentable; no deshace una observación ya registrada.
5. **Validación y entrega.** Probar permisos, mínimos, metadatos parciales,
   cancelación, pérdida de respuesta y doble envío. Reconstruir HA local y probar
   en navegador móvil, incluida cámara/galería en un dispositivo real. Publicar
   sólo tras aceptación del usuario y el flujo de release del repositorio.

El procesamiento debe conservar los límites de tamaño y el contrato de fotos
existente, con lectura de metadatos antes de transformaciones que puedan perderlos.
Evitar copias grandes en memoria de HA/RPi y no transportar catálogos o geometrías
duplicados por observación. Textos visibles en ES/CA/EN.

## Criterios de aceptación

- Con foto, GPS y fecha: confirmar propuestas y guardar pendiente de revisión.
- Sin EXIF, o con fecha/GPS parciales: completar sólo lo que falta y guardar.
- GPS del móvil denegado o sin precisión suficiente: poder elegir el punto.
- Sin ubicación válida: impedir guardar sin perder lo introducido.
- Sin microárea o con GIS/DEM fallido: poder registrar la observación.
- Foto antigua: no sustituir silenciosamente su fecha/lugar por los actuales.
- Reintento o doble pulsación: una sola observación y una sola foto asociada.
- La observación pendiente no entra en calibración/entrenamiento sin revisión.
- Crear desde el mapa no concede permisos de mantenimiento de especies.

## Fuera de la primera versión

Cola persistente sin cobertura y sincronización posterior, identificación
automática de especies, múltiples fotos por alta y registro sin coordenadas.
La conservación de capturas sin cobertura merece una segunda fase específica;
no se debe presentar la primera versión como disponible sin conexión.

## Base actual comprobada

- `rainmapper-app/app/web_server.py`: `observation_payload_from_form` exige
  especie, fecha y coordenadas; microárea opcional. El lector
  `extract_photo_exif_observation_fields` actualmente exige fecha y GPS juntos.
- `rainmapper-app/app/mushroom_profiles_ui.py`: formulario compartido, estados
  iniciales `draft`/`review` y abundancia inicial `normal`.
- `rainmapper-app/app/observation-map-workspace.js`: selección de punto,
  microáreas, búsqueda y propuesta GIS/DEM del editor actual.
- `rainmapper_core/viewers/maplibre-viewer/app.js`: visor de lluvias donde se
  integraría la nueva entrada. No se ha implementado aquí el alta rápida.
- [Contrato de observaciones](mushroom-observations-schema-es.md) y
  [tratamiento actual de fotos](observation-photo-maintenance-es.md).
