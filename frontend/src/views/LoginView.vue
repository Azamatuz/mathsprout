<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../stores/auth.js'
import { errorText, t } from '../strings.js'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  try {
    await auth.login(email.value, password.value)
    const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : null
    router.push(next || (auth.isTeacher ? { name: 'teacher' } : auth.children.length ? { name: 'who' } : { name: 'parent' }))
  } catch (e) {
    error.value = errorText(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="card auth-card">
    <h1>{{ t('auth.loginTitle') }}</h1>
    <p v-if="route.query.next && !error" class="notice" role="status">{{ String(route.query.next).startsWith('/parent') ? t('auth.loginToSeeFamily') : t('auth.loginToContinue') }}</p>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <form class="form" @submit.prevent="submit">
      <label class="field">
        <span>{{ t('auth.email') }}</span>
        <input v-model="email" type="email" autocomplete="email" required />
      </label>
      <label class="field">
        <span>{{ t('auth.password') }}</span>
        <input v-model="password" type="password" autocomplete="current-password" required />
      </label>
      <button type="submit" class="btn primary" :disabled="busy">{{ t('auth.login') }}</button>
    </form>
    <p class="muted"><RouterLink to="/forgot">{{ t('auth.forgot') }}</RouterLink></p>
    <p class="muted">{{ t('auth.noAccount') }} <RouterLink to="/signup">{{ t('nav.signup') }}</RouterLink></p>
  </section>
</template>
