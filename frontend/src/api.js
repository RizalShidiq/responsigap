const API_BASE = import.meta.env.VITE_API_BASE || ''

export function getToken() {
  return localStorage.getItem('responsigap_token')
}

export async function apiRequest(path, options = {}) {
  const token = getToken()
  const isFormData = options.body instanceof FormData

  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    body: isFormData
      ? options.body
      : options.body !== undefined
        ? JSON.stringify(options.body)
        : undefined,
  })

  if (response.status === 401 && !path.startsWith('/api/auth/login')) {
    localStorage.removeItem('responsigap_token')
    localStorage.removeItem('responsigap_user')
    if (window.location.pathname !== '/login') {
      window.location.href = '/login'
    }
    throw new Error('Sesi berakhir. Silakan login kembali.')
  }

  const text = await response.text()
  let data = {}
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = { detail: `Respons server tidak valid (HTTP ${response.status}).` }
    }
  }

  if (!response.ok) {
    throw new Error(data.detail || data.message || `HTTP ${response.status}`)
  }

  return data
}
