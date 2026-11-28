<script setup>
// One problem: number, the drawing for its kind, and its answer widget.
// mode: "input" (worksheet), "result" (after checking), "print" (blank paper), "key" (answer key)
import { computed } from 'vue'
import AnswerBox from './AnswerBox.vue'
import ClockFace from './ClockFace.vue'
import CoinRow from './CoinRow.vue'
import PromptText from './PromptText.vue'
import RightTriangle from './RightTriangle.vue'
import { chunk } from '../utils/format.js'
import { t } from '../strings.js'

const props = defineProps({
  problem: { type: Object, required: true },
  modelValue: { type: String, default: '' },
  mode: { type: String, default: 'input' },
  result: { type: Object, default: null }, // {correct, skipped, expected, feedback, given}
  keyValue: { type: String, default: '' }, // answer shown in "key" mode
})
const emit = defineEmits(['update:modelValue', 'next'])

const SYMBOL = { '+': '+', '-': '−', '*': '×', '/': '÷' }
const p = computed(() => props.problem.parts || {})
const kind = computed(() => p.value.kind)
const vertical = computed(() => kind.value === 'arith' && props.problem.layout === 'vertical')

const status = computed(() => {
  if (props.mode !== 'result' || !props.result) return null
  return props.result.correct ? 'right' : 'wrong'
})

// AnswerBox props for the current mode.
const box = computed(() => {
  if (props.mode === 'input') return { mode: 'input', modelValue: props.modelValue }
  if (props.mode === 'print') return { mode: 'print' }
  if (props.mode === 'key') return { mode: 'static', modelValue: props.keyValue }
  return { mode: 'static', modelValue: props.result?.given || '', status: status.value }
})

// What the comparison circle shows in each mode.
const circleValue = computed(() => {
  if (props.mode === 'key') return props.keyValue
  if (props.mode === 'result') return props.result?.given || ''
  return ''
})

const countRows = computed(() => (kind.value === 'count' ? chunk(p.value.count) : []))

// Where the answer goes in a plain text prompt: after "= ?" or as the exponent in "^?".
const tail = computed(() => {
  const text = props.problem.prompt
  if (text.endsWith(' = ?')) return 'eq'
  if (text.endsWith('^?')) return 'sup'
  return null
})
</script>

