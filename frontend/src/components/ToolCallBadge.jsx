import { useState } from 'react'

// Fila de insignias (una por herramienta usada). Clic → despliega args + resultado crudo.
export default function ToolCallBadges({ calls }) {
  const [open, setOpen] = useState(null)
  if (!calls?.length) {
    return <p className="text-[11px] text-stone-400">Sin herramientas: esta respuesta no usa datos.</p>
  }
  return (
    <div>
      <div className="flex flex-wrap gap-1.5">
        {calls.map((c, i) => (
          <button
            key={i}
            onClick={() => setOpen(open === i ? null : i)}
            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] transition
              ${c.ok
                ? 'border-orange-200 bg-accent-soft text-accent-dark hover:border-accent'
                : 'border-red-200 bg-red-50 text-red-700 hover:border-red-400'}
              ${open === i ? 'ring-2 ring-orange-200' : ''}`}
            title={c.ok ? 'Ver argumentos y resultado' : 'La herramienta devolvió un error (el modelo reintentó)'}
          >
            <span aria-hidden>{c.ok ? '⚙' : '✕'}</span>
            {i + 1}. {c.name}
          </button>
        ))}
      </div>
      {open !== null && calls[open] && <ToolCallDetail call={calls[open]} />}
    </div>
  )
}

function ToolCallDetail({ call }) {
  return (
    <div className="mt-2 space-y-2 rounded-lg border border-stone-200 bg-stone-50 p-2 text-[11px]">
      <JsonBlock label="Argumentos" value={call.args} />
      <JsonBlock label={call.ok ? 'Resultado (pandas)' : 'Error'} value={call.result} />
    </div>
  )
}

function JsonBlock({ label, value }) {
  return (
    <div>
      <div className="mb-0.5 font-semibold text-stone-500">{label}</div>
      <pre className="max-h-56 overflow-auto rounded bg-white p-2 font-mono leading-snug text-stone-700">
        {JSON.stringify(value, null, 2)}
      </pre>
    </div>
  )
}
