import { formatValue } from '../api'

// Una cifra de la lectura del turno. size="lg" para las que cuentan la historia.
export default function KpiCard({ label, value, format, note, size = 'sm' }) {
  const exact = typeof value === 'number' ? value.toLocaleString('es-CO') : undefined
  const big = size === 'lg'
  return (
    <div className="px-5 py-4">
      {/* altura fija: todos los números comparten línea base y las etiquetas empiezan a la misma altura */}
      <div className="flex h-12 items-end">
        <div
          className={`display tabular font-semibold leading-none text-ink ${big ? 'text-5xl' : format === 'text' ? 'text-lg' : 'text-3xl'}`}
          title={exact}
        >
          {formatValue(value, format)}
        </div>
      </div>
      <div className={`mt-2 leading-snug text-ink ${big ? 'text-sm font-medium' : 'text-xs'}`}>{label}</div>
      {note && <div className="mt-0.5 text-xs leading-snug text-ink-2">{note}</div>}
    </div>
  )
}
