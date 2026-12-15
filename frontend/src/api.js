const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

async function request(path, options = {}) {
  let res
  try {
    res = await fetch(`${BASE}/api${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw { message: 'Cannot reach the server. Please try again.', errors: {} }
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw { message: data.detail || 'Something went wrong.', errors: data.errors || {} }
  return data
}

export const getOptions = () => request('/options')
export const getPatients = (filters) => {
  const q = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => v && q.set(k, v))
  return request(`/patients?${q}`)
}
export const createPatient = (p) => request('/patients', { method: 'POST', body: JSON.stringify(p) })
export const updatePatient = (id, p) => request(`/patients/${id}`, { method: 'PUT', body: JSON.stringify(p) })
export const dischargePatient = (id) => request(`/patients/${id}/discharge`, { method: 'PATCH' })
export const deletePatient = (id) => request(`/patients/${id}`, { method: 'DELETE' })
