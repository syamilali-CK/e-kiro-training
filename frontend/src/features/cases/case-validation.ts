// Pure case validators. Same rules and field paths as
// backend/app/services/case_validation.py (Req 9.2-9.7, 10.5, 10.6).

import { MAX_HEIRS, NAME_MAX_LENGTH, RELATIONSHIP_CODES, STATE_CODES } from './options'

// Whole string only; `$` without the `m` flag does not allow a trailing newline.
const IC_PATTERN = /^\d{6}-\d{2}-\d{4}$/
const DATE_PATTERN = /^(\d{4})-(\d{2})-(\d{2})$/

export interface HeirInput {
  name: string
  relationship: string
}

export interface CaseInput {
  deceased: {
    full_name: string
    ic_number: string
    /** ISO calendar date, YYYY-MM-DD. */
    date_of_death: string
    state: string
  }
  applicant_relationship: string
  heirs: HeirInput[]
}

export interface FieldError {
  field: string
  message: string
}

export function validateIcNumber(value: unknown): boolean {
  return typeof value === 'string' && IC_PATTERN.test(value)
}

/** True unless `d` is strictly later than `today`. Both are YYYY-MM-DD strings. */
export function validateDateOfDeath(d: string, today: string): boolean {
  return d <= today
}

function parseIsoDate(value: unknown): string | null {
  if (typeof value !== 'string') return null
  const m = DATE_PATTERN.exec(value)
  if (!m) return null
  const [year, month, day] = [Number(m[1]), Number(m[2]), Number(m[3])]
  if (year < 1 || month < 1 || month > 12 || day < 1) return null
  const daysInMonth = new Date(Date.UTC(2000, month, 0)).getUTCDate()
  const isLeap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0
  const max = month === 2 && !isLeap ? 28 : daysInMonth
  return day <= max ? value : null
}

function nameOk(value: unknown): boolean {
  if (typeof value !== 'string') return false
  const length = Array.from(value).length // count code points, as Python does
  return length >= 1 && length <= NAME_MAX_LENGTH
}

/** One error per invalid field, in the same order as the backend. */
export function validateCase(payload: CaseInput, today: string): FieldError[] {
  const errors: FieldError[] = []
  const add = (field: string, message: string) => errors.push({ field, message })
  const deceased = payload.deceased

  if (!nameOk(deceased?.full_name)) {
    add('deceased.full_name', 'Enter a full name of 1 to 200 characters')
  }
  if (!validateIcNumber(deceased?.ic_number)) {
    add('deceased.ic_number', 'Use the format 000000-00-0000')
  }

  const parsed = parseIsoDate(deceased?.date_of_death)
  if (parsed === null) {
    add('deceased.date_of_death', 'Enter a valid date of death')
  } else if (!validateDateOfDeath(parsed, today)) {
    add('deceased.date_of_death', 'Date of death cannot be in the future')
  }

  if (!STATE_CODES.includes(deceased?.state)) {
    add('deceased.state', 'Select a state')
  }
  if (!RELATIONSHIP_CODES.includes(payload.applicant_relationship)) {
    add('applicant_relationship', 'Select a relationship')
  }

  const heirs = payload.heirs
  if (!Array.isArray(heirs) || heirs.length < 1) {
    add('heirs', 'Add at least one heir')
  } else if (heirs.length > MAX_HEIRS) {
    add('heirs', `Declare at most ${MAX_HEIRS} heirs`)
  } else {
    heirs.forEach((heir, index) => {
      if (!nameOk(heir?.name)) {
        add(`heirs[${index}].name`, 'Enter a name of 1 to 200 characters')
      }
      if (!RELATIONSHIP_CODES.includes(heir?.relationship)) {
        add(`heirs[${index}].relationship`, 'Select a relationship')
      }
    })
  }

  return errors
}
