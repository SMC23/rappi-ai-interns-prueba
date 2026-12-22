import BarChartView from './BarChartView'
import LineChartView from './LineChartView'

// Envoltorio común: título + gráfico según spec.type ('bar' | 'line').
export default function ChartCard({ spec }) {
  const View = spec.type === 'line' ? LineChartView : BarChartView
  const empty = !spec.data?.length
  return (
    <section className="rounded-xl border border-stone-200 bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-stone-800">{spec.title}</h3>
      {empty ? (
        <p className="py-10 text-center text-sm text-stone-400">Sin datos para este gráfico</p>
      ) : (
        <View spec={spec} />
      )}
    </section>
  )
}
