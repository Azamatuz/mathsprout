<script setup>
// Worksheets per day, last 14 days. One series: the title names it, no legend.
// Plain SVG: thin bars with 4px rounded tops on the baseline, 2px gaps,
// hover/focus tooltip per bar, and a hidden table for screen readers.
import { computed, ref } from 'vue'
import { t } from '../strings.js'

const sheets = (n) => t(n === 1 ? 'stats.tipSheet' : 'stats.tipSheets', { n })

const props = defineProps({
  days: { type: Array, required: true }, // [{date: 'YYYY-MM-DD', worksheets, problems, correct}]
  title: { type: String, required: true },
})

const W = 560
const H = 160
const PAD = { top: 12, right: 8, bottom: 24, left: 28 }
const plotW = W - PAD.left - PAD.right
const plotH = H - PAD.top - PAD.bottom

const max = computed(() => Math.max(2, ...props.days.map((d) => d.worksheets)))
const ticks = computed(() => {
  const m = max.value
  const step = m <= 4 ? 1 : Math.ceil(m / 4)
  const out = []
  for (let v = 0; v <= m; v += step) out.push(v)
  return out
})
const slot = computed(() => plotW / props.days.length)
const barW = computed(() => Math.max(4, Math.min(22, slot.value - 2 - 10)))

function y(v) {
  return PAD.top + plotH - (v / max.value) * plotH
}

function label(date, long = false) {
  const d = new Date(`${date}T12:00:00`)
  return d.toLocaleDateString(undefined, long ? { weekday: 'short', month: 'short', day: 'numeric' } : { day: 'numeric' })
}

/** Path for a bar with 4px rounded top corners, square on the baseline. */
function barPath(i, v) {
  const x = PAD.left + i * slot.value + (slot.value - barW.value) / 2
  const top = y(v)
  const base = PAD.top + plotH
  const r = Math.min(4, barW.value / 2, base - top)
  const w = barW.value
  return `M${x},${base} V${top + r} Q${x},${top} ${x + r},${top} H${x + w - r} Q${x + w},${top} ${x + w},${top + r} V${base} Z`
}

const hover = ref(null) // index
const tip = computed(() => {
  if (hover.value == null) return null
  const d = props.days[hover.value]
  const x = PAD.left + (hover.value + 0.5) * slot.value
  const pct = d.problems ? Math.round((100 * d.correct) / d.problems) : null
  return { x: (x / W) * 100, d, pct }
})
</script>

<template>
  <figure class="daily-bars">
    <figcaption class="chart-title">{{ title }}</figcaption>
    <div class="chart-wrap" @mouseleave="hover = null">
      <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="title" class="chart-svg">
        <g class="chart-grid" aria-hidden="true">
          <template v-for="v in ticks" :key="v">
            <line :x1="PAD.left" :x2="W - PAD.right" :y1="y(v)" :y2="y(v)" />
            <text :x="PAD.left - 6" :y="y(v) + 4" text-anchor="end">{{ v }}</text>
          </template>
        </g>
        <g>
          <template v-for="(d, i) in days" :key="d.date">
            <path v-if="d.worksheets" :d="barPath(i, d.worksheets)" :class="['chart-bar', { dim: hover != null && hover !== i }]" />
            <!-- hit target: the whole column, bigger than the bar -->
            <rect
              :x="PAD.left + i * slot" :y="PAD.top" :width="slot" :height="plotH" class="chart-hit"
              tabindex="0" :aria-label="`${label(d.date, true)}: ${sheets(d.worksheets)}`"
              @mouseenter="hover = i" @focus="hover = i" @blur="hover = null"
            />
            <text
              v-if="i % 2 === (days.length - 1) % 2" :x="PAD.left + (i + 0.5) * slot" :y="H - 6"
              text-anchor="middle" class="chart-axis" aria-hidden="true"
            >{{ label(d.date) }}</text>
          </template>
        </g>
        <line :x1="PAD.left" :x2="W - PAD.right" :y1="PAD.top + plotH" :y2="PAD.top + plotH" class="chart-baseline" />
      </svg>
      <div v-if="tip" class="chart-tip" :style="{ left: `${tip.x}%` }" role="status">
        <strong>{{ label(tip.d.date, true) }}</strong>
        <span>{{ sheets(tip.d.worksheets) }}</span>
        <span v-if="tip.pct !== null">{{ t('stats.tipCorrect', { c: tip.d.correct, n: tip.d.problems, p: tip.pct }) }}</span>
      </div>
    </div>
    <table class="visually-hidden">
      <caption>{{ title }}</caption>
      <thead><tr><th>{{ t('stats.date') }}</th><th>{{ t('stats.worksheets') }}</th><th>{{ t('stats.accuracy') }}</th></tr></thead>
      <tbody>
        <tr v-for="d in days" :key="d.date">
          <td>{{ label(d.date, true) }}</td><td>{{ d.worksheets }}</td><td>{{ d.correct }}/{{ d.problems }}</td>
        </tr>
      </tbody>
    </table>
  </figure>
</template>
