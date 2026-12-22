"""Smoke test sin Gemini: CSV, herramientas, endpoints y verificador. Genérico para cualquier CSV.

Uso:  backend\\.venv\\Scripts\\python scripts\\smoke_test.py            (gratis, ~5 s)
      backend\\.venv\\Scripts\\python scripts\\smoke_test.py --gemini   (+1 pregunta real)
"""
import argparse
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient  # noqa: E402

from app.agent import verify_numbers  # noqa: E402
from app.data_loader import get_df, get_schema  # noqa: E402
from app.main import app  # noqa: E402
from app.tools import REGISTRY, run_tool  # noqa: E402

results = []


def check(name, fn):
    try:
        ok, detail = fn()
    except Exception as e:  # noqa: BLE001
        ok, detail = False, f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=2)}"
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  -> {detail}" if detail else ""))


def tool_ok(name, args):
    def _f():
        r = run_tool(name, args)
        return "error" not in r, (r.get("error") or "")[:200]
    return _f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gemini", action="store_true", help="hacer además una pregunta real a Gemini")
    args = ap.parse_args()

    # --- datos y roles de columnas (detectados del esquema)
    df = get_df()
    cols = get_schema()["columns"]
    num = next((c["name"] for c in cols if c["kind"] == "numeric" and not c["id_like"]), None)
    num2 = next((c["name"] for c in cols if c["kind"] == "numeric" and not c["id_like"] and c["name"] != num), num)
    cat = next((c["name"] for c in cols if c["kind"] == "categorical" and c.get("values")), None)
    date = next((c["name"] for c in cols if c["kind"] == "datetime"), None)
    print(f"CSV: {len(df)} filas, {len(df.columns)} columnas | numérica={num} categórica={cat} fecha={date}\n")
    for c in cols:
        print(f"   - {c['name']:<24} {c['kind']:<12} nulos={c['nulls']}")
    print()

    check("CSV cargado con filas", lambda: (len(df) > 0, ""))
    val = get_schema()["columns"][[c["name"] for c in cols].index(cat)]["values"][0] if cat else None
    f_eq = [{"column": cat, "op": "eq", "value": val}] if cat else []

    # --- herramientas (las que aplican según las columnas disponibles)
    check("tool get_schema", tool_ok("get_schema", {}))
    check("tool aggregate count", tool_ok("aggregate", {"agg": "count"}))
    if num:
        check("tool aggregate mean + filtro", tool_ok("aggregate", {"metric": num, "agg": "mean", "filters": f_eq}))
        check("tool describe_column", tool_ok("describe_column", {"column": num}))
        check("tool top_n", tool_ok("top_n", {"sort_column": num, "n": 3}))
        check("tool correlation", tool_ok("correlation", {"target": num}))
    if cat:
        check("tool group_by", tool_ok("group_by", {"by": [cat], "metric": num, "agg": "sum" if num else "count"}))
        check("tool rate_by", tool_ok("rate_by", {"condition": f_eq, "by": [cat]}))
        check("tool compare", tool_ok("compare", {
            "segment_a": {"label": "A", "filters": f_eq},
            "segment_b": {"label": "B", "filters": [{"column": cat, "op": "neq", "value": val}]},
            "metric": num, "agg": "mean" if num else "count"}))
        check("filtro sin tildes/mayúsculas", tool_ok("aggregate", {"agg": "count", "filters": [
            {"column": cat, "op": "eq", "value": str(val).upper()}]}))
    if date:
        check("tool time_series", tool_ok("time_series", {"date_column": date, "agg": "count", "freq": "month"}))
    if num and date:
        check("tool detect_drops", tool_ok("detect_drops", {"value_column": num, "time_column": date}))
    if num2 and num2 != num:
        check("tool correlation entre columnas", tool_ok("correlation", {"columns": [num, num2]}))
    tested = {"get_schema", "aggregate", "describe_column", "top_n", "correlation", "group_by",
              "rate_by", "compare", "time_series", "detect_drops"}
    check("todas las herramientas registradas fueron probadas",
          lambda: (set(REGISTRY) <= tested, f"sin probar: {set(REGISTRY) - tested}" if set(REGISTRY) - tested else ""))

    # --- errores controlados (deben devolver {'error'}, no excepción)
    check("error: columna inexistente", lambda: ("error" in run_tool("aggregate", {"agg": "sum", "metric": "no_existe"}), ""))
    if cat:
        check("error: valor inexistente", lambda: ("error" in run_tool("aggregate", {"agg": "count", "filters": [
            {"column": cat, "op": "eq", "value": "zzz_no_existe"}]}), ""))
    check("error: herramienta inexistente", lambda: ("error" in run_tool("borrar_todo", {}), ""))

    # --- endpoints (sin levantar uvicorn)
    with TestClient(app) as client:
        for path in ("/api/health", "/api/schema", "/api/kpis", "/api/charts", "/api/preview?n=3"):
            check(f"GET {path}", lambda p=path: (client.get(p).status_code == 200, ""))
        check("charts tienen datos", lambda: (all(c["data"] for c in client.get("/api/charts").json()), ""))

        # --- verificador de cifras
        tc = [{"name": "x", "args": {}, "result": {"value": 41.37, "total": 1234567}}]
        check("verificador acepta cifras de herramientas",
              lambda: (verify_numbers("Promedio 41,4 y total 1.234.567", tc)["verified"], ""))
        check("verificador detecta cifra inventada",
              lambda: (verify_numbers("El promedio es 987,6", tc)["unverified_numbers"] == ["987,6"], ""))
        check("verificador: respuesta sin cifras",
              lambda: (verify_numbers("Solo respondo sobre este dataset.", [])["numbers_checked"] == 0, ""))

        if args.gemini:
            def _g():
                r = client.post("/api/chat", json={"message": "¿Cuántos registros hay en total?", "history": []})
                if r.status_code != 200:
                    return False, r.json().get("detail")
                b = r.json()
                return bool(b["tool_calls"]) and b["verification"]["verified"], f"{b['model']}: {b['answer'][:120]}"
            check("Gemini responde con herramientas y cifras verificadas", _g)

    n_ok = sum(results)
    print(f"\n{'=' * 60}\nSmoke test: {n_ok}/{len(results)} OK")
    sys.exit(0 if n_ok == len(results) else 1)


if __name__ == "__main__":
    main()
