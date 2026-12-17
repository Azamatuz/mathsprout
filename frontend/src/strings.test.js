import { describe, expect, it } from 'vitest'
import { sheetsPerDay, t, tl } from './strings.js'

describe('free-plan wording follows the server number', () => {
  it('says 1 worksheet or n worksheets', () => {
    expect(sheetsPerDay(1)).toBe('1 worksheet a day')
    expect(sheetsPerDay(2)).toBe('2 worksheets a day')
    expect(sheetsPerDay(null)).toBe('Unlimited worksheets')      // FREE_WORKSHEETS_PER_DAY=0
    expect(sheetsPerDay(undefined)).toBe('1 worksheet a day')     // before the config loads
  })
  it('fills the pricing texts', () => {
    expect(t('landing.freeText', { daily: sheetsPerDay(1) })).toBe('1 child, 1 worksheet a day, 7 days of stats.')
    expect(tl('pricing.freeItems', { daily: sheetsPerDay(3) })[1]).toBe('3 worksheets a day')
  })
  it('keeps the no-AI and no-ads promise in plain words', () => {
    expect(t('trust.noAi')).toMatch(/^No AI\./)
    expect(t('trust.noAds')).toMatch(/^No ads\. No tracking\./)
    expect(t('footer.tagline')).toMatch(/^No AI\. No ads\. No tracking\./)
  })
})

describe('bundle texts', () => {
  it('has a title and text for every bundle the server lists', () => {
    // keep in step with backend/practice/bundles.py BUNDLES
    for (const id of ['times-tables', 'fractions-decimals-percents', 'sk-grade-7']) {
      expect(t(`bundles.items.${id}.title`)).not.toContain('bundles.items')
      expect(t(`bundles.items.${id}.text`)).not.toContain('bundles.items')
    }
  })
})

describe('province outcome labels', () => {
  it('names the province, code and strand, and never claims endorsement', () => {
    expect(t('outcome.tag', { prov: 'SK', code: 'N7.6' })).toBe('SK N7.6')
    expect(t('outcome.sheetLine', { grade: '7', strand: 'Shape and Space' })).toBe('Grade 7 · Shape and Space')
    expect(t('outcome.sheetCode', { provName: t('province.names.SK'), code: 'SS7.1' })).toBe(' · Saskatchewan SS7.1')
    expect(t('bundles.outcomeNote')).toContain('Not an official')
    expect(t('trust.human')).not.toMatch(/approved|endorsed|official|saskatchewan|aligned/i)
  })
  it('has a name for every province and territory', () => {
    for (const p of ['AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON', 'PE', 'QC', 'SK', 'YT']) {
      expect(t(`province.names.${p}`)).not.toContain('province.names')
    }
  })
  it('describes only the sheets that are in the Grade 7 pack', () => {
    expect(t('bundles.items.sk-grade-7.title')).toBe('Grade 7 Pack')
    expect(t('bundles.items.sk-grade-7.text')).not.toMatch(/equation/i)
  })
})
