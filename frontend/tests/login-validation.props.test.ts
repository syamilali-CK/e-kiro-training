import { describe, it, expect } from 'vitest'
import fc from 'fast-check'

import { EMAIL_PATTERN, validateLogin } from '../src/features/auth/login-validation'

// Feature: login-and-registration, Property 1: Login input validation
// **Validates: Requirements 1.1, 1.2, 1.3**
// All values are generated and fictional.

const word = fc.stringMatching(/^[a-z0-9]{1,10}$/)
const validEmail = fc.tuple(word, word, word).map(([l, d, t]) => `${l}@${d}.${t}`)

const anyEmail = fc.oneof(
  fc.string({ maxLength: 30 }),
  validEmail,
  validEmail.map((e) => `  ${e}\t`),
  fc.constantFrom('', ' ', 'a@b', 'a@@b.co', 'a b@c.de', '@x.yz', 'x@.yz', 'x@y.'),
)
const anyPassword = fc.oneof(fc.string({ maxLength: 30 }), fc.constantFrom('', ' ', '0'))

// Oracle: the email is checked after surrounding whitespace is trimmed.
const emailInvalid = (email: string) => {
  const t = email.trim()
  return t === '' || !EMAIL_PATTERN.test(t)
}

describe('Property 1: Login input validation', () => {
  it('reports an email error exactly when the email is empty or malformed', () => {
    fc.assert(
      fc.property(anyEmail, anyPassword, (email, password) => {
        expect('email' in validateLogin(email, password)).toBe(emailInvalid(email))
      }),
      { numRuns: 200 },
    )
  })

  it('reports a password error exactly when the password is empty', () => {
    fc.assert(
      fc.property(anyEmail, anyPassword, (email, password) => {
        expect('password' in validateLogin(email, password)).toBe(password === '')
      }),
      { numRuns: 200 },
    )
  })

  it('reports no fields other than email and password', () => {
    fc.assert(
      fc.property(anyEmail, anyPassword, (email, password) => {
        const keys = Object.keys(validateLogin(email, password))
        expect(keys.every((k) => k === 'email' || k === 'password')).toBe(true)
      }),
      { numRuns: 100 },
    )
  })

  it('returns no errors for a valid email and non-empty password', () => {
    fc.assert(
      fc.property(validEmail, fc.string({ minLength: 1, maxLength: 30 }), (email, password) => {
        expect(validateLogin(email, password)).toEqual({})
      }),
      { numRuns: 100 },
    )
  })
})
