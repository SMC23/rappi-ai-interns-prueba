# CLAUDE.md

Plantilla para casos de análisis de datos: se carga un CSV y se ofrece un **dashboard** y un **chatbot**
que responde preguntas sobre esos datos. El chatbot usa Gemini con function calling: el modelo
**elige** la herramienta y **pandas calcula**. Cada respuesta muestra las herramientas usadas y si sus
cifras quedaron verificadas.

## Arquitectura
- **Frontend** (`frontend/`, React + Vite + Tailwind + Recharts): `App.jsx` muestra el dashboard a la
  izquierda y el chat a la derecha. Vite redirige `/api` a `127.0.0.1:8000`.
- **Backend** (`backend/app/`, FastAPI + pandas): un único DataFrame en memoria. El dashboard y las
  herramientas usan las mismas funciones de `analytics.py`.
- **Agente** (`agent.py`): bucle de function calling **manual** con google-genai. Reintenta los errores
  429/503 (esperas de 1, 2 y 4 s) y después usa `GEMINI_FALLBACK_MODEL`. Un 404 pasa directo al respaldo.
- **Verificador** (`verify_numbers` en `agent.py`): comprueba que cada cifra de la respuesta aparezca en
  los resultados de las herramientas o en el esquema. Devuelve `verified`, `numbers_checked`
  (0 = sin cifras) y `unverified_numbers`.

## Archivos clave (★ = punto de adaptación para un caso nuevo)
| Archivo | Qué hace |
|---|---|
| `backend/app/data_loader.py` | Carga el CSV, pasa columnas a snake_case, detecta fechas y números, genera el esquema. ★ `clean()`: limpieza específica del caso |
| `backend/app/analytics.py` | Funciones pandas puras (aggregate, group_by, rate_by, top_n, time_series, compare, describe_column, correlation) y el dashboard. ★ `case_kpis()` y `case_charts()`: si devuelven `None`, el dashboard se arma en modo automático |
| `backend/app/tools.py` | Declaraciones JSON Schema para Gemini y `REGISTRY`. `run_tool()` nunca lanza excepciones: devuelve `{"error": ...}`. Una herramienta nueva necesita su función en analytics, su declaración y su entrada en `REGISTRY` |
| `backend/app/agent.py` | Prompt de sistema (alcance, reglas de cifras, protección contra prompt injection), bucle del agente, `generate_insights()` y verificador |
| `backend/app/routers/` | `data.py`: `/api/schema`, `/preview`, `/kpis`, `/charts`, `/reload`. `chat.py`: `/api/chat`, `/api/insights` |
| `backend/app/main.py` | App, CORS, `/api/health` y manejadores globales de errores (mensajes genéricos al usuario) |
| `frontend/src/components/ChatPanel.jsx` | Chat, historial (excluye intercambios fallidos), límite de 500 caracteres. ★ `SUGGESTIONS` |
| `scripts/eval_chat.py` | 5 preguntas a `/api/chat` con la respuesta esperada calculada con `analytics.py`. ★ `CASES` |
| `scripts/smoke_test.py` | Pruebas sin Gemini sobre las herramientas, los endpoints y el verificador; elige las columnas a partir del esquema |

## Reglas (no negociables)
1. **El modelo nunca calcula ni inventa cifras.** Todo número sale de una herramienta. Si hace falta una
   cifra derivada (diferencia, %, tasa), se crea o amplía una herramienta; no se le pide al modelo.
2. **La API key vive solo en `backend/.env`**, que git ignora. Nunca va al frontend ni a git.
3. **Nada de `eval`, `exec`, `df.query` libre ni código generado por el modelo.** Los filtros usan la
   estructura fija `{column, op, value}`.
4. **No romper los endpoints existentes** ni la forma de sus respuestas (`answer`, `tool_calls`,
   `verification`, `model`, `fallback_used`). Solo se añaden campos.
5. Los errores al usuario no muestran detalles internos: el detalle va a los logs.

## Cómo correr (Windows, desde la raíz)
```powershell
# Backend: copiar backend/.env.example a backend/.env y poner GEMINI_API_KEY
cd backend; .venv\Scripts\activate; uvicorn app.main:app --reload     # :8000
# Frontend
cd frontend; npm install; npm run dev                                 # :5173
# Pruebas
backend\.venv\Scripts\python scripts\smoke_test.py [--gemini]         # sin Gemini, ~5 s
backend\.venv\Scripts\python scripts\eval_chat.py [--out eval.json]   # backend debe estar corriendo
```
Al cambiar el `.env` hay que reiniciar uvicorn (`--reload` no lo vigila).

## Flujo de trabajo para un caso nuevo
**Todo cambio debe seguir `SPEC.md`.** Leerlo antes de tocar código. Si un cambio no está contemplado
allí, actualizar primero `SPEC.md` (supuestos y decisiones) y después implementar. Orden habitual:
1. Copiar el CSV a `backend/data/` y fijar `CSV_PATH`.
2. Correr `smoke_test.py` y revisar los tipos detectados; ajustar `clean()` si hace falta.
3. Adaptar `case_kpis()`/`case_charts()`, `SUGGESTIONS` y `CASES`.
4. Volver a correr `smoke_test.py` y `eval_chat.py` (objetivo: 5/5). Registrar el uso de IA en `AI_LOG.md`.
