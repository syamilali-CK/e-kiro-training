// Shapes returned by the backend (backend/app/schemas). No secrets here.

export type Role = "applicant" | "officer" | "administrator";

export interface User {
  name: string;
  role: Role;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export type CaseStatus = "draft" | "submitted_awaiting_documents";

export interface DeceasedInput {
  full_name?: string | null;
  ic_number?: string | null;
  /** ISO date, YYYY-MM-DD */
  date_of_death?: string | null;
  state?: string | null;
}

export interface HeirInput {
  name?: string | null;
  relationship?: string | null;
}

export interface CaseCreate {
  submit: boolean;
  deceased: DeceasedInput;
  applicant_relationship?: string | null;
  heirs?: HeirInput[] | null;
}

export interface CaseDetail {
  id: string;
  status: CaseStatus;
  status_label: string;
  reference_number: string | null;
  deceased: {
    full_name: string;
    ic_number: string;
    date_of_death: string;
    state: string;
  };
  applicant_relationship: string;
  heirs: { name: string; relationship: string }[];
  created_at: string;
  submitted_at: string | null;
}

export interface CaseSummary {
  id: string;
  status: CaseStatus;
  status_label: string;
  reference_number: string | null;
  deceased_full_name: string;
  deceased_ic_masked: string;
  created_at: string;
  submitted_at: string | null;
}

/** One entry of the backend `errors` array, for example field "heirs[2].name". */
export interface FieldError {
  field: string;
  message: string;
}

/** Field path mapped to message. When a field has several errors, the first wins. */
export type FieldErrors = Record<string, string>;
