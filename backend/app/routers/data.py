"""Endpoints de datos para el dashboard. Usan las mismas funciones que las herramientas."""
from fastapi import APIRouter, Query

from .. import analytics as A
from ..data_loader import get_df, get_schema, reload

router = APIRouter(prefix="/api", tags=["data"])


@router.get("/schema")
def schema():
    return get_schema()


@router.get("/preview")
def preview(n: int = Query(20, ge=1, le=200)):
    df = get_df()
    return {"columns": list(df.columns), "rows": A.to_jsonable(df.head(n).to_dict(orient="records"))}


@router.get("/kpis")
def kpis():
    return A.build_kpis(get_df())


@router.get("/charts")
def charts():
    return A.build_charts(get_df())


@router.post("/reload")
def reload_data():
    """Recarga el CSV sin reiniciar el servidor (útil si cambias el archivo)."""
    df = reload()
    return {"rows": len(df), "columns": list(df.columns)}
