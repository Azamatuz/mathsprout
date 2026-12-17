<script setup>
// The promise to parents, in plain words: no AI, no ads, no tracking.
// Keep it true: adding AI or ads anywhere (parent and teacher pages too) breaks it.
import { t } from '../strings.js'

defineProps({ compact: { type: Boolean, default: false } })
</script>

<template>
  <section :class="['card', 'trust', { compact }]" :aria-label="t('trust.label')">
    <ul class="trust-list">
      <li><span aria-hidden="true">🧠</span> <span>{{ t('trust.noAi') }}</span></li>
      <li><span aria-hidden="true">🚫</span> <span>{{ t('trust.noAds') }}</span></li>
      <li v-if="!compact"><span aria-hidden="true">✏️</span> <span>{{ t('trust.human') }}</span></li>
    </ul>
  </section>
</template>
