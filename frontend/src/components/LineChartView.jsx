import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatAxis, formatValue } from '../api'

const ACCENT = '#ea580c'
const INK_2 = '#666666'

export default function LineChartView({ spec }) {
  const s = spec.series[0]
  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={spec.data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} stroke="#e7e7e7" />
        <XAxis
          dataKey={spec.x_key} tick={{ fill: INK_2, fontSize: 11 }} minTickGap={24}
          axisLine={{ stroke: '#c2c2c2' }} tickLine={false}
        />
        <YAxis tickFormatter={formatAxis} tick={{ fill: INK_2, fontSize: 11 }} axisLine={false} tickLine={false} width={48} />
        <Tooltip
          cursor={{ stroke: '#c2c2c2', strokeDasharray: '3 3' }}
          formatter={(v) => [formatValue(v), s.label]}
          contentStyle={{ borderRadius: 8, borderColor: '#e7e5e4', fontSize: 12 }}
        />
        <Line
          type="monotone" isAnimationActive={false} dataKey={s.key} name={s.label} stroke={ACCENT} strokeWidth={2}
          dot={false} activeDot={{ r: 4, stroke: '#fff', strokeWidth: 2 }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
