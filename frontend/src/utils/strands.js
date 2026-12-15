// One colour (a CSS variable from base.css) and one icon per strand.
const STRANDS = {
  Counting: { color: 'var(--sun)', icon: '🔢' },
  Comparing: { color: 'var(--grape)', icon: '⚖️' },
  Addition: { color: 'var(--sky)', icon: '➕' },
  Subtraction: { color: 'var(--coral)', icon: '➖' },
  'Addition & subtraction': { color: 'var(--teal)', icon: '🔁' },
  Multiplication: { color: 'var(--leaf)', icon: '✖️' },
  Division: { color: 'var(--orange)', icon: '➗' },
  'Place value': { color: 'var(--pink)', icon: '🎯' },
  Money: { color: 'var(--leaf)', icon: '🪙' },
  Time: { color: 'var(--sky)', icon: '🕒' },
  Fractions: { color: 'var(--grape)', icon: '🍕' },
  Decimals: { color: 'var(--teal)', icon: '🔟' },
  Integers: { color: 'var(--coral)', icon: '🌡️' },
  'Rational numbers': { color: 'var(--pink)', icon: '🧮' },
  'Ratios & percents': { color: 'var(--orange)', icon: '％' },
  'Expressions & equations': { color: 'var(--grape)', icon: '🔣' },
  Exponents: { color: 'var(--sky)', icon: '🚀' },
  'Number theory': { color: 'var(--leaf)', icon: '🔍' },
  'Scientific notation': { color: 'var(--teal)', icon: '🔬' },
  Geometry: { color: 'var(--sun)', icon: '📐' },
  'Patterns & relations': { color: 'var(--teal)', icon: '📈' },
  Data: { color: 'var(--grape)', icon: '📊' },
  'Mixed review': { color: 'var(--sun)', icon: '🎲' },
}

export function strandStyle(strand) {
  return STRANDS[strand] || { color: 'var(--sky)', icon: '⭐' }
}
