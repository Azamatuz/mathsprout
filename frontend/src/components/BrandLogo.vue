<script setup>
// The logo (a wheat stalk). The artwork lives only in frontend/public/logo.svg,
// which the favicon, the Django pages and printouts share.
defineProps({ size: { type: [Number, String], default: 28 } })
</script>

<template>
  <img src="/logo.svg" alt="" class="brand-logo" :width="size" :height="size" />
</template>
