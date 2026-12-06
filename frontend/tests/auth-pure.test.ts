import fc from "fast-check";
import { describe, expect, it } from "vitest";
import { EMAIL_PATTERN, validateLogin } from "../src/features/auth/login-validation";
import { LANDING_PATHS, ROUTE_SET, resolveRoute } from "../src/features/auth/route-guard";
import type { Role } from "../src/api/types";

const roles: Role[] = ["applicant", "officer", "administrator"];
const OWNER: Record<string, Role | undefined> = {
  "/my-cases": "applicant",
  "/my-cases/new": "applicant",
  "/work-queue": "officer",
  "/admin": "administrator",
};

describe("login validation", () => {
  // Feature: login-and-registration, Property 1: Login input validation
  // **Validates: Requirements 1.1, 1.2, 1.3, 1.4**
  it("reports email and password errors exactly when invalid", () => {
    fc.assert(
      fc.property(fc.string(), fc.string(), (email, password) => {
        const errors = validateLogin(email, password);
        const trimmed = email.trim();
        const emailBad = trimmed === "" || !EMAIL_PATTERN.test(trimmed);
        expect("email" in errors).toBe(emailBad);
        expect("password" in errors).toBe(password === "");
        expect(Object.keys(errors).every((k) => k === "email" || k === "password")).toBe(true);
      }),
      { numRuns: 100 },
    );
  });

  it("accepts a fictional valid pair", () => {
    expect(validateLogin("applicant1@example.test", "x")).toEqual({});
  });
});

describe("route guard", () => {
  // Feature: login-and-registration, Property 6: Route guard
  // **Validates: Requirements 4.1, 4.2, 4.3, 4.5, 6.1, 6.2, 8.3**
  it("resolves every user and path as specified", () => {
    fc.assert(
      fc.property(
        fc.option(fc.constantFrom(...roles), { nil: null }),
        fc.constantFrom(...ROUTE_SET),
        (role, path) => {
          const user = role ? { name: "Fiktif", role } : null;
          const result = resolveRoute(user, path);
          if (!role) {
            expect(result).toBe("/login");
          } else if (path !== "/login" && OWNER[path] === role) {
            expect(result).toBe(path);
          } else {
            expect(result).toBe(LANDING_PATHS[role]);
          }
        },
      ),
      { numRuns: 100 },
    );
  });

  it("uses the documented landing paths", () => {
    expect(LANDING_PATHS).toEqual({
      applicant: "/my-cases",
      officer: "/work-queue",
      administrator: "/admin",
    });
  });
});
