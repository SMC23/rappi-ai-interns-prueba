"""Herramientas expuestas a Gemini: declaraciones (JSON Schema) + registro nombre -> función.

Para agregar una herramienta del caso: escribe la función en analytics.py, añade su
declaración a TOOL_DECLARATIONS y su entrada en REGISTRY. Nada más.
"""
import logging
from typing import Any, Callable

from . import analytics as A
from .data_loader import get_df, get_schema

log = logging.getLogger("uvicorn.error")

# ---- piezas de schema reutilizables
FILTER = {
    "type": "object",
    "properties": {
        "column": {"type": "string"},
        "op": {"type": "string", "enum": A.OPS},
        "value": {"type": "string", "description": "Valor a comparar. Fechas en YYYY-MM-DD."},
        "values": {"type": "array", "items": {"type": "string"}, "description": "Para in / not_in."},
    },
    "required": ["column", "op"],
}
FILTERS = {"type": "array", "items": FILTER, "description": "Filtros combinados con AND. Opcional."}
AGG = {"type": "string", "enum": A.AGGS, "description": "count sin metric = número de filas."}
METRIC = {"type": "string", "description": "Columna numérica a agregar. Omitir con agg=count para contar filas."}
SORT = {"type": "string", "enum": ["desc", "asc"]}
SEGMENT = {
    "type": "object",
    "properties": {"label": {"type": "string"}, "filters": FILTERS},
    "required": ["label", "filters"],
}

TOOL_DECLARATIONS: list[dict] = [
    {
        "name": "get_schema",
        "description": "Columnas del dataset con tipo, nulos, rango y valores posibles. Úsala si dudas de nombres o valores.",
        "parameters": {"type": "object", "properties": {}},
    },
    {
        "name": "aggregate",
        "description": "Calcula UN número: count/sum/mean/median/min/max/nunique de una columna, con filtros opcionales.",
        "parameters": {
            "type": "object",
            "properties": {"metric": METRIC, "agg": AGG, "filters": FILTERS},
            "required": ["agg"],
        },
    },
    {
        "name": "group_by",
        "description": "Agrega una métrica por una o dos columnas (ranking de categorías). Devuelve valor, n y share_pct (participación) cuando aplica.",
        "parameters": {
            "type": "object",
            "properties": {
                "by": {"type": "array", "items": {"type": "string"}, "description": "1 o 2 columnas de agrupación."},
                "metric": METRIC, "agg": AGG, "filters": FILTERS, "sort": SORT,
                "limit": {"type": "integer", "description": "Máx. grupos (default 10, máx 50)."},
            },
            "required": ["by", "agg"],
        },
    },
    {
        "name": "rate_by",
        "description": "Porcentaje de filas que cumplen una condición (ej. tasa de cancelación, % de entregas > 45 min), global o por grupo.",
        "parameters": {
            "type": "object",
            "properties": {
                "condition": {**FILTERS, "description": "Filtros que definen el 'éxito' cuya tasa se mide."},
                "by": {"type": "array", "items": {"type": "string"}, "description": "Columnas de agrupación. Opcional."},
                "filters": FILTERS, "sort": SORT,
                "limit": {"type": "integer"},
                "min_rows": {"type": "integer", "description": "Ignorar grupos con menos filas (default 1)."},
            },
            "required": ["condition"],
        },
    },
    {
        "name": "top_n",
        "description": "Filas individuales ordenadas por una columna (ej. los 5 registros con mayor valor).",
        "parameters": {
            "type": "object",
            "properties": {
                "sort_column": {"type": "string"},
                "n": {"type": "integer"},
                "order": SORT,
                "columns": {"type": "array", "items": {"type": "string"}, "description": "Columnas a mostrar."},
                "filters": FILTERS,
            },
            "required": ["sort_column"],
        },
    },
    {
        "name": "time_series",
        "description": "Métrica agregada por periodo (day/week/month/quarter/year). Incluye pico y cambio % primero→último.",
        "parameters": {
            "type": "object",
            "properties": {
                "date_column": {"type": "string"},
                "metric": METRIC, "agg": AGG,
                "freq": {"type": "string", "enum": list(A.FREQS)},
                "filters": FILTERS,
            },
            "required": ["date_column", "agg", "freq"],
        },
    },
    {
        "name": "compare",
        "description": "Compara una métrica entre dos segmentos (A vs B). Devuelve ambos valores, diferencia absoluta, % y ratio.",
        "parameters": {
            "type": "object",
            "properties": {"segment_a": SEGMENT, "segment_b": SEGMENT, "metric": METRIC, "agg": AGG},
            "required": ["segment_a", "segment_b", "agg"],
        },
    },
    {
        "name": "describe_column",
        "description": "Distribución de una columna: media, desviación y percentiles (numérica) o frecuencias (categórica).",
        "parameters": {
            "type": "object",
            "properties": {"column": {"type": "string"}, "filters": FILTERS},
            "required": ["column"],
        },
    },
    {
        "name": "correlation",
        "description": "Correlación de Pearson entre columnas numéricas, o de todas contra una columna objetivo.",
        "parameters": {
            "type": "object",
            "properties": {
                "columns": {"type": "array", "items": {"type": "string"}},
                "target": {"type": "string"},
                "filters": FILTERS,
            },
        },
    },
    {
        "name": "detect_drops",
        "description": (
            "Detecta CAÍDAS de disponibilidad: momentos con valor 0 o bajas > threshold_pct % frente a la "
            "medición anterior. Devuelve total, por día, días con más caídas, la más larga, cada evento "
            "(inicio, fin, duración, contexto) y los huecos sin datos durante el día. Contexto de cada caída: "
            "'cierre_nocturno' (los datos se cortan cerca de medianoche), 'arranque' (primera lectura tras el "
            "hueco nocturno) o 'intradia' (incidente real). Por defecto cuenta SOLO las intradía (las caídas "
            "acordadas); usa context='todas' para ver también los eventos del corte nocturno. Explica el contexto."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "context": {"type": "string", "enum": A.DROP_CONTEXTS,
                            "description": "Filtrar por contexto (default 'intradia')."},
                "threshold_pct": {"type": "number", "description": "% de baja que cuenta como caída (default 50)."},
                "filters": FILTERS,
                "limit": {"type": "integer", "description": "Máx. eventos listados (default 20)."},
            },
        },
    },
]


