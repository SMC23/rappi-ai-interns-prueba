// Muestra el resultado de verify_numbers() del backend: toda cifra debe venir de una herramienta.
export default function VerificationBadge({ verification }) {
  if (!verification) return null
  if (!verification.numbers_checked) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-stone-100 px-2 py-0.5 text-[11px] font-medium text-stone-500">
        Sin cifras
      </span>
    )
  }
  if (verification.verified) {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-green-50 px-2 py-0.5 text-[11px] font-medium text-green-800">
        <span aria-hidden>✓</span> Cifras verificadas
      </span>
    )
  }
  return (
    <span
      className="inline-flex flex-wrap items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-800"
      title="Estas cifras no aparecen en ningún resultado de herramienta"
    >
      <span aria-hidden>⚠</span> Cifras no verificadas:
      <span className="font-mono">{verification.unverified_numbers.join(', ')}</span>
    </span>
  )
}
