<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import ChildForm from '../components/ChildForm.vue'
import PlanCard from '../components/PlanCard.vue'
import InstallCard from '../components/InstallCard.vue'
import ProvincePicker from '../components/ProvincePicker.vue'
import { useAuth } from '../stores/auth.js'
import { errorText, gradeName, t } from '../strings.js'

const route = useRoute()
const router = useRouter()
const auth = useAuth()

const maxChildren = computed(() => auth.limits.children)
const deletePassword = ref('')
const summaries = ref({}) // child id -> 7-day stats
const adding = ref(false)
const editing = ref(null) // child id
const busy = ref(false)
const error = ref('')
const fields = ref({})
const notice = ref('')

const country = ref(auth.user?.country || 'US')
const pinForm = ref({ pin: '', password: '' })
const pinFields = ref({})

async function loadSummaries() {
  const entries = await Promise.all(
    auth.children.map((c) => api.stats(c.id, '7d').then((s) => [c.id, s]).catch(() => [c.id, null])),
  )
  summaries.value = Object.fromEntries(entries)
}

onMounted(async () => {
  await auth.loadChildren().catch(() => {})
  loadSummaries()
  if (route.query.billing === 'success') waitForPremium()
})

// Back from Stripe Checkout: Premium turns on when Stripe's webhook arrives,
// usually within seconds, so check a few times.
async function waitForPremium() {
  notice.value = t('plan.thanks')
  for (let i = 0; i < 10 && auth.plan !== 'premium'; i++) {
    await new Promise((resolve) => setTimeout(resolve, 2000))
    await auth.refresh().catch(() => {})
  }
  if (auth.plan === 'premium') notice.value = t('plan.active')
  router.replace({ name: 'parent' })
}

async function deleteAccount() {
  if (!window.confirm(t('deleteAccount.confirm'))) return
  error.value = ''
  try {
    await auth.deleteAccount(deletePassword.value)
    router.push('/')
  } catch (e) {
    handle(e)
  }
}

function handle(e) {
  if (e.locked) return router.push({ name: 'pin', query: { next: '/parent' } })
  error.value = errorText(e)
  fields.value = e.fields || {}
}

async function saveChild(body) {
  busy.value = true
  error.value = ''
  fields.value = {}
  try {
    if (editing.value) await api.updateChild(editing.value, body)
    else await api.addChild(body)
    adding.value = false
    editing.value = null
    await auth.loadChildren()
    loadSummaries()
  } catch (e) {
    handle(e)
  } finally {
    busy.value = false
  }
}

async function removeChild(child) {
  if (!window.confirm(t('parent.confirmDelete', { name: child.display_name }))) return
  try {
    await api.deleteChild(child.id)
    await auth.loadChildren()
  } catch (e) {
    handle(e)
  }
}

async function saveCountry() {
  try {
    auth.setUser(await api.updateMe({ country: country.value }))
    notice.value = auth.user.currency_locked
      ? `${t('parent.countrySaved')} ${t('parent.currencyLocked', { currency: auth.user.currency })}`
      : t('parent.countrySaved')
  } catch (e) {
    handle(e)
  }
}

async function savePin(remove = false) {
  pinFields.value = {}
  error.value = ''
  try {
    auth.setUser(remove ? await api.removePin(pinForm.value.password) : await api.setPin(pinForm.value.pin, pinForm.value.password))
    notice.value = remove ? t('parent.pinRemoved') : t('parent.pinSaved')
    pinForm.value = { pin: '', password: '' }
  } catch (e) {
    if (e.locked) return handle(e)
    error.value = errorText(e)
    pinFields.value = e.fields || {}
  }
}

async function goPractice() {
  router.push({ name: 'who' })
}

async function logout() {
  await auth.logout()
  router.push('/')
}
</script>

