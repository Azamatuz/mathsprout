<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../stores/auth.js'
import { usePrefs } from '../stores/prefs.js'
import { errorText, t } from '../strings.js'
import TrustPoints from '../components/TrustPoints.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const prefs = usePrefs()

const form = ref({
  role: route.query.role === 'teacher' ? 'teacher' : 'parent',
  email: '',
  password: '',
  country: prefs.country,
  consent: false,
})
const fields = ref({})
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  fields.value = {}
  try {
    await auth.signup(form.value)
    router.push(auth.isTeacher ? { name: 'teacher' } : { name: 'parent' })
  } catch (e) {
    error.value = errorText(e)
    fields.value = e.fields || {}
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="card auth-card">
    <h1>{{ t('auth.signupTitle') }}</h1>
    <TrustPoints compact />
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <form class="form" novalidate @submit.prevent="submit">
      <fieldset class="field">
        <legend>{{ t('role.question') }}</legend>
        <div class="role-pick">
          <label :class="['role-card', { on: form.role === 'parent' }]">
            <input v-model="form.role" type="radio" name="role" value="parent" />
            <strong>👪 {{ t('role.parent') }}</strong>
            <small>{{ t('role.parentText') }}</small>
          </label>
          <label :class="['role-card', { on: form.role === 'teacher' }]">
            <input v-model="form.role" type="radio" name="role" value="teacher" />
            <strong>🍎 {{ t('role.teacher') }}</strong>
            <small>{{ t('role.teacherText') }}</small>
          </label>
        </div>
      </fieldset>
      <p v-if="form.role === 'parent'" class="muted small">{{ t('auth.signupText') }}</p>
      <label class="field">
        <span>{{ t('auth.email') }}</span>
        <input v-model="form.email" type="email" autocomplete="email" required :aria-invalid="!!fields.email" />
        <small v-if="fields.email" class="field-error">{{ fields.email }}</small>
      </label>
      <label class="field">
        <span>{{ t('auth.password') }}</span>
        <input v-model="form.password" type="password" autocomplete="new-password" required :aria-invalid="!!fields.password" />
        <small :class="fields.password ? 'field-error' : 'muted'">{{ fields.password || t('auth.passwordHint') }}</small>
      </label>
      <label class="field">
        <span>{{ t('auth.country') }}</span>
        <select v-model="form.country">
          <option value="US">{{ t('country.US') }}</option>
          <option value="CA">{{ t('country.CA') }}</option>
        </select>
      </label>
      <label class="check">
        <input v-model="form.consent" type="checkbox" :aria-invalid="!!fields.consent" />
        <span>{{ form.role === 'teacher' ? t('role.teacherConsent') : t('auth.consent') }}</span>
      </label>
      <small v-if="fields.consent" class="field-error">{{ fields.consent }}</small>
      <p class="muted small">
        {{ t('auth.agree') }}
        <RouterLink to="/terms">{{ t('footer.terms') }}</RouterLink> ·
        <RouterLink to="/privacy">{{ t('footer.privacy') }}</RouterLink>
      </p>
      <button type="submit" class="btn primary" :disabled="busy">{{ t('auth.create') }}</button>
    </form>
    <p class="muted">{{ t('auth.haveAccount') }} <RouterLink to="/login">{{ t('auth.login') }}</RouterLink></p>
  </section>
</template>
