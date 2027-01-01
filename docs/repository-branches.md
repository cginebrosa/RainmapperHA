# Ramas y carpetas de trabajo

## Integración del asistente · 01/01/2027

La [publicación de HA 0.2.349](reports/release-ha-0.2.349-2027-01-01.md)
parte de `4f7b694`, base común de `feature/map-assistant` e `inicial`.
Se publica el mismo commit en ambas ramas.

## Integración del asistente · 31/12/2026

La [publicación de HA 0.2.348](reports/release-ha-0.2.348-2026-12-31.md)
parte de `8ae58fc`, base común de `feature/map-assistant` e `inicial`.
Ambas ramas avanzan al mismo commit de publicación.

La [publicación de HA 0.2.347](reports/release-ha-0.2.347-2026-12-31.md)
integra el asistente en `inicial` por avance directo desde `67e1e91`.
La validación se hizo en la carpeta habitual de `feature/map-assistant`.
La carpeta auxiliar de la Pi se dejó en su revisión anterior, con HEAD separado.

## Estado comprobado el 30/12/2026

GitHub tiene dos ramas. `inicial` es la rama predeterminada y de publicación
de HA. `feature/map-assistant` contiene el trabajo del asistente del mapa que
ya se ha guardado en Git. La rama antigua `main` se conserva en local.

| Trabajo | Rama | Ubicación observada en el Mac |
|---|---|---|
| Asistente del mapa y pilotos Qwen4 | `feature/map-assistant` | Carpeta habitual `RainmapperHA/` |
| Rainmapper y versiones destinadas a HA | `inicial` | Carpeta auxiliar `RainmapperHA-rpi4/` usada para las correcciones y la publicación de HA 0.2.346 |
| Asistente LLM anterior, MCP, corpus y RAG | `feature/local-llm` | Rama local guardada en `c20d3c6d`, sin carpeta activa |

Antes de la integración, la base común era `73eac492`. El commit
`a5aeee1b` del asistente conservaba la especificación y los pilotos. Las
versiones de HA 0.2.344, 0.2.345 y 0.2.346 se publicaron por separado en
`inicial`. Se usó una carpeta auxiliar temporal para evitar mezclar la
publicación y los cambios locales del asistente. Un worktree puede estar
en un commit concreto sin tener una rama activa.

Antes de continuar, comprobar `git worktree list`, `git status --short --branch`
en cada carpeta y `git branch -vv`. Consultar las ramas publicadas con
`git ls-remote --symref origin HEAD 'refs/heads/*'`. La sincronización de una
rama con su remoto solo cubre los commits. Revisar también los archivos
modificados y los nuevos antes de cambiar de rama o integrar trabajo.

La separación del LLM se realizó el 04/11/2026. El 07/11 se retiraron los
worktrees auxiliares de AEMET y Wunderground tras comprobar su contenido.
Se mantiene el acuerdo de no crear worktrees permanentes adicionales sin
consultarlo con el usuario.

## Historial de la rama principal

En el momento de la separación, `inicial` y `origin/inicial` apuntan a
`612f162b2ab22e2ae06ad38375657dde841acc8c` (HA 0.2.340). Incluyen el refresco
diario de AEMET de 0.2.339, la recuperación Wunderground de 0.2.340 y las
excepciones manuales Meteoclimatic de 0.2.338.

La corrección común de coordenadas se publica en la release **0.2.341** desde
`inicial`, tras aceptar el usuario la validación operativa local. Incluye los
cuatro adaptadores, archivo Parquet/CSV, resumen agrupado y revisión de traslados
en el mapa. [Contrato](weather-coordinate-protection-es.md) y
[validación](reports/weather-coordinates-local-2026-11-04.md).
La imagen multi-arch está verificada en GHCR. El 07/11/2026 el usuario confirmó
que la había instalado y había funcionado en HA real; no se realizó una
inspección remota independiente.
[Publicación y validación](reports/release-ha-0.2.341-2026-11-07.md).

## Asistente del mapa

El 28/12/2026 se inició [el asistente del mapa](map-assistant/README.md)
en `feature/map-assistant` sobre `inicial`, con los pilotos de Qwen4 como
referencia. Mantener `feature/local-llm` intacta. Revisar piezas concretas
con `git show` sin fusionar la base antigua ni publicar modelos o datos locales.

