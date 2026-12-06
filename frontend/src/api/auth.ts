import { request } from "./client";
import type { LoginRequest, User } from "./types";

export function login(credentials: LoginRequest): Promise<User> {
  return request<User>("/api/auth/login", {
    method: "POST",
    body: credentials,
    skipUnauthorizedRedirect: true,
  });
}

export function logout(): Promise<void> {
  return request<void>("/api/auth/logout", { method: "POST" });
}

/** Initial session check. A 401 here means "not signed in", not "session lost". */
export function fetchMe(): Promise<User> {
  return request<User>("/api/auth/me", { skipUnauthorizedRedirect: true });
}
