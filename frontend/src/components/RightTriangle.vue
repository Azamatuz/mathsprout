<script setup>
// A right triangle with its sides labelled; the missing side shows "?".
// Legs: a (vertical), b (horizontal); hypotenuse c. Not drawn to scale.
defineProps({
  a: { type: Number, default: null },
  b: { type: Number, default: null },
  c: { type: Number, default: null },
})
</script>

<template>
  <svg class="triangle" viewBox="0 0 180 120" role="img" aria-label="Right triangle">
    <polygon points="30,10 30,100 160,100" class="tri-shape" />
    <polyline points="30,88 42,88 42,100" class="tri-right" />
    <text x="22" y="58" text-anchor="end" class="tri-label">{{ a ?? '?' }}</text>
    <text x="95" y="116" text-anchor="middle" class="tri-label">{{ b ?? '?' }}</text>
    <text x="104" y="46" class="tri-label">{{ c ?? '?' }}</text>
  </svg>
</template>
