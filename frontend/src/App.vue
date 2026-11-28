<script setup>
import { useAuth } from './stores/auth.js'
import { usePrefs } from './stores/prefs.js'
import { t } from './strings.js'

const auth = useAuth()
const prefs = usePrefs()
</script>

<template>
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="site-header no-print">
    <RouterLink :to="auth.isAuthed ? auth.home : '/'" class="brand"><span aria-hidden="true">🌱</span> {{ t('app.name') }}</RouterLink>
    <nav class="site-nav" aria-label="Main">
      <template v-if="auth.isTeacher">
        <RouterLink to="/print">{{ t('nav.print') }}</RouterLink>
        <RouterLink to="/teacher">{{ t('nav.teacher') }}</RouterLink>
      </template>
      <template v-else-if="auth.isAuthed">
        <RouterLink
          v-if="auth.activeChild" to="/who" class="kid-chip" :style="{ '--tile': `var(--${auth.activeChild.color})` }"
          :title="t('nav.switch')"
        >
          <span aria-hidden="true">{{ auth.activeChild.avatar }}</span> {{ auth.activeChild.display_name }}
          <span class="visually-hidden">— {{ t('nav.switch') }}</span>
        </RouterLink>
        <RouterLink v-else to="/who">{{ t('nav.who') }}</RouterLink>
        <RouterLink to="/parent">{{ auth.unlocked ? '' : '🔒 ' }}{{ t('nav.parent') }}</RouterLink>
      </template>
      <template v-else>
        <a href="/free-math-worksheets/" class="hide-small">{{ t('footer.worksheets') }}</a>
        <RouterLink to="/teachers" class="hide-small">{{ t('nav.teachers') }}</RouterLink>
        <RouterLink to="/pricing" class="hide-small">{{ t('nav.pricing') }}</RouterLink>
        <label class="country-picker">
          <span class="visually-hidden">{{ t('nav.country') }}</span>
          <select :value="prefs.country" @change="prefs.setCountry($event.target.value)">
            <option value="US">🇺🇸 US</option>
            <option value="CA">🇨🇦 CA</option>
          </select>
        </label>
        <RouterLink to="/login">{{ t('nav.login') }}</RouterLink>
        <RouterLink to="/signup" class="btn primary small">{{ t('nav.signup') }}</RouterLink>
      </template>
    </nav>
  </header>
  <main id="main" class="page">
    <RouterView />
  </main>
  <footer class="site-footer no-print">
    <nav aria-label="Footer">
      <a href="/free-math-worksheets/">{{ t('footer.worksheets') }}</a>
      <RouterLink to="/teachers">{{ t('footer.teachers') }}</RouterLink>
      <RouterLink to="/pricing">{{ t('footer.pricing') }}</RouterLink>
      <RouterLink to="/privacy">{{ t('footer.privacy') }}</RouterLink>
      <RouterLink to="/terms">{{ t('footer.terms') }}</RouterLink>
    </nav>
    <p>{{ t('footer.tagline') }}</p>
  </footer>
</template>
