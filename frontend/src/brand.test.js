// The app was renamed from MathSprout to Prairie Sums (another app already had the old
// name). These checks keep the old name and the old 🌱 logo from creeping back.
import { readdirSync, readFileSync, statSync } from 'node:fs'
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

  it('has no trace of the old name or logo in the app', () => {
    const sources = [...files('src'), 'index.html', 'public/logo.svg'].filter((f) => !f.endsWith('brand.test.js'))
    const bad = sources.filter((f) => /math\s*sprout|🌱/i.test(readFileSync(f, 'utf8')))
    expect(bad).toEqual([])
  })

  it('index.html uses the logo file for the favicon', () => {
    const html = readFileSync('index.html', 'utf8')
    expect(html).toContain('<title>Prairie Sums</title>')
    expect(html).toContain('href="/logo.svg"')
  })
})
