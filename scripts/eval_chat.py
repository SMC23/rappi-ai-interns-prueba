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

V = "visible_stores"


def _drops(df):
    # decisión SPEC §5: caídas = intradía (hoy 0); la respuesta debe decir que no hubo
    r = A.detect_drops(df)
    assert r["total"] == 0, "actualizar este caso: ya hay caídas intradía"
    return [("no hubo", "no se registraron", "no se detectaron", "ninguna", "0 caídas", "cero caídas")]


def _peak_hour(df):
    r = A.group_by(df, ["hora"], V, "mean", limit=1)["rows"][0]
    return [(f"{r['hora']}:00", f"{r['hora']} h", f"las {r['hora']}"), r["value"]]


def _min_day(df):
    # se excluyen los días parciales (SPEC §5): el 11 de feb solo tiene datos hasta las 15:00
    r = A.group_by(df, ["fecha"], V, "mean", sort="asc", limit=1,
                   filters=[{"column": "tipo_dia", "op": "eq", "value": "completo"}])["rows"][0]
    d = r["fecha"]  # 'YYYY-MM-DD'
    day = str(int(d[8:10]))
    return [(d, f"{day} de febrero", f"{day} feb", f"{d[8:10]}/02"), r["value"]]


# ---------------------------------------------------------------- CASOS (preguntas de SPEC.md §4)
CASES = [
    ("¿Cuántas tiendas visibles hay en promedio?",
     lambda df: [A.aggregate(df, V, "mean")["value"]]),
    ("¿Cuál fue el máximo de tiendas visibles registrado?",
     lambda df: [A.aggregate(df, V, "max")["value"]]),
    ("¿Hubo caídas de disponibilidad durante el día?",
     _drops),
    ("¿A qué hora del día hay más tiendas visibles en promedio?",
     _peak_hour),
    ("¿Qué día tuvo la menor disponibilidad promedio?",
     _min_day),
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
