<script setup>
// One bundle, ready to print (or "Save as PDF" in the print dialog).
// Worksheets and the answer key are printed separately (?key=1), so a parent can hand
// out the sheets and keep the key.
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api.js'
import ProblemCard from '../components/ProblemCard.vue'
import SheetFooter from '../components/SheetFooter.vue'
import SheetHeader from '../components/SheetHeader.vue'
import { errorText, t } from '../strings.js'

const route = useRoute()
const data = ref(null)
const error = ref('')
const wantKey = computed(() => route.query.key === '1')

async function load() {
  error.value = ''
  data.value = null
  try {
    data.value = await api.bundle(route.params.id, wantKey.value)
  } catch (e) {
    error.value = e.code === 'plan_limit' ? t('bundles.locked') : e.status === 404 ? t('errors.notFound') : errorText(e)
  }
}
watch(() => [route.params.id, wantKey.value], load, { immediate: true })

// In the Saskatchewan Grade 7 pack every sheet is Grade 7 work (some skills start in
// earlier grades, e.g. decimals), so the header says the pack's grade.
function headerSkill(s) {
  return data.value?.sk_aligned ? { ...s.skill, grade: data.value.grades } : s.skill
}

function print() {
  window.print()
}
</script>

<template>
  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <p v-if="!data && !error" class="page-loading" role="status"><span class="spinner" aria-hidden="true"></span> {{ t('app.loading') }}</p>

  <template v-if="data">
    <div class="sheet-toolbar no-print">
      <div>
        <RouterLink :to="{ name: 'printables' }" class="back">← {{ t('bundles.title') }}</RouterLink>
        <h1 class="sheet-h1">{{ t(`bundles.items.${data.id}.title`) }}</h1>
        <p class="muted">{{ wantKey ? t('bundles.keyOnly') : t('bundles.sheetsOnly', { n: data.sheets.length }) }}</p>
      </div>
      <div class="toolbar-actions">
        <RouterLink
          :to="{ name: 'bundle-print', params: { id: data.id }, query: wantKey ? {} : { key: '1' } }"
          class="btn ghost"
        >{{ wantKey ? t('bundles.printSheets') : t('bundles.printKey') }}</RouterLink>
        <button type="button" class="btn primary" @click="print">🖨️ {{ t('bundles.printAll') }}</button>
      </div>
    </div>

    <template v-if="!wantKey">
      <div v-for="s in data.sheets" :key="s.number" class="paper bundle-page">
        <SheetHeader :skill="headerSkill(s)" on-screen />
        <p v-if="s.skill.sk" class="sk-line">{{ t('sk.sheetLine', s.skill.sk) }}</p>
        <div class="problem-grid paper-grid">
          <ProblemCard v-for="p in s.problems" :key="p.index" :problem="p" mode="print" />
        </div>
        <SheetFooter :code="s.code" />
      </div>
    </template>
    <template v-else>
      <div v-for="s in data.sheets" :key="s.number" class="paper bundle-page">
        <SheetHeader :skill="headerSkill(s)" on-screen answer-key />
        <p v-if="s.skill.sk" class="sk-line">{{ t('sk.sheetLine', s.skill.sk) }}</p>
        <div class="problem-grid paper-grid">
          <ProblemCard
            v-for="p in s.problems" :key="p.index"
            :problem="p" mode="key" :key-value="s.answer_key[p.index]"
          />
        </div>
        <SheetFooter :code="s.code" />
      </div>
    </template>
  </template>
</template>
