import { describe, it, expect } from 'vitest'
import fc from 'fast-check'

import { resolveRoute } from '../src/features/auth/route-guard'
import type { Role, User } from '../src/api/types'

// Feature: login-and-registration, Property 6: Route guard
// **Validates: Requirements 4.1, 4.2, 4.3, 4.5, 6.1, 6.2, 8.3**
// All values are generated and fictional.

const LANDING: Record<Role, string> = {
  applicant: '/my-cases',
  officer: '/work-queue',
  administrator: '/admin',
}

const OWNED: Record<string, Role> = {
  '/my-cases': 'applicant',
  '/my-cases/new': 'applicant',
  '/work-queue': 'officer',
  '/admin': 'administrator',
}

const pathArb = fc.constantFrom('/login', '/my-cases', '/my-cases/new', '/work-queue', '/admin')
const roleArb = fc.constantFrom<Role>('applicant', 'officer', 'administrator')
const userArb: fc.Arbitrary<User> = fc.record({
  name: fc.string({ minLength: 1, maxLength: 20 }),
  role: roleArb,
})

describe('Property 6: Route guard', () => {
  it('sends a visitor with no user to /login for every path', () => {
    fc.assert(
      fc.property(fc.constantFrom(null, undefined), pathArb, (user, path) => {
        expect(resolveRoute(user, path)).toBe('/login')
      }),
      { numRuns: 100 },
    )
  })

  it('sends a signed-in user to their landing path, or keeps an own-role path', () => {
    fc.assert(
      fc.property(userArb, pathArb, (user, path) => {
        const result = resolveRoute(user, path)
        if (path !== '/login' && OWNED[path] === user.role) {
          expect(result).toBe(path)
        } else {
          expect(result).toBe(LANDING[user.role])
        }
      }),
      { numRuns: 100 },
    )
  })
})
