// Which province outcome code (if any) to show for a skill. The practice is the same
// everywhere; only Canadian families who picked a province we've checked see its code.
export const PROVINCES = ['AB', 'BC', 'MB', 'NB', 'NL', 'NS', 'NT', 'NU', 'ON', 'PE', 'QC', 'SK', 'YT']

export function outcomeFor(skill, country, province) {
  if (country !== 'CA' || !province) return null
  return skill?.outcomes?.[province] || null
}

// The strand for the printed line under a sheet title, from any checked province.
export function anyStrand(skill) {
  return Object.values(skill?.outcomes || {})[0]?.strand || ''
}
