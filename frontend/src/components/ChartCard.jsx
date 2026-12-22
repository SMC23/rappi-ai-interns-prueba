import BarChartView from './BarChartView'
import DataTable from './DataTable'
import LineChartView from './LineChartView'

// Envoltorio común: título + vista según spec.type ('bar' | 'line' | 'table').
// spec.wide = ocupa las dos columnas del grid.
export default function ChartCard({ spec }) {
  const empty = !spec.data?.length
  let body
  if (empty) {
    body = <p className="py-10 text-center text-sm text-stone-400">Sin datos para este gráfico</p>
  } else if (spec.type === 'table') {
    body = (
      <div className="max-h-80 overflow-y-auto">
        <DataTable columns={spec.columns ?? Object.keys(spec.data[0])} rows={spec.data} />
      </div>
    )
  } else {
    const View = spec.type === 'line' ? LineChartView : BarChartView
    body = <View spec={spec} />
  }
  return (
    <section className={`rounded-xl border border-stone-200 bg-white p-4 ${spec.wide ? 'xl:col-span-2' : ''}`}>
      <h3 className="mb-3 text-sm font-semibold text-stone-800">{spec.title}</h3>
      {body}
    </section>
  )
}
