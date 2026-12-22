import { useState } from 'react'

// Sellos de herramientas usadas en una respuesta. Clic: argumentos y resultado crudo de pandas.
export default function ToolCallBadges({ calls }) {
  const [open, setOpen] = useState(null)
  if (!calls?.length) return null
  return (
    <div>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="text-xs text-ink-2">Calculado con</span>
        {calls.map((c, i) => (
          <button
            key={i}
            onClick={() => setOpen(open === i ? null : i)}
            aria-expanded={open === i}
            className={`rounded-sm border px-1.5 py-0.5 tabular text-[11px] ${
              c.ok
                ? 'border-accent/40 text-accent-dark hover:bg-accent-soft'
                : 'border-bad/40 text-bad hover:bg-red-50'
            } ${open === i ? 'bg-accent-soft' : ''}`}
            title={c.ok ? 'Ver argumentos y resultado' : 'Esta llamada falló y el asistente la corrigió'}
          >
            {c.name}{c.ok ? '' : ' (falló)'}
          </button>
        ))}
      </div>
      {open !== null && calls[open] && (
        <div className="mt-2 space-y-2 border-l-2 border-rule pl-3 text-[11px]">
          <JsonBlock label="Lo que pidió el asistente" value={calls[open].args} />
          <JsonBlock label={calls[open].ok ? 'Lo que calculó pandas' : 'Error devuelto'} value={calls[open].result} />
        </div>
      )}
    </div>
  )
}

function JsonBlock({ label, value }) {
  return (
    <div>
      <div className="mb-0.5 font-medium text-ink-2">{label}</div>
      <pre className="max-h-56 overflow-auto bg-paper p-2 tabular leading-snug text-ink">
        {JSON.stringify(value, null, 2)}
      </pre>
    </div>
  )
}
