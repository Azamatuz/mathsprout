<script setup>
// The logo ("Plus Petals": a sunflower with a white plus in its seed-brown centre).
// The artwork lives only in frontend/public: logo.svg is the full mark (28 px and up:
// header, loading screen, Django pages), favicon.svg the simplified mark for small
// sizes (the 14 px logo on printed sheets). alt="" because the brand name is always
// written next to it.
import { computed } from 'vue'

const props = defineProps({ size: { type: [Number, String], default: 28 } })
const src = computed(() => (Number(props.size) <= 20 ? '/favicon.svg' : '/logo.svg'))
</script>

<template>
  <img :src="src" alt="" class="brand-logo" :width="size" :height="size" />
</template>
