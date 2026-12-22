"""Evalúa el chatbot: 5 preguntas a /api/chat; la respuesta correcta se calcula con analytics.py.

Uso (con el backend corriendo):
    backend\\.venv\\Scripts\\python scripts\\eval_chat.py
    backend\\.venv\\Scripts\\python scripts\\eval_chat.py --url http://localhost:8000 --out eval.json

PARA EL CASO REAL: reescribe CASES (pregunta + función que calcula lo esperado con pandas).
Cada función devuelve una lista de valores esperados: números (float/int) o textos (categorías).
Un texto puede ser una tupla de alias aceptados, ej. ("2025-03", "marzo").
"""
import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
sys.stdout.reconfigure(encoding="utf-8")

import httpx  # noqa: E402

from app import analytics as A  # noqa: E402
from app.data_loader import get_df  # noqa: E402

CANCEL = [{"column": "status", "op": "eq", "value": "Cancelado"}]
MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def _top_rate_city(df):
    r = A.rate_by(df, CANCEL, by=["city"], limit=1)["rows"][0]
    return [r["city"], r["rate_pct"]]


def _top_discount_month(df):
    peak = A.time_series(df, "order_date", "discount", "sum", "month")["peak"]
    month_name = MONTHS[int(peak["period"][5:7]) - 1]
    return [(peak["period"], month_name), peak["value"]]


# ---------------------------------------------------------------- CASOS (editar para el caso real)
CASES = [
    ("¿Cuántos pedidos hay en total?",
     lambda df: [A.aggregate(df, agg="count")["value"]]),
    ("¿Cuál es el tiempo de entrega promedio en Bogotá?",
     lambda df: [A.aggregate(df, "delivery_time_min", "mean",
                             [{"column": "city", "op": "eq", "value": "Bogotá"}])["value"]]),
    ("¿Qué ciudad tiene la mayor tasa de cancelación y cuál es esa tasa?",
     _top_rate_city),
    ("¿Cuál es la tasa de cancelación de los pedidos pagados en efectivo?",
     lambda df: [A.rate_by(df, CANCEL, filters=[{"column": "payment_method", "op": "eq", "value": "Efectivo"}])["rate_pct"]]),
    ("¿En qué mes se dio el mayor monto total de descuentos y cuánto sumó?",
     _top_discount_month),
]
# Plantilla:
#   ("¿Pregunta?", lambda df: [A.group_by(df, ["col"], "metrica", "sum", limit=1)["rows"][0]["col"]]),


# ---------------------------------------------------------------- calificación

def norm(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()


def numbers_in(text: str) -> list[float]:
    """Todas las lecturas posibles de cada número: '1.234,5', '1,234.5', '9,83%', '2,2 M'."""
    out = []
    for core, suf in re.findall(r"(\d[\d.,]*)\s?(millones|mill|mil|M|k|K)?(?![\w])", text):
        core = core.rstrip(".,")
        mult = {"millones": 1e6, "mill": 1e6, "M": 1e6, "mil": 1e3, "k": 1e3, "K": 1e3}.get(suf, 1)
        for th, dec in ((",", "."), (".", ",")):
            try:
                out.append(float(core.replace(th, "").replace(dec, ".")) * mult)
            except ValueError:
                pass
    return out


def found(expected, answer: str) -> bool:
    if isinstance(expected, (int, float)):
        nums = numbers_in(answer)
        tol = max(abs(expected) * 0.01, 0.06)  # 1% por redondeos
        return any(abs(n - expected) <= tol for n in nums)
    aliases = expected if isinstance(expected, tuple) else (expected,)
    return any(norm(a) in norm(answer) for a in aliases)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--out", help="guardar resultados en JSON")
    ap.add_argument("--pause", type=float, default=1.5, help="segundos entre preguntas (evita 429)")
    args = ap.parse_args()

    df = get_df()
    try:
        httpx.get(f"{args.url}/api/health", timeout=5).raise_for_status()
    except Exception as e:  # noqa: BLE001
        sys.exit(f"Backend no disponible en {args.url} ({e}). Arráncalo con uvicorn primero.")

    results, passed = [], 0
    for i, (question, expected_fn) in enumerate(CASES, 1):
        expected = expected_fn(df)
        print(f"\n[{i}/{len(CASES)}] {question}")
        t0 = time.time()
        try:
            r = httpx.post(f"{args.url}/api/chat", json={"message": question, "history": []}, timeout=180)
            body = r.json()
            if r.status_code != 200:
                raise RuntimeError(f"{r.status_code}: {body.get('detail')}")
        except Exception as e:  # noqa: BLE001
            print(f"  ❌ ERROR: {e}")
            results.append({"question": question, "expected": expected, "ok": False, "error": str(e)})
            continue
        answer = body["answer"]
        checks = {str(e): found(e, answer) for e in expected}
        ok = all(checks.values())
        passed += ok
        tools = [t["name"] for t in body["tool_calls"]]
        ver = body["verification"]
        print(f"  {'✅' if ok else '❌'} esperado: {expected}")
        for k, v in checks.items():
            print(f"     {'✓' if v else '✗'} {k}")
        print(f"  herramientas: {tools or '-'} · modelo: {body['model']}"
              f"{' (respaldo)' if body.get('fallback_used') else ''} · "
              f"cifras {'verificadas' if ver['verified'] else 'NO verificadas ' + str(ver['unverified_numbers'])}"
              f" · {time.time() - t0:.1f}s")
        print("  respuesta: " + answer.replace("\n", " ")[:300])
        results.append({"question": question, "expected": expected, "ok": ok, "checks": checks,
                        "answer": answer, "tools": tools, "model": body["model"], "verification": ver})
        if i < len(CASES):
            time.sleep(args.pause)

    print(f"\n{'=' * 60}\nResultado: {passed}/{len(CASES)}")
    if args.out:
        Path(args.out).write_text(json.dumps(results, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        print(f"Guardado en {args.out}")
    sys.exit(0 if passed == len(CASES) else 1)


if __name__ == "__main__":
    main()
