import { useEffect, useState } from 'react'
import { api } from './api'
import ChartCard from './components/ChartCard'
import ChatPanel from './components/ChatPanel'
import DataTable from './components/DataTable'
import InsightsPanel from './components/InsightsPanel'
import KpiCard from './components/KpiCard'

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

  return (
    <div className="flex min-h-screen flex-col">
      <header className="flex items-center justify-between border-b border-stone-200 bg-white px-6 py-3">
        <div className="flex items-center gap-2">
          <span className="h-6 w-6 rounded-md bg-accent" aria-hidden />
          <h1 className="text-base font-semibold">Análisis de datos · Dashboard + Chat</h1>
        </div>
        {data.health && (
          <div className="tabular flex items-center gap-3 text-xs text-stone-500">
            <span>{data.health.source} · {data.health.rows.toLocaleString('es-CO')} filas</span>
            <span className={`rounded-full px-2 py-0.5 ${data.health.gemini_configured ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-700'}`}>
              {data.health.gemini_configured ? data.health.model : 'Sin GEMINI_API_KEY'}
            </span>
          </div>
        )}
      </header>

      <main className="grid flex-1 gap-4 p-4 lg:grid-cols-[minmax(0,1fr)_420px]">
        {/* Dashboard */}
        <div className="min-w-0 space-y-4">
          {data.loading && <p className="animate-pulse text-sm text-stone-500">Cargando dashboard…</p>}

          {data.error && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
              <p className="font-medium">No se pudo cargar el dashboard</p>
              <p className="mt-1">{data.error}</p>
              <button onClick={load} className="mt-2 rounded-md bg-white px-3 py-1 text-xs font-medium ring-1 ring-red-200 hover:bg-red-100">
                Reintentar
              </button>
            </div>
          )}

          {data.kpis && (
            <>
              <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
                {data.kpis.map((k) => <KpiCard key={k.label} {...k} />)}
              </div>

              <InsightsPanel />

              <div className="grid gap-4 xl:grid-cols-2">
                {data.charts.map((c) => <ChartCard key={c.id} spec={c} />)}
              </div>

              <section>
                <h2 className="mb-2 text-sm font-semibold text-stone-800">Vista previa de los datos</h2>
                <DataTable columns={data.preview.columns} rows={data.preview.rows} />
              </section>
            </>
          )}
        </div>

        {/* Chat */}
        <aside className="lg:sticky lg:top-4 lg:h-[calc(100vh-5.5rem)]">
          <ChatPanel />
        </aside>
      </main>
    </div>
  )
}
