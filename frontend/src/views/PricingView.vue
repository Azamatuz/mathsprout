<script setup>
// Pricing: Free, Premium (one subscription per family; yearly first) and Teachers.
// The server picks the currency (family's, or the browser's region for visitors);
// visitors can switch USD/CAD. All amounts come from the server.
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { usePrefs } from '../stores/prefs.js'
import { errorText, t, tl } from '../strings.js'
import { priceTexts } from '../utils/pricing.js'

const router = useRouter()
const auth = useAuth()
const prefs = usePrefs()
const config = ref({ enabled: false })
const busy = ref(false)
const error = ref('')

const texts = computed(() => priceTexts(config.value))
const isVisitor = computed(() => !auth.isAuthed)

async function loadConfig() {
  try {
    config.value = await api.billingConfig(isVisitor.value ? prefs.currency : null)
  } catch {
    /* show the page without prices */
  }
}
watch(() => [auth.isAuthed, prefs.currency, auth.user?.country], loadConfig, { immediate: true })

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

  <div class="price-currency">
    <template v-if="isVisitor">
      <span class="muted small" id="currency-label">{{ t('pricing.currency') }}</span>
      <div class="segmented" role="group" aria-labelledby="currency-label">
        <button v-for="c in ['CAD', 'USD']" :key="c" type="button"
                :aria-pressed="config.currency === c" @click="prefs.setCurrency(c)">{{ c }}</button>
      </div>
    </template>
    <p v-else-if="!auth.isTeacher && config.currency" class="muted small">
      {{ t(config.currency_locked ? 'pricing.lockedCurrency' : 'pricing.familyCurrency', { currency: config.currency }) }}
    </p>
  </div>

  <div v-if="texts?.founding && !auth.isTeacher && auth.plan !== 'premium'" class="founding-banner" role="note">
    <span aria-hidden="true">🌱</span>
    <span><strong>{{ t('pricing.foundingTitle') }}:</strong> {{ t('pricing.founding', { price: texts.founding.year }) }}</span>
    <span class="tag">{{ t('pricing.foundingLeft', { n: texts.founding.spotsLeft }) }}</span>
  </div>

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
      <template v-if="texts">
        <p class="price">{{ texts.year }}</p>
        <p class="price-sub">
          {{ texts.yearPerMonth }} <span class="tag save-tag">{{ texts.save }}</span>
        </p>
        <p v-if="texts.founding && auth.plan !== 'premium'" class="founding-line">
          🌱 {{ t('pricing.foundingPrice', { price: texts.founding.year }) }}
        </p>
        <p class="muted small">{{ t('pricing.family', { n: config.family_children }) }}</p>
      </template>
      <ul><li v-for="item in tl('pricing.premiumItems')" :key="item">{{ item }}</li></ul>
      <span v-if="auth.plan === 'premium'" class="tag">{{ t('pricing.current') }}</span>
      <template v-else-if="!auth.isTeacher">
        <template v-if="config.enabled && texts">
          <button type="button" class="btn primary" :disabled="busy" @click="buy('year')">
            {{ t('pricing.getYearly') }}
          </button>
          <p v-if="texts.founding" class="muted small">{{ t('pricing.foundingApplied') }}</p>
          <p class="price-alt">
            <span>{{ t('pricing.orMonthly', { price: texts.month }) }}</span>
            <button type="button" class="btn ghost small" :disabled="busy" @click="buy('month')">
              {{ t('pricing.getMonthly') }}
            </button>
          </p>
        </template>
        <template v-else>
          <p v-if="texts" class="muted">{{ t('pricing.orMonthly', { price: texts.month }) }}</p>
          <p class="muted small">{{ t('pricing.soon') }}</p>
        </template>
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
  <p v-if="config.currency" class="muted center small" style="padding-top: 1rem;">{{ t('pricing.note', { currency: config.currency }) }}</p>
</template>
