import fc from 'fast-check'
import { describe, expect, it } from 'vitest'
import { validateCase, type CaseInput } from '../src/features/cases/case-validation'
import { MAX_HEIRS, NAME_MAX_LENGTH, RELATIONSHIP_CODES, STATE_CODES } from '../src/features/cases/options'

// Feature: login-and-registration, Property 10: Case validation reports exactly the invalid fields
// Validates: Requirements 9.2, 9.5, 9.7, 10.5, 10.6

const TODAY = '2024-06-15'

// Fictional data only.
const validName = fc.constantFrom('Ahmad Fiktif bin Contoh', 'Siti Rekaan binti Ujian', 'Test Person')
const badName = fc.oneof(
  fc.constant(''),
  fc.integer({ min: NAME_MAX_LENGTH + 1, max: NAME_MAX_LENGTH + 50 }).map((n) => 'a'.repeat(n)),
)
const validIc = fc
  .tuple(fc.integer({ min: 0, max: 999999 }), fc.integer({ min: 0, max: 99 }), fc.integer({ min: 0, max: 9999 }))
  .map(([a, b, c]) => `${String(a).padStart(6, '0')}-${String(b).padStart(2, '0')}-${String(c).padStart(4, '0')}`)
const badIc = fc.constantFrom('', '123456789012', '12345-67-8901', '123456-78-901', 'abcdef-gh-ijkl', '123456-78-9012\n', ' 123456-78-9012')
const validDate = fc.constantFrom('1990-01-01', '2020-02-29', '2024-06-15', '2024-06-14')
const futureDate = fc.constantFrom('2024-06-16', '2025-01-01', '2999-12-31')
const code = (codes: readonly string[]) => fc.constantFrom(...codes)
const badCode = fc.constantFrom('', 'not-a-code', 'JOHOR')

const heirArb = fc.record({ name: validName, relationship: code(RELATIONSHIP_CODES) })

const scenario = fc.record({
  base: fc.record({
    full_name: validName,
    ic_number: validIc,
    date_of_death: validDate,
    state: code(STATE_CODES),
    rel: code(RELATIONSHIP_CODES),
  }),
  bad: fc.record({
    name: fc.boolean(),
    ic: fc.boolean(),
    date: fc.boolean(),
    state: fc.boolean(),
    rel: fc.boolean(),
  }),
  badName,
  badIc,
  futureDate,
  badState: badCode,
  badRel: badCode,
  heirsMode: fc.constantFrom<'ok' | 'empty' | 'toomany'>('ok', 'ok', 'ok', 'empty', 'toomany'),
  heirs: fc.array(heirArb, { minLength: 1, maxLength: 8 }),
  heirBad: fc.array(
    fc.record({ name: fc.boolean(), rel: fc.boolean(), badName, badRel: badCode }),
    { minLength: 8, maxLength: 8 },
  ),
})

function build(s: fc.ValueOf<typeof scenario>, corrupt: boolean) {
  const expected: string[] = []
  const on = (flag: boolean) => corrupt && flag
  const deceased = {
    full_name: s.base.full_name,
    ic_number: s.base.ic_number,
    date_of_death: s.base.date_of_death,
    state: s.base.state,
  }
  let rel = s.base.rel
  if (on(s.bad.name)) { deceased.full_name = s.badName; expected.push('deceased.full_name') }
  if (on(s.bad.ic)) { deceased.ic_number = s.badIc; expected.push('deceased.ic_number') }
  if (on(s.bad.date)) { deceased.date_of_death = s.futureDate; expected.push('deceased.date_of_death') }
  if (on(s.bad.state)) { deceased.state = s.badState; expected.push('deceased.state') }
  if (on(s.bad.rel)) { rel = s.badRel; expected.push('applicant_relationship') }

  let heirs = s.heirs.map((h) => ({ ...h }))
  const mode = corrupt ? s.heirsMode : 'ok'
  if (mode === 'empty') {
    heirs = []
    expected.push('heirs')
  } else if (mode === 'toomany') {
    heirs = Array.from({ length: MAX_HEIRS + 1 }, () => ({ ...s.heirs[0] }))
    expected.push('heirs')
  } else if (corrupt) {
    heirs.forEach((h, i) => {
      if (s.heirBad[i].name) { h.name = s.heirBad[i].badName; expected.push(`heirs[${i}].name`) }
      if (s.heirBad[i].rel) { h.relationship = s.heirBad[i].badRel; expected.push(`heirs[${i}].relationship`) }
    })
  }
  const payload: CaseInput = { deceased, applicant_relationship: rel, heirs }
  return { payload, expected }
}

describe('Property 10: case validation reports exactly the invalid fields', () => {
  it('errors cover exactly the corrupted fields', () => {
    fc.assert(
      fc.property(scenario, (s) => {
        const { payload, expected } = build(s, true)
        const fields = validateCase(payload, TODAY).map((e) => e.field)
        expect([...fields].sort()).toEqual([...expected].sort())
      }),
      { numRuns: 200 },
    )
  })

  it('reports no errors for an untouched valid payload', () => {
    fc.assert(
      fc.property(scenario, (s) => {
        const { payload } = build(s, false)
        expect(validateCase(payload, TODAY)).toEqual([])
      }),
      { numRuns: 100 },
    )
  })
})
