// The app was called MathSprout, then briefly Prairie Sums, and is now Sumflower (other
// apps already had the first name). These checks keep the old names, the old 🌱 logo
// and the old wheat-stalk logo from creeping back.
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
  it('is Sumflower, from one constant', () => {
    expect(BRAND).toBe('Sumflower')
    expect(t('app.name')).toBe(BRAND)
  })

  it('has no trace of the old names or logos in the app', () => {
    const sources = [...files('src'), ...files('public'), 'index.html'].filter((f) => !f.endsWith('brand.test.js'))
    const bad = sources.filter((f) => /math\s*sprout|prairie\s*sums|\bwheat|🌱/i.test(readFileSync(f, 'utf8')))
    expect(bad).toEqual([])
  })

  it('uses the logo file for the favicon', () => {
    const html = readFileSync('index.html', 'utf8')
    expect(html).toContain('<title>Sumflower</title>')
    expect(html).toContain('<link rel="icon" type="image/svg+xml" href="/favicon.svg" />')
    expect(html).toContain('src="/logo.svg"')
    for (const f of ['public/logo.svg', 'public/favicon.svg']) {
      expect(existsSync(f), f).toBe(true)
      expect(readFileSync(f, 'utf8')).toContain('aria-label="Sumflower"')
    }
  })
})
