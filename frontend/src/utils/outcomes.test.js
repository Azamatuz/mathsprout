import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { anyStrand, outcomeFor, PROVINCES } from './outcomes.js'

const circles = { id: 'g7.circles', outcomes: { SK: { code: 'SS7.1', strand: 'Shape and Space', outcome: 'Circles' } } }
const muldiv = { id: 'g7.int.muldiv', outcomes: {} }

describe('outcome tag', () => {
  it('is hidden when no province is set', () => {
    expect(outcomeFor(circles, 'CA', '')).toBeNull()
  })
  it('is hidden for a province we have not checked', () => {
    for (const p of PROVINCES.filter((x) => x !== 'SK')) expect(outcomeFor(circles, 'CA', p)).toBeNull()
  })
  it('is shown for Saskatchewan', () => {
    expect(outcomeFor(circles, 'CA', 'SK')).toEqual(circles.outcomes.SK)
  })
  it('is hidden outside Canada, and for skills without a code', () => {
    expect(outcomeFor(circles, 'US', 'SK')).toBeNull()
    expect(outcomeFor(muldiv, 'CA', 'SK')).toBeNull()
  })
  it('gives the strand for the printed line whatever the province', () => {
    expect(anyStrand(circles)).toBe('Shape and Space')
    expect(anyStrand(muldiv)).toBe('')
  })
  it('is what the skill cards use', () => {
    const src = readFileSync('src/views/SkillPickerView.vue', 'utf8')
    expect(src).toContain('outcomeFor(skill, prefs.current, prefs.province)')
    expect(src).not.toMatch(/skill\.sk\b/)
  })
})
