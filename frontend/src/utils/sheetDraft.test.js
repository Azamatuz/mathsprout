import { beforeEach, describe, expect, it } from 'vitest'
import { clearDraft, loadDraft, saveDraft } from './sheetDraft.js'

const store = new Map()
globalThis.sessionStorage = {
  getItem: (k) => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: (k) => store.delete(k),
}

describe('worksheet drafts', () => {
  beforeEach(() => store.clear())

  it('restores typed answers and paused time', () => {
    saveDraft('abc', { answers: ['12', '', '7'], pausedMs: 30_000, pausedAt: 99_000 })
    expect(loadDraft('abc', 3)).toEqual({ answers: ['12', '', '7'], pausedMs: 30_000, pausedAt: 99_000 })
  })

  it('ignores a draft that does not fit the sheet or is damaged', () => {
    saveDraft('abc', { answers: ['1', '2'], pausedMs: 0 })
    expect(loadDraft('abc', 12)).toBeNull()
    store.set('ms.draft.bad', '{not json')
    expect(loadDraft('bad', 12)).toBeNull()
    expect(loadDraft('missing', 12)).toBeNull()
  })

  it('cleans up odd values', () => {
    store.set('ms.draft.x', JSON.stringify({ answers: ['5', null, 3], pausedMs: -9, pausedAt: 'x' }))
    expect(loadDraft('x', 3)).toEqual({ answers: ['5', '', ''], pausedMs: 0, pausedAt: null })
  })

  it('is gone once cleared', () => {
    saveDraft('abc', { answers: ['1'], pausedMs: 0 })
    clearDraft('abc')
    expect(loadDraft('abc', 1)).toBeNull()
  })
})
