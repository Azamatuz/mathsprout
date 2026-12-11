<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import ProblemCard from '../components/ProblemCard.vue'
import StarRow from '../components/StarRow.vue'
import { usePrefs } from '../stores/prefs.js'
import { errorText, t } from '../strings.js'
import { isDemoId, loadDemoResults, missedIndices } from '../utils/demo.js'
import { formatDuration, starsFor } from '../utils/format.js'
import LimitNotice from '../components/LimitNotice.vue'

const route = useRoute()
const router = useRouter()
const prefs = usePrefs()

const data = ref(null)
const limitCode = ref('') // today's free sheet / sample used up
const error = ref('')
const busy = ref(false)

const stars = computed(() => (data.value ? starsFor(data.value.score.correct, data.value.score.total) : 0))
const cheer = computed(() => ['results.practice', 'results.ok', 'results.good', 'results.great'][stars.value])
const confetti = Array.from({ length: 24 }, (_, i) => i)

async function load() {
  error.value = ''
  if (isDemoId(route.params.id)) {
    data.value = loadDemoResults(route.params.id)
    if (!data.value) router.replace({ name: 'worksheet', params: { id: route.params.id } })
    return
  }
  try {
    const d = await api.worksheet(route.params.id)
    if (!d.submitted) {
      router.replace({ name: 'worksheet', params: { id: d.id } })
      return
    }
    data.value = d
  } catch (e) {
    error.value = e.status === 404 ? t('errors.notFound') : t('errors.generic')
  }
}
watch(() => route.params.id, load, { immediate: true })

async function go(request) {
  busy.value = true
  limitCode.value = ''
  try {
    const ws = await request()
    router.push({ name: 'worksheet', params: { id: ws.id } })
  } catch (e) {
    if (['daily_limit', 'sample_limit'].includes(e.code)) limitCode.value = e.code
    else error.value = errorText(e)
    busy.value = false
  }
}

function newSheet() {
  const body = { skill_id: data.value.skill.id, country: prefs.current }
  if (data.value.child) body.child_id = data.value.child.id
  return go(() => api.createWorksheet(body))
}

function retryMissed() {
  const missed = data.value.demo ? missedIndices(data.value.results) : undefined
  return go(() => api.retry(data.value.id, missed))
}
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <LimitNotice v-if="limitCode" :code="limitCode" />

  <template v-if="data">
    <section class="card results-summary">
      <div v-if="stars === 3" class="confetti" aria-hidden="true">
        <span v-for="i in confetti" :key="i" :style="{ '--i': i }"></span>
      </div>
      <p class="muted">
        <template v-if="data.child">{{ data.child.avatar }} {{ data.child.display_name }} · </template>{{ data.skill.title }}
        <template v-if="data.is_retry"> · {{ t('stats.retry') }}</template>
      </p>
      <h1>{{ t(cheer) }}</h1>
      <StarRow :stars="stars" />
      <p class="score">{{ t('results.score', data.score) }}</p>
      <p class="muted">⏱️ {{ t('results.time', { time: formatDuration(data.duration_seconds) }) }}</p>
      <div class="result-actions">
        <button v-if="data.missed" type="button" class="btn primary" :disabled="busy" @click="retryMissed">
          🎯 {{ t('results.retry', { n: data.missed }) }}
        </button>
        <button type="button" :class="['btn', data.missed ? 'ghost' : 'primary']" :disabled="busy" @click="newSheet">🔄 {{ t('results.newSheet') }}</button>
        <RouterLink :to="`/practice/${data.skill.grade}`" class="btn ghost">📚 {{ t('results.otherSkill') }}</RouterLink>
      </div>
    </section>

    <p v-if="data.details_expired" class="card muted">{{ t('results.expired') }}</p>
    <div v-else class="problem-grid results">
      <ProblemCard v-for="r in data.results" :key="r.index" :problem="r" :result="r" mode="result" />
    </div>
  </template>
</template>
