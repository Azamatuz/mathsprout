<script setup>
// Public page explaining the free teacher accounts.
import { useAuth } from '../stores/auth.js'
import { t } from '../strings.js'

const auth = useAuth()
</script>

<template>
  <section class="hero">
    <h1>🍎 {{ t('teachers.title') }}</h1>
    <p class="lead">{{ t('teachers.lead') }}</p>
    <p class="cta-row">
      <RouterLink v-if="!auth.isAuthed" :to="{ name: 'signup', query: { role: 'teacher' } }" class="btn primary big">
        {{ t('teachers.cta') }}
      </RouterLink>
      <RouterLink v-else-if="auth.isTeacher" to="/teacher" class="btn primary big">{{ t('teacher.title') }}</RouterLink>
    </p>
  </section>

  <div class="features">
    <div class="card feature"><span class="feature-icon" aria-hidden="true">🖨️</span><h3>{{ t('teachers.how1Title') }}</h3><p>{{ t('teachers.how1Text') }}</p></div>
    <div class="card feature"><span class="feature-icon" aria-hidden="true">🎚️</span><h3>{{ t('teachers.how2Title') }}</h3><p>{{ t('teachers.how2Text') }}</p></div>
    <div class="card feature"><span class="feature-icon" aria-hidden="true">🔑</span><h3>{{ t('teachers.how3Title') }}</h3><p>{{ t('teachers.how3Text') }}</p></div>
  </div>

  <section class="card notice-card">
    <p>🌱 {{ t('teachers.brand') }}</p>
    <p>🏠 {{ t('teachers.home') }}</p>
    <p><a href="/free-math-worksheets/">{{ t('landing.library') }} →</a></p>
  </section>
</template>
