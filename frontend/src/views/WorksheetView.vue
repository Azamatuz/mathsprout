<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import ProblemCard from '../components/ProblemCard.vue'
import SheetFooter from '../components/SheetFooter.vue'
import SheetHeader from '../components/SheetHeader.vue'
import { usePrefs } from '../stores/prefs.js'
import { gradeName, t } from '../strings.js'
import { saveDemoResults } from '../utils/demo.js'
import { formatDuration } from '../utils/format.js'
import { isPaused, newTimer, pause, pausedMs, practiceSeconds, resume } from '../utils/practiceTimer.js'
import { clearDraft, loadDraft, saveDraft } from '../utils/sheetDraft.js'

const route = useRoute()
const router = useRouter()
const prefs = usePrefs()

const ws = ref(null)
const answers = ref([])
const error = ref('')
const submitting = ref(false)
const timer = ref(null)
const now = ref(Date.now())
let ticker = null
let loadId = 0   // a newer load (another sheet) makes older ones stale

const elapsed = computed(() => (timer.value ? practiceSeconds(timer.value, now.value) : 0))
const paused = computed(() => !!timer.value && isPaused(timer.value))
const blanks = computed(() => answers.value.filter((a) => !String(a).trim()).length)

async function load() {
  const mine = ++loadId
  error.value = ''
  try {
    const data = await api.worksheet(route.params.id)
    if (mine !== loadId) return
    if (data.submitted) {
      clearDraft(data.id)
      router.replace({ name: 'results', params: { id: data.id } })
      return
    }
    // A reload keeps what was typed (and the pauses) from this tab.
    const draft = loadDraft(data.id, data.problems.length)
    answers.value = draft ? draft.answers : data.problems.map(() => '')
    ws.value = data
    // The timer starts when the kid first sees the problems.
    const started = await api.start(data.id)
    if (mine !== loadId) return
    timer.value = { ...newTimer(new Date(started.started_at).getTime()), ...(draft && { pausedMs: draft.pausedMs, pausedAt: draft.pausedAt }) }
    now.value = Date.now()
    ticker = setInterval(() => (now.value = Date.now()), 1000)
    await nextTick()
    if (!paused.value) focusAnswer(draft ? Math.max(0, answers.value.findIndex((a) => !String(a).trim())) : 0)
  } catch (e) {
    if (mine !== loadId) return
    error.value = e.status === 404 ? t('errors.notFound') : e.status === 0 ? t('errors.network') : t('errors.generic')
  }
}

function keepDraft() {
  if (ws.value && timer.value) saveDraft(ws.value.id, { answers: answers.value, pausedMs: timer.value.pausedMs, pausedAt: timer.value.pausedAt })
}
watch(answers, keepDraft, { deep: true })

function togglePause() {
  const at = Date.now()
  timer.value = paused.value ? resume(timer.value, at) : pause(timer.value, at)
  now.value = at
  keepDraft()
  if (!paused.value) nextTick(() => focusAnswer(Math.max(0, answers.value.findIndex((a) => !String(a).trim()))))
}

function focusAnswer(index) {
  const el = document.querySelector(`[data-answer-index="${index}"]`)
  if (el) el.focus()
  else document.querySelector('.check-button')?.focus()
}

async function submit() {
  if (blanks.value > 0 && !window.confirm(t('worksheet.unanswered', { n: blanks.value }))) return
  submitting.value = true
  try {
    const pausedSeconds = Math.round(pausedMs(timer.value, Date.now()) / 1000)
    const results = await api.submit(ws.value.id, answers.value, pausedSeconds)
    clearDraft(ws.value.id)
    // Visitors' demo sheets aren't stored on the server, so keep the results in this tab.
    if (ws.value.demo) saveDemoResults(ws.value.id, { ...ws.value, ...results, submitted: true })
    router.push({ name: 'results', params: { id: ws.value.id } })
  } catch (e) {
    if (e.status === 409) {
      clearDraft(ws.value.id)
      router.push({ name: 'results', params: { id: ws.value.id } })
    }
    else error.value = e.status === 0 ? t('errors.network') : t('errors.generic')
    submitting.value = false
  }
}

function print() {
  window.print()
}

watch(() => route.params.id, () => {
  clearInterval(ticker)
  ws.value = null
  timer.value = null
  load()
}, { immediate: true })
onBeforeUnmount(() => clearInterval(ticker))
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <template v-if="ws">
    <div class="sheet-toolbar no-print">
      <div>
        <RouterLink :to="`/practice/${ws.skill.grade}`" class="back">← {{ gradeName(ws.skill.grade) }}</RouterLink>
        <h1 class="sheet-h1">{{ ws.skill.title }}</h1>
        <p v-if="ws.is_retry" class="muted">🎯 {{ t('worksheet.retrySheet') }}</p>
      </div>
      <div class="toolbar-actions">
        <span v-if="!prefs.hideTimer" class="timer" role="timer" :aria-label="t('worksheet.timer')">
          ⏱️ {{ formatDuration(elapsed) }}
        </span>
        <button type="button" class="btn ghost small" :aria-pressed="paused" @click="togglePause">
          {{ paused ? `▶ ${t('worksheet.resume')}` : `⏸ ${t('worksheet.pause')}` }}
        </button>
        <button type="button" class="btn ghost small" @click="prefs.toggleTimer()">
          {{ prefs.hideTimer ? t('worksheet.showTimer') : t('worksheet.hideTimer') }}
        </button>
        <button type="button" class="btn ghost small" @click="print">🖨️ {{ t('worksheet.print') }}</button>
      </div>
    </div>

    <SheetHeader :skill="ws.skill" :show-grade="prefs.showGradeOnPrint" />

    <div v-if="paused" class="card paused-card no-print" role="status">
      <p class="paused-title">⏸ {{ t('worksheet.pausedTitle') }}</p>
      <p class="muted">{{ t('worksheet.pausedText') }}</p>
      <button type="button" class="btn primary big" @click="togglePause">▶ {{ t('worksheet.resume') }}</button>
    </div>

    <form class="sheet" :class="{ 'is-paused': paused }" :inert="paused || undefined" @submit.prevent="submit">
      <div class="problem-grid">
        <ProblemCard
          v-for="(p, i) in ws.problems" :key="p.index"
          v-model="answers[i]" :problem="p" mode="input"
          @next="focusAnswer(i + 1)"
        />
      </div>
      <div class="submit-row no-print">
        <button type="submit" class="btn primary big check-button" :disabled="submitting">
          ✔ {{ t('worksheet.check') }}
        </button>
      </div>
    </form>

    <SheetFooter print-only :code="prefs.showGradeOnPrint ? ws.code : ws.id.slice(0, 8)" />
  </template>
</template>
