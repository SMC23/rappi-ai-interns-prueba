import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import ModelTag from './ModelTag'
import ToolCallBadges from './ToolCallBadge'
import VerificationBadge from './VerificationBadge'

// Preguntas sugeridas del caso (SPEC.md §4).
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
    setMessages((m) => [...m, { id, role: 'user', content: question, at: new Date() }])
    setInput('')
    setLoading(true)
    try {
      const res = await api.chat(question, history)
      setMessages((m) => [...m, {
        role: 'assistant', content: res.answer, tool_calls: res.tool_calls, verification: res.verification,
        model: res.model, fallback_used: res.fallback_used, at: new Date(),
      }])
    } catch (e) {
      setMessages((m) => [
        ...m.map((x) => (x.id === id ? { ...x, failed: true } : x)),
        { role: 'assistant', content: e.message, error: true, retry: question, at: new Date() },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex h-full flex-col">
      <header className="flex items-start justify-between gap-3 border-b border-rule px-5 pb-4 pt-6">
        <div>
          <h2 className="display text-xl font-semibold text-ink">Bitácora de preguntas</h2>
          <p className="mt-1 text-xs text-ink-2">Gemini elige qué calcular y pandas hace la cuenta. Ninguna cifra sale del modelo.</p>
        </div>
        {messages.length > 0 && (
          <button onClick={() => setMessages([])} className="shrink-0 text-xs text-ink-2 underline-offset-2 hover:text-ink hover:underline">
            Empezar de nuevo
          </button>
        )}
      </header>

      <div className="flex-1 overflow-y-auto px-5 py-4" aria-live="polite">
        {messages.length === 0 && (
          <div>
            <p className="mb-2 text-sm text-ink-2">Prueba preguntando:</p>
            <ul className="divide-y divide-rule border-y border-rule">
              {SUGGESTIONS.map((s) => (
                <li key={s}>
                  <button
                    onClick={() => send(s)}
                    className="block w-full py-2.5 text-left text-sm text-ink hover:text-accent"
                  >
                    {s}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}

        <ol className="space-y-5">
          {messages.map((m, i) => <Entry key={i} msg={m} onRetry={loading ? null : send} />)}
        </ol>

        {loading && (
          <p className="mt-5 tabular text-xs text-ink-2 motion-safe:animate-pulse">Consultando las herramientas…</p>
        )}
        <div ref={bottomRef} />
      </div>

      <form
        onSubmit={(e) => { e.preventDefault(); send(input) }}
        className="border-t border-rule p-4"
      >
        <label htmlFor="pregunta" className="sr-only">Tu pregunta sobre los datos</label>
        <div className="flex gap-2">
          <input
            id="pregunta"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Escribe tu pregunta sobre los datos"
            maxLength={MAX_CHARS}
            className="min-w-0 flex-1 rounded-md border border-ink-2/40 bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-2 focus:border-accent focus:outline-none focus:ring-2 focus:ring-accent/30"
            disabled={loading}
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-white hover:bg-accent-dark disabled:opacity-40"
          >
            Enviar
          </button>
        </div>
        {input.length > MAX_CHARS * 0.8 && (
          <p className="tabular mt-1 text-right tabular text-[11px] text-ink-2">{input.length}/{MAX_CHARS}</p>
        )}
      </form>
    </div>
  )
}

const hhmm = (d) => (d ? d.toLocaleTimeString('es-CO', { hour: '2-digit', minute: '2-digit', hour12: false }) : '')

// Entrada de bitácora: hora, autor y contenido. Las respuestas firman con herramientas y verificación.
function Entry({ msg, onRetry }) {
  const who = msg.role === 'user' ? 'Tú' : 'Monitor'
  const stamp = (
    <div className="mb-1 flex items-baseline gap-2 tabular text-[11px] text-ink-2">
      <time>{hhmm(msg.at)}</time>
      <span className={msg.role === 'user' ? '' : 'font-medium text-accent-dark'}>{who}</span>
    </div>
  )
  if (msg.role === 'user') {
    return (
      <li>
        {stamp}
        <p className={`text-sm font-medium ${msg.failed ? 'text-ink-2 line-through decoration-ink-2/40' : 'text-ink'}`}>{msg.content}</p>
      </li>
    )
  }
  if (msg.error) {
    return (
      <li role="alert">
        {stamp}
        <div className="border-l-2 border-bad pl-3 text-sm text-ink">
          <p>{msg.content}</p>
          {msg.retry && onRetry && (
            <button
              onClick={() => onRetry(msg.retry)}
              className="mt-2 rounded-md border border-ink px-2.5 py-0.5 text-xs font-medium hover:bg-ink hover:text-surface"
            >
              Reintentar
            </button>
          )}
        </div>
      </li>
    )
  }
  return (
    <li>
      {stamp}
      <div className="border-l-2 border-accent pl-3">
        <div className="text-sm leading-relaxed text-ink"><SimpleMarkdown text={msg.content} /></div>
        <div className="mt-3 space-y-1.5 border-t border-dashed border-rule pt-2">
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <VerificationBadge verification={msg.verification} />
            <ModelTag model={msg.model} fallback={msg.fallback_used} />
          </div>
          <ToolCallBadges calls={msg.tool_calls} />
        </div>
      </div>
    </li>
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
