import { describe, expect, it } from 'vitest'
import { money, priceTexts } from './pricing.js'

const USD = {
  currency: 'USD',
  prices: { month_cents: 399, year_cents: 2999, year_per_month_cents: 250, save_percent: 37 },
  founding: null,
}
const CAD = {
  currency: 'CAD',
  prices: { month_cents: 499, year_cents: 3999, year_per_month_cents: 333, save_percent: 33 },
  founding: { spots_left: 42, year_cents: 2999 },
}

describe('money', () => {
  it('shows the currency so Canadians and Americans can tell them apart', () => {
    expect(money(399, 'USD')).toBe('US$3.99')
    expect(money(3999, 'CAD')).toBe('CA$39.99')
    expect(money(250, 'USD')).toBe('US$2.50')
  })
})

describe('priceTexts', () => {
  it('builds the USD texts', () => {
    expect(priceTexts(USD)).toEqual({
      month: 'US$3.99/month',
      year: 'US$29.99/year',
      yearPerMonth: 'US$2.50/mo billed yearly',
      save: 'Save 37%',
      founding: null,
    })
  })

  it('builds the CAD texts with the founding offer', () => {
    const p = priceTexts(CAD)
    expect([p.month, p.year, p.yearPerMonth, p.save]).toEqual([
      'CA$4.99/month', 'CA$39.99/year', 'CA$3.33/mo billed yearly', 'Save 33%',
    ])
    expect(p.founding).toEqual({ year: 'CA$29.99/year', spotsLeft: 42 })
  })

  it('returns null before the config has loaded', () => {
    expect(priceTexts({})).toBeNull()
  })
})
