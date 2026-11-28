// Visitors' sample worksheets are not stored on the server: their id is a
// signed token, and the checked results live only in this browser tab.

const PREFIX = 'ms.demo:'

/** Saved worksheet ids are UUIDs; anything else is a demo token. */
export function isDemoId(id) {
  return !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(String(id))
}

export function saveDemoResults(id, data) {
  try {
    sessionStorage.setItem(PREFIX + id, JSON.stringify(data))
  } catch {
    /* storage full or blocked: the results page will say the sheet is gone */
  }
}

export function loadDemoResults(id) {
  try {
    const raw = sessionStorage.getItem(PREFIX + id)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

/** Indices of the problems that were not answered correctly. */
export function missedIndices(results) {
  return (results || []).filter((r) => !r.correct).map((r) => r.index)
}
