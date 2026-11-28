<script setup>
import { UPDATED, terms } from '../content/legal.js'
</script>

<template>
  <article class="card legal">
    <h1>Terms of use</h1>
    <p class="muted small">Last updated {{ UPDATED }} · Draft: pending legal review</p>
    <section v-for="s in terms" :key="s.h">
      <h2>{{ s.h }}</h2>
      <p v-for="(para, i) in s.p" :key="i">{{ para }}</p>
    </section>
  </article>
</template>
