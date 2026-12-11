<script setup>
// Shown when today's free sheet (or a visitor's free sample) is used up. Written for
// the grown-up: no pressure on the child, no countdowns, no coins or gems.
import { useAuth } from '../stores/auth.js'
import { t } from '../strings.js'

const auth = useAuth()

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
      <!-- The upgrade is for the grown-up only: not shown while a child is practising. -->
      <template v-if="auth.unlocked && !auth.activeChild">
        <p class="limit-more">{{ t('limits.dailyParent') }}</p>
        <RouterLink to="/pricing" class="btn ghost">{{ t('limits.seePlans') }}</RouterLink>
      </template>
    </template>
  </div>
</template>
