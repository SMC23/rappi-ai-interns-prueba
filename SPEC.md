# SPEC – Monitor de disponibilidad de tiendas

## 1. Problema de negocio
En Rappi, que una tienda esté visible (online) impacta directamente la experiencia del usuario y las ventas. Hoy los datos de disponibilidad están en 201 archivos CSV difíciles de leer (formato ancho, una columna cada 10 segundos). El equipo necesita entender de un vistazo cómo se comporta la disponibilidad, detectar caídas y poder hacer preguntas sobre los datos sin saber programar.

## 2. Usuario
Equipo de operaciones / monitoreo de Rappi: necesita saber si la disponibilidad es normal, cuándo hubo caídas y cuánto duraron.

## 3. Datos
- Fuente: 201 CSV con la métrica `synthetic_monitoring_visible_stores` (tiendas visibles), un valor cada 10 segundos.
- Transformación: se unieron y se pasaron de formato ancho a largo → `backend/data/disponibilidad_tiendas_limpio.csv`.
- Columnas: `timestamp` (fecha y hora, Colombia), `visible_stores` (número de tiendas visibles).
- Rango: 1 al 11 de febrero de 2026 · 67.141 registros · sin duplicados.
- Observaciones: patrón diario marcado (sube en el día, baja en la madrugada) y varios momentos en 0 → posibles caídas.

## 4. Preguntas que debe responder
1. ¿Cuántas tiendas visibles hay en promedio, como máximo y como mínimo?
2. ¿Cuántas caídas hubo, cuándo y cuánto duraron?
3. ¿Qué día tuvo la menor (y la mayor) disponibilidad promedio?
4. ¿A qué hora del día hay más y menos tiendas visibles?
5. ¿Cómo evolucionó la disponibilidad a lo largo de los días?

## 5. Definiciones (supuestos)
- **Caída:** periodo en que `visible_stores` = 0, o baja más de un 50 % frente a la medición anterior. Duración = desde el inicio de la caída hasta que se recupera.
- Supuesto: los valores en 0 representan incidentes reales y no fallas del sistema de monitoreo (habría que validarlo con el equipo).
- **Hallazgo al explorar los datos:** no hay mediciones entre ~00:06 y 06:11 cada noche (hueco de ~6 h). Todos los 0 y todas las bajas > 50 % ocurren justo antes del corte nocturno o en la primera lectura del arranque (06:11:20); **ninguna ocurre durante el día**.
- **Implementación (`detect_drops`):** se aplica la regla tal cual, pero solo entre lecturas consecutivas (≤ 60 s); tras un hueco no hay "medición anterior". Cada evento se clasifica por contexto: `cierre_nocturno`, `arranque` o `intradia`. Además se reportan los **huecos sin datos durante el día** (> 60 s y ≤ 3 h).
- **Decisión 1 – qué cuenta como caída:** solo los eventos **intradía** (hoy: **0**). Los ceros y bajas del corte nocturno (13 eventos: 9 de cierre y 4 de arranque) son **contexto** y se muestran en la tabla, no como caídas. Al lado se muestra el KPI **"Huecos de monitoreo intradía"**: **7**, el mayor de 59 min el 8 de feb a las 19:00.
- **Decisión 2 – días parciales:** un día es parcial si empieza después de las 07:00 o termina antes de las 23:00 (columna `tipo_dia`). El **11 de feb es parcial** (datos solo hasta las 15:00): se marca como "(parcial)" en las gráficas y **se excluye** al comparar días (por ejemplo, "día con menor disponibilidad"). El chatbot lo aclara cuando aplica.

## 6. Dashboard
- **KPIs:** tiendas visibles promedio, máximo, mínimo, número de caídas, día con más caídas.
- **Gráficas:**
  - Serie de tiempo de tiendas visibles (por hora) con las caídas marcadas.
  - Promedio por día.
  - Patrón promedio por hora del día (0–23).
  - Tabla de caídas detectadas (inicio, fin, duración).
- **Filtros:** rango de fechas.

## 7. Asistente (chatbot)
- Responde en español preguntas sobre los datos del dashboard.
- Usa herramientas (function calling): las genéricas + `detect_drops` para caídas.
- Reglas: nunca calcula ni inventa cifras; todo número sale de una herramienta y pasa por el verificador; si no hay dato, lo dice.

## 8. Stack y decisiones
| Decisión | Por qué |
|---|---|
| FastAPI + pandas | Rápido de construir; pandas es ideal para series de tiempo |
| React + Vite + Recharts | Lo domino y permite gráficas claras |
| Gemini con function calling + verificador | El modelo decide qué calcular, pandas calcula → sin cifras inventadas |
| Reintentos + modelo de respaldo | Gemini puede saturarse (503); la app debe seguir funcionando |
| Railway (backend) + Vercel (frontend) | Despliegue gratuito y rápido; la API key queda solo en el backend |

## 9. Criterios de aceptación
- [ ] El dashboard muestra KPIs, gráficas y tabla de caídas con los datos reales.
- [ ] El chatbot responde correctamente 5 preguntas de evaluación (scripts/eval_chat.py).
- [ ] El chatbot dice "no tengo esa información" cuando corresponde.
- [ ] La web está desplegada y accesible por enlace.
- [ ] README con instrucciones y decisiones.

## 10. Fuera de alcance (por tiempo)
Login, alertas en tiempo real, datos por tienda individual (el CSV trae solo el total).