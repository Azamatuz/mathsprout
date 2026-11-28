<script setup>
import { t } from '../strings.js'
</script>

<template>
  <section class="card empty">
    <h1>🔍 {{ t('errors.notFound') }}</h1>
    <RouterLink to="/" class="btn primary">{{ t('errors.home') }}</RouterLink>
  </section>
</template>
