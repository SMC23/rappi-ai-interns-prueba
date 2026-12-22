"""Funciones de análisis puras (pandas). Fuente única de verdad para dashboard, chat y eval.

Todas reciben un DataFrame y devuelven dicts serializables a JSON.
Los errores de uso (columna inexistente, valor inválido) lanzan AnalyticsError con un
mensaje que le sirve al LLM para corregirse.
"""
import math
import unicodedata
from datetime import date, datetime

import numpy as np
import pandas as pd

from .data_loader import column_kind, is_id_like

AGGS = ["count", "sum", "mean", "median", "min", "max", "nunique"]
OPS = ["eq", "neq", "gt", "gte", "lt", "lte", "in", "not_in", "contains", "is_null", "not_null"]
FREQS = {"hour": "h", "day": "D", "week": "W-MON", "month": "MS", "quarter": "QS", "year": "YS"}
MAX_ROWS = 50


class AnalyticsError(ValueError):
    pass


# ---------------------------------------------------------------- utilidades


def to_jsonable(v):
    """Convierte tipos numpy/pandas a JSON. Redondea floats a 2 decimales."""
    if isinstance(v, dict):
        return {str(k): to_jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [to_jsonable(x) for x in v]
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return None if pd.isna(v) else v.isoformat()
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return None if math.isnan(v) or math.isinf(v) else round(float(v), 2)
    if isinstance(v, np.bool_):
        return bool(v)
    if v is pd.NA or v is pd.NaT:
        return None
    return v


def records(df: pd.DataFrame) -> list[dict]:
    return to_jsonable(df.head(MAX_ROWS).to_dict(orient="records"))


def _norm_text(s: pd.Series) -> pd.Series:
    return (
        s.astype("string").str.normalize("NFKD").str.encode("ascii", "ignore")
        .str.decode("ascii").str.lower().str.strip()
    )


def _norm_value(v) -> str:
    return unicodedata.normalize("NFKD", str(v)).encode("ascii", "ignore").decode().lower().strip()


def check_column(df: pd.DataFrame, col: str | None, kinds: tuple[str, ...] | None = None) -> str:
    if not col or col not in df.columns:
        raise AnalyticsError(f"Columna '{col}' no existe. Columnas válidas: {list(df.columns)}")
    if kinds and column_kind(df[col]) not in kinds:
        raise AnalyticsError(
            f"La columna '{col}' es de tipo {column_kind(df[col])}; se requiere {' o '.join(kinds)}."
        )
    return col


def check_agg(agg: str, metric: str | None, df: pd.DataFrame) -> None:
    if agg not in AGGS:
        raise AnalyticsError(f"Agregación '{agg}' no válida. Usa una de {AGGS}.")
    if agg in ("sum", "mean", "median") and metric:
        check_column(df, metric, ("numeric",))
    if agg != "count" and not metric:
        raise AnalyticsError(f"La agregación '{agg}' necesita 'metric'.")


def _coerce(series: pd.Series, value):
    if pd.api.types.is_datetime64_any_dtype(series):
        try:
            return pd.Timestamp(value)
        except Exception as e:
            raise AnalyticsError(f"Fecha inválida '{value}' (usa YYYY-MM-DD).") from e
    if pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
        try:
            return float(value)
        except (TypeError, ValueError) as e:
            raise AnalyticsError(f"'{value}' no es numérico y la columna lo es.") from e
    return value


def apply_filters(df: pd.DataFrame, filters: list[dict] | None) -> pd.DataFrame:
    """filters: [{column, op, value?, values?}] combinados con AND."""
    if not filters:
        return df
    mask = pd.Series(True, index=df.index)
    for f in filters:
        col = check_column(df, f.get("column"))
        op = f.get("op", "eq")
        if op not in OPS:
            raise AnalyticsError(f"Operador '{op}' no válido. Usa uno de {OPS}.")
        s = df[col]
        text = not (pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s))

        if op == "is_null":
            m = s.isna()
        elif op == "not_null":
            m = s.notna()
        elif op in ("in", "not_in"):
            vals = f.get("values") or ([f["value"]] if f.get("value") is not None else [])
            if not vals:
                raise AnalyticsError(f"El operador '{op}' necesita 'values' (lista).")
            if text:
                normed = [_norm_value(v) for v in vals]
                _check_categories(s, normed, col)
                m = _norm_text(s).isin(normed)
            else:
                m = s.isin([_coerce(s, v) for v in vals])
            if op == "not_in":
                m = ~m
        elif op == "contains":
            m = _norm_text(s).str.contains(_norm_value(f.get("value", "")), regex=False)
        else:
            if f.get("value") is None:
                raise AnalyticsError(f"El operador '{op}' necesita 'value'.")
            if text and op in ("eq", "neq"):
                v = _norm_value(f["value"])
                _check_categories(s, [v], col)
                m = _norm_text(s) == v
                if op == "neq":
                    m = ~m
            else:
                v = _coerce(s, f["value"])
                m = {
                    "eq": s == v, "neq": s != v, "gt": s > v,
                    "gte": s >= v, "lt": s < v, "lte": s <= v,
                }[op]
        mask &= m.fillna(False).astype(bool)
    return df[mask]


