"""Read-only stdio tools for Llama Chat. No listener or login endpoint."""
from mcp.server import MCPServer
from mcp_types import ToolAnnotations

from . import queries, rainmapper_read as api
from .guidance import INSTRUCTIONS

server = MCPServer("rainmapper", log_level="ERROR", instructions=INSTRUCTIONS)
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                            idempotentHint=True, openWorldHint=False)


@server.tool(annotations=READ_ONLY, structured_output=True)
def permisos() -> dict[str, object]:
    """Permisos de la sesión de Rainmapper conectada. No acreditan datos ni cobertura de una fecha."""
    return queries.run(lambda: {"fuente": api.SOURCE, **api.permissions(api.read(api.STATUS))})


@server.tool(annotations=READ_ONLY, structured_output=True)
def observaciones(municipio: str = "", radio_km: int = 0, anio: int = 0, mes: int = 0,
                  fechas: bool = False) -> dict[str, object]:
    """Recuento por especie, incluidas ausencias. Para salidas sin especie usa fechas=true (10 fechas recientes). Año y mes opcionales. Municipio y radio explícito juntos u omite ambos."""
    return queries.run(queries.summary, municipio, radio_km, anio, mes, fechas)


@server.tool(annotations=READ_ONLY, structured_output=True)
def especies(especie: str = "", mes: int = 0, fecha: str = "") -> dict[str, object]:
    """Qué setas están en temporada. Usa mes (1-12) o fecha (hoy, mañana, avui, demà o AAAA-MM-DD), sin municipio ni radio. Con especie da sus meses y hábitat. Sin filtros solo lista nombres. Para saber dónde ir usa recomendaciones."""
    return queries.run(queries.seasons, especie, mes, fecha)


@server.tool(annotations=READ_ONLY, structured_output=True)
def municipio(nombre: str) -> dict[str, object]:
    """Solo para localizar un municipio español en el IGN. Para buscar setas usa directamente recomendaciones, que ya localiza el municipio."""
    return queries.run(queries.municipality, nombre)


@server.tool(annotations=READ_ONLY, structured_output=True)
def registros(especie: str, municipio: str = "", radio_km: int = 0, anio: int = 0,
              mes: int = 0, ficha: bool = True, ultima: bool = False, pagina: int = 1) -> dict[str, object]:
    """Para última salida usa ultima=true. Para analizar usa desglose_mensual de todos los registros. Distingue presencia de valoración favorable para recolectar. Para las cinco fichas siguientes conserva los filtros y usa siguiente_pagina en pagina."""
    return queries.run(queries.records, especie, municipio, radio_km, anio, mes, ficha, ultima, pagina)


@server.tool(annotations=READ_ONLY, structured_output=True)
def meteorologia(municipio: str, dias: int = 7, hasta: str = "") -> dict[str, object]:
    """Lluvia acumulada, última lluvia, días con mínima bajo cero y extremos de temperatura y humedad por estación. De 1 a 60 días hasta ayer. Para un día concreto usa dias=1 y hasta=AAAA-MM-DD inclusive. No sumes estaciones."""
    return queries.run(queries.weather, municipio, dias, hasta)


@server.tool(annotations=READ_ONLY, structured_output=True)
def recomendaciones(municipio: str = "", radio_km: int = 0, fecha: str = "hoy", especie: str = "") -> dict[str, object]:
    """Dónde ir según el Predictor semanal. Municipio y radio de 1 a 200 km juntos, omite ambos para búsqueda global. Revisa por_especie además de los cinco primeros. Sin favorables no recomiendes. Para hábitat y tiempo observado usa condiciones."""
    return queries.run(queries.forecast, municipio, radio_km, fecha, especie)


@server.tool(annotations=READ_ONLY, structured_output=True)
def condiciones(municipio: str = "", radio_km: int = 0, especie: str = "", dias: int = 15,
                hasta: str = "", pagina: int = 1, detalle: bool = False) -> dict[str, object]:
    """Sin Predictor. Hábitat, cota, lluvia y heladas. Omite especie para todas en temporada. Municipio y radio juntos u omite ambos. Omite dias salvo periodo explícito (1–30 días, por defecto 15). Dos ejemplos o detalle=true para páginas de cinco."""
    return queries.run(queries.conditions, municipio, radio_km, especie, dias, hasta, pagina, detalle)


if __name__ == "__main__":
    server.run(transport="stdio")
