// Feature: login-and-registration, Property 16: Heir row list operations
// **Validates: Requirements 10.2, 10.3, 10.4**
import fc from 'fast-check'
import { describe, expect, it } from 'vitest'

import { addHeirRow, canRemove, emptyHeirRow, removeHeirRow } from '../src/features/cases/heir-rows'

const heirArb = fc.record({
  name: fc.string({ maxLength: 40 }),
  relationship: fc.constantFrom('', 'anak', 'isteri', 'suami', 'ibu', 'bapa'),
})
const rowsArb = fc.array(heirArb, { minLength: 1, maxLength: 30 })
const runs = { numRuns: 100 }

describe('Property 16: Heir row list operations', () => {
  it('add gives a list one longer, originals unchanged, empty row at the end', () => {
    fc.assert(
      fc.property(rowsArb, (rows) => {
        const snapshot = structuredClone(rows)
        const out = addHeirRow(rows)
        expect(out).toHaveLength(rows.length + 1)
        expect(out.slice(0, rows.length)).toEqual(snapshot)
        expect(out[out.length - 1]).toEqual(emptyHeirRow())
        expect(rows).toEqual(snapshot)
      }),
      runs,
    )
  })

  it('remove at any index of a list with 2+ rows gives one shorter, in order', () => {
    fc.assert(
      fc.property(
        fc.array(heirArb, { minLength: 2, maxLength: 30 }).chain((rows) =>
          fc.tuple(fc.constant(rows), fc.nat({ max: rows.length - 1 })),
        ),
        ([rows, index]) => {
          const snapshot = structuredClone(rows)
          const out = removeHeirRow(rows, index)
          expect(out).toHaveLength(rows.length - 1)
          expect(out).toEqual([...snapshot.slice(0, index), ...snapshot.slice(index + 1)])
          expect(rows).toEqual(snapshot)
        },
      ),
      runs,
    )
  })

  it('canRemove is true exactly when there are 2+ rows', () => {
    fc.assert(
      fc.property(rowsArb, (rows) => {
        expect(canRemove(rows)).toBe(rows.length >= 2)
      }),
      runs,
    )
  })

  it('remove from a one-row list leaves it unchanged', () => {
    fc.assert(
      fc.property(heirArb, fc.nat({ max: 5 }), (row, index) => {
        expect(removeHeirRow([row], index)).toEqual([row])
      }),
      runs,
    )
  })
})
