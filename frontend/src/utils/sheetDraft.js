// Keeps typed answers (and the timer's pauses) in this browser tab, so reloading
// the page doesn't wipe a half-done worksheet. Cleared once the sheet is checked.

const key = (id) => `ms.draft.${id}`

function storage() {
  try {
    return globalThis.sessionStorage ?? null
  } catch {
    return null   // storage blocked (private mode, settings)
  }
}

export function saveDraft(id, draft) {
  try {
    storage()?.setItem(key(id), JSON.stringify(draft))
  } catch {
    /* full or blocked: the sheet still works, it just isn't kept */
  }
}

/** The saved draft for a sheet with `count` problems, or null if none fits. */
export function loadDraft(id, count) {
  try {
    const d = JSON.parse(storage()?.getItem(key(id)) ?? 'null')
    if (!d || !Array.isArray(d.answers) || d.answers.length !== count) return null
    const pausedMs = Number.isFinite(d.pausedMs) && d.pausedMs > 0 ? d.pausedMs : 0
    const pausedAt = Number.isFinite(d.pausedAt) && d.pausedAt > 0 ? d.pausedAt : null
    return { answers: d.answers.map((a) => (typeof a === 'string' ? a : '')), pausedMs, pausedAt }
  } catch {
    return null
  }
}

export function clearDraft(id) {
  try {
    storage()?.removeItem(key(id))
  } catch {
    /* nothing to do */
  }
}
