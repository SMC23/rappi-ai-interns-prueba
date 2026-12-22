import { formatValue } from '../api'

export default function KpiCard({ label, value, format, note }) {
  const exact = typeof value === 'number' ? value.toLocaleString('es-CO') : undefined
  return (
    <div className="rounded-xl border border-stone-200 bg-white px-4 py-3">
      <div className="line-clamp-2 text-xs font-medium leading-tight text-stone-500" title={label}>{label}</div>
      <div
        className={`tabular mt-1 font-semibold text-stone-900 ${format === 'text' ? 'text-sm' : 'text-2xl'}`}
        title={exact}
      >
        {formatValue(value, format)}
      </div>
      {note && <div className="mt-0.5 text-[11px] leading-tight text-stone-400">{note}</div>}
    </div>
  )
}
