<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api.js'
import { useAuth } from '../stores/auth.js'
import { usePrefs } from '../stores/prefs.js'
import { errorText, gradeName, t } from '../strings.js'
import { strandStyle } from '../utils/strands.js'
import { outcomeFor } from '../utils/outcomes.js'
import LimitNotice from '../components/LimitNotice.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuth()
const prefs = usePrefs()

const GRADES = ['K', '1', '2', '3', '4', '5', '6', '7', '8']
const grade = computed(() => String(route.params.grade).toUpperCase())
const child = computed(() => auth.activeChild)
const strands = ref([])
const stars = ref({}) // skill id -> best stars for the active child
const loading = ref(true)
const creating = ref(null)
const error = ref('')
const limitCode = ref('') // today's free sheet / sample used up

async function load() {
  loading.value = true
  error.value = ''
  try {
    const data = await api.skills(grade.value, prefs.current)
    strands.value = data.grades[0]?.strands || []
  } catch (e) {
    error.value = errorText(e)
    strands.value = []
  } finally {
    loading.value = false
  }
}
watch([grade, () => prefs.current], load, { immediate: true })

// A province's code only for Canadian families who picked a province we've checked.
const outcome = (skill) => outcomeFor(skill, prefs.current, prefs.province)

async function loadStars() {
  stars.value = {}
  if (!child.value) return
  try {
    const s = await api.stats(child.value.id, 'all')
    stars.value = Object.fromEntries(s.per_skill.map((r) => [r.skill_id, r.best_stars]))
  } catch {
    /* stars are a nice-to-have */
  }
}
watch(() => child.value?.id, loadStars, { immediate: true })

async function start(skill) {
  creating.value = skill.id
  error.value = ''
  try {
    const body = { skill_id: skill.id, country: prefs.current }
    if (child.value) body.child_id = child.value.id
    const ws = await api.createWorksheet(body)
    router.push({ name: 'worksheet', params: { id: ws.id } })
  } catch (e) {
    if (['daily_limit', 'sample_limit'].includes(e.code)) limitCode.value = e.code
    else error.value = errorText(e)
    creating.value = null
  }
}
</script>

<template>
  <h1>{{ child ? t('skills.hello', { name: child.display_name }) : t('skills.title') }}</h1>
  <p class="muted">{{ t('skills.browse') }}</p>

  <nav class="grade-tabs" aria-label="Grades">
    <RouterLink
      v-for="g in GRADES" :key="g" :to="`/practice/${g}`"
      :class="['grade-tab', { active: g === grade, mine: child && g === child.grade }]"
      :aria-current="g === grade ? 'page' : undefined" :title="gradeName(g)"
    >{{ g }}</RouterLink>
  </nav>

  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <LimitNotice v-if="limitCode" :code="limitCode" />
  <p v-if="loading" class="muted">…</p>
  <p v-else-if="!strands.length && !error" class="card empty">{{ t('skills.none') }}</p>

  <section v-for="s in strands" :key="s.strand" class="strand" :style="{ '--strand': strandStyle(s.strand).color }">
    <h2 class="strand-title"><span aria-hidden="true">{{ strandStyle(s.strand).icon }}</span> {{ s.strand }}</h2>
    <div class="skill-grid">
      <div v-for="skill in s.skills" :key="skill.id" class="skill-item">
        <button type="button" class="skill-button" :disabled="!!creating" @click="start(skill)">
          <span class="skill-title">{{ skill.title }}
            <span
              v-if="outcome(skill)" class="tag outcome-tag"
              :title="t('outcome.title', { ...outcome(skill), provName: t(`province.names.${prefs.province}`) })"
            >{{ t('outcome.tag', { ...outcome(skill), prov: prefs.province }) }}</span>
          </span>
          <span class="skill-desc">{{ creating === skill.id ? t('skills.loading') : skill.description }}</span>
          <span v-if="child" class="skill-stars" :aria-label="`${stars[skill.id] || 0} of 3 stars`">
            <span v-for="i in 3" :key="i" :class="['mini-star', { on: i <= (stars[skill.id] || 0) }]" aria-hidden="true">★</span>
          </span>
        </button>
        <RouterLink class="skill-print" :to="{ name: 'print-builder', query: { grade, skill: skill.id } }">
          🖨️ <span class="visually-hidden">{{ skill.title }}:</span> {{ t('skills.printable') }}
        </RouterLink>
      </div>
    </div>
  </section>
</template>
