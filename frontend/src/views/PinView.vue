<script setup>
// 4-digit keypad that unlocks the parent area. Works with a keyboard too.
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../stores/auth.js'
import { errorText, t } from '../strings.js'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const pin = ref('')
const error = ref('')
const busy = ref(false)
const shake = ref(false)
const KEYS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', '⌫']

function next() {
  const target = route.query.next
  return typeof target === 'string' && target.startsWith('/') ? target : '/parent'
}

async function press(key) {
  if (busy.value) return
  if (key === '⌫') {
    pin.value = pin.value.slice(0, -1)
    return
  }
  if (!/^\d$/.test(key) || pin.value.length >= 4) return
  pin.value += key
  error.value = ''
  if (pin.value.length === 4) await submit()
}

async function submit() {
  busy.value = true
  try {
    await auth.unlock(pin.value)
    router.replace(next())
  } catch (e) {
    error.value = e.status === 400 ? t('pin.wrong') : errorText(e)
    shake.value = true
    setTimeout(() => (shake.value = false), 400)
    pin.value = ''
  } finally {
    busy.value = false
  }
}

async function logout() {
  await auth.logout()
  router.push('/login')
}

function onKey(e) {
  if (/^\d$/.test(e.key)) press(e.key)
  else if (e.key === 'Backspace') press('⌫')
}

onMounted(async () => {
  // No PIN set (or already unlocked): go straight through.
  if (auth.unlocked) router.replace(next())
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <section class="card pin-card">
    <h1>🔒 {{ t('pin.title') }}</h1>
    <p class="muted">{{ t('pin.text') }}</p>
    <div :class="['pin-dots', { shake }]" aria-live="polite" :aria-label="`${pin.length} of 4 digits entered`">
      <span v-for="i in 4" :key="i" :class="{ on: i <= pin.length }"></span>
    </div>
    <!-- fixed height, so the keypad never jumps when the message appears or clears -->
    <p class="pin-error" role="alert">{{ error }}</p>
    <div class="pin-pad">
      <template v-for="k in KEYS" :key="k || 'blank'">
        <span v-if="!k"></span>
        <button v-else type="button" class="pin-key" :aria-label="k === '⌫' ? t('pin.clear') : k" @click="press(k)">{{ k }}</button>
      </template>
    </div>
    <p class="muted small">{{ t('pin.forgot') }}</p>
    <div class="form-actions pin-actions">
      <RouterLink to="/who" class="btn ghost small">← {{ t('pin.back') }}</RouterLink>
      <button type="button" class="btn ghost small" @click="logout">{{ t('auth.logout') }}</button>
    </div>
  </section>
</template>
