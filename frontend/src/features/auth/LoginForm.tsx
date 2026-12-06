import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { login } from "../../api/auth";
import { ApiError } from "../../api/client";
import type { FieldErrors } from "../../api/types";
import { FieldError } from "../../components/FieldError";
import { FormAlert } from "../../components/FormAlert";
import { validateLogin } from "./login-validation";
import { LANDING_PATHS } from "./route-guard";
import { sessionQueryKey } from "./use-session";

export function LoginForm() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setFormError(null);
    const errors = validateLogin(email, password);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setSubmitting(true);
    try {
      const user = await login({ email: email.trim(), password });
      queryClient.setQueryData(sessionQueryKey, user);
      await navigate({ to: LANDING_PATHS[user.role] as "/" });
    } catch (error) {
      if (error instanceof ApiError && (error.status === 401 || error.status === 423)) {
        setFormError(error.message);
      } else if (error instanceof ApiError && error.status === 422) {
        setFieldErrors(error.fieldErrors);
      } else {
        setFormError("Something went wrong. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="w-full max-w-sm space-y-4">
      <h1 className="text-xl font-semibold">Log in</h1>
      <FormAlert message={formError} />
      <div>
        <label htmlFor="email" className="block text-sm font-medium">
          Email
        </label>
        <input
          id="email"
          type="email"
          autoComplete="username"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          aria-invalid={fieldErrors.email ? true : undefined}
          aria-describedby={fieldErrors.email ? "email-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        />
        <FieldError id="email-error" message={fieldErrors.email} />
      </div>
      <div>
        <label htmlFor="password" className="block text-sm font-medium">
          Password
        </label>
        <input
          id="password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          aria-invalid={fieldErrors.password ? true : undefined}
          aria-describedby={fieldErrors.password ? "password-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        />
        <FieldError id="password-error" message={fieldErrors.password} />
      </div>
      <button
        type="submit"
        disabled={submitting}
        className="w-full rounded bg-blue-700 px-3 py-2 text-white disabled:opacity-50"
      >
        Log in
      </button>
    </form>
  );
}
