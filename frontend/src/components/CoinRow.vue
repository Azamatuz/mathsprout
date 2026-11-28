<script setup>
// Draws coins as labelled circles. Sizes roughly follow real coins.
import { computed } from 'vue'

const props = defineProps({ coins: { type: Array, required: true } })

const SIZE = { toonie: 58, loonie: 54, quarter: 50, nickel: 44, penny: 40, dime: 38 }
const label = (cents) => (cents >= 100 ? `$${cents / 100}` : `${cents}¢`)

const flat = computed(() =>
  props.coins.flatMap((c) =>
    Array.from({ length: c.count }, (_, i) => ({ key: `${c.name}-${i}`, name: c.name, text: label(c.cents) })),
  ),
)
</script>

<template>
  <div class="coins" role="list">
    <span
      v-for="coin in flat" :key="coin.key" role="listitem"
      :class="['coin', `coin-${coin.name}`]"
      :style="{ '--d': SIZE[coin.name] }"
      :aria-label="`${coin.name}, ${coin.text}`"
    >{{ coin.text }}</span>
  </div>
</template>
