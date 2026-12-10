// Practice time: from start to now, minus the time the timer was paused.
// All times are milliseconds (Date.now()).

export function newTimer(startedAt) {
  return { startedAt, pausedMs: 0, pausedAt: null }
}

export function isPaused(timer) {
  return timer.pausedAt !== null
}

export function pause(timer, now) {
  return isPaused(timer) ? timer : { ...timer, pausedAt: now }
}

export function resume(timer, now) {
  if (!isPaused(timer)) return timer
  return { ...timer, pausedMs: timer.pausedMs + Math.max(0, now - timer.pausedAt), pausedAt: null }
}

/** Total paused milliseconds, counting a pause that is still going on. */
export function pausedMs(timer, now) {
  return timer.pausedMs + (isPaused(timer) ? Math.max(0, now - timer.pausedAt) : 0)
}

/** Seconds of practice so far (never negative). */
export function practiceSeconds(timer, now) {
  return Math.max(0, (now - timer.startedAt - pausedMs(timer, now)) / 1000)
}
