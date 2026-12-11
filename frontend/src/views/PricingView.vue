<script setup>
// Pricing: Free, Premium (one subscription per family) and Teachers.
// The server picks the currency: the family's, or for visitors the one for the country
// of their IP address (CAD in Canada, USD everywhere else). All amounts come from the server.
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { errorText, sheetsPerDay, t, tl } from '../strings.js'
import TrustPoints from '../components/TrustPoints.vue'
import { priceTexts } from '../utils/pricing.js'

const router = useRouter()
const auth = useAuth()
const config = ref({ enabled: false })
const busy = ref(false)
const error = ref('')
const interval = ref('year') // yearly is the default (best value)

const texts = computed(() => priceTexts(config.value))
const showFounding = computed(() => !!texts.value?.founding && !auth.isTeacher && auth.plan !== 'premium')

async function loadConfig() {
  try {
    config.value = await api.billingConfig()
  } catch {
    /* show the page without prices */
  }
}
watch(() => [auth.isAuthed, auth.user?.country], loadConfig, { immediate: true })

async function buy() {
  error.value = ''
  if (!auth.isAuthed) return router.push({ name: 'signup' })
  if (!auth.unlocked) return router.push({ name: 'pin', query: { next: '/pricing' } })
  busy.value = true
  try {
    const { url } = await api.checkout(interval.value)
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

  <TrustPoints compact />
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <p v-if="auth.isAuthed && !auth.isTeacher && config.currency" class="muted small center">
    {{ t(config.currency_locked ? 'pricing.lockedCurrency' : 'pricing.familyCurrency', { currency: config.currency }) }}
  </p>

  <div v-if="showFounding" class="founding-banner" role="note">
    <span aria-hidden="true">🌱</span>
    <span><strong>{{ t('pricing.foundingTitle') }}:</strong> {{ t('pricing.founding', { price: texts.founding.year }) }}</span>
    <span class="tag">{{ t('pricing.foundingLeft', { n: texts.founding.spotsLeft }) }}</span>
  </div>

  <div class="price-grid">
    <article :class="['card', 'price-card', { current: auth.plan === 'free' && auth.isAuthed && !auth.isTeacher }]">
      <h2>{{ t('pricing.free') }}</h2>
      <p class="price">{{ t('pricing.freePrice') }}</p>
      <ul><li v-for="item in tl('pricing.freeItems', { daily: sheetsPerDay(config.free_daily ?? 1) })" :key="item">{{ item }}</li></ul>
      <RouterLink v-if="!auth.isAuthed" to="/signup" class="btn ghost">{{ t('pricing.start') }}</RouterLink>
      <span v-else-if="auth.plan === 'free'" class="tag center">{{ t('pricing.current') }}</span>
    </article>

    <article :class="['card', 'price-card', 'featured', { current: auth.plan === 'premium' }]">
      <h2>⭐ {{ t('pricing.premium') }}</h2>
      <template v-if="texts">
        <div class="segmented interval-switch" role="radiogroup" :aria-label="t('pricing.billing')">
          <button
            v-for="i in ['month', 'year']" :key="i" type="button" role="radio"
            :aria-checked="interval === i" @click="interval = i"
          >
            {{ t(i === 'year' ? 'pricing.yearly' : 'pricing.monthly') }}
            <span v-if="i === 'year'" class="tag save-tag">{{ texts.save }}</span>
          </button>
        </div>

        <!-- the amount actually charged is the big number -->
        <p class="price" aria-live="polite">
          {{ interval === 'year' ? texts.yearAmount : texts.monthAmount }}
          <span class="price-per">{{ t(`price.per.${interval}`) }}</span>
        </p>
        <template v-if="interval === 'year'">
          <p class="price-sub">{{ texts.yearBilled }}</p>
          <p class="save-line">{{ texts.saveAmount }}</p>
          <p v-if="showFounding" class="founding-line">
            🌱 {{ t('pricing.foundingPrice', { price: texts.founding.year }) }}
          </p>
        </template>
        <p v-else class="price-sub">{{ t('price.billedMonthly') }}</p>
        <p class="muted small">{{ t('pricing.family', { n: config.family_children }) }}</p>
      </template>

      <ul><li v-for="item in tl('pricing.premiumItems')" :key="item">{{ item }}</li></ul>

      <span v-if="auth.plan === 'premium'" class="tag center">{{ t('pricing.current') }}</span>
      <template v-else-if="!auth.isTeacher">
        <template v-if="config.enabled && texts">
          <button type="button" class="btn primary" :disabled="busy" @click="buy">
            {{ t(`pricing.get.${interval}`) }}
          </button>
          <p v-if="interval === 'year' && showFounding" class="muted small">{{ t('pricing.foundingApplied') }}</p>
        </template>
        <p v-else class="muted small">{{ t('pricing.soon') }}</p>
      </template>
      <p class="terms small">{{ t('pricing.renews') }} {{ t('pricing.cancelAnytime') }} {{ t('pricing.taxes') }}</p>
      <p v-if="interval === 'year'" class="terms small">
        {{ t('pricing.refunds') }} <RouterLink to="/terms">{{ t('footer.terms') }}</RouterLink>
      </p>
    </article>

    <article :class="['card', 'price-card', { current: auth.isTeacher }]">
      <h2>🍎 {{ t('pricing.teacher') }}</h2>
      <p class="price">{{ t('pricing.teacherPrice') }}</p>
      <ul><li v-for="item in tl('pricing.teacherItems')" :key="item">{{ item }}</li></ul>
      <span v-if="auth.isTeacher" class="tag center">{{ t('pricing.current') }}</span>
      <RouterLink v-else-if="!auth.isAuthed" to="/teachers" class="btn ghost">{{ t('pricing.teacherCta') }}</RouterLink>
    </article>
  </div>
</template>
