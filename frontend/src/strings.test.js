import { describe, expect, it } from 'vitest'
import { sheetsPerDay, t, tl } from './strings.js'

describe('free-plan wording follows the server number', () => {
  it('says 1 worksheet or n worksheets', () => {
    expect(sheetsPerDay(1)).toBe('1 worksheet a day')
    expect(sheetsPerDay(2)).toBe('2 worksheets a day')
  })
  it('fills the pricing texts', () => {
    expect(t('landing.freeText', { daily: sheetsPerDay(1) })).toBe('1 child, 1 worksheet a day, 7 days of stats.')
    expect(tl('pricing.freeItems', { daily: sheetsPerDay(3) })[1]).toBe('3 worksheets a day')
  })
  it('keeps the no-AI and no-ads promise in plain words', () => {
    expect(t('trust.noAi')).toMatch(/^No AI\./)
    expect(t('trust.noAds')).toMatch(/^No ads\. No tracking\./)
  })
})

describe('bundle texts', () => {
  it('has a title and text for every bundle the server lists', () => {
    // keep in step with backend/practice/bundles.py BUNDLES
    for (const id of ['times-tables', 'fractions-decimals-percents', 'grade-7']) {
      expect(t(`bundles.items.${id}.title`)).not.toContain('bundles.items')
      expect(t(`bundles.items.${id}.text`)).not.toContain('bundles.items')
    }
  })
})