<template>
  <!-- after logout/deletion the user is gone before navigation finishes -->
  <template v-if="auth.user">
  <div class="parent-head">
    <h1>{{ t('parent.title') }}</h1>
    <div class="toolbar-actions">
      <button type="button" class="btn primary" @click="goPractice">🎒 {{ t('parent.goPractice') }}</button>
      <button type="button" class="btn ghost small" @click="logout">{{ t('auth.logout') }}</button>
    </div>
  </div>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="notice" class="notice" role="status">{{ notice }}</p>

  <section aria-labelledby="kids-title">
    <h2 id="kids-title">{{ t('parent.kids') }}</h2>
    <div class="kid-grid">
      <article v-for="c in auth.children" :key="c.id" class="card kid-card" :style="{ '--tile': `var(--${c.color})` }">
        <ChildForm
          v-if="editing === c.id" :child="c" :busy="busy" :fields="fields"
          @save="saveChild" @cancel="editing = null"
        />
        <template v-else>
          <div class="kid-head">
            <span class="kid-avatar" aria-hidden="true">{{ c.avatar }}</span>
            <div>
              <h3>{{ c.display_name }}</h3>
              <span class="muted">{{ gradeName(c.grade) }}</span>
            </div>
          </div>
          <div v-if="summaries[c.id]" class="kid-week">
            <strong>{{ t('parent.week') }}:</strong>{{ ' ' }}
            <template v-if="summaries[c.id].totals.worksheets">
              {{ summaries[c.id].totals.worksheets }} {{ t('parent.sheets') }} ·
              {{ summaries[c.id].totals.accuracy }}% {{ t('parent.accuracy') }} ·
              {{ summaries[c.id].totals.minutes }} {{ t('parent.minutes') }}
              <span v-if="summaries[c.id].streak > 1" class="streak">🔥 {{ t('parent.streak', { n: summaries[c.id].streak }) }}</span>
            </template>
            <span v-else class="muted">{{ t('parent.noActivity') }}</span>
          </div>
          <div class="kid-actions">
            <RouterLink :to="`/parent/children/${c.id}`" class="btn ghost small">📊 {{ t('parent.stats') }}</RouterLink>
            <button type="button" class="btn ghost small" @click="editing = c.id; adding = false">✏️ {{ t('parent.editChild') }}</button>
            <button type="button" class="btn ghost small danger" @click="removeChild(c)">🗑️ {{ t('parent.deleteChild') }}</button>
          </div>
        </template>
      </article>

      <article v-if="adding" class="card kid-card">
        <h3>{{ t('parent.addChild') }}</h3>
        <ChildForm :busy="busy" :fields="fields" @save="saveChild" @cancel="adding = false" />
      </article>
      <button
        v-else-if="auth.children.length < maxChildren" type="button" class="card kid-add"
        @click="adding = true; editing = null; fields = {}"
      >
        <span aria-hidden="true">➕</span> {{ t('parent.addChild') }}
      </button>
      <p v-else-if="auth.plan === 'free'" class="card muted">
        {{ t('plan.limitKids', { n: maxChildren }) }} <RouterLink to="/pricing">{{ t('pricing.choose') }} →</RouterLink>
      </p>
      <p v-else class="muted">{{ t('parent.limit', { n: maxChildren }) }}</p>
    </div>
  </section>

  <section aria-labelledby="print-title">
    <h2 id="print-title">🖨️ {{ t('nav.print') }}</h2>
    <RouterLink to="/printables" class="btn primary">{{ t('bundles.title') }}</RouterLink>
    <RouterLink to="/print" class="btn ghost">{{ t('parent.printables') }}</RouterLink>
  </section>

  <section aria-labelledby="settings-title">
    <h2 id="settings-title">{{ t('parent.settings') }}</h2>
    <div class="features">
      <InstallCard />
      <PlanCard />
      <div class="card">
        <h3>{{ t('parent.account') }}</h3>
        <p>{{ auth.user.email }}</p>
        <form class="inline-form" @submit.prevent="saveCountry">
          <label class="field">
            <span>{{ t('auth.country') }}</span>
            <select v-model="country">
              <option value="US">{{ t('country.US') }}</option>
              <option value="CA">{{ t('country.CA') }}</option>
            </select>
          </label>
          <button type="submit" class="btn ghost small">{{ t('child.save') }}</button>
        </form>
        <ProvincePicker v-if="country === 'CA'" />
      </div>
      <div class="card">
        <h3>🔒 {{ t('parent.pinTitle') }}</h3>
        <p class="muted">{{ auth.user.has_pin ? t('parent.pinOn') : t('parent.pinOff') }}</p>
        <form class="form" @submit.prevent="savePin(false)">
          <label class="field">
            <span>{{ t('parent.newPin') }}</span>
            <input v-model="pinForm.pin" inputmode="numeric" maxlength="4" pattern="\d{4}" autocomplete="off" />
            <small v-if="pinFields.pin" class="field-error">{{ pinFields.pin }}</small>
          </label>
          <label class="field">
            <span>{{ t('parent.currentPassword') }}</span>
            <input v-model="pinForm.password" type="password" autocomplete="current-password" />
            <small v-if="pinFields.password" class="field-error">{{ pinFields.password }}</small>
          </label>
          <div class="form-actions">
            <button type="submit" class="btn primary small">{{ t('parent.setPin') }}</button>
            <button v-if="auth.user.has_pin" type="button" class="btn ghost small" @click="savePin(true)">{{ t('parent.removePin') }}</button>
          </div>
        </form>
      </div>
    </div>
  </section>
  <section aria-labelledby="delete-title">
    <div class="card danger-zone">
      <h3 id="delete-title">{{ t('deleteAccount.title') }}</h3>
      <p class="muted small">{{ t('deleteAccount.text') }}</p>
      <form class="inline-form" @submit.prevent="deleteAccount">
        <label class="field">
          <span>{{ t('deleteAccount.password') }}</span>
          <input v-model="deletePassword" type="password" autocomplete="current-password" required />
        </label>
        <button type="submit" class="btn ghost small danger">{{ t('deleteAccount.button') }}</button>
      </form>
    </div>
  </section>
  </template>
</template>
