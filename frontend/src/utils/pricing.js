// Turns the numbers from GET /api/billing/config into price texts.
// The server owns the amounts (cents) and the maths; the words live in strings.js.
import { t } from '../strings.js'

/** 399, 'USD' -> "US$3.99" */
export function money(cents, currency) {
  return t(`money.${currency}`, { amount: (cents / 100).toFixed(2) })
}

/** Everything the pricing page and the plan card show about Premium. */
export function priceTexts(config) {
  const { currency, prices, founding } = config
  if (!currency || !prices) return null
  return {
    month: t('price.perMonth', { price: money(prices.month_cents, currency) }),
    year: t('price.perYear', { price: money(prices.year_cents, currency) }),
    yearPerMonth: t('price.billedYearly', { price: money(prices.year_per_month_cents, currency) }),
    save: t('price.save', { n: prices.save_percent }),
    founding: founding
      ? {
          year: t('price.perYear', { price: money(founding.year_cents, currency) }),
          spotsLeft: founding.spots_left,
        }
      : null,
  }
}
