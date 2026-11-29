// Who is logged in (the parent), their children, and which child is practising.
import { defineStore } from 'pinia'
import { api } from '../api.js'
import { usePrefs } from './prefs.js'

const CHILD_KEY = 'ms.child'

function savedChild() {
  const v = Number(localStorage.getItem(CHILD_KEY))
  return Number.isInteger(v) && v > 0 ? v : null
}

export const useAuth = defineStore('auth', {
  state: () => ({
    user: null, // {email, country, plan, has_pin, parent_unlocked}
    loaded: false,
    children: [],
    activeChildId: savedChild(),
  }),
  getters: {
    isAuthed: (s) => !!s.user,
    unlocked: (s) => !!s.user?.parent_unlocked,
    isTeacher: (s) => s.user?.role === 'teacher',
    plan: (s) => s.user?.plan || 'free', // "free" | "premium" | "teacher"
    // Limits for visitors match the free plan, except visitors get no answer keys either.
    limits: (s) =>
      s.user?.limits || { children: 0, daily_worksheets: null, stats_days: 7, answer_keys: false, print_counts: [12] },
    home: (s) => (s.user?.role === 'teacher' ? '/teacher' : '/who'),
    activeChild: (s) => s.children.find((c) => c.id === s.activeChildId) || null,
  },
  actions: {
    setUser(me) {
      this.user = me && me.authenticated ? me : null
    },
    async fetchMe() {
      try {
        const me = await api.me()
        this.setUser(me)
        if (!this.user) usePrefs().guessCountryFrom(me.country)
        if (this.user && !this.isTeacher) await this.loadChildren()
      } catch {
        this.user = null
      } finally {
        this.loaded = true
      }
    },
    async loadChildren() {
      this.children = await api.children()
      if (this.activeChildId && !this.activeChild) this.setActive(null)
    },
    async login(email, password) {
      this.setUser(await api.login(email, password))
      if (!this.isTeacher) await this.loadChildren()
    },
    async signup(body) {
      this.setUser(await api.signup(body))
      this.children = []
    },
    async deleteAccount(password) {
      await api.deleteAccount(password)
      this.user = null
      this.children = []
      this.setActive(null)
    },
    async logout() {
      await api.logout().catch(() => {})
      this.user = null
      this.children = []
      this.setActive(null)
    },
    setActive(id) {
      this.activeChildId = id
      if (id == null) localStorage.removeItem(CHILD_KEY)
      else localStorage.setItem(CHILD_KEY, String(id))
    },
    /** A kid picked their tile: remember them and lock the parent area (if a PIN is set). */
    async startPracticing(child) {
      this.setActive(child.id)
      this.setUser(await api.lock())
    },
    async unlock(pin) {
      this.setUser(await api.verifyPin(pin))
    },
    async refresh() {
      this.setUser(await api.me())
    },
  },
})
