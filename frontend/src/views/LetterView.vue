<script setup>
// One printable page a teacher can send home, inviting families to practise.
// No student information involved: families sign up on their own.
import { computed } from 'vue'
import { t, tl } from '../strings.js'

const site = computed(() => window.location.host)

function print() {
  window.print()
}
</script>

<template>
  <div class="sheet-toolbar no-print">
    <RouterLink to="/teacher" class="back">← {{ t('letter.back') }}</RouterLink>
    <button type="button" class="btn primary" @click="print">🖨️ {{ t('letter.print') }}</button>
  </div>
  <article class="paper letter">
    <h1>🌱 {{ t('letter.title') }}</h1>
    <p v-for="(para, i) in tl('letter.body', { site })" :key="i">{{ para }}</p>
    <p class="letter-url">{{ site }}</p>
    <p>{{ t('letter.signoff') }}</p>
    <p class="letter-sign">{{ t('letter.teacherLine') }} <i></i></p>
  </article>
</template>
