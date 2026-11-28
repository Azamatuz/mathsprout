<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../stores/auth.js'
import { gradeName, t } from '../strings.js'

const router = useRouter()
const auth = useAuth()

onMounted(() => auth.loadChildren().catch(() => {}))

async function pick(child) {
  await auth.startPracticing(child)
  router.push(`/practice/${child.grade}`)
}
</script>

<template>
  <section class="who">
    <h1>{{ t('who.title') }}</h1>
    <div v-if="auth.children.length" class="who-grid">
      <button
        v-for="c in auth.children" :key="c.id" type="button" class="who-tile"
        :style="{ '--tile': `var(--${c.color})` }" @click="pick(c)"
      >
        <span class="who-avatar" aria-hidden="true">{{ c.avatar }}</span>
        <span class="who-name">{{ c.display_name }}</span>
        <span class="who-grade">{{ gradeName(c.grade) }}</span>
      </button>
    </div>
    <div v-else class="card empty">
      <p>{{ t('who.noKids') }}</p>
      <RouterLink v-if="auth.unlocked" to="/parent" class="btn primary">{{ t('who.addFirst') }}</RouterLink>
      <p v-else class="muted">{{ t('who.askParent') }}</p>
    </div>
    <p class="who-parent">
      <RouterLink to="/parent" class="btn ghost small">🔒 {{ t('who.parent') }}</RouterLink>
    </p>
  </section>
</template>
