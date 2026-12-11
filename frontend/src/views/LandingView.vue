<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api.js'
import { usePrefs } from '../stores/prefs.js'
import { gradeName, sheetsPerDay, t } from '../strings.js'
import TrustPoints from '../components/TrustPoints.vue'
import { priceTexts } from '../utils/pricing.js'

const prefs = usePrefs()
const grades = ref(['K', '1', '2', '3', '4', '5', '6', '7', '8'].map((grade) => ({ grade, available: true })))
const COLORS = ['--sun', '--coral', '--sky', '--leaf', '--grape', '--teal', '--orange', '--pink', '--sky']

async function load() {
  try {
    grades.value = (await api.allGrades(prefs.country)).grades
  } catch {
    /* keep the tiles as links; the skill page shows any error */
  }
}
onMounted(load)

// Premium's price and the free plan's daily sheets come from the server (one source of truth).
const config = ref({})
const texts = computed(() => priceTexts(config.value))
async function loadConfig() {
  try {
    config.value = await api.billingConfig()
  } catch {
    /* the tiers still show without numbers */
  }
}
onMounted(loadConfig)
watch(() => prefs.country, load)
</script>

<template>
  <section class="hero">
    <h1>{{ t('landing.heroTitle') }}</h1>
    <p class="lead">{{ t('landing.heroText') }}</p>
  </section>

  <TrustPoints />

  <section class="card try" aria-labelledby="try-title">
    <h2 id="try-title">{{ t('landing.tryTitle') }}</h2>
    <p>{{ t('landing.tryText') }}</p>
    <div class="grade-grid">
      <component
        :is="g.available ? 'RouterLink' : 'span'"
        v-for="(g, i) in grades" :key="g.grade"
        :to="g.available ? `/practice/${g.grade}` : undefined"
        :class="['grade-tile', { disabled: !g.available }]"
        :style="{ '--tile': `var(${COLORS[i]})` }"
        :aria-disabled="!g.available || undefined"
      >
        <span class="grade-big">{{ g.grade }}</span>
        <span class="grade-small">{{ gradeName(g.grade) }}</span>
        <span v-if="!g.available" class="soon">{{ t('landing.comingSoon') }}</span>
      </component>
    </div>
  </section>

  <section aria-labelledby="features-title">
    <h2 id="features-title">{{ t('landing.featuresTitle') }}</h2>
    <div class="features">
      <div class="card feature"><span class="feature-icon" aria-hidden="true">📄</span><h3>{{ t('landing.f1Title') }}</h3><p>{{ t('landing.f1Text') }}</p></div>
      <div class="card feature"><span class="feature-icon" aria-hidden="true">🖨️</span><h3>{{ t('landing.f2Title') }}</h3><p>{{ t('landing.f2Text') }}</p></div>
      <div class="card feature"><span class="feature-icon" aria-hidden="true">⏱️</span><h3>{{ t('landing.f3Title') }}</h3><p>{{ t('landing.f3Text') }}</p></div>
    </div>
  </section>

  <section aria-labelledby="pricing-title">
    <h2 id="pricing-title">{{ t('landing.pricingTitle') }}</h2>
    <div class="features mb-2">
      <div class="card"><h3>{{ t('landing.free') }}</h3><p>{{ t('landing.freeText', { daily: sheetsPerDay(config.free_daily ?? 1) }) }}</p></div>
      <div class="card"><h3>{{ t('landing.premium') }}</h3>
        <p v-if="texts" class="tier-price">{{ t('landing.premiumPrice', { year: texts.year, month: texts.month }) }}</p>
        <p>{{ t('landing.premiumText') }}</p></div>
      <RouterLink to="/teachers" class="card link-card"><h3>🍎 {{ t('landing.teachersTitle') }}</h3><p>{{ t('landing.teachersText') }}</p></RouterLink>
    </div>
    <p class="center"><a href="/free-math-worksheets/">{{ t('landing.library') }} →</a></p>
    <p class="cta-row">
      <RouterLink to="/signup" class="btn primary big">{{ t('landing.cta') }}</RouterLink>
    </p>
   <p class="muted center" style="padding-top: 1rem;">{{ t('landing.privacy') }}</p>
  </section>
</template>
