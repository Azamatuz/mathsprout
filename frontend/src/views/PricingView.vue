<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { errorText, t, tl } from '../strings.js'

const router = useRouter()
const auth = useAuth()
const config = ref({ enabled: false, prices: { month: '', year: '' } })
const busy = ref(false)
const error = ref('')

onMounted(async () => {
  try {
    config.value = await api.billingConfig()
  } catch {
    /* show the page without prices */
  }
})

async function buy(interval) {
  error.value = ''
  if (!auth.isAuthed) return router.push({ name: 'signup' })
  if (!auth.unlocked) return router.push({ name: 'pin', query: { next: '/pricing' } })
  busy.value = true
  try {
    const { url } = await api.checkout(interval)
    window.location.href = url // Stripe-hosted checkout page
  } catch (e) {
    error.value = errorText(e)
    busy.value = false
  }
}
</script>

<template>
  <section class="hero">
    <h1>{{ t('pricing.title') }}</h1>
    <p class="lead">{{ t('pricing.text') }}</p>
  </section>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <div class="price-grid">
    <article :class="['card', 'price-card', { current: auth.plan === 'free' && auth.isAuthed && !auth.isTeacher }]">
      <h2>{{ t('pricing.free') }}</h2>
      <p class="price">{{ t('pricing.freePrice') }}</p>
      <ul><li v-for="item in tl('pricing.freeItems')" :key="item">{{ item }}</li></ul>
      <RouterLink v-if="!auth.isAuthed" to="/signup" class="btn ghost">{{ t('pricing.start') }}</RouterLink>
      <span v-else-if="auth.plan === 'free'" class="tag">{{ t('pricing.current') }}</span>
    </article>

    <article :class="['card', 'price-card', 'featured', { current: auth.plan === 'premium' }]">
      <h2>⭐ {{ t('pricing.premium') }}</h2>
      <p class="price">{{ config.prices.month || '…' }}</p>
      <p class="muted">{{ t('pricing.yearly') }}: <strong>{{ config.prices.year }}</strong> <span class="tag">{{ t('pricing.yearlySave') }}</span></p>
      <ul><li v-for="item in tl('pricing.premiumItems')" :key="item">{{ item }}</li></ul>
      <span v-if="auth.plan === 'premium'" class="tag">{{ t('pricing.current') }}</span>
      <template v-else-if="!auth.isTeacher">
        <div v-if="config.enabled" class="form-actions">
          <button type="button" class="btn primary" :disabled="busy" @click="buy('year')">{{ t('pricing.yearly') }}</button>
          <button type="button" class="btn ghost" :disabled="busy" @click="buy('month')">{{ t('pricing.monthly') }}</button>
        </div>
        <p v-else class="muted small">{{ t('pricing.soon') }}</p>
      </template>
    </article>

    <article :class="['card', 'price-card', { current: auth.isTeacher }]">
      <h2>🍎 {{ t('pricing.teacher') }}</h2>
      <p class="price">{{ t('pricing.teacherPrice') }}</p>
      <ul><li v-for="item in tl('pricing.teacherItems')" :key="item">{{ item }}</li></ul>
      <span v-if="auth.isTeacher" class="tag">{{ t('pricing.current') }}</span>
      <RouterLink v-else-if="!auth.isAuthed" to="/teachers" class="btn ghost">{{ t('pricing.teacherCta') }}</RouterLink>
    </article>
  </div>
  <p class="muted center small">{{ t('pricing.note') }}</p>
</template>
