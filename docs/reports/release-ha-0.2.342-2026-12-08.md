# Release HA 0.2.342 — 08/12/2026

Publicación solicitada por el usuario tras probar el buscador local y recibir el
resultado de las comprobaciones: «pues si ya está hecho, subimos version de
rainmapper, no?». Base `af4d2c91c46f737c1f21ad679cf6e81442a3390b`, rama
`inicial`, coincidente con `origin/inicial` al empezar.

## Contenido

- Coordenadas decimales y grados/minutos/segundos en ambos mapas, resueltas y
  validadas en el navegador sin Photon. Nombres de lugares siguen usando Photon.
- Espera de hasta 60 s para búsquedas online, contador de segundos transcurridos
  y mensaje de timeout distinto del resto de errores, con textos ES/CA/EN.
- Retirada del contador al terminar o cancelar y reinicio por consulta. Caché
  de resultados en memoria conservada.
- Documentación del diagnóstico de latencia de Photon y tarea pendiente de
  renovar la clave AEMET antes de su vencimiento; la clave no se ha renovado.

El LLM permanece en `feature/local-llm`. El cambio es de UI; no se modifica ni
reconstruye el worker, ni se lanzan entrenamiento, precálculo o runner operativo.

## Validación

- Smoke del código funcional final: **2.194 tests, 55 omitidos**, batería Python
  en **136,686 s**, exit 0. Incluye la batería de coordenadas: 35 casos por mapa,
  70 en total. Después sólo cambian versión, cache-busters y documentación.
- Metadatos de `config.yaml`/Dockerfile y cache-busters de ambos visores alineados
  en `0.2.342`.
- HA local reconstruida y recreada después del bump, imagen
  `sha256:e75d1a2ad6b1627d8a272e6c72990e1dfdd9f788e85690e3faf059df03ff3d1c`.
  Etiqueta `io.hass.version=0.2.342`; siete archivos efectivos coinciden con el
  worktree. Montajes, entorno, credenciales y opciones conservados.
- Navegador sobre esa imagen: contador con tiempo real, reinicio, cancelación,
  caché, centrado decimal/DMS y validación de coordenadas sin red en ambos mapas.
  Respuesta tardía, timeout de 60 s y error de red comprobados con reloj acelerado
  y respuestas Photon simuladas. Sin consultas externas Photon en esta prueba.
- Perfiles temporales de Chrome retirados. Logs y recibos conservados en
  `local/evidence/release-ha-0.2.342-20261208/`, fuera de Git.

Las mediciones reales de Photon (`DOSRIUS` directo: 52,595 s) están en el
[informe del buscador](photon-search-local-2026-12-08.md). Esta release mejora la
espera y la búsqueda por coordenadas; no acredita una mejora de velocidad del
servicio externo.

## Publicación

Una única ejecución de `scripts/build-push-ha-image.sh`, exit 0. Consultas
independientes con `docker buildx imagetools inspect` verifican que `0.2.342`
y `latest` comparten el digest:

`sha256:f91a5df71cddd75f081515b0022d49a31a5c7684632ca7ccbb31217526a79512`

| Arquitectura | Manifest |
| --- | --- |
| `linux/amd64` | `sha256:9bb176facce3c88a2685bc51a61b8823739c7fc6c945b7f6c0014926ffd5d8ec` |
| `linux/arm64` | `sha256:5f7186b548e73285fa7e2c0cba577205e8aa12446156d05f68cf9ae6683a6068` |

El script retira la etiqueta local GHCR 0.2.341 y aplica su límite habitual de
caché Buildx a 8 GiB (0 B liberados); no elimina versiones remotas. Código,
pruebas, bump, changelog y documentación se agrupan en un único commit de release
destinado a `origin/inicial`.

La instalación de HA real queda a cargo del usuario; no se ha accedido por SSH.
[Recibo estructurado](release-ha-0.2.342-2026-12-08.json).
