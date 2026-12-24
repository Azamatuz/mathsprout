<script setup>
// "Put Prairie Sums on this device" (parent and teacher settings). One click where the
// browser allows it (Chrome, Edge); short steps everywhere else (iPad, Mac Safari).
import { computed } from 'vue'
import { t } from '../strings.js'
import { installEvent, installed, platform, promptInstall, runningInstalled } from '../utils/install.js'

const done = computed(() => installed.value || runningInstalled())
const steps = computed(() => t(`install.steps.${platform()}`))
</script>

<template>
  <div class="card install-card">
    <h3><img src="/favicon.svg" alt="" width="22" height="22" class="brand-logo" /> {{ t('install.title') }}</h3>
    <p v-if="done" class="notice">{{ t('install.done') }}</p>
    <template v-else>
      <p>{{ t('install.text') }}</p>
      <button v-if="installEvent" type="button" class="btn primary" @click="promptInstall">
        {{ t('install.button') }}
      </button>
      <p v-else class="install-steps"><strong>{{ t('install.how') }}</strong> {{ steps }}</p>
    </template>
  </div>
</template>
