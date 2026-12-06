import fc from 'fast-check'
import { describe, expect, it } from 'vitest'
import { validateCase, validateDateOfDeath } from '../src/features/cases/case-validation'

// Feature: login-and-registration, Property 9: Date of death is not in the future
// Validates: Requirements 9.4, 18.8

const isoDate = fc
  .date({ min: new Date('1900-01-01T00:00:00Z'), max: new Date('2100-12-31T00:00:00Z'), noInvalidDate: true })
  .map((d) => d.toISOString().slice(0, 10))

describe('Property 9: Date of death is not in the future', () => {
  it('rejects d exactly when d is strictly later than today', () => {
    fc.assert(
      fc.property(isoDate, isoDate, (d, today) => {
        expect(validateDateOfDeath(d, today)).toBe(!(d > today))
      }),
      { numRuns: 100 },
    )
  })

  it('accepts today itself', () => {
    fc.assert(
      fc.property(isoDate, (today) => {
        expect(validateDateOfDeath(today, today)).toBe(true)
      }),
      { numRuns: 100 },
    )
  })

  it('validateCase reports a date_of_death error exactly when d is after today', () => {
    fc.assert(
      fc.property(isoDate, isoDate, (d, today) => {
        const errors = validateCase(
          {
            deceased: {
              full_name: 'Ahmad Contoh',
              ic_number: '000000-00-0000',
              date_of_death: d,
              state: 'JHR',
            },
            applicant_relationship: 'son',
            heirs: [{ name: 'Siti Contoh', relationship: 'daughter' }],
          },
          today,
        )
        const dateError = errors.some((e) => e.field === 'deceased.date_of_death')
        expect(dateError).toBe(d > today)
      }),
      { numRuns: 100 },
    )
  })
})
