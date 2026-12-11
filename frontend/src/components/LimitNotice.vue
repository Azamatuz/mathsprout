<script setup>
// Shown when today's free sheet (or a visitor's free sample) is used up. Written for
// the grown-up: no pressure on the child, no countdowns, no coins or gems.
import { t } from '../strings.js'

defineProps({ code: { type: String, required: true } })  // "daily_limit" | "sample_limit"
</script>

<template>
  <div class="card done-today" role="status">
    <template v-if="code === 'sample_limit'">
      <p><span aria-hidden="true">🌟</span> {{ t('limits.sampleDone') }}</p>
      <p class="limit-more">{{ t('limits.sampleMore') }}</p>
      <RouterLink to="/signup" class="btn primary">{{ t('limits.signUp') }}</RouterLink>
    </template>
    <template v-else>
      <p><span aria-hidden="true">🌟</span> {{ t('limits.dailyDone') }}</p>
      <p class="limit-more">{{ t('limits.dailyMore') }}</p>
      <RouterLink to="/pricing" class="btn ghost">{{ t('limits.seePlans') }}</RouterLink>
    </template>
  </div>
</template>