def _check_categories(s: pd.Series, normed_values: list[str], col: str) -> None:
    existing = set(_norm_text(s.dropna().drop_duplicates()))
    missing = [v for v in normed_values if v not in existing]
    if missing and len(existing) <= 200:
        sample = sorted(str(x) for x in s.dropna().unique())[:25]
        raise AnalyticsError(f"Valor(es) {missing} no existen en '{col}'. Valores válidos: {sample}")


def _aggregate_series(s: pd.Series, agg: str):
    return s.size if agg == "count" else getattr(s, agg)()


# ---------------------------------------------------------------- herramientas


def aggregate(df, metric=None, agg="count", filters=None) -> dict:
    """Un único número: agg(metric) sobre las filas filtradas."""
    check_agg(agg, metric, df)
    d = apply_filters(df, filters)
    if agg == "count":
        value = len(d) if not metric else int(d[metric].notna().sum())
    else:
        value = _aggregate_series(d[metric].dropna(), agg)
    return to_jsonable({"metric": metric, "agg": agg, "value": value, "rows_used": len(d)})


def group_by(df, by, metric=None, agg="count", filters=None, sort="desc", limit=10) -> dict:
    """Métrica agregada por una o dos dimensiones, con participación % cuando aplica."""
    by = [by] if isinstance(by, str) else list(by or [])
    if not by:
        raise AnalyticsError("'by' necesita al menos una columna.")
    for c in by:
        check_column(df, c)
    check_agg(agg, metric, df)
    d = apply_filters(df, filters)
    if agg == "count" and not metric:
        g = d.groupby(by, dropna=False, observed=True).size().to_frame("value")
    else:
        g = d.groupby(by, dropna=False, observed=True)[metric].agg(value=agg, n="size")
    total = g["value"].sum() if agg in ("count", "sum") else None
    if total:
        g["share_pct"] = g["value"] / total * 100
    n_groups = len(g)
    g = g.sort_values("value", ascending=(sort == "asc")).head(min(int(limit), MAX_ROWS))
    return to_jsonable({
        "by": by, "metric": metric, "agg": agg, "groups_total": n_groups,
        "total": total, "rows": records(g.reset_index()),
    })


