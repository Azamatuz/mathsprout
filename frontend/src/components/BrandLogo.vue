<script setup>
// The logo: a canola flower. Its four petals form a cross, so the flower itself is the
// plus sign (canola's plant family was named Cruciferae, "cross-bearing").
// The artwork lives only in frontend/public: logo.svg is the full mark (28 px and up:
// header, loading screen, Django pages), favicon.svg the same flower redrawn on a 16-pixel grid
// for small sizes (the 14 px logo on printed sheets). alt="" because the brand name is always
// written next to it.
import { computed } from 'vue'

const props = defineProps({ size: { type: [Number, String], default: 28 } })
const src = computed(() => (Number(props.size) <= 20 ? '/favicon.svg' : '/logo.svg'))
</script>

<template>
  <img :src="src" alt="" class="brand-logo" :width="size" :height="size" />
</template>
