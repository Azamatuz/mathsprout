<script setup>
// The parent's plan and billing: upgrade (Stripe Checkout), or for Premium the price,
// currency, next payment, cancel / keep, receipts. Card changes go to Stripe's portal.
// Shown only in the parent area: kids never see upgrade prompts.
import { computed, ref, watch } from 'vue'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { errorText, sheetsPerDay, t } from '../strings.js'
import { longDate, money, priceTexts } from '../utils/pricing.js'

const auth = useAuth()
const config = ref({})
const texts = computed(() => priceTexts(config.value))
const busy = ref(false)
const error = ref('')
const notice = ref('')
const billing = ref(null) // {subscription, invoices} from Stripe, via our server
const confirming = ref(false)

const premium = computed(() => auth.plan === 'premium')
const sub = computed(() => billing.value?.subscription)
const ending = computed(() => auth.user?.cancel_at_period_end)
const endDate = computed(() => longDate(sub.value?.ends_on || auth.user?.current_period_end))
const status = computed(() => {
  if (ending.value) return t('plan.statusEnding')
  return auth.user?.subscription_status === 'past_due' ? t('plan.statusPastDue') : t('plan.statusActive')
})

// The server picks the family's currency (locked once subscribed, else by country),
// so reload when the parent changes the country in settings.
async function loadPrices() {
  try {
    config.value = await api.billingConfig()
  } catch {
    /* labels are optional */
  }
}
watch(() => auth.user?.country, loadPrices, { immediate: true })

async function loadBilling() {
  if (!auth.user?.billing_enabled) return
  try {
    billing.value = await api.billingSummary()
  } catch (e) {
    error.value = errorText(e)
  }
}
watch(() => [premium.value, ending.value], loadBilling, { immediate: true })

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

async function setCancel(cancel) {
  busy.value = true
  error.value = ''
  notice.value = ''
  try {
    const state = await (cancel ? api.cancelSubscription() : api.resumeSubscription())
    Object.assign(auth.user, state)
    confirming.value = false
    notice.value = t(cancel ? 'plan.cancelled' : 'plan.resumed')
  } catch (e) {
    error.value = errorText(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="card plan-card">
    <h3>{{ t('plan.title') }}: {{ premium ? `⭐ ${t('plan.premium')}` : t('plan.free') }}</h3>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>

    <template v-if="premium">
      <p v-if="auth.user.subscription_status === 'past_due'" class="error">{{ t('plan.pastDue') }}</p>
      <p v-if="ending" class="notice">
        {{ t('plan.endingText', { site: t('app.name'), date: endDate }) }}
        <template v-if="sub?.interval === 'year'"><br>{{ t('plan.refundYearly') }}</template>
      </p>

      <dl class="billing-facts">
        <div><dt>{{ t('plan.status') }}</dt><dd>{{ status }}</dd></div>
        <template v-if="sub">
          <div>
            <dt>{{ t('plan.amount') }}</dt>
            <dd>{{ t('plan.amountTax', { price: money(sub.amount_cents, sub.currency), per: t(`price.per.${sub.interval}`) }) }}</dd>
          </div>
          <div><dt>{{ t('plan.currencyLabel') }}</dt><dd>{{ sub.currency }}</dd></div>
          <div><dt>{{ t('plan.billed') }}</dt><dd>{{ t(sub.interval === 'year' ? 'plan.yearly' : 'plan.monthly') }}</dd></div>
        </template>
        <div v-if="ending">
          <dt>{{ t('plan.premiumUntil') }}</dt><dd>{{ endDate }}</dd>
        </div>
        <div v-else-if="sub?.next_payment || auth.user.current_period_end">
          <dt>{{ t('plan.nextPayment') }}</dt><dd>{{ longDate(sub?.next_payment || auth.user.current_period_end) }}</dd>
        </div>
      </dl>
      <p v-if="auth.user.billing_enabled && !billing" class="muted small">{{ t('plan.loadingBilling') }}</p>

      <div v-if="confirming" class="confirm-box" role="alertdialog" aria-labelledby="cancel-title">
        <strong id="cancel-title">{{ t('plan.cancelTitle') }}</strong>
        <p>{{ t('plan.cancelText', { date: endDate }) }}</p>
        <p v-if="sub?.interval === 'year'" class="small">{{ t('plan.refundYearly') }}</p>
        <div class="form-actions">
          <button type="button" class="btn ghost small danger" :disabled="busy" @click="setCancel(true)">{{ t('plan.cancelYes') }}</button>
          <button type="button" class="btn primary small" :disabled="busy" @click="confirming = false">{{ t('plan.cancelNo') }}</button>
        </div>
      </div>
      <div v-else class="form-actions">
        <button v-if="ending" type="button" class="btn primary small" :disabled="busy" @click="setCancel(false)">
          {{ t('plan.resume') }}
        </button>
        <button type="button" class="btn ghost small" :disabled="busy" @click="go(api.portal)">{{ t('plan.manage') }}</button>
        <button v-if="!ending" type="button" class="btn ghost small" :disabled="busy" @click="confirming = true">
          {{ t('plan.cancel') }}
        </button>
      </div>
      <p v-if="!ending" class="muted small">{{ t('pricing.cancelAnytime') }}</p>
    </template>

    <template v-else>
      <p class="muted">{{ t('plan.upgradeText') }}</p>
      <p v-if="texts?.founding" class="notice small">
        🌱 {{ t('plan.founding', { price: texts.founding.year, n: texts.founding.spotsLeft }) }}
      </p>
      <div v-if="auth.user.billing_enabled && texts" class="form-actions">
        <button type="button" class="btn primary small" :disabled="busy" @click="go(() => api.checkout('year'))">
          {{ t('plan.yearly') }} · {{ texts.founding ? texts.founding.year : texts.year }}
          <span v-if="texts.founding" class="was small">{{ texts.year }}</span>
          <span class="tag save-tag">{{ texts.save }}</span>
        </button>
        <button type="button" class="btn ghost small" :disabled="busy" @click="go(() => api.checkout('month'))">
          {{ t('plan.monthly') }} · {{ texts.month }}
        </button>
      </div>
      <p v-if="auth.user.billing_enabled && texts" class="muted small">
        {{ t('plan.currency', { currency: config.currency }) }} {{ t('pricing.cancelAnytime') }} {{ t('pricing.taxes') }}
      </p>
      <p v-else-if="!auth.user.billing_enabled" class="muted small">{{ t('plan.off') }}</p>
      <p class="muted small">{{ t('plan.dailyNote', { daily: sheetsPerDay(auth.limits.daily_worksheets) }) }}</p>
    </template>

    <template v-if="billing?.invoices?.length">
      <h4>{{ t('plan.history') }}</h4>
      <table class="payments">
        <tbody>
          <tr v-for="inv in billing.invoices" :key="inv.id">
            <td>{{ longDate(inv.date) }}</td>
            <td>{{ money(inv.amount_cents, inv.currency) }}</td>
            <td><a v-if="inv.url" :href="inv.url" target="_blank" rel="noopener">{{ t('plan.receipt') }}</a></td>
          </tr>
        </tbody>
      </table>
    </template>
  </div>
</template>
