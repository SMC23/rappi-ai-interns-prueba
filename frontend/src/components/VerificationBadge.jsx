// Firma de la entrada: resultado de verify_numbers() del backend.
export default function VerificationBadge({ verification }) {
  if (!verification) return null
  if (!verification.numbers_checked) {
    return <span className="text-xs text-ink-2">Sin cifras</span>
  }
  if (verification.verified) {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-ok">
        <span aria-hidden>✓</span> Cifras verificadas
      </span>
    )
  }
  return (
    <span className="inline-flex flex-wrap items-center gap-1 text-xs font-medium text-warn">
      <span aria-hidden>⚠</span> Cifras no verificadas:
      <span className="tabular">{verification.unverified_numbers.join(', ')}</span>
    </span>
  )
}
