import BarChartView from './BarChartView'
import DataTable from './DataTable'
import LineChartView from './LineChartView'

// Sección de gráfico o tabla, sin caja: título + vista según spec.type ('bar' | 'line' | 'table').
export default function ChartCard({ spec }) {
  const title = spec.title.replaceAll(' · ', ', ')
  const empty = !spec.data?.length
  let body
  if (empty) {
    body = <p className="py-8 text-sm text-ink-2">No hay datos para mostrar aquí.</p>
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
    <section className="min-w-0">
      <h2 className={`mb-3 font-semibold text-ink ${spec.type === 'table' ? 'display text-xl' : 'text-[15px]'}`}>{title}</h2>
      {body}
    </section>
  )
}
