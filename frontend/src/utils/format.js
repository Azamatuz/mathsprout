// Small pure helpers (unit-tested in format.test.js).

/** 65 -> "1:05", 3725 -> "1:02:05" */
export function formatDuration(totalSeconds) {
  const s = Math.max(0, Math.floor(totalSeconds || 0))
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = String(s % 60).padStart(2, '0')
  return h > 0 ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`
}

/** 0-3 stars: all right = 3, at least 80% = 2, at least half = 1. */
export function starsFor(correct, total) {
  if (!total) return 0
  const ratio = correct / total
  if (ratio === 1) return 3
  if (ratio >= 0.8) return 2
  if (ratio >= 0.5) return 1
  return 0
}

/**
 * Split prompt text into text, fraction and superscript tokens:
 * "3/8 ○ 5/8" -> [frac, text, frac];  "2^5 = ?" -> [text "2", sup "5", text " = ?"].
 * Exponents may be negative ("10^−3") or a blank ("2^?").
 */
export function tokenize(text) {
  const tokens = []
  const re = /(\d+)\/(\d+)|\^([−-]?\d+|\?)/g
  let last = 0
  let m
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) tokens.push({ type: 'text', value: text.slice(last, m.index) })
    if (m[3] !== undefined) tokens.push({ type: 'sup', value: m[3] })
    else tokens.push({ type: 'frac', num: m[1], den: m[2] })
    last = re.lastIndex
  }
  if (last < text.length) tokens.push({ type: 'text', value: text.slice(last) })
  return tokens
}

/** Mobile keyboard hint per answer type. */
export function inputModeFor(answerType) {
  if (answerType === 'int') return 'numeric'
  if (answerType === 'decimal' || answerType === 'money') return 'decimal'
  return 'text' // negatives, fractions, "12 R 3" need more than digits
}

/**
 * Cash-register money entry: digits fill in from the right.
 * "8" -> "0.08", "85" -> "0.85", "125" -> "1.25". Whatever is in the box
 * (e.g. "0.085" after typing 5 into "0.08") is reduced to its digits first.
 * Max 6 digits ($9999.99). Empty -> "" (counts as skipped).
 */
export function moneyFromTyping(raw) {
  const digits = String(raw ?? '').replace(/\D/g, '').replace(/^0+/, '').slice(0, 6)
  if (!digits) return ''
  const padded = digits.padStart(3, '0')
  return `${padded.slice(0, -2)}.${padded.slice(-2)}`
}

/** Hour/minute boxes -> "3:25" (blank if both empty). */
export function joinTime(hour, minute) {
  const h = String(hour ?? '').trim()
  const m = String(minute ?? '').trim()
  if (!h && !m) return ''
  return `${h}:${m.padStart(2, '0')}`
}

/** "3:25" -> ["3", "25"] */
export function splitTime(value) {
  const [h = '', m = ''] = String(value || '').split(':')
  return [h, m]
}

/** Group n items into rows of `size` (ten-frame style counting). */
export function chunk(n, size = 5) {
  const rows = []
  for (let i = 0; i < n; i += size) rows.push(Math.min(size, n - i))
  return rows
}