def rate_by(df, condition, by=None, filters=None, sort="desc", limit=10, min_rows=1) -> dict:
    """% de filas que cumplen `condition` (lista de filtros), opcionalmente por grupo.
    Ej: tasa de cancelación por ciudad."""
    if not condition:
        raise AnalyticsError("'condition' necesita al menos un filtro (lo que se quiere medir).")
    d = apply_filters(df, filters)
    hit = pd.Series(False, index=d.index)
    hit.loc[apply_filters(d, condition).index] = True
    overall = {"rows": len(d), "matches": int(hit.sum()), "rate_pct": hit.mean() * 100 if len(d) else None}
    if not by:
        return to_jsonable({"condition": condition, **overall})
    by = [by] if isinstance(by, str) else list(by)
    for c in by:
        check_column(df, c)
    g = hit.groupby([d[c] for c in by], observed=True).agg(rows="size", matches="sum")
    g["rate_pct"] = g["matches"] / g["rows"] * 100
    g = g[g["rows"] >= int(min_rows)]
    n_groups = len(g)
    g = g.sort_values("rate_pct", ascending=(sort == "asc")).head(min(int(limit), MAX_ROWS))
    return to_jsonable({
        "condition": condition, "by": by, "overall": overall,
        "groups_total": n_groups, "rows": records(g.reset_index()),
    })


def top_n(df, sort_column, n=5, order="desc", columns=None, filters=None) -> dict:
    """Filas individuales ordenadas por una columna (ej. los 5 pedidos más caros)."""
    check_column(df, sort_column)
    cols = columns or list(df.columns)
    for c in cols:
        check_column(df, c)
    if sort_column not in cols:
        cols = [sort_column, *cols]
    d = apply_filters(df, filters).dropna(subset=[sort_column])
    d = d.sort_values(sort_column, ascending=(order == "asc")).head(min(int(n), MAX_ROWS))
    return {"sort_column": sort_column, "order": order, "rows": records(d[cols])}


def time_series(df, date_column, metric=None, agg="count", freq="month", filters=None) -> dict:
    """Métrica agregada por periodo. Incluye cambio % entre primer y último periodo."""
    check_column(df, date_column, ("datetime",))
    check_agg(agg, metric, df)
    if freq not in FREQS:
        raise AnalyticsError(f"freq '{freq}' no válida. Usa una de {list(FREQS)}.")
    d = apply_filters(df, filters).dropna(subset=[date_column]).set_index(date_column)
    r = d.resample(FREQS[freq])
    s = r.size() if (agg == "count" and not metric) else r[metric].agg(agg)
    s = s.rename("value")
    out = s.reset_index().rename(columns={date_column: "period"})
    fmt = {"hour": "%Y-%m-%d %H:00", "day": "%Y-%m-%d", "week": "%Y-%m-%d", "month": "%Y-%m", "quarter": "%Y-%m", "year": "%Y"}[freq]
    out["period"] = out["period"].dt.strftime(fmt)
    first, last = (s.iloc[0], s.iloc[-1]) if len(s) else (None, None)
    change = (last - first) / first * 100 if first not in (None, 0) and not pd.isna(first) else None
    peak = out.loc[out["value"].idxmax()] if len(out) and out["value"].notna().any() else None
    return to_jsonable({
        "date_column": date_column, "metric": metric, "agg": agg, "freq": freq,
        "points": len(out), "change_first_to_last_pct": change,
        "peak": None if peak is None else {"period": peak["period"], "value": peak["value"]},
        "series": out.tail(MAX_ROWS).to_dict(orient="records"),
    })


def compare(df, segment_a, segment_b, metric=None, agg="count") -> dict:
    """Compara una métrica entre dos segmentos. segment_x = {label, filters}."""
    check_agg(agg, metric, df)
    res = {}
    for key, seg in (("a", segment_a), ("b", segment_b)):
        r = aggregate(df, metric, agg, (seg or {}).get("filters"))
        res[key] = {"label": (seg or {}).get("label", key), "value": r["value"], "rows_used": r["rows_used"]}
    a, b = res["a"]["value"], res["b"]["value"]
    diff = None if a is None or b is None else a - b
    pct = None if diff is None or not b else diff / b * 100
    ratio = None if a is None or not b else a / b
    return to_jsonable({
        "metric": metric, "agg": agg, "a": res["a"], "b": res["b"],
        "diff_a_minus_b": diff, "diff_pct_vs_b": pct, "ratio_a_over_b": ratio,
    })


