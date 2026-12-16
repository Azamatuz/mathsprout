// Device preferences (country for visitors, timer visibility), kept in localStorage.
// For a logged-in parent the account's country wins (see `current`).
import { defineStore } from 'pinia'
import { useAuth } from './auth.js'

export function guessCountry(language = globalThis.navigator?.language) {
  // Canada first: only a US browser region starts on the United States.
  const lang = (language || '').toUpperCase()
  return lang.endsWith('-US') ? 'US' : 'CA'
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
    // Teachers often give a sheet above or below a child's grade, so the grade
    // label on printables can be turned off (remembered on this device).
    showGradeOnPrint: load('ms.showGradeOnPrint', true),
    // Canadian province ('' = not set), only on this device. Used to show a province's
    // official outcome codes where we've checked them (practice/curriculum.py).
    province: load('ms.province', ''),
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
    // The server's guess from the IP address, for visitors who never picked a country.
    guessCountryFrom(country) {
      if (localStorage.getItem('ms.country') === null && (country === 'US' || country === 'CA')) this.country = country
    },
    setShowGradeOnPrint(value) {
      this.showGradeOnPrint = !!value
      localStorage.setItem('ms.showGradeOnPrint', JSON.stringify(this.showGradeOnPrint))
    },
    setProvince(value) {
      this.province = value || ''
      localStorage.setItem('ms.province', JSON.stringify(this.province))
    },
    toggleTimer() {
      this.hideTimer = !this.hideTimer
      localStorage.setItem('ms.hideTimer', JSON.stringify(this.hideTimer))
    },
  },
})
