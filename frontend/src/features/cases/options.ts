// Fixed value lists. Codes must match backend/app/schemas/case.py.

export interface Option {
  code: string
  label: string
}

export const RELATIONSHIP_OPTIONS: readonly Option[] = [
  { code: 'spouse', label: 'Spouse' },
  { code: 'son', label: 'Son' },
  { code: 'daughter', label: 'Daughter' },
  { code: 'father', label: 'Father' },
  { code: 'mother', label: 'Mother' },
  { code: 'brother', label: 'Brother' },
  { code: 'sister', label: 'Sister' },
  { code: 'grandson', label: 'Grandson' },
  { code: 'granddaughter', label: 'Granddaughter' },
  { code: 'grandfather', label: 'Grandfather' },
  { code: 'grandmother', label: 'Grandmother' },
  { code: 'other', label: 'Other' },
]

export const STATE_OPTIONS: readonly Option[] = [
  { code: 'johor', label: 'Johor' },
  { code: 'kedah', label: 'Kedah' },
  { code: 'kelantan', label: 'Kelantan' },
  { code: 'melaka', label: 'Melaka' },
  { code: 'negeri_sembilan', label: 'Negeri Sembilan' },
  { code: 'pahang', label: 'Pahang' },
  { code: 'perak', label: 'Perak' },
  { code: 'perlis', label: 'Perlis' },
  { code: 'pulau_pinang', label: 'Pulau Pinang' },
  { code: 'sabah', label: 'Sabah' },
  { code: 'sarawak', label: 'Sarawak' },
  { code: 'selangor', label: 'Selangor' },
  { code: 'terengganu', label: 'Terengganu' },
  { code: 'kuala_lumpur', label: 'Kuala Lumpur' },
  { code: 'labuan', label: 'Labuan' },
  { code: 'putrajaya', label: 'Putrajaya' },
]

export const RELATIONSHIP_CODES: readonly string[] = RELATIONSHIP_OPTIONS.map((o) => o.code)
export const STATE_CODES: readonly string[] = STATE_OPTIONS.map((o) => o.code)

export const NAME_MAX_LENGTH = 200
export const MAX_HEIRS = 30