def describe_column(df, column, filters=None) -> dict:
    """Distribución de una columna: percentiles si es numérica, frecuencias si es categórica."""
    check_column(df, column)
    d = apply_filters(df, filters)
    s = d[column]
    kind = column_kind(df[column])
    out = {"column": column, "kind": kind, "rows_used": len(d), "nulls": int(s.isna().sum())}
    if kind == "numeric":
        q = s.quantile([0.1, 0.25, 0.5, 0.75, 0.9, 0.95])
        out.update(
            mean=s.mean(), std=s.std(), min=s.min(), max=s.max(), sum=s.sum(),
            percentiles={f"p{int(k * 100)}": v for k, v in q.items()},
        )
    elif kind == "datetime":
        out.update(min=s.min(), max=s.max(), days_span=(s.max() - s.min()).days if s.notna().any() else None)
    else:
        vc = s.value_counts(dropna=True)
        out.update(
            unique=int(s.nunique()),
            top_values=[{"value": k, "count": v, "share_pct": v / max(len(s.dropna()), 1) * 100}
                        for k, v in vc.head(15).items()],
        )
    return to_jsonable(out)


def correlation(df, columns=None, target=None, filters=None) -> dict:
    """Correlación de Pearson entre columnas numéricas (o de todas contra `target`)."""
    d = apply_filters(df, filters)
    num = [c for c in d.columns if column_kind(d[c]) == "numeric" and not is_id_like(c, d[c])]
    cols = columns or num
    for c in cols:
        check_column(df, c, ("numeric",))
    corr = d[cols].corr(numeric_only=True)
    if target:
        check_column(df, target, ("numeric",))
        if target not in corr:
            corr = d[list({*cols, target})].corr(numeric_only=True)
        s = corr[target].drop(target).sort_values(key=abs, ascending=False)
        return to_jsonable({"target": target, "correlations": s.to_dict(), "rows_used": len(d)})
    pairs = [
        {"a": a, "b": b, "r": corr.loc[a, b]}
        for i, a in enumerate(cols) for b in cols[i + 1:]
    ]
    pairs.sort(key=lambda p: -abs(p["r"]) if not pd.isna(p["r"]) else 0)
    return to_jsonable({"pairs": pairs[:MAX_ROWS], "rows_used": len(d)})


# ---------------------------------------------------------------- caídas (caso disponibilidad)
GAP_S = 60            # lecturas separadas por más de esto no se comparan entre sí
NIGHT_GAP_S = 3 * 3600  # hueco largo = sin monitoreo nocturno (~00:06 a 06:11)
DROP_CONTEXTS = ["todas", "intradia", "cierre_nocturno", "arranque"]


def _fmt_dur(sec: float) -> str:
    sec = int(round(sec))
    h, r = divmod(sec, 3600)
    m, s_ = divmod(r, 60)
    return (f"{h} h " if h else "") + (f"{m} min " if (m or h) else "") + f"{s_} s"


