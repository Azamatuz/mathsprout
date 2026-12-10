import { describe, expect, it } from 'vitest'
import { isPaused, newTimer, pause, pausedMs, practiceSeconds, resume } from './practiceTimer.js'

describe('practice timer', () => {
  it('counts time from the start', () => {
    expect(practiceSeconds(newTimer(1000), 61_000)).toBe(60)
  })

  it('does not count paused time, including a pause still going on', () => {
    let t = newTimer(0)
    t = pause(t, 10_000)
    expect(isPaused(t)).toBe(true)
    expect(practiceSeconds(t, 70_000)).toBe(10)        // frozen while paused
    t = resume(t, 70_000)
    expect(practiceSeconds(t, 80_000)).toBe(20)
    expect(pausedMs(t, 80_000)).toBe(60_000)
  })

  it('ignores a second pause or resume', () => {
    let t = pause(newTimer(0), 5_000)
    t = pause(t, 9_000)
    t = resume(resume(t, 10_000), 20_000)
    expect(pausedMs(t, 30_000)).toBe(5_000)
  })

  it('is never negative', () => {
    expect(practiceSeconds(newTimer(10_000), 5_000)).toBe(0)
  })
})
