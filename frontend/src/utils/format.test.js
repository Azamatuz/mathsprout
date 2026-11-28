import { describe, expect, it } from 'vitest'
import {
  chunk, formatDuration, inputModeFor, joinTime, moneyFromTyping, splitTime, starsFor, tokenize,
} from './format.js'
import { t } from '../strings.js'

describe('formatDuration', () => {
  it.each([
    [0, '0:00'], [5, '0:05'], [65, '1:05'], [600, '10:00'], [3725, '1:02:05'], [null, '0:00'], [-3, '0:00'],
  ])('%s -> %s', (s, out) => expect(formatDuration(s)).toBe(out))
})

describe('starsFor', () => {
  it.each([
    [12, 12, 3], [11, 12, 2], [10, 12, 2], [9, 12, 1], [6, 12, 1], [5, 12, 0], [0, 12, 0], [0, 0, 0],
  ])('%s/%s -> %s stars', (c, total, stars) => expect(starsFor(c, total)).toBe(stars))
})

describe('tokenize', () => {
  it('finds fractions', () => {
    expect(tokenize('3/8 ○ 5/8')).toEqual([
      { type: 'frac', num: '3', den: '8' },
      { type: 'text', value: ' ○ ' },
      { type: 'frac', num: '5', den: '8' },
    ])
  })
  it('finds exponents', () => {
    expect(tokenize('2^5 = ?')).toEqual([
      { type: 'text', value: '2' }, { type: 'sup', value: '5' }, { type: 'text', value: ' = ?' },
    ])
    expect(tokenize('4.5 × 10^−3')).toEqual([{ type: 'text', value: '4.5 × 10' }, { type: 'sup', value: '−3' }])
    expect(tokenize('2^?')[1]).toEqual({ type: 'sup', value: '?' })
  })
  it('does not treat decimals or spaced division as fractions', () => {
    expect(tokenize('0.45 ○ 0.5')).toEqual([{ type: 'text', value: '0.45 ○ 0.5' }])
    expect(tokenize('x ÷ 4 = 5')).toEqual([{ type: 'text', value: 'x ÷ 4 = 5' }])
  })
  it('leaves plain text alone', () => {
    expect(tokenize('47 + 38 = ?')).toEqual([{ type: 'text', value: '47 + 38 = ?' }])
  })
})

describe('time helpers', () => {
  it('joins and splits', () => {
    expect(joinTime('3', '5')).toBe('3:05')
    expect(joinTime('3', '25')).toBe('3:25')
    expect(joinTime('', '')).toBe('')
    expect(splitTime('3:25')).toEqual(['3', '25'])
    expect(splitTime('')).toEqual(['', ''])
  })
})

describe('moneyFromTyping', () => {
  it.each([
    ['', ''], ['8', '0.08'], ['85', '0.85'], ['125', '1.25'], ['1250', '12.50'],
    ['0.085', '0.85'],   // typed 5 after 0.08
    ['0.8', '0.08'],     // backspace on 0.85
    ['0.0', ''],         // backspace on 0.08
    ['0.00', ''], ['$1.25', '1.25'], ['abc', ''], ['12345678', '1234.56'],
  ])('%s -> %s', (raw, out) => expect(moneyFromTyping(raw)).toBe(out))
})

describe('misc', () => {
  it('picks mobile keyboards', () => {
    expect(inputModeFor('int')).toBe('numeric')
    expect(inputModeFor('money')).toBe('decimal')
    expect(inputModeFor('fraction')).toBe('text')
  })
  it('chunks into rows of five', () => {
    expect(chunk(12)).toEqual([5, 5, 2])
    expect(chunk(5)).toEqual([5])
    expect(chunk(0)).toEqual([])
  })
  it('translates with placeholders', () => {
    expect(t('results.score', { correct: 10, total: 12 })).toBe('10 out of 12 correct')
    expect(t('missing.key')).toBe('missing.key')
  })
})
