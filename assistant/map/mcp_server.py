"""Read-only stdio tools for Llama Chat. No listener or login endpoint."""
from mcp.server import MCPServer
from mcp_types import ToolAnnotations

from . import catalog, queries, rainmapper_read as api
from rainmapper_core.mushroom_read_places import municipality

server = MCPServer("rainmapper", log_level="ERROR", instructions=(
    "Rainmapper estudia la lluvia y la fructificación de setas. Consulta una herramienta a la vez. "
    "Identifica fuente, fecha y limitaciones. Los registros pueden incluir ausencias. "
    "Nunca pidas credenciales ni deduzcas comestibilidad, coordenadas privadas o predicciones. "
    "Si falta cobertura o permiso, informa del límite sin inventar ni reutilizar resultados."
))
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                            idempotentHint=True, openWorldHint=False)


@server.tool(annotations=READ_ONLY, structured_output=True)
def permisos() -> dict[str, object]:
    """Permisos efectivos en Rainmapper HA. No acreditan datos ni cobertura de una fecha."""
    return queries.run(lambda: {"fuente": "Rainmapper HA", **api.permissions(api.read(api.STATUS))})


@server.tool(annotations=READ_ONLY, structured_output=True)
def observaciones() -> dict[str, object]:
    """Totales de todas las especies en HA. Favorable depende de la abundancia, sin valorar comestibilidad."""
    return queries.run(queries.summary)


@server.tool(annotations=READ_ONLY, structured_output=True)
def especies(especie: str = "") -> dict[str, object]:
    """Catálogo de referencia del Mac. Para una especie da meses, árboles y bosques. Sin especie lista perfiles."""
    return queries.run(catalog.profile, especie)


@server.tool(annotations=READ_ONLY, structured_output=True)
def municipio(nombre: str) -> dict[str, object]:
    """Solo para localizar un municipio español en el IGN. Para buscar setas usa directamente recomendaciones, que ya localiza el municipio."""
    return queries.run(municipality, nombre)


@server.tool(annotations=READ_ONLY, structured_output=True)
def registros(especie: str, municipio: str = "", radio_km: int = 0, anio: int = 0,
              mes: int = 0, ficha: bool = False) -> dict[str, object]:
    """Observaciones reales por año y mes, fechas y abundancia. Copia literalmente la especie del usuario (camagrocs = Cantharellus lutescens, rossinyols = Cantharellus cibarius). Filtros opcionales de año, mes y municipio con radio en km rectos. Para el hábitat del registro más reciente usa ficha=true."""
    return queries.run(queries.records, especie, municipio, radio_km, anio, mes, ficha)


@server.tool(annotations=READ_ONLY, structured_output=True)
def meteorologia(municipio: str, dias: int = 7, hasta: str = "") -> dict[str, object]:
    """Lluvia acumulada, temperatura y humedad de estaciones próximas. 7, 15, 30 o 60 días hasta ayer. Para histórico usa hasta=AAAA-MM-DD (inclusive)."""
    return queries.run(queries.weather, municipio, dias, hasta)


@server.tool(annotations=READ_ONLY, structured_output=True)
def recomendaciones(municipio: str, radio_km: int, fecha: str, especie: str = "") -> dict[str, object]:
    """Primera opción para dónde buscar setas según el Predictor. Ya resuelve el municipio. Requiere municipio, radio en km rectos (1-200) y fecha (hoy, mañana o AAAA-MM-DD). Copia la especie literalmente (por ejemplo camagrocs) u omítela para todas. Sin datos válidos no recomiendes zonas."""
    return queries.run(queries.forecast, municipio, radio_km, fecha, especie)


if __name__ == "__main__":
    server.run(transport="stdio")
