<script setup>
import { ref } from 'vue'
import { api } from '../api.js'
import { errorText, t } from '../strings.js'

const email = ref('')
const sent = ref(false)
const error = ref('')
const busy = ref(false)

async function submit() {
  busy.value = true
  error.value = ''
  try {
    await api.passwordReset(email.value)
    sent.value = true
  } catch (e) {
    error.value = errorText(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="card auth-card">
    <h1>{{ t('auth.forgotTitle') }}</h1>
    <p v-if="sent" class="notice" role="status">{{ t('auth.sent') }}</p>
    <template v-else>
      <p class="muted">{{ t('auth.forgotText') }}</p>
      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <form class="form" @submit.prevent="submit">
        <label class="field">
          <span>{{ t('auth.email') }}</span>
          <input v-model="email" type="email" autocomplete="email" required />
        </label>
        <button type="submit" class="btn primary" :disabled="busy">{{ t('auth.send') }}</button>
      </form>
    </template>
    <p class="muted"><RouterLink to="/login">{{ t('auth.login') }}</RouterLink></p>
  </section>
</template>
