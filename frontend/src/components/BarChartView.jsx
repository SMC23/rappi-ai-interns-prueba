import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatAxis, formatValue } from '../api'

const ACCENT = '#4338ca'
const INK_2 = '#566074'

// Barras horizontales: las etiquetas de categoría se leen completas.
export default function BarChartView({ spec }) {
  const s = spec.series[0]
  const height = Math.max(160, spec.data.length * 30 + 40)
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={spec.data} layout="vertical" margin={{ top: 0, right: 16, bottom: 0, left: 0 }} barCategoryGap={2}>
        <CartesianGrid horizontal={false} stroke="#d3d9e1" />
        <XAxis type="number" tickFormatter={formatAxis} tick={{ fill: INK_2, fontSize: 11 }} axisLine={{ stroke: '#a9b1bd' }} tickLine={false} />
        <YAxis
          type="category" dataKey={spec.x_key} width={110}
          tick={{ fill: INK_2, fontSize: 12 }} axisLine={false} tickLine={false}
        />
        <Tooltip
          cursor={{ fill: '#e6e8fa' }}
          formatter={(v, _n, item) => [
            formatValue(v) + (item.payload.share_pct != null ? ` (${formatValue(item.payload.share_pct, 'percent')})` : ''),
            s.label,
          ]}
          contentStyle={{ borderRadius: 4, borderColor: '#d3d9e1', fontSize: 12, fontFamily: 'Rubik, sans-serif', fontVariantNumeric: 'tabular-nums' }}
        />
        <Bar isAnimationActive={false} dataKey={s.key} name={s.label} fill={ACCENT} radius={[0, 4, 4, 0]} maxBarSize={22} />
      </BarChart>
    </ResponsiveContainer>
  )
}
