import { describe, expect, it } from 'vitest'
import { isDemoId, missedIndices } from './demo.js'

describe('demo helpers', () => {
  it('tells saved ids from demo tokens', () => {
    expect(isDemoId('1c063228-d17f-46f7-905a-df6388dd2557')).toBe(false)
    expect(isDemoId('.eJxVjEEKwjAQRf8y64Lt:1vqZ7')).toBe(true)
  })
  it('lists missed problems', () => {
    expect(missedIndices([{ index: 0, correct: true }, { index: 1, correct: false }, { index: 2, correct: null }]))
      .toEqual([1, 2])
    expect(missedIndices(undefined)).toEqual([])
  })
})
