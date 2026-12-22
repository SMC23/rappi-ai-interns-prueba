import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import ModelTag from './ModelTag'
import ToolCallBadges from './ToolCallBadge'
import VerificationBadge from './VerificationBadge'

//cambiar por 3 preguntas del caso real.
const MAX_CHARS = 500 // igual que MAX_MESSAGE_CHARS del backend

const SUGGESTIONS = [
  '¿Cuántas caídas hubo y cuándo?',
  '¿A qué hora hay más tiendas visibles?',
  '¿Qué día tuvo la menor disponibilidad promedio?',
]

export default function ChatPanel() {
  const [messages, setMessages] = useState([]) // {role, content, tool_calls?, verification?, error?}
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [messages, loading])

  async function send(text) {
    const question = text.trim()
    if (!question || question.length > MAX_CHARS || loading) return
    // Historial para Gemini: solo intercambios completos. Se excluyen los errores Y la
    // pregunta que los provocó (si no, quedarían dos turnos de usuario seguidos).
    const history = messages
      .filter((m) => !m.error && !m.failed)
      .slice(-10)
      .map(({ role, content }) => ({ role, content }))
    const id = Date.now()
    setMessages((m) => [...m, { id, role: 'user', content: question }])
    setInput('')
    setLoading(true)
    try {
      const res = await api.chat(question, history)
      setMessages((m) => [...m, {
        role: 'assistant', content: res.answer, tool_calls: res.tool_calls, verification: res.verification,
        model: res.model, fallback_used: res.fallback_used,
      }])
    } catch (e) {
      setMessages((m) => [
        ...m.map((x) => (x.id === id ? { ...x, failed: true } : x)),
        { role: 'assistant', content: e.message, error: true, retry: question },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex h-full flex-col rounded-xl border border-stone-200 bg-white">
      <header className="flex items-center justify-between border-b border-stone-100 px-4 py-3">
        <div>
          <h2 className="text-sm font-semibold">Pregúntale a los datos</h2>
          <p className="text-xs text-stone-500">Gemini elige la herramienta · pandas calcula</p>
        </div>
        {messages.length > 0 && (
          <button onClick={() => setMessages([])} className="text-xs text-stone-400 hover:text-stone-700">
            Limpiar
          </button>
        )}
      </header>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {messages.length === 0 && (
          <div className="space-y-2">
            <p className="text-xs text-stone-500">Prueba con:</p>
            {SUGGESTIONS.map((s) => (
              <button
                key={s}
                onClick={() => send(s)}
                className="block w-full rounded-lg border border-stone-200 px-3 py-2 text-left text-sm text-stone-700 hover:border-accent hover:bg-accent-soft"
              >
                {s}
              </button>
            ))}
          </div>
        )}

        {messages.map((m, i) => <Message key={i} msg={m} onRetry={loading ? null : send} />)}

        {loading && (
          <div className="flex items-center gap-2 text-sm text-stone-500">
            <span className="h-2 w-2 animate-ping rounded-full bg-accent" />
            Consultando herramientas…
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => { e.preventDefault(); send(input) }}
        className="flex gap-2 border-t border-stone-100 p-3"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Escribe una pregunta sobre los datos…"
          maxLength={MAX_CHARS}
          className="flex-1 rounded-lg border border-stone-200 px-3 py-2 text-sm outline-none focus:border-accent focus:ring-2 focus:ring-orange-100"
          disabled={loading}
        />
        {input.length > MAX_CHARS * 0.8 && (
          <span className="tabular self-center text-[11px] text-stone-400">{input.length}/{MAX_CHARS}</span>
        )}
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="rounded-lg bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-dark disabled:opacity-50"
        >
          Enviar
        </button>
      </form>
    </div>
  )
}

function Message({ msg, onRetry }) {
  if (msg.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className={`max-w-[85%] rounded-2xl rounded-br-sm px-3 py-2 text-sm text-white ${msg.failed ? 'bg-stone-400' : 'bg-stone-900'}`}>
          {msg.content}
        </div>
      </div>
    )
  }
  if (msg.error) {
    return (
      <div className="flex items-start justify-between gap-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
        <span>{msg.content}</span>
        {msg.retry && onRetry && (
          <button
            onClick={() => onRetry(msg.retry)}
            className="shrink-0 rounded-md bg-white px-2 py-0.5 text-xs font-medium ring-1 ring-red-200 hover:bg-red-100"
          >
            Reintentar
          </button>
        )}
      </div>
    )
  }
  return (
    <div className="space-y-2">
      <div className="max-w-[95%] rounded-2xl rounded-bl-sm bg-stone-100 px-3 py-2 text-sm text-stone-800">
        <SimpleMarkdown text={msg.content} />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <VerificationBadge verification={msg.verification} />
        <ModelTag model={msg.model} fallback={msg.fallback_used} />
      </div>
      <ToolCallBadges calls={msg.tool_calls} />
    </div>
  )
}

// Markdown mínimo: párrafos, viñetas (- / * / 1.) y **negritas**. Suficiente para respuestas cortas.
function SimpleMarkdown({ text }) {
  const blocks = []
  let list = null
  for (const raw of text.split('\n')) {
    const line = raw.trim()
    const item = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)/)
    if (item) {
      if (!list) blocks.push((list = { type: 'list', items: [] }))
      list.items.push(item[1])
    } else {
      list = null
      if (line) blocks.push({ type: 'p', text: line.replace(/^#+\s*/, '') })
    }
  }
  return (
    <div className="space-y-1.5">
      {blocks.map((b, i) =>
        b.type === 'list' ? (
          <ul key={i} className="list-disc space-y-0.5 pl-5">
            {b.items.map((t, j) => <li key={j}><Inline text={t} /></li>)}
          </ul>
        ) : (
          <p key={i}><Inline text={b.text} /></p>
        ),
      )}
    </div>
  )
}

function Inline({ text }) {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith('**') && part.endsWith('**')
      ? <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>
      : <span key={i}>{part}</span>,
  )
}
