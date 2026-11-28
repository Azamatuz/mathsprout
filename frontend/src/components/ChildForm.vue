<script setup>
// Add or edit a child profile: nickname, grade, avatar, colour.
import { computed, ref } from 'vue'
import { gradeName, t } from '../strings.js'

const props = defineProps({
  child: { type: Object, default: null }, // null = adding
  busy: { type: Boolean, default: false },
  fields: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['save', 'cancel'])

const AVATARS = ['🦊', '🐼', '🐯', '🐸', '🦄', '🐙', '🐧', '🦁', '🐨', '🐵', '🐳', '🦖']
const COLORS = ['sun', 'coral', 'sky', 'leaf', 'grape', 'teal', 'orange', 'pink']
const GRADES = ['K', '1', '2', '3', '4', '5', '6', '7', '8']

const form = ref({
  display_name: props.child?.display_name || '',
  grade: props.child?.grade || 'K',
  avatar: props.child?.avatar || AVATARS[0],
  color: props.child?.color || 'sky',
})
// Nicknames only: nudge parents who type a first + last name.
const looksLikeFullName = computed(() => form.value.display_name.trim().split(/\s+/).length > 1)
</script>

<template>
  <form class="form child-form" @submit.prevent="emit('save', { ...form })">
    <label class="field">
      <span>{{ t('child.name') }}</span>
      <input v-model="form.display_name" maxlength="30" required autocomplete="off" :aria-invalid="!!fields.display_name" />
      <small v-if="fields.display_name" class="field-error">{{ fields.display_name }}</small>
      <small v-else-if="looksLikeFullName" class="field-warning">{{ t('child.fullNameWarning') }}</small>
      <small v-else class="muted">{{ t('child.nameHint') }}</small>
    </label>
    <label class="field">
      <span>{{ t('child.grade') }}</span>
      <select v-model="form.grade">
        <option v-for="g in GRADES" :key="g" :value="g">{{ gradeName(g) }}</option>
      </select>
    </label>
    <fieldset class="field">
      <legend>{{ t('child.avatar') }}</legend>
      <div class="swatches">
        <label v-for="a in AVATARS" :key="a" :class="['swatch', 'avatar-swatch', { on: form.avatar === a }]">
          <input v-model="form.avatar" type="radio" name="avatar" :value="a" />
          <span aria-hidden="true">{{ a }}</span>
        </label>
      </div>
    </fieldset>
    <fieldset class="field">
      <legend>{{ t('child.color') }}</legend>
      <div class="swatches">
        <label
          v-for="c in COLORS" :key="c" :class="['swatch', 'color-swatch', { on: form.color === c }]"
          :style="{ background: `var(--${c})` }" :title="c"
        >
          <input v-model="form.color" type="radio" name="color" :value="c" :aria-label="c" />
        </label>
      </div>
    </fieldset>
    <div class="form-actions">
      <button type="submit" class="btn primary" :disabled="busy">{{ child ? t('child.save') : t('child.add') }}</button>
      <button type="button" class="btn ghost" @click="emit('cancel')">{{ t('child.cancel') }}</button>
    </div>
  </form>
</template>
