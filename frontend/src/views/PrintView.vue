<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api.js'
import ProblemCard from '../components/ProblemCard.vue'
import SheetFooter from '../components/SheetFooter.vue'
import SheetHeader from '../components/SheetHeader.vue'
import { usePrefs } from '../stores/prefs.js'
import { t } from '../strings.js'

const route = useRoute()
const prefs = usePrefs()
const data = ref(null)
const error = ref('')
const wantKey = computed(() => route.query.key === '1')

async function load() {
  error.value = ''
  try {
    data.value = await api.print(route.params.id, wantKey.value)
  } catch (e) {
    error.value = e.status === 404 ? t('errors.notFound') : t('errors.generic')
  }
}
watch(() => [route.params.id, wantKey.value], load, { immediate: true })

// The normal sheet code starts with the skill id ("g2.add..."), which gives the
// grade away; with the grade hidden, show the neutral worksheet id instead.
const code = computed(() => (prefs.showGradeOnPrint ? data.value.code : data.value.id.slice(0, 8)))

function print() {
  window.print()
}
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>

  <template v-if="data">
    <div class="sheet-toolbar no-print">
      <RouterLink :to="{ name: 'print-builder', query: { grade: data.skill.grade, skill: data.skill.id } }" class="back">
        ← {{ t('printBuilder.another') }}
      </RouterLink>
      <div class="toolbar-actions">
        <label class="check">
          <input
            type="checkbox" :checked="prefs.showGradeOnPrint"
            @change="prefs.setShowGradeOnPrint($event.target.checked)"
          />
          {{ t('printBuilder.showGrade') }}
        </label>
        <button type="button" class="btn primary" @click="print">🖨️ {{ t('printBuilder.print') }}</button>
      </div>
    </div>

    <div class="paper">
      <SheetHeader :skill="data.skill" on-screen :show-grade="prefs.showGradeOnPrint" />
      <div class="problem-grid paper-grid">
        <ProblemCard v-for="p in data.problems" :key="p.index" :problem="p" mode="print" />
      </div>
      <SheetFooter :code="code" />
    </div>

    <div v-if="data.answer_key" class="paper answer-key-page">
      <SheetHeader :skill="data.skill" on-screen answer-key :show-grade="prefs.showGradeOnPrint" />
      <div class="problem-grid paper-grid">
        <ProblemCard
          v-for="p in data.problems" :key="p.index"
          :problem="p" mode="key" :key-value="data.answer_key[p.index]"
        />
      </div>
      <SheetFooter :code="code" />
    </div>
  </template>
</template>