def detect_drops(df, value_column="visible_stores", time_column="timestamp", threshold_pct=50,
                 context="intradia", filters=None, limit=20) -> dict:
    """Caídas según SPEC: valor = 0 o baja > threshold_pct % frente a la medición anterior.

    - Solo se comparan lecturas consecutivas (<= 60 s); tras un hueco no hay "medición anterior".
    - La caída dura hasta que el valor vuelve a >= (1 - threshold) x valor previo (o > 0 si no hay previo).
    - contexto: 'cierre_nocturno' (los datos se cortan después), 'arranque' (primera lectura tras
      el hueco nocturno) o 'intradia' (el resto: candidatas a incidente real).
    - Decisión (SPEC §5): por defecto solo se cuentan como CAÍDAS las 'intradia'; cierre y arranque
      son contexto del corte nocturno de datos, no incidentes.
    """
    check_column(df, value_column, ("numeric",))
    check_column(df, time_column, ("datetime",))
    if context not in DROP_CONTEXTS:
        raise AnalyticsError(f"context '{context}' no válido. Usa uno de {DROP_CONTEXTS}.")
    if not 0 < float(threshold_pct) < 100:
        raise AnalyticsError("threshold_pct debe estar entre 0 y 100.")
    d = apply_filters(df, filters).dropna(subset=[time_column, value_column]).sort_values(time_column)
    t = d[time_column].to_numpy()
    v = d[value_column].to_numpy(dtype=float)
    n = len(v)
    if n == 0:
        return {"total": 0, "eventos": [], "huecos_sin_datos": []}
    gap_before = np.r_[np.inf, (np.diff(t) / np.timedelta64(1, "s")).astype(float)]
    factor = 1 - float(threshold_pct) / 100

    events, i = [], 0
    while i < n:
        consec = gap_before[i] <= GAP_S
        prev = v[i - 1] if i > 0 else np.nan
        if not (v[i] == 0 or (consec and prev > 0 and v[i] < factor * prev)):
            i += 1
            continue
        baseline = prev if (consec and prev > 0) else None
        j = i
        while (j + 1 < n and gap_before[j + 1] <= GAP_S
               and (v[j + 1] == 0 or (baseline is not None and v[j + 1] < factor * baseline))):
            j += 1
        recovered = j + 1 < n and gap_before[j + 1] <= GAP_S
        end = t[j + 1] if recovered else t[j]
        gap_after = gap_before[j + 1] if j + 1 < n else np.inf
        if gap_before[i] > NIGHT_GAP_S:
            ctx = "arranque"
        elif not recovered and gap_after > NIGHT_GAP_S:
            ctx = "cierre_nocturno"
        else:
            ctx = "intradia"
        dur = (end - t[i]) / np.timedelta64(1, "s")
        events.append({
            "inicio": pd.Timestamp(t[i]).strftime("%Y-%m-%d %H:%M:%S"),
            "fin": pd.Timestamp(end).strftime("%Y-%m-%d %H:%M:%S"),
            "duracion_s": float(dur), "duracion": _fmt_dur(dur),
            "valor_antes": baseline, "valor_minimo": float(v[i:j + 1].min()),
            "recuperada": bool(recovered), "contexto": ctx,
            "fecha": pd.Timestamp(t[i]).strftime("%Y-%m-%d"),
        })
        i = j + 1

    por_contexto = {c: sum(e["contexto"] == c for e in events) for c in DROP_CONTEXTS[1:]}
    sel = events if context == "todas" else [e for e in events if e["contexto"] == context]
    por_dia = pd.Series([e["fecha"] for e in sel]).value_counts().sort_index() if sel else pd.Series(dtype=int)
    top = int(por_dia.max()) if len(por_dia) else 0
    gaps = [
        {"desde": pd.Timestamp(t[k - 1]).strftime("%Y-%m-%d %H:%M:%S"),
         "hasta": pd.Timestamp(t[k]).strftime("%Y-%m-%d %H:%M:%S"),
         "duracion_s": float(gap_before[k]), "duracion": _fmt_dur(gap_before[k])}
        for k in range(1, n) if GAP_S < gap_before[k] <= NIGHT_GAP_S
    ]
    longest = max(sel, key=lambda e: e["duracion_s"]) if sel else None
    return to_jsonable({
        "regla": f"valor = 0 o baja > {threshold_pct}% vs. la medición anterior (lecturas consecutivas)",
        "context": context,
        "total": len(sel),
        "por_contexto": por_contexto,
        "por_dia": por_dia.to_dict(),
        "dias_con_mas_caidas": [k for k, c in por_dia.items() if c == top] if top else [],
        "max_caidas_en_un_dia": top,
        "duracion_total": _fmt_dur(sum(e["duracion_s"] for e in sel)),
        "caida_mas_larga": longest,
        "eventos": sel[: min(int(limit), MAX_ROWS)],
        "huecos_sin_datos_intradia": {
            "total": len(gaps),
            "hueco_mas_largo": max(gaps, key=lambda g: g["duracion_s"]) if gaps else None,
            "huecos": gaps[:MAX_ROWS],
        },
    })


