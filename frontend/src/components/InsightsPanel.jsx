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
    <section aria-labelledby="hallazgos" className="border-t border-rule pt-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="hallazgos" className="display text-xl font-semibold text-ink">Hallazgos del agente</h2>
          <p className="mt-1 text-sm text-ink-2">El asistente recorre los datos y te deja 3 hallazgos con cifras y 2 acciones.</p>
        </div>
        <button
          onClick={generate}
          disabled={loading}
          className="shrink-0 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-dark disabled:opacity-50"
        >
          {loading ? 'Analizando…' : data ? 'Generar de nuevo' : 'Generar insights'}
        </button>
      </div>

      {loading && <p className="mt-4 tabular text-xs text-ink-2 motion-safe:animate-pulse">Explorando los datos, puede tardar de 10 a 30 s…</p>}
      {error && <p role="alert" className="mt-4 border-l-2 border-bad pl-3 text-sm text-ink">{error}</p>}

      {data && (
        <div className="mt-5 space-y-5">
          {data.raw ? (
            <div className="border-l-2 border-warn pl-3 text-sm text-ink">
              <p className="mb-1 font-medium">El asistente no devolvió el formato esperado. Esto fue lo que respondió:</p>
              <p className="whitespace-pre-wrap">{data.raw}</p>
            </div>
          ) : (
            <div className="grid gap-8 md:grid-cols-[3fr_2fr]">
              <InsightList title="Lo que encontró" items={data.findings} />
              <InsightList title="Qué haría" items={data.actions} />
            </div>
          )}
          <div className="space-y-1.5 border-t border-dashed border-rule pt-2">
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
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

function InsightList({ title, items }) {
  return (
    <div>
      <h3 className="mb-3 text-[15px] font-semibold text-ink">{title}</h3>
      <ol className="space-y-3">
        {items.map((it, i) => (
          <li key={i} className="grid grid-cols-[2rem_1fr] text-sm">
            <span className="tabular text-xs leading-6 text-accent-dark">{String(i + 1).padStart(2, '0')}</span>
            <div>
              <div className="font-medium text-ink">{it.title}</div>
              <div className="mt-0.5 leading-relaxed text-ink-2">{it.detail}</div>
            </div>
          </li>
        ))}
      </ol>
    </div>
  )
}