<template>
  <article :class="['problem', `kind-${kind || 'text'}`, status, { vertical }]">
    <span class="problem-num" :aria-label="t('worksheet.problem', { n: problem.index + 1 })">{{ problem.index + 1 }}</span>

    <div class="problem-body">
      <!-- stacked column arithmetic -->
      <div v-if="vertical" class="column-math">
        <span class="cm-row">{{ p.a }}</span>
        <span class="cm-row"><span class="cm-op">{{ SYMBOL[p.op] }}</span>{{ p.b }}</span>
        <span class="cm-rule" aria-hidden="true"></span>
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <div v-else-if="kind === 'arith'" class="inline-math">
        <span>{{ p.a }} {{ SYMBOL[p.op] }} {{ p.b }} =</span>
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <div v-else-if="kind === 'missing'" class="inline-math">
        <span>{{ p.a }} {{ SYMBOL[p.op] }}</span>
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
        <span>= {{ p.total }}</span>
      </div>

      <div v-else-if="kind === 'count'" class="stack">
        <div class="count-grid" role="img" :aria-label="t('worksheet.howMany')">
          <div v-for="(n, r) in countRows" :key="r" class="count-row">
            <span v-for="i in n" :key="i" class="count-item" aria-hidden="true">{{ p.emoji }}</span>
          </div>
        </div>
        <div class="inline-math small">
          <span>{{ t('worksheet.howMany') }}</span>
          <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
        </div>
      </div>

      <div v-else-if="kind === 'choose'" class="stack">
        <span class="label">{{ mode === 'print' ? t('worksheet.circleBigger') : t('worksheet.whichBigger') }}</span>
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <div v-else-if="kind === 'sequence'" class="inline-math sequence">
        <span v-for="(item, i) in p.items" :key="i" class="seq-item">
          <AnswerBox
            v-if="item === null" v-bind="box" :problem="problem"
            @update:model-value="emit('update:modelValue', $event)" @next="emit('next')"
          />
          <span v-else>{{ item }}</span>
          <span v-if="i < p.items.length - 1" class="comma">,</span>
        </span>
      </div>

      <!-- a [< = > dropdown] b; on results, answer key and paper it is a circle -->
      <div v-else-if="kind === 'compare'" class="inline-math compare-row">
        <PromptText :text="p.a" />
        <AnswerBox
          v-if="mode === 'input'" v-bind="box" :problem="problem"
          @update:model-value="emit('update:modelValue', $event)" @next="emit('next')"
        />
        <span v-else :class="['answer-circle', status, { blank: !circleValue }]" aria-hidden="true">{{ circleValue }}</span>
        <PromptText :text="p.b" />
      </div>

      <div v-else-if="kind === 'clock'" class="stack">
        <ClockFace :hour="p.hour" :minute="p.minute" />
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <div v-else-if="kind === 'coins'" class="stack">
        <span class="label">{{ t('worksheet.howMuch') }}</span>
        <CoinRow :coins="p.coins" />
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <!-- 3/4 = [?]/12 : the answer box sits in the numerator -->
      <div v-else-if="kind === 'frac_missing'" class="inline-math">
        <PromptText :text="`${p.n}/${p.d}`" />
        <span>=</span>
        <span class="frac frac-answer">
          <span class="frac-num">
            <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
          </span>
          <span class="frac-den">{{ p.D }}</span>
        </span>
      </div>

      <!-- 3 : 4 = 9 : [?] -->
      <div v-else-if="kind === 'ratio'" class="inline-math ratio">
        <template v-for="(term, i) in p.terms" :key="i">
          <AnswerBox
            v-if="term === null" v-bind="box" :problem="problem"
            @update:model-value="emit('update:modelValue', $event)" @next="emit('next')"
          />
          <span v-else>{{ term }}</span>
          <span v-if="i === 0 || i === 2">:</span>
          <span v-else-if="i === 1">=</span>
        </template>
      </div>

      <div v-else-if="kind === 'triangle'" class="stack">
        <span class="label small-label">{{ problem.prompt }}</span>
        <RightTriangle :a="p.a" :b="p.b" :c="p.c" />
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <!-- equations: the prompt, then "x = [  ]" -->
      <div v-else-if="kind === 'equation'" class="stack">
        <!-- each side stays on one line; a long equation may wrap only at "=" -->
        <span class="label equation">
          <template v-for="(side, i) in problem.prompt.split(' = ')" :key="i">
            <span v-if="i > 0"> = </span><span class="eq-side"><PromptText :text="side" /></span>
          </template>
        </span>
        <span class="inline-math">
          <span>x =</span>
          <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
        </span>
      </div>

      <!-- "... = ?" : the answer box replaces the question mark -->
      <div v-else-if="tail === 'eq'" class="inline-math">
        <PromptText :text="problem.prompt.slice(0, -1)" />
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>

      <!-- "2^3 × 2^4 = 2^?" : the answer box is the exponent -->
      <div v-else-if="tail === 'sup'" class="inline-math">
        <PromptText :text="problem.prompt.slice(0, -2)" />
        <span class="sup-answer">
          <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
        </span>
      </div>

      <div v-else class="stack">
        <span class="label"><PromptText :text="problem.prompt" /></span>
        <AnswerBox v-bind="box" :problem="problem" @update:model-value="emit('update:modelValue', $event)" @next="emit('next')" />
      </div>
    </div>

    <p v-if="status" class="verdict" role="status">
      <template v-if="status === 'right'"><span aria-hidden="true">✅</span> {{ t('results.right') }}</template>
      <template v-else>
        <span aria-hidden="true">❌</span>
        <span v-if="result.feedback === 'not_simplified'">{{ t('results.simplify') }}</span>
        <span v-else>{{ t('results.correctAnswer') }}: <strong>{{ result.expected }}</strong></span>
      </template>
    </p>
  </article>
</template>
