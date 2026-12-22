# Monitor de disponibilidad de tiendas

**Demo:** https://rappi-ai-interns-prueba.vercel.app

Dashboard y asistente conversacional que muestran cómo se comporta la visibilidad de las tiendas
(una medición cada 10 s, del 1 al 11 de febrero de 2026), detectan caídas y huecos de monitoreo, y
responden preguntas en español con cifras calculadas por pandas, nunca por el modelo.

> Datos proporcionados por Rappi para esta prueba técnica.

## Hallazgos clave

- **0 caídas intradía.** Los 13 eventos en 0 o con bajas de más del 50 % ocurren solo en el corte nocturno
  de datos (00:06–06:11) y en el arranque de la mañana: son contexto, no incidentes
  ([SPEC.md §5](SPEC.md#5-definiciones-supuestos)).
- **7 huecos de monitoreo intradía.** El mayor dura **59 min 40 s, el 8 de febrero a las 19:00**, en pleno horario de alta demanda.
- **El 11 de febrero es un día parcial** (datos hasta las 15:00): se marca en las gráficas y se excluye de las comparaciones entre días.
- **El pico de disponibilidad llega hacia las 17:00.**

## Cómo usé la IA

- **Claude Code para construir**, guiado por dos documentos: [SPEC.md](SPEC.md) es la especificación
  (problema, usuario, datos, preguntas, definición de caída y criterios de aceptación) y
  [CLAUDE.md](CLAUDE.md) es el contexto con las reglas del proyecto (el modelo nunca calcula cifras, la API
  key solo vive en el backend, no se ejecuta código generado y todo cambio sigue SPEC.md). Las decisiones
  están registradas en [AI_LOG.md](AI_LOG.md).
- **Gemini con function calling para el asistente.** Gemini solo decide qué herramienta usar (agregar,
  agrupar, detectar caídas…); pandas hace el cálculo.
- **Verificador de cifras.** Cada número de la respuesta debe aparecer en el resultado de alguna
  herramienta; si no, la interfaz lo marca como "no verificado".
- **Evaluación 5/5.** `scripts/eval_chat.py` hace 5 preguntas al asistente y compara cada respuesta con el
  valor calculado directamente con pandas.

## Qué muestra

**Dashboard**
- KPIs: tiendas visibles (promedio, máximo, mínimo), caídas intradía, huecos de monitoreo intradía y día con más caídas.
- Pulso de 11 días (mapa de calor día × hora), promedio por día, patrón promedio por hora del día (0–23) y tabla de eventos de caída.
- Botón **"Generar insights"**: el agente explora los datos y propone 3 hallazgos con cifras y 2 acciones.

**Asistente**
- Responde en español preguntas como "¿Cuántas caídas hubo y cuándo?" o "¿Qué día tuvo la menor disponibilidad promedio?".
- Debajo de cada respuesta: insignias con las herramientas usadas (al hacer clic se ven los argumentos y el resultado crudo de pandas), indicador **✓ Cifras verificadas / ⚠ no verificadas / Sin cifras** y el modelo que respondió.
- Se mantiene en su función: ante saludos o preguntas ajenas a los datos, redirige a preguntas que sí puede responder.

## Hallazgos en detalle

| | |
|---|---|
| Registros | 67.141 (1 al 11 de feb 2026) |
| Tiendas visibles | promedio 3.208.766,74 · máximo 6.198.472 |
| Hora con más tiendas visibles | 17:00 (promedio 5.247.763,45) |
| Día con menor disponibilidad (días completos) | 2 de febrero (promedio 2.620.566,56) |
| Caídas intradía | **0** |
| Huecos de monitoreo intradía | **7** (el mayor, 59 min 40 s el 8 de feb a las 19:00) |

- **No hay caídas durante el día.** Todos los valores en 0 y las bajas de más del 50 % ocurren en el corte
  nocturno de datos: no hay mediciones entre las ~00:06 y las 06:11, y la primera lectura del arranque
  suele ser 0. Son 13 eventos (9 de cierre y 4 de arranque) y se muestran como contexto, no como incidentes.
- **Los huecos de monitoreo merecen revisión.** Durante el día faltan mediciones en 7 momentos. El más
  largo dura casi una hora (8 de feb, 19:00), en pleno horario de alta demanda.
- **El 11 de febrero es un día parcial** (datos solo hasta las 15:00): se marca en las gráficas y se excluye al comparar días.

## Decisiones

| Decisión | Por qué |
|---|---|
| **Caída = valor en 0 o baja > 50 % frente a la medición anterior**, comparando solo lecturas consecutivas (≤ 60 s) | Es la definición del SPEC. Comparar a través del hueco nocturno (6 h) produciría caídas falsas. |
| **Solo cuentan como caídas las intradía**; los eventos de cierre o arranque nocturno son contexto | Todos los ceros coinciden con el corte de datos, no con incidentes. Supuesto pendiente de validar con el equipo. |
| **Días parciales** (empiezan después de las 07:00 o terminan antes de las 23:00) se marcan y se excluyen de las comparaciones entre días | El 11 de feb, con datos hasta las 15:00, saldría falsamente como el peor día. |
| **Function calling manual + verificador de cifras** | El modelo elige la herramienta y pandas calcula. Un verificador comprueba que cada número de la respuesta aparezca en los resultados de las herramientas. |
| **Herramientas genéricas + `detect_drops`** (10 en total) | Las genéricas (agregar, agrupar, tasas, series, comparar…) cubren preguntas abiertas; `detect_drops` encapsula la definición de caída del caso. |
| **Filtros estructurados `{column, op, value}`**, sin `eval` ni código generado | Elimina la ejecución de código arbitrario desde el modelo. |
| **Reintentos (1 s, 2 s, 4 s) ante 503/429 y modelo de respaldo** | Gemini puede saturarse; la demo debe seguir funcionando. Si todo falla, el usuario ve un mensaje claro, no un error técnico. |
| **Seguridad básica** | Mensajes de máximo 500 caracteres; errores genéricos para el usuario (el detalle queda en los logs); el prompt trata los datos y los resultados de herramientas como datos, no como instrucciones; la API key solo vive en el backend. |
| FastAPI + pandas · React + Vite + Tailwind + Recharts · Gemini (`google-genai`) | Rápido de construir; pandas es ideal para series de tiempo. |

## Arquitectura

```
frontend (React)  ──/api──►  backend (FastAPI)
                               ├─ data_loader.py   CSV → DataFrame limpio (+ fecha, hora, tipo_dia)
                               ├─ analytics.py     cálculos pandas: dashboard Y herramientas
                               ├─ tools.py         declaraciones para Gemini + registro
                               └─ agent.py         bucle de function calling + verificador
                                                      └──► Gemini (principal → respaldo)
```

| Endpoint | Uso |
|---|---|
| `GET /api/health` | estado, filas y modelo |
| `GET /api/kpis`, `/api/charts`, `/api/preview`, `/api/schema` | datos del dashboard |
| `POST /api/chat` | `{message, history}` → `{answer, tool_calls, verification, model, fallback_used}` |
| `POST /api/insights` | 3 hallazgos + 2 acciones |
| `POST /api/reload` | recarga el CSV sin reiniciar |

## Cómo correrlo

Requisitos: Python 3.12, Node 20+ y una API key de Gemini.

```powershell
# 1. Backend  (http://localhost:8000, docs en /docs)
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env          # poner GEMINI_API_KEY
uvicorn app.main:app --reload

# 2. Frontend  (http://localhost:5173)
cd frontend
npm install
npm run dev
```

Variables en `backend/.env`:

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `GEMINI_API_KEY` | — | obligatoria |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | modelo principal |
| `GEMINI_FALLBACK_MODEL` | `gemini-3.5-flash` | respaldo si el principal sigue fallando (vacío = sin respaldo) |
| `CSV_PATH` | `data/disponibilidad_tiendas_limpio.csv` | ruta del CSV, relativa a `backend/` |
| `ALLOWED_ORIGINS` | — | orígenes extra para CORS, separados por coma (localhost:5173 siempre está permitido) |
| `MAX_AGENT_STEPS` | `6` | máximo de llamadas a herramientas por pregunta |

Al cambiar el `.env` hay que reiniciar uvicorn.

## Despliegue

- **Backend en Railway**: Root Directory = `backend`. El comando de inicio está en `backend/railway.json`
  (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`, healthcheck en `/api/health`).
  El CSV va en el repositorio, en `backend/data/`.
- **Frontend en Vercel**: Root Directory = `frontend`, preset Vite. `VITE_API_URL` apunta al backend;
  si está vacía (en local), se usa el proxy de Vite.

## Pruebas

```powershell
backend\.venv\Scripts\python scripts\smoke_test.py            # sin Gemini, ~5 s  → 27/27
backend\.venv\Scripts\python scripts\smoke_test.py --gemini   # + una pregunta real
backend\.venv\Scripts\python scripts\eval_chat.py             # con el backend corriendo → 5/5
```

- **`smoke_test.py`**: ejecuta todas las herramientas, los errores controlados, los endpoints y el verificador.
- **`eval_chat.py`**: hace 5 preguntas al chatbot. La respuesta correcta de cada una se calcula
  directamente con `analytics.py` (nunca con el agente) y se comprueba que aparezca en la respuesta.

## Limitaciones

- **El verificador valida cifras, no la interpretación.** Comprueba que cada número venga de una
  herramienta, pero el modelo puede razonar mal sobre números correctos; los insights automáticos deben
  revisarse antes de usarse para decidir.
- **Nivel gratuito de Gemini.** Puede haber latencia y saturación (errores 503/429). Se mitiga con
  reintentos (1 s, 2 s, 4 s) y un modelo de respaldo; si todo falla, el usuario ve un mensaje claro.
- **Datos agregados.** El CSV solo trae el total de tiendas visibles: no hay detalle por tienda, ciudad ni vertical.
- Falta validar con el equipo si los ceros del arranque (06:11) y los huecos intradía son incidentes reales
  o fallas del monitoreo.
