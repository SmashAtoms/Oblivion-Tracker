import { expect, test } from 'vitest'
import { network } from '../src/Roads'
test('DEMO route uses the shortest connected road, ignoring isolated scenery', () => {
  const path = network({
    nodes: [
      [0, 0],
      [0, 10],
      [0, 20],
      [100, 0],
      [0, 1],
    ],
    edges: [
      [0, 1],
      [1, 2],
      [0, 3],
      [3, 2],
    ],
  })
  expect(
    path([
      [0, 1],
      [0, 21],
    ]),
  ).toEqual([
    [0, 0],
    [0, 10],
    [0, 20],
  ])
  expect(
    path([
      [0, 1],
      [0, 2],
    ]),
  ).toEqual([[0, 0]])
})
