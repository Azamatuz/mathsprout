// The app was called MathSprout, then Sumflower, and is now Prairie Sums (other apps
// already use both old names). These checks keep the old names, the old 🌱 logo and the
// old wheat-stalk logo from creeping back.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { BRAND, t } from './strings.js'

function files(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    return statSync(path).isDirectory() ? files(path) : [path]
  })
}

describe('brand', () => {
  it('is Prairie Sums, from one constant', () => {
    expect(BRAND).toBe('Prairie Sums')
    expect(t('app.name')).toBe(BRAND)
  })

  it('has no trace of the old names or logos in the app', () => {
    const sources = [...files('src'), ...files('public'), 'index.html'].filter((f) => !f.endsWith('brand.test.js'))
    const bad = sources.filter((f) => /math\s*sprout|sum\s*flower|\bwheat|🌱|🌾/i.test(readFileSync(f, 'utf8')))
    expect(bad).toEqual([])
  })

  it('uses the logo file for the favicon', () => {
    const html = readFileSync('index.html', 'utf8')
    expect(html).toContain('<title>Prairie Sums</title>')
    expect(html).toContain('<link rel="icon" type="image/svg+xml" href="/favicon.svg" />')
    expect(html).toContain('src="/logo.svg"')
    for (const f of ['public/logo.svg', 'public/favicon.svg']) {
      expect(existsSync(f), f).toBe(true)
      expect(readFileSync(f, 'utf8')).toContain('aria-label="Prairie Sums"')
    }
  })
})
