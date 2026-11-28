<script setup>
// Paper header: title, grade (optional), and Name / Date / Time lines.
// Hidden on screen unless `onScreen` is set (print preview page).
import { gradeName, t } from '../strings.js'

defineProps({
  skill: { type: Object, required: true },
  onScreen: { type: Boolean, default: false },
  answerKey: { type: Boolean, default: false },
  showGrade: { type: Boolean, default: true },
})
</script>

<template>
  <header :class="['sheet-header', onScreen ? 'on-screen' : 'print-only']">
    <div class="sheet-title">
      <strong>{{ skill.title }}</strong>
      <span>
        <template v-if="showGrade">{{ gradeName(skill.grade) }}</template>
        <template v-if="showGrade && answerKey"> · </template>
        <template v-if="answerKey">{{ t('sheet.answerKey') }}</template>
      </span>
    </div>
    <div v-if="!answerKey" class="sheet-lines">
      <span>{{ t('sheet.name') }}: <i></i></span>
      <span>{{ t('sheet.date') }}: <i class="short"></i></span>
      <span>{{ t('sheet.time') }}: <i class="short"></i></span>
    </div>
  </header>
</template>
