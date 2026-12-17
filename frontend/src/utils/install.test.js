import { existsSync, readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { t } from '../strings.js'
import { platform, runningInstalled } from './install.js'

const UA = {
  ipad: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15',
  iphone: 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1',
  ipadChrome: 'Mozilla/5.0 (iPad; CPU OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/131.0 Mobile/15E148 Safari/604.1',
  macSafari: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15',
  winChrome: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
  winEdge: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0',
  firefox: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0',
}

describe('install steps by device', () => {
  it('knows an iPad even though it says "Macintosh"', () => {
    expect(platform({ userAgent: UA.ipad, maxTouchPoints: 5 })).toBe('ios')
    expect(platform({ userAgent: UA.macSafari, maxTouchPoints: 0 })).toBe('mac-safari')
  })
  it('tells the other browsers apart', () => {
    expect(platform({ userAgent: UA.iphone, maxTouchPoints: 5 })).toBe('ios')
    expect(platform({ userAgent: UA.ipadChrome, maxTouchPoints: 5 })).toBe('ios-other')
    expect(platform({ userAgent: UA.winChrome })).toBe('chrome')
    expect(platform({ userAgent: UA.winEdge })).toBe('edge')
    expect(platform({ userAgent: UA.firefox })).toBe('firefox')
    expect(platform({ userAgent: '' })).toBe('other')
  })
  it('has steps for every case', () => {
    for (const p of ['ios', 'ios-other', 'mac-safari', 'chrome', 'edge', 'firefox', 'other']) {
      expect(t(`install.steps.${p}`)).not.toContain('install.steps')
    }
  })
  it('knows when it was opened from the shortcut', () => {
    expect(runningInstalled({ matchMedia: () => ({ matches: true }), navigator: {} })).toBe(true)
    expect(runningInstalled({ matchMedia: () => ({ matches: false }), navigator: { standalone: true } })).toBe(true)
    expect(runningInstalled({ matchMedia: () => ({ matches: false }), navigator: {} })).toBe(false)
  })
})

describe('app manifest', () => {
  const manifest = JSON.parse(readFileSync('public/manifest.webmanifest', 'utf8'))
  it('opens Sumflower in its own window from the home page', () => {
    expect(manifest).toMatchObject({ name: 'Sumflower', short_name: 'Sumflower', start_url: '/', display: 'standalone' })
  })
  it('has every icon it lists, plus the iPad icon, and index.html links them', () => {
    for (const icon of manifest.icons) expect(existsSync(`public${icon.src}`), icon.src).toBe(true)
    expect(manifest.icons.some((i) => i.sizes === '512x512' && i.purpose === 'maskable')).toBe(true)
    expect(existsSync('public/apple-touch-icon.png')).toBe(true)
    const html = readFileSync('index.html', 'utf8')
    expect(html).toContain('<link rel="manifest" href="/manifest.webmanifest" />')
    expect(html).toContain('<link rel="apple-touch-icon" href="/apple-touch-icon.png" />')
  })
})
