// Device preferences (country for visitors, timer visibility), kept in localStorage.
// For a logged-in parent the account's country wins (see `current`).
import { defineStore } from 'pinia'
import { useAuth } from './auth.js'

function guessCountry() {
  const lang = (navigator.language || '').toUpperCase()
  return lang.endsWith('-CA') ? 'CA' : 'US'
}

function load(key, fallback) {
  try {
    const v = localStorage.getItem(key)
    return v === null ? fallback : JSON.parse(v)
  } catch {
    return fallback
  }
}

export const usePrefs = defineStore('prefs', {
  state: () => ({
    country: load('ms.country', guessCountry()),
    hideTimer: load('ms.hideTimer', false),
    // Visitor's USD/CAD choice on the pricing page (null = let the server guess).
    currency: load('ms.currency', null),
    // Teachers often give a sheet above or below a child's grade, so the grade
    // label on printables can be turned off (remembered on this device).
    showGradeOnPrint: load('ms.showGradeOnPrint', true),
  }),
  getters: {
    current() {
      return useAuth().user?.country || this.country
    },
  },
  actions: {
    setCountry(country) {
      this.country = country
      localStorage.setItem('ms.country', JSON.stringify(country))
    },
    setCurrency(currency) {
      this.currency = currency
      localStorage.setItem('ms.currency', JSON.stringify(currency))
    },
    setShowGradeOnPrint(value) {
      this.showGradeOnPrint = !!value
      localStorage.setItem('ms.showGradeOnPrint', JSON.stringify(this.showGradeOnPrint))
    },
    toggleTimer() {
      this.hideTimer = !this.hideTimer
      localStorage.setItem('ms.hideTimer', JSON.stringify(this.hideTimer))
    },
  },
})
