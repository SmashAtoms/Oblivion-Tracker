import React from 'react'
import { describe, it, expect, vi } from 'vitest'
import { render, fireEvent } from '@testing-library/react'
import { percent, Context } from '../src/data'
import { Result } from '../src/Journal'
describe('manual journal', () => {
  it('does not round unfinished objectives to completion', () => {
    expect(percent(0, 0)).toBe('N/A')
    expect(percent(1, 6000)).toBe('<1%')
    expect(percent(999, 1000)).toBe('99%')
  })
  it('sends an explicit state for the correct row', () => {
    const change = vi.fn()
    const entry = {
      id: 'DEMO',
      name: 'DEMO quest',
      type: 'quests',
      state: {},
      revision: 0,
    }
    const view = render(
      <Context.Provider value={{ change }}>
        <Result r={entry} />
      </Context.Provider>,
    )
    fireEvent.click(view.getByRole('checkbox'))
    expect(change).toHaveBeenCalledWith(entry, { done: true })
  })
})