# ---------------------------------------------------------------- dashboard
#  rellenar case_kpis / case_charts con lo que pida el caso.
# Si devuelven None se usa el modo automático (sirve para cualquier CSV).


def _is_availability_case(df) -> bool:
    return {"timestamp", "visible_stores"} <= set(df.columns)


def case_kpis(df: pd.DataFrame) -> list[dict] | None:
    if not _is_availability_case(df):
        return None
    v = "visible_stores"
    drops = detect_drops(df)  # intradía (decisión SPEC §5)
    gaps = drops["huecos_sin_datos_intradia"]
    g = gaps["hueco_mas_largo"]
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    gd = pd.Timestamp(g["desde"]) if g else None
    g_note = f"mayor: {g['duracion']} el {gd.day} {meses[gd.month - 1]} {gd:%H:%M}" if g else "sin huecos"
    dias = drops["dias_con_mas_caidas"]
    return to_jsonable([
        {"label": "Tiendas visibles (promedio)", "value": aggregate(df, v, "mean")["value"], "format": "number"},
        {"label": "Tiendas visibles (máximo)", "value": aggregate(df, v, "max")["value"], "format": "number"},
        {"label": "Tiendas visibles (mínimo)", "value": aggregate(df, v, "min")["value"], "format": "number"},
        {"label": "Caídas intradía", "value": drops["total"], "format": "number",
         "note": f"{drops['por_contexto']['cierre_nocturno'] + drops['por_contexto']['arranque']} eventos del corte nocturno (contexto)"},
        {"label": "Huecos de monitoreo intradía", "value": gaps["total"], "format": "number", "note": g_note},
        {"label": "Día con más caídas", "value": ", ".join(dias) if dias else "Ninguno", "format": "text",
         "note": "solo caídas intradía"},
    ])


def _partial_days(df) -> list[str]:
    return sorted(df.loc[df["tipo_dia"] == "parcial", "fecha"].unique()) if "tipo_dia" in df else []


def case_notes(df: pd.DataFrame) -> str | None:
    """Notas del caso que se añaden al prompt de sistema (contexto, no cifras)."""
    if not _is_availability_case(df):
        return None
    partial = _partial_days(df)
    lines = [
        "- CAÍDAS: usa detect_drops. Por defecto cuenta solo caídas 'intradia' (las reales). Los eventos "
        "'cierre_nocturno' y 'arranque' son ceros/bajas del corte nocturno de datos (~00:06 a 06:11): "
        "menciónalos como contexto, no como caídas. Menciona también los huecos de monitoreo intradía.",
    ]
    if partial:
        lines.append(
            f"- DÍAS PARCIALES: {', '.join(partial)} tiene datos incompletos (columna tipo_dia = 'parcial'). "
            "Para comparar días (mayor/menor disponibilidad promedio, etc.) usa el filtro "
            "tipo_dia eq 'completo' y aclara en la respuesta que el día parcial se excluyó y por qué. "
            "Si preguntan por ese día, aclara que es parcial."
        )
    return "\n".join(lines)


