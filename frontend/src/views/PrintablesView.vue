<script setup>
// "My printables": ready-made bundles for parents (behind the parent PIN) and teachers.
// This page is the library families come back to; bundles never expire and print the
// same every time (see backend/practice/bundles.py).
import { onMounted, ref } from 'vue'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { errorText, t } from '../strings.js'
import { money } from '../utils/pricing.js'

const auth = useAuth()
const list = ref([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    list.value = (await api.bundles()).bundles
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section class="hero">
    <h1>🖨️ {{ t('bundles.title') }}</h1>
    <p class="lead">{{ t('bundles.text') }}</p>
  </section>

  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="loading" class="page-loading" role="status"><span class="spinner" aria-hidden="true"></span> {{ t('app.loading') }}</p>

  <div class="features">
    <article v-for="b in list" :key="b.id" class="card bundle-card">
      <p class="bundle-meta">
        <span>{{ t(b.grades.includes('-') ? 'bundles.grades' : 'bundles.grade', { grades: b.grades }) }} · {{ t('bundles.sheets', { n: b.sheets }) }}</span>
        <span v-if="b.free" class="tag">{{ t('bundles.free') }}</span>
        <span v-else class="tag">{{ t('bundles.premium') }}</span>
      </p>
      <h2 class="bundle-title">{{ t(`bundles.items.${b.id}.title`) }}</h2>
      <p>{{ t(`bundles.items.${b.id}.text`) }}</p>
      <p v-if="b.outcome_provinces?.length" class="muted small">{{ t('bundles.outcomeNote') }}</p>
      <p v-if="b.price && !b.unlocked" class="muted small">{{ t('bundles.oneTime', { price: money(b.price.cents, b.price.currency) }) }}</p>
      <div v-if="b.unlocked" class="bundle-actions">
        <RouterLink :to="{ name: 'bundle-print', params: { id: b.id } }" class="btn primary">
          {{ t('bundles.printSheets') }}
        </RouterLink>
        <RouterLink :to="{ name: 'bundle-print', params: { id: b.id }, query: { key: '1' } }" class="btn ghost">
          {{ t('bundles.printKey') }}
        </RouterLink>
      </div>
      <p v-else class="muted">
        {{ t('bundles.locked') }}
        <RouterLink v-if="!auth.isTeacher" to="/pricing">{{ t('pricing.choose') }} →</RouterLink>
      </p>
    </article>
  </div>

  <p class="muted small center">{{ t('bundles.pdfHint') }}</p>
</template>
