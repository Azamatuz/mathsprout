<script setup>
defineProps({ stars: { type: Number, required: true } })
</script>

<template>
  <div class="stars" role="img" :aria-label="`${stars} out of 3 stars`">
    <span v-for="i in 3" :key="i" :class="['star', { on: i <= stars }]" :style="{ animationDelay: `${i * 0.15}s` }">★</span>
  </div>
</template>
