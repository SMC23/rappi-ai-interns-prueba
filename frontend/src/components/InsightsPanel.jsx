import { useState } from 'react'
import { api } from '../api'
import ModelTag from './ModelTag'
import ToolCallBadges from './ToolCallBadge'
import VerificationBadge from './VerificationBadge'

export default function InsightsPanel() {
  const [state, setState] = useState({ loading: false, error: null, data: null })

  async function generate() {
    setState({ loading: true, error: null, data: null })
    try {
      setState({ loading: false, error: null, data: await api.insights() })
    } catch (e) {
      setState({ loading: false, error: e.message, data: null })
    }
  }

  const { loading, error, data } = state
  return (
    <section className="rounded-xl border border-stone-200 bg-white p-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-stone-800">Insights automáticos</h2>
          <p className="text-xs text-stone-500">3 hallazgos con cifras y 2 acciones, calculados por herramientas.</p>
        </div>
        <button
          onClick={generate}
          disabled={loading}
          className="shrink-0 rounded-lg bg-accent px-3 py-2 text-sm font-medium text-white hover:bg-accent-dark disabled:opacity-60"
        >
          {loading ? 'Analizando…' : data ? 'Regenerar' : 'Generar insights'}
        </button>
      </div>

      {loading && <p className="mt-4 animate-pulse text-sm text-stone-500">El agente está explorando los datos (puede tardar 10-30 s)…</p>}
      {error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}

      {data && (
        <div className="mt-4 space-y-4">
          {data.raw ? (
            <div className="rounded-lg bg-amber-50 p-3 text-sm text-amber-900">
              <p className="mb-1 font-medium">El modelo no devolvió el formato esperado. Respuesta cruda:</p>
              <p className="whitespace-pre-wrap">{data.raw}</p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              <InsightList title="Hallazgos" items={data.findings} marker="number" />
              <InsightList title="Acciones recomendadas" items={data.actions} marker="arrow" />
            </div>
          )}
          <div className="space-y-2 border-t border-stone-100 pt-3">
            <div className="flex flex-wrap items-center gap-2">
              <VerificationBadge verification={data.verification} />
              <ModelTag model={data.model} fallback={data.fallback_used} />
            </div>
            <ToolCallBadges calls={data.tool_calls} />
          </div>
        </div>
      )}
    </section>
  )
}

function InsightList({ title, items, marker }) {
  return (
    <div>
      <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">{title}</h3>
      <ol className="space-y-2">
        {items.map((it, i) => (
          <li key={i} className="flex gap-2 text-sm">
            <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent-soft text-[11px] font-semibold text-accent-dark">
              {marker === 'number' ? i + 1 : '→'}
            </span>
            <div>
              <div className="font-medium text-stone-900">{it.title}</div>
              <div className="text-stone-600">{it.detail}</div>
            </div>
          </li>
        ))}
      </ol>
    </div>
  )
}
