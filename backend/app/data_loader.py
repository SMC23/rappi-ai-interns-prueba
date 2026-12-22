"""Carga, limpieza y perfil del CSV. Un único DataFrame en memoria, cacheado.

MAÑANA: ajustar `clean()` si el CSV trae formatos raros (moneda, fechas, columnas a renombrar).
"""
import re
import unicodedata
from functools import lru_cache

import pandas as pd

from . import config


def _snake(name: str) -> str:
    name = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    name = re.sub(r"[^0-9a-zA-Z]+", "_", name).strip("_").lower()
    return name or "col"


def _is_text(s: pd.Series) -> bool:
    return pd.api.types.is_string_dtype(s) or pd.api.types.is_object_dtype(s)


def _try_numeric(s: pd.Series) -> pd.Series | None:
    """Convierte texto tipo '$1,234' o '12%' a número si >=90% de valores lo permiten."""
    non_null = s.dropna().astype(str)
    if non_null.empty:
        return None
    cleaned = s.astype("string").str.replace(r"[\s$%]", "", regex=True).str.replace(",", "", regex=False)
    num = pd.to_numeric(cleaned, errors="coerce")
    return num if num.notna().sum() >= 0.9 * len(non_null) else None


def _try_datetime(s: pd.Series) -> pd.Series | None:
    non_null = s.dropna().astype(str)
    if non_null.empty or not non_null.str.contains(r"\d{1,4}[-/]\d{1,2}", regex=True).mean() > 0.9:
        return None
    dt = pd.to_datetime(s, errors="coerce", format="mixed")
    return dt if dt.notna().sum() >= 0.9 * len(non_null) else None


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [_snake(c) for c in df.columns]
    df = df.loc[:, ~df.columns.duplicated()]
    for col in df.columns:
        s = df[col]
        if not _is_text(s):
            continue
        df[col] = s.astype("string").str.strip().replace("", pd.NA)
        if (dt := _try_datetime(df[col])) is not None:
            df[col] = dt
        elif (num := _try_numeric(df[col])) is not None and not col.endswith("id"):
            df[col] = num
    df = df.drop_duplicates().reset_index(drop=True)
    # --- Limpieza específica del caso (mañana) -------------------------------
    # df = df.rename(columns={...})
    # df["mes"] = df["fecha"].dt.to_period("M").astype(str)
    return df


@lru_cache(maxsize=1)
def get_df() -> pd.DataFrame:
    if not config.CSV_PATH.exists():
        raise FileNotFoundError(f"No existe el CSV: {config.CSV_PATH}")
    raw = pd.read_csv(config.CSV_PATH, sep=None, engine="python", encoding_errors="replace")
    return clean(raw)


def reload() -> pd.DataFrame:
    get_df.cache_clear()
    get_schema.cache_clear()
    return get_df()


def column_kind(s: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(s):
        return "categorical"
    if pd.api.types.is_datetime64_any_dtype(s):
        return "datetime"
    if pd.api.types.is_numeric_dtype(s):
        return "numeric"
    nunique = s.nunique(dropna=True)
    return "categorical" if nunique <= max(30, 0.05 * len(s)) else "text"


def is_id_like(name: str, s: pd.Series) -> bool:
    return bool(re.search(r"(^|_)(id|uuid|codigo|code)($|_)", name)) or (
        s.nunique(dropna=True) == len(s) and not pd.api.types.is_float_dtype(s)
    )


@lru_cache(maxsize=1)
def get_schema() -> dict:
    df = get_df()
    cols = []
    for name in df.columns:
        s = df[name]
        kind = column_kind(s)
        info = {
            "name": name,
            "kind": kind,
            "dtype": str(s.dtype),
            "nulls": int(s.isna().sum()),
            "unique": int(s.nunique(dropna=True)),
            "id_like": is_id_like(name, s),
        }
        if kind == "numeric":
            info.update(min=_f(s.min()), max=_f(s.max()), mean=_f(s.mean()))
        elif kind == "datetime":
            info.update(min=str(s.min()), max=str(s.max()))
        elif kind == "categorical":
            info["values"] = [str(v) for v in s.value_counts().head(15).index]
        else:
            info["examples"] = [str(v)[:40] for v in s.dropna().head(3)]
        cols.append(info)
    return {"rows": len(df), "columns": cols, "source": config.CSV_PATH.name}


def _f(v):
    return None if pd.isna(v) else round(float(v), 2)
