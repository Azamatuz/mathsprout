// Tiny fetch wrapper for the Django API (same origin; session cookie + CSRF).

export class ApiError extends Error {
  constructor(message, status, fields = {}, code = null) {
    super(message)
    this.status = status
    this.fields = fields // per-field messages from the server, e.g. {email: "..."}
    this.code = code // e.g. "daily_limit", "plan_limit"
  }

  /** The parent area is locked: show the PIN screen. */
  get locked() {
    return this.status === 403 && this.message === 'parent_locked'
  }
}

function cookie(name) {
  const match = document.cookie.match(new RegExp('(^|; )' + name + '=([^;]*)'))
  return match ? decodeURIComponent(match[2]) : null
}

const TIMEOUT_MS = 30_000   // a sleeping free-tier server can take ~40 s on the very first request

async function request(method, url, body) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const csrf = cookie('csrftoken')
  if (csrf && method !== 'GET') headers['X-CSRFToken'] = csrf

  let response
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), url === '/auth/me' ? TIMEOUT_MS * 2 : TIMEOUT_MS)
  try {
    response = await fetch('/api' + url, {
      method,
      headers,
      credentials: 'same-origin',
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    })
  } catch {
    throw new ApiError('network', 0)
  } finally {
    clearTimeout(timer)
  }
  if (response.status === 204) return null
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new ApiError(data.error || data.detail || response.statusText, response.status, data.fields, data.code || null)
  }
  return data
}

const q = encodeURIComponent

export const api = {
  // catalog + worksheets
  skills: (grade, country) => request('GET', `/skills?grade=${q(grade)}&country=${q(country)}`),
  allGrades: (country) => request('GET', `/skills?country=${q(country)}`),
  createWorksheet: (body) => request('POST', '/worksheets', body),
  worksheet: (id) => request('GET', `/worksheets/${id}`),
  start: (id) => request('POST', `/worksheets/${id}/start`, {}),
  submit: (id, answers, pausedSeconds = 0) =>
    request('POST', `/worksheets/${id}/submit`, { answers, paused_seconds: pausedSeconds }),
  // Saved sheets know what was missed; visitors' demo sheets send the indices.
  retry: (id, missed) => request('POST', `/worksheets/${id}/retry`, missed ? { missed } : {}),
  print: (id, answerKey) => request('GET', `/worksheets/${id}/print${answerKey ? '?answer_key=1' : ''}`),

  // parent account
  me: () => request('GET', '/auth/me'),
  updateMe: (body) => request('PATCH', '/auth/me', body),
  deleteAccount: (password) => request('DELETE', '/auth/me', { password }),
  signup: (body) => request('POST', '/auth/signup', body),
  login: (email, password) => request('POST', '/auth/login', { email, password }),
  logout: () => request('POST', '/auth/logout', {}),
  passwordReset: (email) => request('POST', '/auth/password-reset', { email }),
  passwordResetConfirm: (uid, token, password) =>
    request('POST', '/auth/password-reset/confirm', { uid, token, password }),
  lock: () => request('POST', '/auth/lock', {}),
  setPin: (pin, password) => request('POST', '/auth/pin', { pin, password }),
  removePin: (password) => request('DELETE', '/auth/pin', { password }),
  verifyPin: (pin) => request('POST', '/auth/pin/verify', { pin }),

  // billing (Stripe-hosted pages; we only get back a URL to go to)
  // visitors may pass USD/CAD (the toggle); otherwise the server picks: the family's
  // currency when logged in, else the browser's language region (en-CA -> CAD)
  billingConfig: () => request('GET', '/billing/config'),
  bundles: () => request('GET', '/bundles'),
  bundle: (id, answerKey) => request('GET', `/bundles/${encodeURIComponent(id)}${answerKey ? '?answer_key=1' : ''}`),
  billingSummary: () => request('GET', '/billing/summary'),
  cancelSubscription: () => request('POST', '/billing/cancel'),
  resumeSubscription: () => request('POST', '/billing/resume'),
  checkout: (interval) => request('POST', '/billing/checkout', { interval }),
  portal: () => request('POST', '/billing/portal', {}),

  // children + stats
  children: () => request('GET', '/children'),
  addChild: (body) => request('POST', '/children', body),
  updateChild: (id, body) => request('PATCH', `/children/${id}`, body),
  deleteChild: (id) => request('DELETE', `/children/${id}`),
  stats: (id, range = '7d') => {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC'
    return request('GET', `/children/${id}/stats?range=${q(range)}&tz=${q(tz)}`)
  },
}
