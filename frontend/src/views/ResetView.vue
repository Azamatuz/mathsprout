<script setup>
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api.js'
import { errorText, t } from '../strings.js'

const route = useRoute()
const password = ref('')
const done = ref(false)
const error = ref('')
const fieldError = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  fieldError.value = ''
  try {
    await api.passwordResetConfirm(route.params.uid, route.params.token, password.value)
    done.value = true
  } catch (e) {
    error.value = errorText(e)
    fieldError.value = e.fields?.password || ''
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="card auth-card">
    <h1>{{ t('auth.resetTitle') }}</h1>
    <template v-if="done">
      <p class="notice" role="status">{{ t('auth.resetDone') }}</p>
      <RouterLink to="/login" class="btn primary">{{ t('auth.login') }}</RouterLink>
    </template>
    <template v-else>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <form class="form" @submit.prevent="submit">
        <label class="field">
          <span>{{ t('auth.newPassword') }}</span>
          <input v-model="password" type="password" autocomplete="new-password" required />
          <small :class="fieldError ? 'field-error' : 'muted'">{{ fieldError || t('auth.passwordHint') }}</small>
        </label>
        <button type="submit" class="btn primary" :disabled="busy">{{ t('auth.save') }}</button>
      </form>
    </template>
  </section>
</template>
