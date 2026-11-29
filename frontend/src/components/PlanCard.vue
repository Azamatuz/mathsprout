<script setup>
// The parent's plan: upgrade (Stripe Checkout) or manage (Stripe Customer Portal).
// Shown only in the parent area: kids never see upgrade prompts.
import { computed, ref, watch } from 'vue'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { errorText, t } from '../strings.js'

const auth = useAuth()
const prices = ref({ month: '', year: '' })
const currency = ref('')
const busy = ref(false)
const error = ref('')

const premium = computed(() => auth.plan === 'premium')
const renews = computed(() =>
  auth.user?.current_period_end ? new Date(auth.user.current_period_end).toLocaleDateString() : '',
)

// The server picks the currency from the account's country (CAD for Canada),
// so reload when the parent changes the country in settings.
async function loadPrices() {
  try {
    const config = await api.billingConfig()
    prices.value = config.prices
    currency.value = config.currency
  } catch {
    /* labels are optional */
  }
}
watch(() => auth.user?.country, loadPrices, { immediate: true })

async function go(request) {
  busy.value = true
  error.value = ''
  try {
    const { url } = await request()
    window.location.href = url // Stripe-hosted page
  } catch (e) {
    error.value = errorText(e)
    busy.value = false
  }
}
</script>

<template>
  <div class="card plan-card">
    <h3>{{ t('plan.title') }}: {{ premium ? `⭐ ${t('plan.premium')}` : t('plan.free') }}</h3>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <template v-if="premium">
      <p v-if="auth.user.subscription_status === 'past_due'" class="error">{{ t('plan.pastDue') }}</p>
      <p v-else-if="renews" class="muted">{{ t('plan.renews', { date: renews }) }}</p>
      <button type="button" class="btn ghost small" :disabled="busy" @click="go(api.portal)">{{ t('plan.manage') }}</button>
    </template>
    <template v-else>
      <p class="muted">{{ t('plan.upgradeText') }}</p>
      <div v-if="auth.user.billing_enabled" class="form-actions">
        <button type="button" class="btn primary small" :disabled="busy" @click="go(() => api.checkout('year'))">
          {{ t('plan.yearly') }} · {{ prices.year }}
        </button>
        <button type="button" class="btn ghost small" :disabled="busy" @click="go(() => api.checkout('month'))">
          {{ t('plan.monthly') }} · {{ prices.month }}
        </button>
      </div>
      <p v-if="auth.user.billing_enabled && currency" class="muted small">{{ t('plan.currency', { currency }) }}</p>
      <p v-else-if="!auth.user.billing_enabled" class="muted small">{{ t('plan.off') }}</p>
      <p class="muted small">{{ t('plan.dailyNote', { n: auth.limits.daily_worksheets }) }}</p>
    </template>
  </div>
</template>
