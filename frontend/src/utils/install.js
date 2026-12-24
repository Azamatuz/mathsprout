// "Put Prairie Sums on this device": a shortcut that opens the app in its own window.
// Chrome and Edge (Windows, Mac, Chromebook, Android) let us show their install
// dialog from our own button; Safari (iPad, iPhone, Mac) and Firefox don't, so for
// those we show the steps instead. Nothing is downloaded: it's the same website.
import { ref } from 'vue'

// Chrome fires this once, early, when the site can be installed. Keep it for the button.
export const installEvent = ref(null)
export const installed = ref(false)

export function listenForInstall(win = globalThis.window) {
  if (!win?.addEventListener) return
  win.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault() // we show our own button instead of the browser's mini-bar
    installEvent.value = e
  })
  win.addEventListener('appinstalled', () => {
    installed.value = true
    installEvent.value = null
  })
}

// Already opened from the shortcut? Then there's nothing to install.
export function runningInstalled(win = globalThis.window) {
  return !!(win?.matchMedia?.('(display-mode: standalone)').matches || win?.navigator?.standalone)
}

// Which steps to show when the browser has no install dialog for us.
// iPadOS Safari says "Macintosh" but has a touch screen.
export function platform({ userAgent = '', maxTouchPoints = 0 } = globalThis.navigator || {}) {
  const ua = userAgent
  const ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && maxTouchPoints > 1)
  if (ios) return /CriOS|FxiOS|EdgiOS/.test(ua) ? 'ios-other' : 'ios'
  if (/Firefox\//.test(ua)) return 'firefox'
  if (/Macintosh/.test(ua) && /Safari\//.test(ua) && !/Chrome|Chromium|Edg\//.test(ua)) return 'mac-safari'
  if (/Edg\//.test(ua)) return 'edge'
  if (/Chrome|Chromium/.test(ua)) return 'chrome'
  return 'other'
}

export async function promptInstall() {
  const e = installEvent.value
  if (!e) return false
  e.prompt()
  const choice = await e.userChoice
  installEvent.value = null
  if (choice?.outcome === 'accepted') installed.value = true
  return choice?.outcome === 'accepted'
}
