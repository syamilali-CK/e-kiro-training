import type { QueryClient } from "@tanstack/react-query";
import type { FieldError, FieldErrors } from "./types";

/** Error thrown for any non-2xx response. */
export class ApiError extends Error {
  readonly status: number;
  readonly fieldErrors: FieldErrors;

  constructor(status: number, message: string, fieldErrors: FieldErrors = {}) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

/** Turn the backend `errors` array into a field path -> message map (Req 1.5). */
export function mapFieldErrors(errors: unknown): FieldErrors {
  const result: FieldErrors = {};
  if (!Array.isArray(errors)) return result;
  for (const entry of errors as Partial<FieldError>[]) {
    if (
      entry &&
      typeof entry.field === "string" &&
      typeof entry.message === "string" &&
      !(entry.field in result)
    ) {
      result[entry.field] = entry.message;
    }
  }
  return result;
}

interface Session401Handlers {
  queryClient: QueryClient;
  navigate: (path: string) => void;
}

let handlers: Session401Handlers | null = null;

/** Called once at startup so a 401 can clear the cache and go to /login (Req 5.8). */
export function configureClient(config: Session401Handlers): void {
  handlers = config;
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  /** Login and the initial `me` call skip the 401 redirect. */
  skipUnauthorizedRedirect?: boolean;
}

function handleUnauthorized(): void {
  if (!handlers) return;
  handlers.queryClient.clear();
  handlers.navigate("/login");
}

export async function request<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const { method = "GET", body, skipUnauthorizedRedirect = false } = options;
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(path, {
    method,
    headers,
    credentials: "same-origin",
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.ok) {
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  }

  if (response.status === 401 && !skipUnauthorizedRedirect) {
    handleUnauthorized();
  }

  let message = `Request failed (${response.status})`;
  let fieldErrors: FieldErrors = {};
  try {
    const data = (await response.json()) as {
      message?: unknown;
      errors?: unknown;
    };
    if (typeof data.message === "string") message = data.message;
    fieldErrors = mapFieldErrors(data.errors);
  } catch {
    // Body was not JSON; keep the generic message.
  }
  throw new ApiError(response.status, message, fieldErrors);
}
