// Cliente de la API. Todos los errores salen como Error con un mensaje legible.

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(`/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new Error('No se pudo conectar con el backend. ¿Está corriendo en http://localhost:8000?')
  }
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`
    try {
      const body = await res.json()
      if (body?.detail) detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch { /* respuesta sin JSON */ }
    if (res.status === 503) detail = `Servicio de IA no disponible: ${detail}`
    if (res.status === 502) detail = `Falló la llamada a Gemini: ${detail}`
    if (res.status === 500 && detail.includes('500')) detail = 'Error interno del backend (revisa la consola de uvicorn).'
    throw new Error(detail)
  }
  return res.json()
}

export const api = {
  health: () => request('/health'),
  kpis: () => request('/kpis'),
  charts: () => request('/charts'),
  preview: (n = 8) => request(`/preview?n=${n}`),
  chat: (message, history) =>
    request('/chat', { method: 'POST', body: JSON.stringify({ message, history }) }),
  insights: () => request('/insights', { method: 'POST' }),
}

// Formato de números para la interfaz (es-CO: 1.234.567,8)
const nf = new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 })
const compact = new Intl.NumberFormat('es-CO', { notation: 'compact', maximumFractionDigits: 1 })

export function formatValue(value, format = 'number') {
  if (value === null || value === undefined) return '—'
  if (typeof value !== 'number') return String(value)
  if (format === 'percent') return `${nf.format(value)}%`
  if (format === 'currency') return `$${Math.abs(value) >= 1e6 ? compact.format(value) : nf.format(value)}`
  return Math.abs(value) >= 1e6 ? compact.format(value) : nf.format(value)
}

export const formatAxis = (v) => (typeof v === 'number' ? compact.format(v) : v)
