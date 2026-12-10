import { describe, expect, it } from 'vitest'
import { guessCountry } from './prefs.js'

describe('guessCountry (before the server answers)', () => {
  it('is Canada first: only a US browser region starts on the United States', () => {
    expect(guessCountry('en-US')).toBe('US')
    expect(guessCountry('en-CA')).toBe('CA')
    expect(guessCountry('fr-CA')).toBe('CA')
    expect(guessCountry('en-GB')).toBe('CA')
    expect(guessCountry('en')).toBe('CA')
    expect(guessCountry('')).toBe('CA')   // no language reported
  })
})
