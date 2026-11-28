<script setup>
// The answer widget for one problem.
//   mode "input":  interactive (text box, money box, < = > dropdown, choice buttons, or hour:minute boxes)
//   mode "static": shows `modelValue` read-only (results page, answer key)
//   mode "print":  an empty box / circle to write in on paper
import { computed } from 'vue'
import { inputModeFor, joinTime, moneyFromTyping, splitTime } from '../utils/format.js'
import { t } from '../strings.js'

const props = defineProps({
  problem: { type: Object, required: true },
  modelValue: { type: String, default: '' },
  mode: { type: String, default: 'input' },
  status: { type: String, default: null }, // "right" | "wrong" | null
})
const emit = defineEmits(['update:modelValue', 'next'])

const n = computed(() => props.problem.index + 1)
const kind = computed(() => props.problem.parts?.kind)
const type = computed(() => props.problem.answer_type)
const isComparison = computed(() => type.value === 'comparison')
const isChoice = computed(() => kind.value === 'choose')
const isTime = computed(() => type.value === 'time')
const isMoney = computed(() => type.value === 'money')

// A short "how to type it" hint under answer types that aren't just digits.
const HINTS = { remainder: 'worksheet.hintRemainder', fraction: 'worksheet.hintFraction', mixed: 'worksheet.hintMixed' }
const hint = computed(() => (HINTS[type.value] ? t(HINTS[type.value]) : ''))

// Read-only display: money typed as "0.85" is shown as "$0.85".
const shown = computed(() =>
  isMoney.value && props.modelValue && /^\d/.test(props.modelValue) ? `$${props.modelValue}` : props.modelValue,
)

function onMoney(e) {
  const value = moneyFromTyping(e.target.value)
  e.target.value = value // keep the box in sync even when the value did not change
  e.target.setSelectionRange(value.length, value.length)
  emit('update:modelValue', value)
}

const COMPARE = [
  { sym: '<', label: 'worksheet.less' },
  { sym: '=', label: 'worksheet.equal' },
  { sym: '>', label: 'worksheet.greater' },
]

const time = computed(() => splitTime(props.modelValue))

function setTime(part, value) {
  const [h, m] = time.value
  const digits = value.replace(/\D/g, '').slice(0, 2)
  emit('update:modelValue', part === 'h' ? joinTime(digits, m) : joinTime(h, digits))
}

function onText(e) {
  emit('update:modelValue', e.target.value)
}

function pick(value) {
  emit('update:modelValue', props.modelValue === value ? '' : value)
}

function onEnter(e) {
  e.preventDefault()
  emit('next')
}
</script>

<template>
  <!-- ======= interactive ======= -->
  <template v-if="mode === 'input'">
    <template v-if="isComparison">
      <select
        :class="['compare-select', 'no-print', { chosen: modelValue }]" :value="modelValue"
        :aria-label="t('worksheet.answer', { n })" :data-answer-index="problem.index"
        @change="emit('update:modelValue', $event.target.value)" @keydown.enter="onEnter"
      >
        <option value="">?</option>
        <option v-for="c in COMPARE" :key="c.sym" :value="c.sym" :aria-label="t(c.label)">{{ c.sym }}</option>
      </select>
      <span class="answer-circle print-only" aria-hidden="true">{{ modelValue }}</span>
    </template>

    <template v-else-if="isChoice">
      <div class="choice-group no-print" role="group" :aria-label="t('worksheet.answer', { n })">
        <button
          v-for="(opt, i) in problem.parts.options" :key="opt" type="button"
          class="choice number-choice" :aria-pressed="modelValue === String(opt)"
          :data-answer-index="i === 0 ? problem.index : null"
          @click="pick(String(opt))" @keydown.enter="onEnter"
        >{{ opt }}</button>
      </div>
      <span class="print-options print-only" aria-hidden="true">
        <span v-for="opt in problem.parts.options" :key="opt" class="print-option">{{ opt }}</span>
      </span>
    </template>

    <div v-else-if="isTime" class="time-input">
      <input
        class="answer-input short" inputmode="numeric" autocomplete="off" maxlength="2"
        :value="time[0]" :aria-label="`${t('worksheet.answer', { n })}: ${t('worksheet.hours')}`"
        :data-answer-index="problem.index"
        @input="setTime('h', $event.target.value)" @keydown.enter="onEnter"
      />
      <span class="colon" aria-hidden="true">:</span>
      <input
        class="answer-input short" inputmode="numeric" autocomplete="off" maxlength="2"
        :value="time[1]" :aria-label="`${t('worksheet.answer', { n })}: ${t('worksheet.minutes')}`"
        @input="setTime('m', $event.target.value)" @keydown.enter="onEnter"
      />
    </div>

    <!-- cash-register style: digits fill in from the right, 8 -> 0.08, 85 -> 0.85, 125 -> 1.25 -->
    <span v-else-if="isMoney" class="money-input">
      <span class="currency" aria-hidden="true">$</span>
      <input
        class="answer-input money" type="text" autocomplete="off" inputmode="numeric" placeholder="0.00"
        :value="modelValue" :aria-label="t('worksheet.answer', { n })" :data-answer-index="problem.index"
        @input="onMoney" @keydown.enter="onEnter"
      />
    </span>

    <span v-else class="text-answer">
      <input
        :class="['answer-input', { wide: type !== 'int' }]" type="text" autocomplete="off" autocorrect="off" spellcheck="false"
        maxlength="20" :inputmode="inputModeFor(type)" :value="modelValue"
        :aria-label="t('worksheet.answer', { n })" :data-answer-index="problem.index"
        @input="onText" @keydown.enter="onEnter"
      />
      <small v-if="hint" class="hint">{{ hint }}</small>
    </span>
  </template>

  <!-- ======= print: blank space to write ======= -->
  <template v-else-if="mode === 'print'">
    <span v-if="isComparison" class="answer-circle" aria-hidden="true"></span>
    <span v-else-if="isChoice" class="print-options">
      <span v-for="opt in problem.parts.options" :key="opt" class="print-option">{{ opt }}</span>
    </span>
    <span v-else-if="isTime" class="print-time">
      <span class="answer-box short"></span><span class="colon">:</span><span class="answer-box short"></span>
    </span>
    <span v-else class="answer-box"></span>
  </template>

  <!-- ======= static: show a value ======= -->
  <template v-else>
    <span :class="['answer-box', 'static', status, { 'answer-circle': isComparison, blank: !modelValue }]">
      {{ shown ||' ' }}
    </span>
  </template>
</template>
