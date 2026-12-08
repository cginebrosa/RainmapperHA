# Photon: diagnóstico de latencia y espera — 08/12/2026

## Evidencia

- Ambos buscadores usaban `https://photon.komoot.io/api/`, con `q`, `limit: 8`,
  latitud/longitud aproximadas del mapa y cancelación a los 20 s:
  `known-sites.js` y `maplibre-viewer/app.js`, función `renderPlaceSearch`.
- `curl` fuera de Rainmapper confirmó DNS, conexión TLS y certificado correctos.
  La portada respondió HTTP 200 en 0,187 s. `/status` y búsquedas simples
  (`Girona`, `can carreras`, con/sin cabecera Origin) agotaron 12 s sin recibir
  respuesta; otra consulta de `can carreras` agotó 35,007 s sin recibir bytes.
- El usuario mostró GeoJSON válido de `can carreras` en Safari e indicó que esa
  respuesta había tardado más de 20 s. Reportó también respuestas rápidas.
- Chrome sobre setales local registró la petición y `net::ERR_ABORTED` a los
  **20,001 s**, con el mensaje genérico. El fallo por demora se reproduce sin
  depender del formato DMS. No se acredita una caída completa ni la causa interna
  de la latencia de Photon; tampoco se recibió una respuesta para auditar CORS.

## Cambio solicitado

Ambos mapas esperan hasta **60 segundos**. El vencimiento marca `timedOut` antes
de cancelar y presenta: «Tiempo de espera agotado: Photon no ha respondido en
60 segundos. Vuelve a intentarlo». Textos en ES/CA/EN; errores de conexión o
respuesta inválida conservan el mensaje genérico. Las coordenadas de setales
siguen resolviéndose localmente, sin Photon.

## Validación de la espera de 60 s (antes del contador)

- Sintaxis de ambos JavaScript correcta; 34 casos de coordenadas y cuatro tests
  Python de navegación correctos.
- `node tests/photon_search_browser_check.mjs`: **seis escenarios correctos**,
  tres en cada mapa de HA local reconstruida. Respuesta a los 30 s aceptada;
  cancelación a los 60 s con mensaje de timeout; fallo de red con mensaje distinto.
  Reloj acelerado 100 veces, respuestas simuladas, cero peticiones reales Photon,
  sin excepciones JavaScript. Validación de textos EN/ES/CA coincidentes entre mapas.
- HA local reconstruida/recreada conservando montajes, credenciales y agenda
  desactivada. **Cinco archivos efectivos en paridad**: JS y renderizador de
  setales, etiquetas, JS y traducciones del visor de lluvias.
- Imagen: `sha256:bba2a55dba24fd9dad81d0f7b2cb1b4b1dc304da02f55a07985a106a415d52d0`.
- `git diff --check` correcto. Validación dirigida; el smoke previo de 2.194
  tests pertenece al estado DMS anterior y no se atribuye al código posterior.

Logs y huellas: `local/evidence/photon-search-20261208.v1uQSi/`, fuera de Git.
Temporales propios retirados. Worker y HA real no modificados; sin bump, publicación,
commit ni push. El usuario comprobó después una búsqueda local completada en
unos 50 s y comunicó respuesta inmediata al repetir el lugar. Ambos mapas tienen
caché en memoria (hasta 50 consultas, clave con texto y centro aproximado del mapa);
no se ha comprobado una posible caché interna de Photon.

## Contador y coordenadas del mapa de lluvias

El usuario solicitó un contador y detectó después que el mapa de lluvias enviaba
las coordenadas a Photon. La corrección inicial DMS sólo cubría setales; el
handler de lluvias no interpretaba coordenadas antes de llamar a la API.

- Ambos buscadores muestran «Buscando lugares online… (0 s)» y actualizan los
  segundos con `performance.now()`, una vez por segundo. El intervalo se retira
  al completar, fallar o cancelar; otra búsqueda empieza desde cero.
- El mapa de lluvias acepta los mismos decimales y DMS que setales, con centrado
  y marcador locales. También rechaza coordenadas inválidas sin Photon. Título,
  placeholder y error en ES/CA/EN. La batería de casos recorre ambos parsers.
- Caso de la captura: `41°24'58.8"N 1°17'42.1"E` corresponde a
  `41.416333333333334, 1.2950277777777779`.

Validación posterior a estos cambios:

- `node tests/known_sites_coordinates_check.mjs`: 35 casos por mapa, 70 en total
  (16 válidos, 15 inválidos y cuatro nombres). Sintaxis JS y cuatro tests Python
  de navegación correctos.
- `node tests/photon_search_browser_check.mjs`, exit 0 sobre HA local reconstruida:
  los seis escenarios de respuesta/error anteriores, más contador `0 → 1 s` con
  reloj real, reemplazo desde cero, cancelación sin intervalo residual y consulta
  cacheada sin red. En cada mapa, cuatro centrados decimales/DMS y dos entradas
  inválidas sin Photon; marcador único y posición conservada al fallar.
- Imagen `sha256:676893f821bef7d596f498048e96513d3c164e09d25294c02bfdf1452ffdae5a`;
  cinco archivos efectivos en paridad, montajes, entorno y opciones conservados.
- Logs y huellas: `local/evidence/photon-progress-20261208.w9dvntzu/`.
  Perfiles temporales de Chrome retirados. No se repitió el smoke completo para
  este cambio acotado. En esa etapa no se modificaron worker ni HA real, ni se
  publicó o hizo commit. Después, a petición del usuario, se ejecutó el smoke
  del código final y se publicó [HA 0.2.342](release-ha-0.2.342-2026-12-08.md).

## Medición externa de DOSRIUS (08/12)

Tras indicar 51 s en el mapa, el usuario precisó que había buscado `DOSRIUS`.
Se midieron cuatro peticiones directas con `curl`, sin pasar por Rainmapper,
con `--connect-timeout 8 --max-time 58 --get`, cuerpo descartado en `/dev/null`
y métricas de conexión/primer byte/total. Endpoint:
`https://photon.komoot.io/api/`. Todas devolvieron HTTP 200.

| Consulta | Parámetros adicionales | TLS listo (s) | Primer byte (s) | Total (s) | Bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| `can carreras` | ninguno | 0,148504 | 52,036647 | 52,037182 | 6387 |
| `can carreras` | `limit=8&lat=41.8&lon=1.7` | 0,140100 | 53,632010 | 53,632671 | 2937 |
| `DOSRIUS` | ninguno | 0,167135 | 52,593996 | 52,594555 | 5880 |
| `DOSRIUS` | `limit=8&lat=41.8&lon=1.7` | 0,143795 | 30,214577 | 30,214944 | 3119 |

La latencia se reproduce fuera de la aplicación y se acumula antes del primer
byte, después de establecer TLS. Los parámetros reproducen el formato de la
petición del mapa; no se ha leído el centro actual del navegador del usuario.
Una muestra por variante no permite atribuir causalidad a los parámetros ni
confirmar sobrecarga, caché interna u otro problema del servidor. El handler
actual sólo espacia las peticiones un mínimo de un segundo; no añade una espera
de 51 s. La caché propia sigue resolviendo repeticiones sin consultar Photon.

La [documentación oficial de Photon](https://github.com/komoot/photon#demo-server),
consultada en esta comprobación, identifica esta instancia como servidor público
de demostración sin garantía de disponibilidad; no confirma la causa de esta
latencia concreta. Diagnóstico de lectura, sin cambios de código ni runtime y
sin temporales creados.
