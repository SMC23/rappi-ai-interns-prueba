import { formatValue } from '../api'

export default function DataTable({ columns, rows }) {
  if (!rows?.length) return <p className="text-sm text-stone-400">Sin filas</p>
  return (
    <div className="overflow-x-auto rounded-xl border border-stone-200 bg-white">
      <table className="w-full text-left text-xs">
        <thead className="bg-stone-50 text-stone-500">
          <tr>
            {columns.map((c) => (
              <th key={c} className="whitespace-nowrap px-3 py-2 font-medium">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-stone-100">
              {columns.map((c) => {
                const v = r[c]
                const isNum = typeof v === 'number'
                return (
                  <td key={c} className={`whitespace-nowrap px-3 py-1.5 ${isNum ? 'tabular text-right' : ''}`}>
                    {isNum ? formatValue(v) : typeof v === 'string' ? v.replace(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}(?::\d{2})?)$/, '$1 $2').replace(/(\d{2}:\d{2}):00$/, '$1') : (v ?? '—')}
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
