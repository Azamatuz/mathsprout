<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { usePrefs } from '../stores/prefs.js'
import { errorText, gradeName, t } from '../strings.js'
import LimitNotice from '../components/LimitNotice.vue'

const route = useRoute()
const router = useRouter()
const prefs = usePrefs()
const auth = useAuth()

const grades = ref([])
const grade = ref(String(route.query.grade || 'K').toUpperCase())
const skillId = ref(String(route.query.skill || ''))
const count = ref(12)
// Answer keys and 20/30 problems: Premium families and teachers (checked by the server too).
const keyAllowed = computed(() => auth.limits.answer_keys && auth.unlocked)
const withKey = ref(auth.limits.answer_keys && auth.unlocked)
const countAllowed = (n) => auth.limits.print_counts.includes(n)
const busy = ref(false)
const error = ref('')
const limitCode = ref('') // today's free sheet / sample used up

const available = computed(() => grades.value.filter((g) => g.available))
const skills = computed(() => {
  const g = grades.value.find((x) => x.grade === grade.value)
  return g ? g.strands.flatMap((s) => s.skills.map((sk) => ({ ...sk, strand: s.strand }))) : []
})

async function load() {
  try {
    grades.value = (await api.allGrades(prefs.current)).grades
  } catch (e) {
    error.value = e.status === 0 ? t('errors.network') : t('errors.generic')
  }
}
watch(() => prefs.current, load, { immediate: true })

// Keep the selected skill valid for the selected grade.
watch(skills, (list) => {
  if (list.length && !list.some((s) => s.id === skillId.value)) skillId.value = list[0].id
})

async function make() {
  busy.value = true
  error.value = ''
  try {
    const ws = await api.createWorksheet({
      skill_id: skillId.value, mode: 'print', num_problems: count.value, country: prefs.current,
    })
    router.push({ name: 'print', params: { id: ws.id }, query: withKey.value && keyAllowed.value ? { key: '1' } : {} })
  } catch (e) {
    if (['daily_limit', 'sample_limit'].includes(e.code)) limitCode.value = e.code
    else error.value = e.status === 403 ? e.message : errorText(e)
    busy.value = false
  }
}
</script>

<template>
  <h1>{{ t('printBuilder.title') }}</h1>
  <p class="muted">{{ t('printBuilder.text') }}</p>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <LimitNotice v-if="limitCode" :code="limitCode" />

  <form class="card form" @submit.prevent="make">
    <label class="field">
      <span>{{ t('grade.label') }}</span>
      <select v-model="grade">
        <option v-for="g in available" :key="g.grade" :value="g.grade">{{ gradeName(g.grade) }}</option>
      </select>
    </label>
    <label class="field">
      <span>{{ t('printBuilder.skill') }}</span>
      <select v-model="skillId">
        <option v-for="s in skills" :key="s.id" :value="s.id">{{ s.strand }} — {{ s.title }}</option>
      </select>
    </label>
    <fieldset class="field">
      <legend>{{ t('printBuilder.count') }}</legend>
      <div class="segmented">
        <label v-for="n in [12, 20, 30]" :key="n" :class="{ on: count === n, disabled: !countAllowed(n) }">
          <input v-model="count" type="radio" name="count" :value="n" :disabled="!countAllowed(n)" /> {{ n }}
        </label>
      </div>
      <small v-if="!countAllowed(30)" class="muted">{{ t('printBuilder.countLocked') }}</small>
    </fieldset>
    <label class="check">
      <input
        type="checkbox" :checked="prefs.showGradeOnPrint"
        @change="prefs.setShowGradeOnPrint($event.target.checked)"
      />
      {{ t('printBuilder.showGrade') }}
    </label>
    <label v-if="keyAllowed" class="check">
      <input v-model="withKey" type="checkbox" /> {{ t('printBuilder.key') }}
    </label>
    <p v-else class="muted">
      <template v-if="!auth.isAuthed">{{ t('printBuilder.keySignup') }} <RouterLink to="/signup">{{ t('nav.signup') }}</RouterLink></template>
      <template v-else-if="!auth.limits.answer_keys">{{ t('printBuilder.keyPremium') }} <RouterLink to="/pricing">{{ t('nav.pricing') }}</RouterLink></template>
      <template v-else>{{ t('printBuilder.keyLocked') }}</template>
    </p>
    <p class="muted small">🌱 {{ t('printBuilder.brandNote') }}</p>
    <button type="submit" class="btn primary" :disabled="busy || !skillId">🖨️ {{ t('printBuilder.make') }}</button>
  </form>
</template>