def case_charts(df: pd.DataFrame) -> list[dict] | None:
    if not _is_availability_case(df):
        return None
    v = "visible_stores"
    partial = set(_partial_days(df))
    label = lambda d: f"{d} (parcial)" if d in partial else d  # noqa: E731
    hourly = df.set_index("timestamp")[v].resample("h").mean()
    by_day = df.groupby("fecha")[v].mean()
    by_hour = df.groupby("hora")[v].mean().reindex(range(24))  # 1-5 h: sin datos -> hueco
    events = detect_drops(df, context="todas", limit=MAX_ROWS)
    n_intra = events["por_contexto"]["intradia"]
    partial_note = f" · {', '.join(sorted(partial))} parcial" if partial else ""
    return to_jsonable([
        {"id": "hourly", "title": f"Tiendas visibles promedio por hora{partial_note}", "type": "line", "wide": True,
         "x_key": "periodo", "series": [{"key": "value", "label": "Tiendas visibles"}],
         "data": [{"periodo": k.strftime("%m-%d %H:00"), "value": x} for k, x in hourly.items()]},
        {"id": "by_day", "title": "Promedio de tiendas visibles por día", "type": "bar",
         "x_key": "fecha", "series": [{"key": "value", "label": "Promedio"}],
         "data": [{"fecha": label(k), "value": x} for k, x in by_day.items()]},
        {"id": "by_hour", "title": "Patrón promedio por hora del día (0–23)", "type": "line",
         "x_key": "hora", "series": [{"key": "value", "label": "Promedio"}],
         "data": [{"hora": int(k), "value": x} for k, x in by_hour.items()]},
        {"id": "drops", "type": "table", "wide": True,
         "title": f"Bajas a 0 o > 50 %: {events['total']} eventos · {n_intra} caídas intradía "
                  "(el resto es contexto del corte nocturno)",
         "columns": ["inicio", "fin", "duracion", "contexto", "valor_antes", "valor_minimo"],
         "data": events["eventos"]},
    ])


def _roles(df):
    kinds = {c: column_kind(df[c]) for c in df.columns}
    dates = [c for c, k in kinds.items() if k == "datetime"]
    metrics = [c for c, k in kinds.items() if k == "numeric" and not is_id_like(c, df[c])]
    cats = [c for c, k in kinds.items() if k == "categorical" and 2 <= df[c].nunique() <= 15]
    return dates, metrics, cats


def build_kpis(df: pd.DataFrame) -> list[dict]:
    if (custom := case_kpis(df)) is not None:
        return custom
    dates, metrics, cats = _roles(df)
    kpis = [{"label": "Registros", "value": len(df), "format": "number"}]
    if metrics:
        m = metrics[0]
        kpis.append({"label": f"Total {m}", "value": aggregate(df, m, "sum")["value"], "format": "number"})
    for m in metrics[:3]:
        kpis.append({"label": f"Promedio {m}", "value": aggregate(df, m, "mean")["value"], "format": "number"})
    if dates:
        s = df[dates[0]]
        kpis.append({"label": "Periodo", "value": f"{s.min():%Y-%m-%d} → {s.max():%Y-%m-%d}", "format": "text"})
    return to_jsonable(kpis[:6])


def build_charts(df: pd.DataFrame) -> list[dict]:
    if (custom := case_charts(df)) is not None:
        return custom
    dates, metrics, cats = _roles(df)
    charts = []
    if dates:
        span = (df[dates[0]].max() - df[dates[0]].min()).days
        freq = "day" if span <= 62 else "week" if span <= 180 else "month"
        freq_es = {"day": "día", "week": "semana", "month": "mes"}[freq]
        ts = time_series(df, dates[0], freq=freq)
        charts.append({
            "id": "ts_count", "title": f"Registros por {freq_es}", "type": "line",
            "x_key": "period", "series": [{"key": "value", "label": "Registros"}], "data": ts["series"],
        })
        if metrics:
            ts2 = time_series(df, dates[0], metrics[0], "sum", freq=freq)
            charts.append({
                "id": "ts_metric", "title": f"{metrics[0]} (suma) por {freq_es}", "type": "line",
                "x_key": "period", "series": [{"key": "value", "label": metrics[0]}], "data": ts2["series"],
            })
    for c in cats[:2]:
        g = group_by(df, c, limit=15)
        charts.append({
            "id": f"count_{c}", "title": f"Registros por {c}", "type": "bar",
            "x_key": c, "series": [{"key": "value", "label": "Registros"}], "data": g["rows"],
        })
    if metrics and cats:
        g = group_by(df, cats[0], metrics[0], "mean", limit=15)
        charts.append({
            "id": f"mean_{metrics[0]}_{cats[0]}", "title": f"Promedio {metrics[0]} por {cats[0]}",
            "type": "bar", "x_key": cats[0], "series": [{"key": "value", "label": f"Promedio {metrics[0]}"}],
            "data": g["rows"],
        })
    return charts
