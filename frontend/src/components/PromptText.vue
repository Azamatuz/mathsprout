<script setup>
// Renders prompt text, drawing "a/b" as a stacked fraction and "^n" as a superscript.
import { computed } from 'vue'
import { tokenize } from '../utils/format.js'

const props = defineProps({ text: { type: String, required: true } })
const tokens = computed(() => tokenize(props.text))
</script>

<template>
  <span class="prompt-text">
    <template v-for="(tok, i) in tokens" :key="i">
      <span v-if="tok.type === 'frac'" class="frac" :aria-label="`${tok.num} over ${tok.den}`">
        <span class="frac-num">{{ tok.num }}</span>
        <span class="frac-den">{{ tok.den }}</span>
      </span>
      <sup v-else-if="tok.type === 'sup'" class="power">{{ tok.value }}</sup>
      <template v-else>{{ tok.value }}</template>
    </template>
  </span>
</template>
