import { useMemo, useState } from 'react'
import { formatValue } from '../api'

// Pulso de disponibilidad: una fila por día, una celda por hora (0–23).
// Usa la serie por hora que ya devuelve /api/charts (id "hourly"); solo se reorganiza aquí.
const RAMP = ['#e6e8fa', '#c3c6f2', '#9a9ee6', '#6f72d6', '#4338ca', '#2a2380']
const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic']
const HOURS = Array.from({ length: 24 }, (_, h) => h)

const dayLabel = (md) => `${Number(md.slice(3, 5))} ${MESES[Number(md.slice(0, 2)) - 1]}`

export default function PulseHeatmap({ series, partialDays = [] }) {
  const { days, grid, max } = useMemo(() => {
    const grid = {}
    let max = 0
    for (const { periodo, value } of series) {
      const [md, hh] = periodo.split(' ') // "02-03 17:00"
      grid[md] ??= {}
      grid[md][Number(hh.slice(0, 2))] = value
      if (value != null && value > max) max = value
    }
    return { days: Object.keys(grid).sort(), grid, max }
  }, [series])

  const [active, setActive] = useState(null) // {d, h}
  const partial = new Set(partialDays.map((d) => d.slice(5))) // "2026-02-11" -> "02-11"
  const color = (v) => RAMP[Math.min(RAMP.length - 1, Math.floor((v / max) * RAMP.length))]

  const describe = (d, h) => {
    const v = grid[d]?.[h]
    const when = `${dayLabel(d)}, ${String(h).padStart(2, '0')}:00`
    return v == null ? `${when}: sin datos` : `${when}: ${formatValue(v)} tiendas visibles en promedio`
  }

  function onKey(e) {
    const cur = active ?? { d: 0, h: 12 }
    const moves = { ArrowRight: [0, 1], ArrowLeft: [0, -1], ArrowDown: [1, 0], ArrowUp: [-1, 0] }
    if (!moves[e.key]) return
    e.preventDefault()
    const [dd, dh] = moves[e.key]
    setActive({ d: Math.max(0, Math.min(days.length - 1, cur.d + dd)), h: Math.max(0, Math.min(23, cur.h + dh)) })
  }

  const readout = active ? describe(days[active.d], active.h) : 'Pasa el cursor sobre una hora, o usa las flechas del teclado.'

  return (
    <div>
      <p className="mb-3 min-h-5 tabular text-[13px] text-ink-2" aria-live="polite">{readout}</p>
      <div
        role="grid"
        aria-label="Tiendas visibles promedio por día y hora"
        tabIndex={0}
        onKeyDown={onKey}
        onBlur={() => setActive(null)}
        className="overflow-x-auto pb-1"
      >
        <div className="grid min-w-[640px] grid-cols-[6.5rem_repeat(24,minmax(0,1fr))] gap-[2px]">
          {days.map((d, di) => (
            <div key={d} role="row" className="contents">
              <div role="rowheader" className="flex items-center gap-1.5 whitespace-nowrap pr-2 tabular text-xs text-ink-2">
                {dayLabel(d)}
                {partial.has(d) && <span className="text-[10px] text-warn">parcial</span>}
              </div>
              {HOURS.map((h) => {
                const v = grid[d]?.[h]
                const isActive = active && active.d === di && active.h === h
                return (
                  <div
                    key={h}
                    role="gridcell"
                    aria-label={describe(d, h)}
                    onMouseEnter={() => setActive({ d: di, h })}
                    className={`h-6 ${v == null ? 'no-data' : ''} ${isActive ? 'outline-2 outline-offset-1 outline-ink' : ''}`}
                    style={v == null ? undefined : { backgroundColor: color(v) }}
                  />
                )
              })}
            </div>
          ))}
          <div />
          {HOURS.map((h) => (
            <div key={h} className="pt-1 text-center tabular text-[10px] text-ink-2">
              {h % 3 === 0 ? String(h).padStart(2, '0') : ''}
            </div>
          ))}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-ink-2">
        <div className="flex items-center gap-2">
          <span>Pocas tiendas</span>
          <span className="flex">
            {RAMP.map((c) => <span key={c} className="h-3 w-6" style={{ backgroundColor: c }} />)}
          </span>
          <span>Muchas ({formatValue(max)})</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="no-data inline-block h-3 w-6" />
          <span>Sin datos: corte nocturno o día incompleto</span>
        </div>
      </div>
    </div>
  )
}
