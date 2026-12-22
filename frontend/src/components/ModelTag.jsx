// Modelo que respondió; en ámbar si fue el de respaldo.
export default function ModelTag({ model, fallback }) {
  if (!model) return null
  return (
    <span
      className={`tabular text-[11px] ${fallback ? 'text-warn' : 'text-ink-2'}`}
      title={fallback ? 'El modelo principal estaba saturado; respondió el de respaldo' : 'Modelo que respondió'}
    >
      {fallback ? `respondió el respaldo, ${model}` : model}
    </span>
  )
}
