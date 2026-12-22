// Cliente de la API. Todos los errores salen como Error con un mensaje legible.

// Producción (Vercel): VITE_API_URL = URL del backend en Railway, ej. https://mi-api.up.railway.app
// Local: vacía -> rutas relativas /api, que el proxy de Vite redirige a 127.0.0.1:8000
const API_BASE = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(`${API_BASE}/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new Error('No se pudo conectar con el backend. Intenta de nuevo en unos segundos.')
  }
  if (!res.ok) {
    let detail = 'Ocurrió un error inesperado. Intenta de nuevo.'
    try {
      const body = await res.json()
      // solo se muestra texto pensado para el usuario; nunca estructuras internas
      if (typeof body?.detail === 'string') detail = body.detail
    } catch { /* respuesta sin JSON */ }
    // el backend ya manda mensajes pensados para el usuario (sin detalles internos)
    const err = new Error(detail)
    err.status = res.status
    throw err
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
