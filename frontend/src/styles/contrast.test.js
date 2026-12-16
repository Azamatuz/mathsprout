// The palette's text pairs must pass WCAG AA (4.5:1 for normal text). The colours are
// read from the :root tokens in base.css, so changing a token re-runs this check.
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

const css = readFileSync('src/styles/base.css', 'utf8')
const root = css.slice(css.indexOf(':root'), css.indexOf('}', css.indexOf(':root')))
const tokens = Object.fromEntries([...root.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})/g)].map((m) => [m[1], m[2]]))
const color = (name) => (name === 'white' ? '#FFFFFF' : tokens[name])

function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
  })
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

export function contrast(a, b) {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi + 0.05) / (lo + 0.05)
}

// [text, background]
const PAIRS = [
  ['ink', 'paper'], ['ink', 'white'], ['ink-soft', 'paper'], ['seed', 'paper'], ['seed', 'white'],
  ['sky', 'paper'], ['wrong', 'paper'], ['right', 'paper'],
  ['white', 'leaf'], ['white', 'sky'], ['white', 'wrong'], ['white', 'seed'],
  ['ink', 'sun'], ['ink', 'sun-deep'],
]

describe('palette contrast (WCAG AA)', () => {
  it('has the Sumflower tokens', () => {
    expect(tokens).toMatchObject({
      sun: '#FFC727', 'sun-deep': '#F2A900', seed: '#5A3A1E', leaf: '#2E7D4F', right: '#2E7D4F',
      sky: '#2F6FC4', wrong: '#B4432A', paper: '#FFF8E7', ink: '#1F2430',
    })
  })

  it.each(PAIRS)('%s on %s reaches 4.5:1', (fg, bg) => {
    expect(color(fg), fg).toBeTruthy()
    expect(color(bg), bg).toBeTruthy()
    expect(contrast(color(fg), color(bg))).toBeGreaterThanOrEqual(4.5)
  })

  it('white text on sunflower yellow would fail (so we never use it)', () => {
    expect(contrast('#FFFFFF', color('sun'))).toBeLessThan(4.5)
  })
})
