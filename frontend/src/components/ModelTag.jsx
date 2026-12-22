// Modelo que respondió; en ámbar si fue el de respaldo.
export default function ModelTag({ model, fallback }) {
  if (!model) return null
  return (
    <span
      className={`font-mono text-[11px] ${fallback ? 'text-amber-700' : 'text-stone-400'}`}
      title={fallback ? 'El modelo principal estaba saturado; respondió el modelo de respaldo' : 'Modelo que respondió'}
    >
      {model}{fallback ? ' (respaldo)' : ''}
    </span>
  )
}
