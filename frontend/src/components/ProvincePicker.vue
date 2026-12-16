<script setup>
// Optional province, kept on this device only (no account field). Shown next to the
// country choice when it's Canada. It only decides whether a province's official
// outcome codes appear; the practice is the same everywhere.
import { usePrefs } from '../stores/prefs.js'
import { t } from '../strings.js'
import { PROVINCES } from '../utils/outcomes.js'

const prefs = usePrefs()
</script>

<template>
  <label class="field province-field">
    <span>{{ t('province.label') }}</span>
    <select :value="prefs.province" @change="prefs.setProvince($event.target.value)">
      <option value="">{{ t('province.none') }}</option>
      <option v-for="p in PROVINCES" :key="p" :value="p">{{ t(`province.names.${p}`) }}</option>
    </select>
    <small class="muted">{{ t('province.note') }}</small>
  </label>
</template>