def _with_df(fn: Callable) -> Callable:
    return lambda **kw: fn(get_df(), **kw)


REGISTRY: dict[str, Callable[..., dict]] = {
    "get_schema": lambda **_: get_schema(),
    "aggregate": _with_df(A.aggregate),
    "group_by": _with_df(A.group_by),
    "rate_by": _with_df(A.rate_by),
    "top_n": _with_df(A.top_n),
    "time_series": _with_df(A.time_series),
    "compare": _with_df(A.compare),
    "describe_column": _with_df(A.describe_column),
    "correlation": _with_df(A.correlation),
    "detect_drops": _with_df(A.detect_drops),
}

assert {d["name"] for d in TOOL_DECLARATIONS} == set(REGISTRY), "Declaraciones y registro desalineados"


def run_tool(name: str, args: dict[str, Any] | None) -> dict:
    """Ejecuta una herramienta. Nunca lanza: los errores vuelven como {'error': ...}
    para que el modelo pueda corregir la llamada."""
    fn = REGISTRY.get(name)
    if fn is None:
        return {"error": f"Herramienta '{name}' no existe. Disponibles: {list(REGISTRY)}"}
    try:
        return fn(**(args or {}))
    except A.AnalyticsError as e:
        return {"error": str(e)}
    except TypeError as e:
        return {"error": f"Argumentos inválidos para {name}: {e}"}
    except Exception:  # noqa: BLE001 - el agente debe seguir vivo; el detalle va al log
        log.exception("Error interno en herramienta %s args=%s", name, args)
        return {"error": f"Error interno al ejecutar {name}. Prueba con otros argumentos."}
