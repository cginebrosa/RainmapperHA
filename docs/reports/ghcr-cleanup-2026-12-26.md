# Limpieza de GHCR del 26/12/2026

El usuario confirmó que Rainmapper 0.2.343 está instalada y funciona en HA real.
La limpieza se limitó al paquete `ghcr.io/cginebrosa/rainmapperha`, siguiendo
la retención de [release-flow.md](../release-flow.md) y [decisions.md](../decisions.md#ghcr).

La API de GitHub Packages devolvió 35 entradas. Se cotejaron los índices y sus
dependencias con los manifiestos públicos del registro. Las versiones 0.2.337 a
0.2.341 aportaban 25 entradas exclusivas. Se volvió a comprobar cada ID y su
digest antes de eliminarlo. Los 25 borrados devolvieron HTTP 204.

| Etiquetas conservadas | Digest del índice |
| --- | --- |
| `0.2.343`, `latest` | `sha256:889ae3e5fd55410fca50d21eb764fcf3a519abd92fb8d3051a820a20e5634b98` |
| `0.2.342` | `sha256:f91a5df71cddd75f081515b0022d49a31a5c7684632ca7ccbb31217526a79512` |

El inventario posterior coincide con las diez entradas protegidas. Se volvieron
a leer los dos índices, cuatro manifiestos de plataforma y cuatro de atestación.
Los digests coinciden con los anteriores. También se verificaron los tres tags
con `docker buildx imagetools inspect` en modo anónimo. Ambas versiones incluyen
`linux/amd64` y `linux/arm64`.

El usuario renovó el token de GitHub. La API de GitHub y la solicitud de acceso
de lectura a GHCR con el nuevo token devolvieron HTTP 200. La sesión habitual
de Docker en el Mac devolvió HTTP 403 al consultar `latest`. Tras la limpieza
se renovó la sesión de `ghcr.io` con `docker login` y `--password-stdin`.
Docker devolvió `Login Succeeded`. Con la configuración habitual del Mac,
`docker buildx imagetools inspect` volvió a resolver los tres tags con los
digests y las dos arquitecturas indicadas arriba. La prueba se limitó a lectura.

La evidencia privada está en `local/evidence/ghcr-cleanup-20261226/`.
`public-before.json` y `plan.json` recogen los manifiestos y el plan.
`deleted.jsonl`, `after.json`, `verification.json` y `after-*.txt` contienen los
recibos y las verificaciones posteriores.
