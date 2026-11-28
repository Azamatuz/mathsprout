<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import DailyBars from '../components/DailyBars.vue'
import { useAuth } from '../stores/auth.js'
import { errorText, gradeName, t } from '../strings.js'
import { formatDuration } from '../utils/format.js'

const route = useRoute()
const router = useRouter()

const range = ref('7d')
const data = ref(null)
const error = ref('')
const auth = useAuth()
// The free plan shows 7 days only (the server enforces it too).
const RANGES = computed(() =>
  auth.limits.stats_days ? [['7d', 'stats.range7']] : [['7d', 'stats.range7'], ['30d', 'stats.range30'], ['all', 'stats.rangeAll']],
)

async function load() {
  error.value = ''
  try {
    data.value = await api.stats(route.params.id, range.value)
  } catch (e) {
    if (e.status === 404) router.replace({ name: 'parent' })
    else error.value = errorText(e)
  }
}
watch([() => route.params.id, range], load, { immediate: true })

const tiles = computed(() => {
  if (!data.value) return []
  const s = data.value.totals
  return [
    [t('stats.worksheets'), s.worksheets],
    [t('stats.problems'), s.problems],
    [t('stats.accuracy'), s.accuracy == null ? '–' : `${s.accuracy}%`],
    [t('stats.minutes'), s.minutes],
    [t('stats.streak'), data.value.streak],
  ]
})

function when(iso) {
  return new Date(iso).toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' })
}
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <template v-if="data">
    <RouterLink to="/parent" class="back">← {{ t('parent.title') }}</RouterLink>
    <div class="parent-head">
      <h1><span aria-hidden="true">{{ data.child.avatar }}</span> {{ t('stats.title', { name: data.child.display_name }) }}</h1>
      <div class="segmented" role="radiogroup" aria-label="Time range">
        <label v-for="[key, label] in RANGES" :key="key" :class="{ on: range === key }">
          <input v-model="range" type="radio" name="range" :value="key" /> {{ t(label) }}
        </label>
      </div>
    </div>
    <p class="muted">{{ gradeName(data.child.grade) }}</p>
    <p v-if="auth.limits.stats_days" class="notice">
      {{ t('stats.limited') }} <RouterLink to="/pricing">{{ t('pricing.choose') }} →</RouterLink>
    </p>

    <div class="stat-tiles">
      <div v-for="[label, value] in tiles" :key="label" class="card stat-tile">
        <span class="stat-value">{{ value }}</span>
        <span class="stat-label">{{ label }}</span>
      </div>
    </div>

    <section class="card">
      <DailyBars :days="data.daily" :title="t('stats.last14')" />
    </section>

    <section>
      <h2>{{ t('stats.bySkill') }}</h2>
      <p v-if="!data.per_skill.length" class="muted">{{ t('stats.none') }}</p>
      <div v-else class="table-wrap card">
        <table class="data-table">
          <thead>
            <tr>
              <th scope="col">{{ t('stats.skill') }}</th>
              <th scope="col" class="num">{{ t('stats.sheets') }}</th>
              <th scope="col" class="num">{{ t('stats.accuracy') }}</th>
              <th scope="col" class="num">{{ t('stats.best') }}</th>
              <th scope="col">{{ t('stats.stars') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in data.per_skill" :key="row.skill_id">
              <td>{{ row.title }} <span class="muted small">· {{ gradeName(row.grade) }}</span></td>
              <td class="num">{{ row.worksheets }}</td>
              <td class="num">{{ row.accuracy }}%</td>
              <td class="num">{{ row.best_time_seconds == null ? '–' : formatDuration(row.best_time_seconds) }}</td>
              <td :aria-label="`${row.best_stars} of 3 stars`">
                <span v-for="i in 3" :key="i" :class="['mini-star', { on: i <= row.best_stars }]" aria-hidden="true">★</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <section v-if="data.recent.length">
      <h2>{{ t('stats.recent') }}</h2>
      <ul class="recent-list">
        <li v-for="r in data.recent" :key="r.id" class="card recent-item">
          <span>
            <strong>{{ r.title }}</strong>
            <span v-if="r.is_retry" class="tag">{{ t('stats.retry') }}</span>
            <span class="muted small"> · {{ when(r.submitted_at) }}</span>
          </span>
          <span class="recent-score">{{ r.correct }}/{{ r.total }} · ⏱️ {{ formatDuration(r.duration_seconds) }}</span>
          <RouterLink :to="`/worksheet/${r.id}/results`" class="btn ghost small">{{ t('stats.view') }}</RouterLink>
        </li>
      </ul>
    </section>
  </template>
</template>
