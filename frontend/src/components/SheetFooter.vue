<script setup>
// Footer on every printed sheet: our name + web address (that's how free
// printables pay for themselves) and the sheet code.
import { t } from '../strings.js'
import BrandLogo from './BrandLogo.vue'

defineProps({
  code: { type: String, required: true },
  printOnly: { type: Boolean, default: false },
})
const site = window.location.host
</script>

<template>
  <footer :class="['sheet-footer', { 'print-only': printOnly }]">
    <span class="sheet-brand"><BrandLogo :size="14" /> {{ t('sheet.brand', { name: t('app.name'), site }) }}</span>
    <span>{{ t('sheet.code') }}: {{ code }}</span>
  </footer>
</template>
