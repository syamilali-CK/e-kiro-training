import type { Role, User } from "../../api/types";

export const LANDING_PATHS: Record<Role, string> = {
  applicant: "/my-cases",
  officer: "/work-queue",
  administrator: "/admin",
};

/** Role that owns each protected path. */
const PATH_OWNER: Record<string, Role> = {
  "/my-cases": "applicant",
  "/my-cases/new": "applicant",
  "/work-queue": "officer",
  "/admin": "administrator",
};

export const LOGIN_PATH = "/login";

export const ROUTE_SET: readonly string[] = [LOGIN_PATH, ...Object.keys(PATH_OWNER)];

/** Pure route guard. Returns the path to show; differs from `path` when a redirect is needed. */
export function resolveRoute(user: User | null | undefined, path: string): string {
  if (!user) return LOGIN_PATH;
  const landing = LANDING_PATHS[user.role];
  if (path === LOGIN_PATH) return landing;
  return PATH_OWNER[path] === user.role ? path : landing;
}
