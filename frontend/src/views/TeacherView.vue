<script setup>
// The teacher's home: printables only. No classes, no student profiles.
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import InstallCard from '../components/InstallCard.vue'
import ProvincePicker from '../components/ProvincePicker.vue'
import { useAuth } from '../stores/auth.js'
import { errorText, t } from '../strings.js'

const router = useRouter()
const auth = useAuth()
const country = ref(auth.user?.country || 'US')
const notice = ref('')
const error = ref('')
const password = ref('')

async function saveCountry() {
  try {
    auth.setUser(await api.updateMe({ country: country.value }))
    notice.value = t('parent.countrySaved')
  } catch (e) {
    error.value = errorText(e)
  }
}

async function deleteAccount() {
  if (!window.confirm(t('deleteAccount.confirm'))) return
  try {
    await auth.deleteAccount(password.value)
    router.push('/')
  } catch (e) {
    error.value = errorText(e)
  }
}

async function logout() {
  await auth.logout()
  router.push('/')
}
</script>

<template>
  <!-- after logout/deletion the user is gone before navigation finishes -->
  <template v-if="auth.user">
  <div class="parent-head">
    <h1>🍎 {{ t('teacher.title') }}</h1>
    <button type="button" class="btn ghost small" @click="logout">{{ t('auth.logout') }}</button>
  </div>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="notice" class="notice" role="status">{{ notice }}</p>

  <div class="features">
    <RouterLink to="/print" class="card feature link-card">
      <span class="feature-icon" aria-hidden="true">🖨️</span>
      <h3>{{ t('teacher.print') }}</h3>
      <p>{{ t('teacher.printText') }}</p>
    </RouterLink>
    <RouterLink to="/printables" class="card feature link-card">
      <span class="feature-icon" aria-hidden="true">📦</span>
      <h3>{{ t('bundles.title') }}</h3>
      <p>{{ t('bundles.teacherText') }}</p>
    </RouterLink>
    <a href="/free-math-worksheets/" class="card feature link-card">
      <span class="feature-icon" aria-hidden="true">📚</span>
      <h3>{{ t('teacher.library') }}</h3>
      <p>{{ t('landing.library') }}</p>
    </a>
    <RouterLink to="/teacher/letter" class="card feature link-card">
      <span class="feature-icon" aria-hidden="true">✉️</span>
      <h3>{{ t('teacher.letter') }}</h3>
      <p>{{ t('teacher.letterText') }}</p>
    </RouterLink>
  </div>

  <section class="features mt-2">
    <div class="card">
      <h3>🌼 {{ t('teacher.brandTitle') }}</h3>
      <p>{{ t('teacher.brand') }}</p>
    </div>
    <div class="card">
      <h3>🔒 {{ t('teacher.privacyTitle') }}</h3>
      <p>{{ t('teacher.privacy') }}</p>
    </div>
  </section>

  <section aria-labelledby="t-settings">
    <h2 id="t-settings">{{ t('parent.settings') }}</h2>
    <div class="features">
      <InstallCard />
      <div class="card">
        <h3>{{ t('parent.account') }}</h3>
        <p>{{ auth.user.email }}</p>
        <form class="inline-form" @submit.prevent="saveCountry">
          <label class="field">
            <span>{{ t('auth.country') }}</span>
            <select v-model="country">
              <option value="US">{{ t('country.US') }}</option>
              <option value="CA">{{ t('country.CA') }}</option>
            </select>
          </label>
          <button type="submit" class="btn ghost small">{{ t('child.save') }}</button>
        </form>
        <ProvincePicker v-if="country === 'CA'" />
      </div>
      <div class="card">
        <h3>{{ t('deleteAccount.title') }}</h3>
        <p class="muted small">{{ t('deleteAccount.text') }}</p>
        <form class="form" @submit.prevent="deleteAccount">
          <label class="field">
            <span>{{ t('deleteAccount.password') }}</span>
            <input v-model="password" type="password" autocomplete="current-password" required />
          </label>
          <button type="submit" class="btn ghost small danger">{{ t('deleteAccount.button') }}</button>
        </form>
      </div>
    </div>
  </section>
  </template>
</template>