El 30/12 se guardaron el diagnóstico de la Pi en `fe5123a` y el prototipo
del asistente en `421d8567`. Se incorporó `inicial` hasta `b2603463` a la
rama del asistente. Las versiones de HA se siguen publicando desde `inicial`.

## Rama histórica del asistente

El commit `8984b092174feb27f21fccbc070539fdd8999cd5` conserva el trabajo local
anterior: 480 archivos de código, pruebas, corpus, evaluaciones, configuración
sin credenciales y documentación de trabajo. Se ha comprobado que los contenidos
guardados coinciden con los archivos previos, incluidos los enlaces simbólicos.
El commit es un punto de conservación WIP, no una aceptación funcional nueva.
Conserva también el contexto histórico de sesiones que trataban varios asuntos.

La base del asistente sigue siendo HA 0.2.338. Antes de integrar futuros cambios
del asistente habrá que reconciliarlo con `inicial` y validar los componentes
afectados; no fusionar esta rama en la principal para obtener arreglos
meteorológicos que ya están publicados. Su punta sigue en `c20d3c6d`, con las
notas de separación posteriores al snapshot. No se ha hecho push de esta rama.
Los modelos, runtime y credenciales locales permanecen en el disco y fuera del
commit. Sus exclusiones se conservan también en `.git/info/exclude`, porque los
`.gitignore` de `assistant/`, `mcp/` y `.continue/` pertenecen a la rama LLM.

En la separación de noviembre, HA local ejecutaba la candidata de `inicial`
con el compose base, sin la extensión MCP del LLM. Se conservaron las claves,
los volúmenes y la agenda desactivada. En esa operación se mantuvieron los
contenedores del MCP y del worker.

## Datos locales de observaciones

Durante la separación se conservaron intactos en el checkout de
`feature/local-llm`, fuera del commit del asistente:

- `mushroom-data/mushroom_observations.json`: archivo ya versionado con cambios
  locales; 441 observaciones frente a 49 en la versión de Git examinada.
- `mushroom_observations.json`: archivo sin versionar con 520 observaciones.

El 04/11 el usuario autorizó versionar ambos archivos. Se copiaron sin alterar
su contenido al checkout de `inicial` para incluirlos en el commit final del
trabajo operativo; no se añaden al commit del LLM ni a `.gitignore`.
Al devolver la carpeta raíz a `inicial` se restauraron esos mismos bytes.
Huellas SHA-256 verificadas antes y después del traslado:

- `mushroom-data/mushroom_observations.json`:
  `f2d2df20a7d4397fd905d3e440ef81333feab0c609b43c592ebd18765f4142d0`.
- `mushroom_observations.json`:
  `a7b63784ff444d73ab84824577788c1414630693359df454e46595ff277f9e8f`.

Son dos snapshots distintos: comparten 431 identificadores, con 16 registros
compartidos diferentes; el primero aporta 10 identificadores exclusivos y el
segundo 89. Ambos JSON se leen correctamente y no contienen identificadores
duplicados ni ausentes. Se conservan separados, sin fusionarlos ni asumir que
el archivo con más filas sustituye íntegramente al otro.

## Verificación de la separación

Se compararon por SHA-256 los 482 archivos pendientes: los 480 guardados y los
dos JSON de observaciones. Ninguno cambió durante la separación. Los archivos
LLM/MCP nuevos no están en el árbol de `inicial`. No se ejecutó entrenamiento,
precálculo ni se reinició ningún servicio.

`git diff --cached --check` del snapshot detectó espacios y líneas vacías que
ya estaban en las fuentes y transcripciones. Se conservaron literalmente para
no alterar corpus ni evidencias congeladas; no se declara ese control superado.
La documentación nueva de esta separación se comprueba por separado.

El 07/11 se verificaron por SHA-256 los 28 archivos pendientes al trasladarlos
a la raíz, incluidas las observaciones. Las puntas de ambas ramas no cambiaron.
Los stashes transitorios del traslado se eliminaron sólo después de verificar
la restauración. Se comprobó la conservación de los 90.311 archivos locales
ignorados fuera de los worktrees; no se borraron modelos, credenciales ni datos.
