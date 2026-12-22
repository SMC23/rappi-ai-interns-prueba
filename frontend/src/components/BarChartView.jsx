import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatAxis, formatValue } from '../api'

const ACCENT = '#ea580c'
const INK_2 = '#666666'

// Barras horizontales: las etiquetas de categoría se leen completas.
export default function BarChartView({ spec }) {
  const s = spec.series[0]
  const height = Math.max(160, spec.data.length * 30 + 40)
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={spec.data} layout="vertical" margin={{ top: 0, right: 16, bottom: 0, left: 0 }} barCategoryGap={2}>
        <CartesianGrid horizontal={false} stroke="#e7e7e7" />
        <XAxis type="number" tickFormatter={formatAxis} tick={{ fill: INK_2, fontSize: 11 }} axisLine={{ stroke: '#c2c2c2' }} tickLine={false} />
        <YAxis
          type="category" dataKey={spec.x_key} width={110}
          tick={{ fill: INK_2, fontSize: 12 }} axisLine={false} tickLine={false}
        />
        <Tooltip
          cursor={{ fill: '#fff1e8' }}
          formatter={(v, _n, item) => [
            formatValue(v) + (item.payload.share_pct != null ? ` (${formatValue(item.payload.share_pct, 'percent')})` : ''),
            s.label,
          ]}
          contentStyle={{ borderRadius: 8, borderColor: '#e7e5e4', fontSize: 12 }}
        />
        <Bar isAnimationActive={false} dataKey={s.key} name={s.label} fill={ACCENT} radius={[0, 4, 4, 0]} maxBarSize={22} />
      </BarChart>
    </ResponsiveContainer>
  )
}
