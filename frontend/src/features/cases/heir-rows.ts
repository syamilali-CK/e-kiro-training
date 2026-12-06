// Pure heir row list operations (Req 10.2-10.4). Inputs are never mutated.

import type { HeirInput } from './case-validation'

export function emptyHeirRow(): HeirInput {
  return { name: '', relationship: '' }
}

/** Append one empty row at the end. */
export function addHeirRow(rows: readonly HeirInput[]): HeirInput[] {
  return [...rows, emptyHeirRow()]
}

/** The remove control is enabled only when there are two or more rows. */
export function canRemove(rows: readonly HeirInput[]): boolean {
  return rows.length >= 2
}

/** Remove the row at `index`. A one-row list, or a bad index, is returned unchanged. */
export function removeHeirRow(rows: readonly HeirInput[], index: number): HeirInput[] {
  if (!canRemove(rows) || !Number.isInteger(index) || index < 0 || index >= rows.length) {
    return [...rows]
  }
  return rows.filter((_, i) => i !== index)
}
