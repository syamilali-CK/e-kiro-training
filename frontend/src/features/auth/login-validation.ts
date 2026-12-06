import type { FieldErrors } from "../../api/types";

// Same pattern as EMAIL_PATTERN in backend/app/schemas/auth.py.
export const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

/** Validate the login fields (Req 1.1-1.3). Only `email` and `password` can appear in the result. */
export function validateLogin(email: string, password: string): FieldErrors {
  const errors: FieldErrors = {};
  const trimmed = email.trim();
  if (trimmed === "") {
    errors.email = "Email is required";
  } else if (!EMAIL_PATTERN.test(trimmed)) {
    errors.email = "Enter a valid email address";
  }
  if (password === "") {
    errors.password = "Password is required";
  }
  return errors;
}
