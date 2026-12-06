import { describe, it, expect } from 'vitest'
import fc from 'fast-check'

import { validateIcNumber } from '../src/features/cases/case-validation'

// Feature: login-and-registration, Property 8: IC number format
// **Validates: Requirements 9.3, 18.7**
// All values are generated and fictional.

const digits = (n: number) =>
  fc.array(fc.constantFrom(...'0123456789'.split('')), { minLength: n, maxLength: n }).map((a) => a.join(''))

const validIc = fc
  .tuple(digits(6), digits(2), digits(4))
  .map(([a, b, c]) => `${a}-${b}-${c}`)

// Independent oracle: character-by-character check of ddddd d-dd-dddd.
function expected(s: string): boolean {
  if (s.length !== 14) return false
  return [...s].every((ch, i) => (i === 6 || i === 9 ? ch === '-' : ch >= '0' && ch <= '9'))
}

describe('Property 8: IC number format', () => {
  it('accepts every string of 6-2-4 digits separated by hyphens', () => {
    fc.assert(
      fc.property(validIc, (ic) => {
        expect(validateIcNumber(ic)).toBe(true)
      }),
      { numRuns: 100 },
    )
  })

  it('rejects a valid IC with extra characters before or after', () => {
    const extra = fc.string({ minLength: 1, maxLength: 4 })
    fc.assert(
      fc.property(validIc, extra, fc.boolean(), (ic, x, before) => {
        expect(validateIcNumber(before ? x + ic : ic + x)).toBe(false)
      }),
      { numRuns: 100 },
    )
    for (const tail of ['\n', ' ', '\r\n']) {
      expect(validateIcNumber('900101-01-1234' + tail)).toBe(false)
      expect(validateIcNumber(tail + '900101-01-1234')).toBe(false)
    }
  })

  it('rejects wrong digit counts and missing or misplaced hyphens', () => {
    const wrongShape = fc
      .tuple(fc.integer({ min: 0, max: 9 }), fc.integer({ min: 0, max: 5 }), fc.integer({ min: 0, max: 3 }))
      .chain(([a, b, c]) =>
        fc.tuple(digits(a), digits(b), digits(c)).filter(([x, y, z]) => !(x.length === 6 && y.length === 2 && z.length === 4)),
      )
      .map(([a, b, c]) => `${a}-${b}-${c}`)
    fc.assert(
      fc.property(wrongShape, (s) => {
        expect(validateIcNumber(s)).toBe(false)
      }),
      { numRuns: 100 },
    )
    fc.assert(
      fc.property(digits(12), (s) => {
        expect(validateIcNumber(s)).toBe(false)
      }),
      { numRuns: 100 },
    )
  })

  it('agrees with the character-level oracle on arbitrary strings', () => {
    const nearIc = fc.oneof(
      fc.string({ maxLength: 20 }),
      fc.stringMatching(/^[0-9-]{10,16}$/),
      validIc.chain((ic) =>
        fc.tuple(fc.integer({ min: 0, max: 13 }), fc.constantFrom('a', ' ', '-', '٣', '０')).map(([i, ch]) => ic.slice(0, i) + ch + ic.slice(i + 1)),
      ),
    )
    fc.assert(
      fc.property(nearIc, (s) => {
        expect(validateIcNumber(s)).toBe(expected(s))
      }),
      { numRuns: 200 },
    )
  })
})
