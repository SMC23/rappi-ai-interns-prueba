import { formatValue } from '../api'

const prettyDate = (v) =>
  v.replace(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}(?::\d{2})?)$/, '$1 $2').replace(/(\d{2}:\d{2}):00$/, '$1')

// Tabla con reglas finas, sin caja. Números y fechas con cifras tabulares para alinearse.
export default function DataTable({ columns, rows }) {
  if (!rows?.length) return <p className="text-sm text-ink-2">No hay filas para mostrar.</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-left text-[13px]">
        <thead>
          <tr className="border-b-2 border-ink">
            {columns.map((c) => (
              <th key={c} scope="col" className="whitespace-nowrap px-2 py-2 text-xs font-semibold text-ink first:pl-0">
                {c.replaceAll('_', ' ')}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-rule hover:bg-accent-soft/50">
              {columns.map((c) => {
                const v = r[c]
                const isNum = typeof v === 'number'
                const isDate = typeof v === 'string' && /^\d{4}-\d{2}-\d{2}/.test(v)
                return (
                  <td
                    key={c}
                    className={`whitespace-nowrap px-2 py-1.5 first:pl-0 ${isNum ? 'tabular text-right' : ''} ${isDate ? 'tabular' : ''}`}
                  >
                    {isNum ? formatValue(v) : typeof v === 'string' ? prettyDate(v).replaceAll('_', ' ') : (v ?? '—')}
                  </td>
                )
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
