const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '')

let accessToken = null

export function setAccessToken(token) {
  accessToken = token
}

export async function apiRequest(path, { method = 'GET', body, auth = true, ...options } = {}) {
  const headers = new Headers(options.headers || {})
  if (body !== undefined) headers.set('Content-Type', 'application/json')
  if (auth && accessToken) headers.set('Authorization', `Bearer ${accessToken}`)

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new Error('Unable to reach MediSlot. Check the API connection and try again.')
  }

  if (response.status === 401 && accessToken) {
    window.dispatchEvent(new Event('medislot:unauthorized'))
  }
  if (response.status === 204) return null

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail
    const message = Array.isArray(detail)
      ? detail.map((error) => error.msg).join(' ')
      : typeof detail === 'string' ? detail : `Request failed (${response.status}).`
    throw new Error(message)
  }
  return data
}
