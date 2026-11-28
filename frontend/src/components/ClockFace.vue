<script setup>
// Analog clock drawn in SVG (prints cleanly in black and white).
import { computed } from 'vue'

const props = defineProps({
  hour: { type: Number, required: true },
  minute: { type: Number, required: true },
})

const numbers = Array.from({ length: 12 }, (_, i) => {
  const n = i + 1
  const angle = (n * 30 * Math.PI) / 180
  return { n, x: 50 + 36 * Math.sin(angle), y: 50 - 36 * Math.cos(angle) + 4 }
})
const ticks = Array.from({ length: 60 }, (_, i) => i)

const hourAngle = computed(() => ((props.hour % 12) + props.minute / 60) * 30)
const minuteAngle = computed(() => props.minute * 6)
</script>

<template>
  <svg class="clock" viewBox="0 0 100 100" role="img" aria-label="Analog clock">
    <circle cx="50" cy="50" r="47" class="clock-face" />
    <line
      v-for="i in ticks" :key="i"
      x1="50" :y1="i % 5 === 0 ? 7 : 5" x2="50" y2="3"
      :stroke-width="i % 5 === 0 ? 1.6 : 0.6"
      class="clock-tick"
      :transform="`rotate(${i * 6} 50 50)`"
    />
    <text v-for="num in numbers" :key="num.n" :x="num.x" :y="num.y" class="clock-num">{{ num.n }}</text>
    <line x1="50" y1="50" x2="50" y2="27" class="clock-hand hour" :transform="`rotate(${hourAngle} 50 50)`" />
    <line x1="50" y1="50" x2="50" y2="14" class="clock-hand minute" :transform="`rotate(${minuteAngle} 50 50)`" />
    <circle cx="50" cy="50" r="2.6" class="clock-pin" />
  </svg>
</template>
