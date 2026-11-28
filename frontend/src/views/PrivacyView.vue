<script setup>
import { UPDATED, privacy } from '../content/legal.js'
</script>

<template>
  <article class="card legal">
    <h1>Privacy policy</h1>
    <p class="muted small">Last updated {{ UPDATED }} · Draft: pending legal review</p>
    <section v-for="s in privacy" :key="s.h">
      <h2>{{ s.h }}</h2>
      <p v-for="(para, i) in s.p" :key="i">{{ para }}</p>
    </section>
  </article>
</template>
