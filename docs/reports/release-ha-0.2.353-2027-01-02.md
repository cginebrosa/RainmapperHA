# Rainmapper HA 0.2.353 · 02/01/2027

## Mapa desde la lista de observaciones

- Esperar a que esté disponible el mapa al abrir una observación por su enlace y al volver tras guardar el área.
- Mostrar el tiempo transcurrido y el resultado del guardado. Permitir ocultar y reabrir el progreso mientras el servidor termina la operación.
- Evitar envíos dobles, reconocer reintentos idénticos de una creación ya asignada y revertir el cambio de catálogo si falla la escritura de la observación.
- Mantener el origen de la observación al mover el punto. Conservar el dibujo y el nombre ante errores de guardado.

## Verificación local

- Pasaron 44 pruebas dirigidas de Python y el recorrido local en Chrome con carga retardada, edición, asignación, conflicto y cambio de ubicación. Se simularon las consultas de altitud y suelo. Pendiente comprobarlo en Safari tras la instalación por Carlos.
- `PYTHON_BIN=.venv/bin/python ./scripts/smoke-test.sh` terminó correctamente con 2325 pruebas, 55 omitidas. En ese entorno de Python faltaba `osgeo`.
- Se verificaron tres metadatos de versión y seis referencias de caché. En la imagen local reconstruida 0.2.353, `tests/map_capture_ha_local.py` confirmó 28 archivos coincidentes por idioma (es, ca, en) y superó las pruebas de asignación, reintento, conflicto y reversión con Ingress simulado.
- Sin cambios del worker, entrenamiento o precálculo.

## Publicación

`./scripts/build-push-ha-image.sh` terminó con código 0. Se compararon ambas etiquetas de GHCR con `docker buildx imagetools inspect`.

| Objeto | Huella común a 0.2.353 y latest |
|---|---|
| Índice | `sha256:49855894604b651d6a2d896d542f05545164ead5ee809d5ed7042b444c9615d3` |
| linux/amd64 | `sha256:ab9b70bfc960f1103ddd504d7352df0633c33bc7f1b089bf442fb70b8fd4abb1` |
| linux/arm64 | `sha256:373fcd1771d732caded5dcb6e1f40da65b28311c2629263f0b2b1ff82dbd72bb` |
