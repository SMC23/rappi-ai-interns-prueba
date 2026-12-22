import { useEffect, useState } from 'react'
import { api } from './api'
import ChartCard from './components/ChartCard'
import ChatPanel from './components/ChatPanel'
import DataTable from './components/DataTable'
import InsightsPanel from './components/InsightsPanel'
import KpiCard from './components/KpiCard'
import PulseHeatmap from './components/PulseHeatmap'

// Las cifras que cuentan la historia del caso van grandes; el resto, en pequeño.
const isHeadline = (k) => /ca[ií]das intrad|huecos/i.test(k.label)

export default function App() {
  const [data, setData] = useState({ loading: true, error: null })

  async function load() {
    setData({ loading: true, error: null })
    try {
      const [health, kpis, charts, preview] = await Promise.all([
        api.health(), api.kpis(), api.charts(), api.preview(8),
      ])
      setData({ loading: false, error: null, health, kpis, charts, preview })
    } catch (e) {
      setData({ loading: false, error: e.message })
    }
  }

  useEffect(() => { load() }, [])

  const charts = data.charts ?? []
  const hourly = charts.find((c) => c.id === 'hourly')
  const byDay = charts.find((c) => c.id === 'by_day')
  const partialDays = (byDay?.data ?? []).filter((r) => /parcial/.test(r.fecha)).map((r) => r.fecha.slice(0, 10))
  const restCharts = charts.filter((c) => c.id !== 'hourly' && c.type !== 'table')
  const tables = charts.filter((c) => c.type === 'table')
  const headline = (data.kpis ?? []).filter(isHeadline)
  const secondary = (data.kpis ?? []).filter((k) => !isHeadline(k))

  return (
    <div className="min-h-screen">
      <header className="border-b border-rule bg-paper px-5 pb-4 pt-6 md:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="display text-2xl font-bold leading-tight text-ink md:text-3xl">
              Monitor de disponibilidad de tiendas
            </h1>
            <p className="mt-1 text-sm text-ink-2">Visibilidad cada 10 s, del 1 al 11 feb 2026</p>
          </div>
          {data.health && (
            <dl className="flex min-w-0 flex-wrap gap-x-5 gap-y-1 tabular text-xs text-ink-2">
              <div>
                <dt className="sr-only">Lecturas</dt>
                <dd className="tabular">{data.health.rows.toLocaleString('es-CO')} lecturas</dd>
              </div>
              <div className="flex items-center gap-1.5">
                <span
                  className={`h-2 w-2 rounded-full ${data.health.gemini_configured ? 'bg-ok' : 'bg-bad'}`}
                  aria-hidden
                />
                <dt className="sr-only">Asistente</dt>
                <dd>{data.health.gemini_configured ? 'Asistente disponible' : 'Asistente sin configurar'}</dd>
              </div>
            </dl>
          )}
        </div>
      </header>

      <main className="grid grid-cols-[minmax(0,1fr)] gap-0 lg:grid-cols-[minmax(0,1fr)_400px]">
        <div className="min-w-0 px-5 py-6 md:px-8">
          {data.loading && <p className="text-sm text-ink-2 motion-safe:animate-pulse">Cargando la lectura del turno…</p>}

          {data.error && (
            <div role="alert" className="border-l-4 border-bad bg-surface p-4 text-sm">
              <p className="font-semibold text-bad">No pudimos cargar el monitor</p>
              <p className="mt-1 text-ink">{data.error}</p>
              <button
                onClick={load}
                className="mt-3 rounded-md border border-ink px-3 py-1 text-xs font-medium hover:bg-ink hover:text-surface"
              >
                Reintentar
              </button>
            </div>
          )}

          {data.kpis && (
            <div className="space-y-10">
              {/* Lectura del turno: cifras separadas por reglas, no tarjetas */}
              <section aria-label="Lectura del turno">
                <div className="grid grid-cols-2 divide-x divide-rule border-y border-rule sm:grid-cols-3 xl:grid-cols-6">
                  {headline.map((k) => <KpiCard key={k.label} {...k} size="lg" />)}
                  {secondary.map((k) => <KpiCard key={k.label} {...k} />)}
                </div>
              </section>

              {hourly && (
                <section aria-labelledby="pulso">
                  <h2 id="pulso" className="display text-xl font-semibold text-ink">Pulso de 11 días</h2>
                  <p className="mb-4 mt-1 max-w-2xl text-sm text-ink-2">
                    Cada fila es un día y cada celda una hora. Así se ve cuándo se prenden y se apagan las tiendas,
                    y dónde faltan datos.
                  </p>
                  <div className="bg-surface p-4 md:p-5">
                    <PulseHeatmap series={hourly.data} partialDays={partialDays} />
                  </div>
                </section>
              )}

              <div className="grid gap-x-10 gap-y-8 xl:grid-cols-2">
                {restCharts.map((c) => <ChartCard key={c.id} spec={c} />)}
              </div>

              <InsightsPanel />

              {tables.map((c) => <ChartCard key={c.id} spec={c} />)}

              <details className="group border-t border-rule pt-4">
                <summary className="cursor-pointer text-sm font-medium text-ink hover:text-accent">
                  Ver datos crudos (primeras 8 lecturas)
                </summary>
                <div className="mt-3">
                  <DataTable columns={data.preview.columns} rows={data.preview.rows} />
                </div>
              </details>
            </div>
          )}
        </div>

        <aside className="border-t border-rule bg-surface lg:sticky lg:top-0 lg:h-screen lg:border-l lg:border-t-0">
          <ChatPanel />
        </aside>
      </main>
    </div>
  )
}
