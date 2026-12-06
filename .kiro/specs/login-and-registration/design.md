# Design Document

## Overview

This design covers login, role-based landing pages and case registration for UC-01 of the e-Faraid training prototype. It also adds the `backend` and `frontend` services to Docker Compose.

The design follows the workspace steering:

- Stack: React + TypeScript on Vite, TanStack Router and Query, Tailwind; FastAPI, Pydantic, SQLAlchemy, Alembic; PostgreSQL 16.
- Docker Compose is the only supported way to run services.
- Product rules: AI is not involved in this feature. No case reaches a final status here, because the only statuses are `Draft` and `Submitted - awaiting documents`. No share calculation exists. Test data is fictional.

### Key design decisions

| Decision | Choice | Reason |
|---|---|---|
| Session mechanism | Server-side session row, referenced by an opaque, signed, HTTP-only cookie | See "Session handling decision" below |
| Password hashing | argon2id through `argon2-cffi` | Requirement 7.1 allows argon2 or bcrypt. argon2id is the current OWASP first choice |
| Browser to API path | Same origin: the Vite dev server proxies `/api` to `backend:8000` | The `backend` port stays unpublished (Req 17.6) and the cookie stays first-party |
| Lockout state | Columns on `users` (`failed_login_count`, `locked_until`) | Req 3.7 requires the Database to hold it. Survives restarts |
| Reference number | Per-year counter row, incremented under a row lock in the submit transaction | Unique, gap-free in practice, and ordered by submission (Req 12.2, 12.3) |
| Email validation | Own simple pattern, not Pydantic `EmailStr` | `EmailStr` rejects special-use domains such as `example.test`, which the seed users need |
| Business rules as pure functions | IC format, date of death, lockout transitions, reference formatting, masking, route guard, heir list operations | Makes them directly property-testable |
| "Today" for date of death | Calendar date in `Asia/Kuala_Lumpur` on the server, browser local date on the client | Users are in Malaysia. The validator takes `today` as a parameter, so tests control it |

### Session handling decision: HTTP-only cookie vs. short-lived tokens

**Options considered**

| Option | How it works | Main weakness here |
|---|---|---|
| A. Server-side session, opaque id in HTTP-only cookie (chosen) | Backend stores a session row. Browser holds only a random id it cannot read from JavaScript | Needs a database lookup per request. Needs CSRF controls |
| B. Short-lived JWT access token plus refresh token | Access token (about 15 minutes) kept in memory, refresh token in an HTTP-only cookie | Two token types, a refresh endpoint, rotation and reuse detection. Logout and lockout cannot revoke an access token until it expires unless a deny-list is added, which brings back server state |
| C. JWT in `localStorage` | Token sent in an `Authorization` header | Any XSS can read and steal the token. Rejected |

**Choice: A.**

1. Req 5.1 already requires the session in an HTTP-only, SameSite=Lax cookie. Option A meets it directly. Option B still needs an HTTP-only cookie for the refresh token, so it adds work without removing the cookie.
2. Logout (Req 5.6) must really end the session. With A, deleting the row ends it at once. With B, a copied access token stays valid until it expires.
3. Applicants hold private case data. Immediate revocation (logout, a deactivated user) matters more here than avoiding one indexed lookup per request. At prototype scale that cost is negligible.
4. A single mechanism is easier to teach and to test in a training prototype.
5. Frontend and API share one origin through the Vite proxy, so cookies are first-party and no token handling code is needed in the browser. This also satisfies Req 7.4 (no secrets in the Frontend).

**Cookie contents.** The cookie value is `signer.sign(raw_token)`, where `raw_token = secrets.token_urlsafe(32)` and `signer` is `itsdangerous.URLSafeSerializer` keyed by `SESSION_SECRET`. The signature lets the Backend discard forged values before touching the database. The `sessions` table stores only `sha256(raw_token)`, so a database leak does not yield usable cookies.

**Cookie attributes.** Name `efaraid_session`; `HttpOnly`; `SameSite=Lax`; `Path=/`; `Max-Age=28800` (8 hours); `Secure` only when `COOKIE_SECURE=true` (Req 5.2). Codespaces serve HTTPS, so Codespace users set `COOKIE_SECURE=true`.

**Lifetime.** Absolute 8-hour expiry stored in `sessions.expires_at` (Req 5.5). There is no sliding renewal, to keep the rule simple. Expired rows are deleted when found and on login.

**CSRF controls.** SameSite=Lax blocks cookies on cross-site POSTs. As a second layer, a middleware rejects state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`) whose `Origin` header is present and differs from `FRONTEND_ORIGIN` (HTTP 403). CORS allows only `FRONTEND_ORIGIN` with credentials (Req 6.5).

**When to revisit.** If a mobile app or third-party API client is added later, option B (or OAuth) becomes appropriate. That is out of scope for this prototype.

Reference: OWASP Session Management Cheat Sheet, https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html (content was rephrased for compliance with licensing restrictions).

## Architecture

```mermaid
flowchart LR
    Browser -->|":5173 (only published app port)"| FE["frontend<br/>Vite dev server"]
    FE -->|"/api proxy"| BE["backend<br/>FastAPI + uvicorn --reload"]
    BE -->|"SQLAlchemy"| DB[("db<br/>postgres:16-alpine")]
    Host["127.0.0.1:POSTGRES_PORT"] -.-> DB
```

Compose service rules:

- `db`: unchanged (image, env, `127.0.0.1` port binding, `pgdata` volume, healthcheck) per Req 17.12.
- `backend`: `depends_on: db: condition: service_healthy`. No `ports`. Command `sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"`, so migrations run before requests are accepted (Req 16.3). Healthcheck runs a Python one-liner that requests `GET /api/health` (the slim Python image has no curl).
- `frontend`: `depends_on: backend: condition: service_healthy`. Publishes `5173:5173`. Command `npm run dev -- --host 0.0.0.0`. Healthcheck `wget -q -O /dev/null http://127.0.0.1:5173/`.
- Source folders are bind-mounted for reload. `node_modules` lives in a named volume so host files do not shadow container dependencies.
- Every variable uses `${VAR:?VAR is not set, copy .env.example to .env}` so a missing value fails with a message naming it (Req 17.10).

Vite config: `server.host = "0.0.0.0"`, `server.allowedHosts = [".app.github.dev"]` (Req 17.8), `server.proxy["/api"] = { target: process.env.BACKEND_URL ?? "http://backend:8000" }` (Req 17.7).

### Login sequence

```mermaid
sequenceDiagram
    participant U as Browser
    participant F as Frontend
    participant A as Auth_Service
    participant D as Database
    U->>F: submit email + password
    F->>F: validate fields (Req 1.1-1.3)
    F->>A: POST /api/auth/login
    A->>D: SELECT user FOR UPDATE
    alt unknown or inactive email
        A->>A: verify against dummy hash
        A-->>F: 401 "Invalid email or password"
    else locked_until in future
        A-->>F: 423 "locked for N minutes"
    else wrong password
        A->>D: failed_login_count + 1, lock at 5
        A-->>F: 401 "Invalid email or password"
    else success
        A->>D: reset counters, INSERT session
        A-->>F: 200 {name, role} + Set-Cookie
        F->>F: navigate to landing path for role
    end
```

Decisions inside the flow:

- The 5th failed attempt starts the Lockout and still returns 401, because Req 2.3 fixes wrong-password responses at 401. The 6th attempt and later return 423 until the lock ends.
- An unknown email runs a hash verification against a fixed dummy hash, so response time does not reveal whether the account exists.
- A 423 response does reveal that the account exists. This is accepted: Req 3.2 requires the locked message, and unknown emails never reach that state.
- The Lockout is per account and is not reset by a wrong-password attempt during the lock (those attempts are rejected before the password is checked).

### Route protection

```mermaid
flowchart TD
    A[Navigate to path] --> B{Session?}
    B -- no --> C{path == /login?}
    C -- yes --> D[Show login]
    C -- no --> E[Redirect /login]
    B -- yes --> F{path == /login?}
    F -- yes --> G[Redirect to landing of role]
    F -- no --> H{path allowed for role?}
    H -- yes --> I[Show page]
    H -- no --> G
```

`resolveRoute(user, path)` is a pure function in `frontend/src/features/auth/route-guard.ts`. TanStack Router `beforeLoad` calls it and throws a `redirect` when it returns a different path. The backend enforces the same rules independently with 401 and 403 (Req 6.3, 6.4).

## Components and Interfaces

### Backend (`backend/app/`)

| Module | Responsibility |
|---|---|
| `main.py` | App factory, CORS (single origin, credentials), Origin check middleware, error handlers, routers, log filter |
| `config.py` | Reads env vars into a settings object (`DATABASE_URL`, `SESSION_SECRET`, `FRONTEND_ORIGIN`, `COOKIE_SECURE`). Fails at start when one is missing |
| `db.py` | Engine and session factory |
| `deps.py` | `get_db`, `current_user` (401), `require_role(role)` (403) |
| `api/health.py` | `GET /api/health` returns `{"status": "ok"}`, no auth |
| `api/auth.py` | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` |
| `api/cases.py` | `POST /api/cases`, `GET /api/cases`, `GET /api/cases/{id}` (Applicant only) |
| `api/work_queue.py` | `GET /api/work-queue` (Officer only) |
| `models/` | `user.py`, `user_session.py`, `case.py`, `declared_heir.py`, `reference_counter.py` |
| `schemas/` | `auth.py`, `case.py`, `errors.py` (Pydantic request and response models) |
| `services/security.py` | `hash_password`, `verify_password`, `DUMMY_HASH` |
| `services/lockout.py` | Pure functions: `register_failure`, `is_locked`, `remaining_minutes` |
| `services/auth_service.py` | Login flow, uses `lockout.py` and `session_service.py` |
| `services/session_service.py` | Create, resolve and delete sessions, cookie signing, expiry check |
| `services/case_validation.py` | Pure validators: `validate_ic_number`, `validate_date_of_death`, `validate_case_payload` |
| `services/reference_number.py` | `format_reference`, `parse_reference`, `next_reference(db, year)` |
| `services/case_service.py` | Create draft or submission, list for Applicant, get for Applicant, queue for Officer |
| `services/masking.py` | `mask_ic_number` and the logging filter that masks IC patterns |
| `seed.py` | `python -m app.seed`, idempotent creation of four fictional users |

`services/` holds business logic as the structure steering requires. There is no AI extraction, no share calculation and no status other than the two defined here.

### HTTP API

| Method and path | Role | Success | Errors |
|---|---|---|---|
| `GET /api/health` | none | 200 | none |
| `POST /api/auth/login` | none | 200 `{name, role}` + cookie | 401, 422, 423 |
| `POST /api/auth/logout` | any | 204, cookie cleared | 401 |
| `GET /api/auth/me` | any | 200 `{name, role}` | 401 |
| `POST /api/cases` | Applicant | 201 case, `submit: false` gives Draft, `submit: true` gives Submitted | 401, 403, 422 |
| `GET /api/cases` | Applicant | 200 own cases, newest first | 401, 403 |
| `GET /api/cases/{id}` | Applicant | 200 own case | 401, 403, 404 |
| `GET /api/work-queue` | Officer | 200 submitted cases, oldest submission first | 401, 403 |

Validation errors share one shape, with one entry per invalid field (Req 1.4, 9.8, 10.7, 10.8):

```json
{ "errors": [ { "field": "deceased.ic_number", "message": "Use the format 000000-00-0000" } ] }
```

Field paths: `email`, `password`, `deceased.full_name`, `deceased.ic_number`, `deceased.date_of_death`, `deceased.state`, `applicant_relationship`, `heirs` (list-level), `heirs[2].name`, `heirs[2].relationship`. A custom handler converts FastAPI `RequestValidationError` into this shape.

Case request body:

```json
{
  "submit": true,
  "deceased": { "full_name": "...", "ic_number": "000000-00-0000", "date_of_death": "2025-01-31", "state": "selangor" },
  "applicant_relationship": "son",
  "heirs": [ { "name": "...", "relationship": "spouse" } ]
}
```

Fixed value lists (defined here, as the glossary requires):

- `Relationship` codes: `spouse`, `son`, `daughter`, `father`, `mother`, `brother`, `sister`, `grandson`, `granddaughter`, `grandfather`, `grandmother`, `other`.
- `state` codes: `johor`, `kedah`, `kelantan`, `melaka`, `negeri_sembilan`, `pahang`, `perak`, `perlis`, `pulau_pinang`, `sabah`, `sarawak`, `selangor`, `terengganu`, plus federal territories `kuala_lumpur`, `labuan`, `putrajaya` (16 total, Req 9.6).
- `Case_Status` codes: `draft` (label "Draft") and `submitted_awaiting_documents` (label "Submitted - awaiting documents"). A database check constraint allows only these two (Req 12.8).

List and queue responses return `deceased_ic_masked` instead of the IC number (Req 13.7). Only `GET /api/cases/{id}` returns the full IC number, and only to the owner, so the round trip in Req 9.9 can be checked.

### Frontend (`frontend/src/`)

| Path | Content |
|---|---|
| `routes/` | `__root.tsx`, `login.tsx`, `my-cases.tsx`, `my-cases.new.tsx`, `work-queue.tsx`, `admin.tsx`, `index.tsx` (redirect) |
| `components/` | `AppHeader.tsx` (user name, "Log out"), `FieldError.tsx`, `FormAlert.tsx`, `StatusBadge.tsx` |
| `features/auth/` | `LoginForm.tsx`, `login-validation.ts`, `route-guard.ts`, `use-session.ts` (TanStack Query `me` query) |
| `features/cases/` | `CaseForm.tsx`, `HeirRows.tsx`, `case-validation.ts`, `heir-rows.ts`, `options.ts` (states, relationships), `MyCasesTable.tsx` |
| `features/review/` | `WorkQueueTable.tsx` (read-only, no status controls, Req 14.3) |
| `api/` | `client.ts` (fetch wrapper), `auth.ts`, `cases.ts`, `types.ts` |
| `tests/` | Vitest tests |

Behaviors:

- `client.ts` sends `credentials: "same-origin"` and `Content-Type: application/json`. On HTTP 401 from any call except login and the initial `me`, it clears the query cache and navigates to `/login` (Req 5.8). Backend `errors` arrays are mapped to field errors in forms (Req 1.5).
- The root route loads `me` before rendering, so a refresh on a protected page shows the same page (Req 5.3, 5.4).
- `AppHeader` shows on every protected route (Req 5.7).
- `CaseForm` keeps its values on a failed save (Req 12.7). After a draft save it navigates to `/my-cases`. After a submit it shows the Reference_Number and status (Req 11.4, 12.5).
- Pure helpers (`login-validation.ts`, `case-validation.ts`, `heir-rows.ts`, `route-guard.ts`) hold the rules, and components only call them. This keeps UI code thin and the rules testable.
- Landing paths: Applicant `/my-cases`, Officer `/work-queue`, Administrator `/admin`. `/admin` shows a placeholder message only (Req 4.4).
- Only `VITE_`-prefixed variables reach the browser and none contain secrets (Req 7.4). The feature needs none.

### Environment variables (`.env.example`, placeholders only)

Existing: `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_PORT`. New:

| Variable | Purpose |
|---|---|
| `SESSION_SECRET` | Signs the session cookie value |
| `FRONTEND_ORIGIN` | Allowed CORS and Origin value, for example `http://localhost:5173` |
| `COOKIE_SECURE` | `true` or `false`. Adds `Secure` to the cookie |
| `SEED_APPLICANT_PASSWORD`, `SEED_APPLICANT2_PASSWORD`, `SEED_OFFICER_PASSWORD`, `SEED_ADMIN_PASSWORD` | Passwords for seeded users (placeholders) |

Compose builds `DATABASE_URL` for the backend from the `POSTGRES_*` values and host `db`.

## Data Models

```mermaid
erDiagram
    users ||--o{ sessions : has
    users ||--o{ cases : creates
    cases ||--|{ declared_heirs : lists
    users {
        uuid id PK
        text email UK
        text name
        text password_hash
        text role
        bool is_active
        int failed_login_count
        timestamptz locked_until
        timestamptz created_at
    }
    sessions {
        uuid id PK
        uuid user_id FK
        text token_hash UK
        timestamptz created_at
        timestamptz expires_at
    }
    cases {
        uuid id PK
        uuid applicant_id FK
        text status
        text reference_number UK
        text deceased_full_name
        text deceased_ic_number
        date date_of_death
        text state_of_residence
        text applicant_relationship
        timestamptz created_at
        timestamptz submitted_at
    }
    declared_heirs {
        uuid id PK
        uuid case_id FK
        int position
        text name
        text relationship
    }
    reference_counters {
        int year PK
        int last_value
    }
```

Table rules (Alembic migration `0001_users_sessions_cases`; plural snake_case names, Req 16.1, 16.2):

- `users`: `email` stored lower-case and unique. `role` check in (`applicant`, `officer`, `administrator`). `failed_login_count` default 0, not null.
- `sessions`: index on `user_id` and on `expires_at`. `token_hash` is the SHA-256 hex of the raw token.
- `cases`: `applicant_id` is a not-null foreign key to `users` (Req 16.4). `status` check in (`draft`, `submitted_awaiting_documents`). `reference_number` and `submitted_at` are null for drafts and not null for submissions (check constraint). `created_at` and `submitted_at` are UTC. Index on `(applicant_id, created_at)` and on `(status, submitted_at)`.
- `declared_heirs`: `position` keeps order (Req 10.9). Unique on `(case_id, position)`. Foreign key with `ON DELETE CASCADE`. Between 1 and 30 rows per case is enforced by the service, because a database cannot enforce a minimum child count simply.
- `reference_counters`: one row per year. `next_reference` runs `INSERT ... ON CONFLICT (year) DO UPDATE SET last_value = reference_counters.last_value + 1 RETURNING last_value` inside the submit transaction. The row lock serialises concurrent submissions. A failed submission rolls the counter back, so no number is lost to a failure.

Reference format: `EF-{year}-{n:04d}`. Past 9999 in one year the number simply gains digits, which the parser accepts (`\d{4,}`). The year comes from `submitted_at` in UTC.

Seed users (all fictional, `example.test`): Applicant "Aminah Binti Test" `applicant1@example.test`, second Applicant "Badrul Bin Sample" `applicant2@example.test`, Officer "Officer Fiktif" `officer@example.test`, Administrator "Admin Fiktif" `admin@example.test`. The seed script looks each user up by email and creates only the missing ones, so a second run adds nothing (Req 15.2). Passwords come from the `SEED_*` variables and are stored as argon2id hashes (Req 15.4, 15.5).

Logging: a logging filter replaces any text matching `\d{6}-\d{2}-(\d{4})` with `******-**-\1`. Response schemas never declare `password` or `password_hash`, and no log call receives them (Req 7.2, 7.3).

## Correctness Properties

A correctness property is a characteristic or behavior that should hold true across all valid executions of a system, stated formally as what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.

Reflection on the prework: it yielded about 20 testable criteria. Criteria about the same validator on the frontend and the backend (1.1-1.4, 9.2-9.8, 10.5-10.8, 11.2, 18.7, 18.8) are merged into one property each, and the property is implemented once per side. Password hashing (2.6, 7.1, 15.5) is one property. The three role-redirect criteria and route protection (4.x, 6.1, 6.2, 8.3) are one route-guard property. Ownership (13.2, 13.3) and the officer queue (14.1, 14.2) are one visibility property.

### Property 1: Login input validation

For any email string and password string, the login validator reports an error for `email` exactly when the email is empty or not a valid address under the shared pattern, and an error for `password` exactly when the password is empty. It reports no other fields. This holds for the frontend validator and the backend schema.

**Validates: Requirements 1.1, 1.2, 1.3, 1.4**

### Property 2: Identical rejection for unknown email and wrong password

For any email and password that do not authenticate, whether the cause is an unknown email, an inactive user, or a wrong password for an existing unlocked user, the Auth_Service returns the same status code and the same body.

**Validates: Requirements 2.2, 2.3, 2.4**

### Property 3: Password hashing

For any password string, the stored hash differs from the password, `verify_password(password, hash)` is true, and `verify_password(other, hash)` is false for any different string `other`. The hash starts with an argon2 identifier.

**Validates: Requirements 2.6, 7.1, 15.5**

### Property 4: Lockout state machine

For any sequence of login attempts with non-decreasing timestamps, each attempt being correct or incorrect, the lockout functions behave like this model: the account becomes locked when 5 consecutive incorrect attempts have been recorded; every attempt made before `locked_until` is rejected, including correct ones; the first attempt at or after `locked_until` is evaluated normally with the failure count at 0; a correct, evaluated attempt sets the failure count to 0.

**Validates: Requirements 3.1, 3.3, 3.4, 3.5**

### Property 5: Remaining lockout minutes round up

For any `locked_until` and any `now` earlier than it, `remaining_minutes` equals the ceiling of the remaining seconds divided by 60, and is at least 1 and at most 15 when the lock started at most 15 minutes before `locked_until`.

**Validates: Requirements 3.2**

### Property 6: Route guard

For any user (none, or any Role) and any path in the route set (`/login`, `/my-cases`, `/my-cases/new`, `/work-queue`, `/admin`), `resolveRoute` returns: `/login` when there is no user and the path is not `/login`; the path itself when there is no user and the path is `/login`; the landing path of the user's Role when the user opens `/login` or a path owned by another Role; and the path itself when it belongs to the user's Role. Landing paths are `/my-cases` for Applicant, `/work-queue` for Officer and `/admin` for Administrator.

**Validates: Requirements 4.1, 4.2, 4.3, 4.5, 6.1, 6.2, 8.3**

### Property 7: Session expiry

For any session creation time `t` and any current time `now`, the session is valid exactly when `now < t + 8 hours`.

**Validates: Requirements 5.5**

### Property 8: IC number format

For any string, the IC_Number validator accepts it exactly when it matches six digits, a hyphen, two digits, a hyphen and four digits, with no extra characters before or after. This holds for the frontend and backend validators.

**Validates: Requirements 9.3, 18.7**

### Property 9: Date of death is not in the future

For any date `d` and any `today`, the date-of-death validator rejects `d` exactly when `d` is strictly later than `today`.

**Validates: Requirements 9.4, 18.8**

### Property 10: Case validation reports exactly the invalid fields

For any case payload built from a valid payload by corrupting a chosen subset of fields (full name empty or over 200 characters, malformed IC, future date of death, missing state, missing Relationship, empty heirs list, more than 30 heirs, an heir with an empty or over-long name, an heir without a Relationship), validation returns one error entry for each corrupted field and no entry for an untouched field. A payload with no corrupted field returns no errors. This holds for the backend validator and the frontend `case-validation.ts`, and for drafts and submissions alike.

**Validates: Requirements 9.2, 9.5, 9.7, 9.8, 10.5, 10.6, 10.7, 10.8, 11.2**

### Property 11: Case round trip

For any valid case payload, saving it and reading it back by id returns the same full name, IC_Number, date of death, state and Relationship, and returns the Declared_Heirs in the same order with the same names and Relationships.

**Validates: Requirements 9.9, 10.9**

### Property 12: Save outcome by action

For any case payload and any `submit` flag: when the payload is valid and `submit` is false, one Case is stored with status `draft`, no Reference_Number, the creating Applicant and a UTC creation time. When the payload is valid and `submit` is true, one Case is stored with status `submitted_awaiting_documents`, a Reference_Number and a UTC submission time. When the payload is invalid, no Case is stored and no Reference_Number is assigned. In every stored Case the status is one of the two allowed values.

**Validates: Requirements 11.1, 11.3, 12.1, 12.4, 12.6, 12.8**

### Property 13: Reference number format and order

For any year from 2000 to 9999 and any sequence number `n` from 1 to 99999, `format_reference(year, n)` matches `EF-YYYY-NNNN` (at least four digits, zero-padded), `parse_reference(format_reference(year, n))` returns `(year, n)`, and for `n < m` in the same year the number for `n` sorts before the number for `m` when compared as `(year, sequence)`.

**Validates: Requirements 12.2, 12.3**

### Property 14: Case visibility

For any set of cases created by any mix of Applicants, with any mix of drafts and submissions: listing as Applicant A returns exactly the cases created by A; requesting a case created by another Applicant returns 404; the Officer queue returns exactly the cases with status `submitted_awaiting_documents` and no drafts.

**Validates: Requirements 13.2, 13.3, 14.1, 14.2**

### Property 15: IC masking

For any valid IC_Number, `mask_ic_number` returns a string of the same length and shape in which the last four digits are unchanged and every other digit is replaced by `*`. For any log text containing IC-shaped substrings, the log filter output contains no unmasked IC-shaped substring and keeps the last four digits of each.

**Validates: Requirements 7.3, 13.7**

### Property 16: Heir row list operations

For any list of one or more heir rows: adding a row returns a list one longer with the original rows unchanged and a new empty row at the end; removing a row at any index of a list with two or more rows returns a list one shorter without that row and with the others in order; the remove control is enabled exactly when the list has two or more rows; and removing from a one-row list leaves the list unchanged.

**Validates: Requirements 10.2, 10.3, 10.4**

## Error Handling

| Situation | Response | Where handled |
|---|---|---|
| Missing or malformed login fields | 422 with `errors` array | Pydantic plus custom handler (Req 1.4) |
| Unknown email, inactive user or wrong password | 401 `{"message": "Invalid email or password"}`, identical body | `auth_service` (Req 2.2-2.4) |
| Account locked | 423 `{"message": "Account locked. Try again in N minutes."}`, N rounded up | `auth_service` (Req 3.2) |
| No session or expired session on a protected endpoint | 401; expired row is deleted and the cookie cleared | `deps.current_user` (Req 6.3) |
| Wrong role | 403 | `deps.require_role` (Req 6.4, 14.5) |
| Case belongs to another Applicant, or does not exist | 404, same body for both | `case_service` (Req 13.3) |
| Invalid case fields, empty heirs, more than 30 heirs | 422 with one `errors` entry per invalid field, nothing stored | `case_validation` (Req 9.8, 10.7, 10.8, 12.6) |
| Database failure while storing a case | 500 with a generic message, transaction rolled back, no Reference_Number consumed | Exception handler. The frontend shows an error and keeps the form values (Req 12.7) |
| Cross-site state-changing request | 403 | Origin middleware |
| Missing environment variable | Compose fails with a message naming the variable. The backend also refuses to start | `docker-compose.yml`, `config.py` (Req 17.10) |
| 401 on a protected route in the browser | Cache cleared, navigate to `/login` | `client.ts` (Req 5.8) |

Error messages never include passwords, hashes, stack traces or unmasked IC numbers. Unhandled exceptions are logged without request bodies.

## Testing Strategy

### Why property-based testing applies in part

The feature has pure business rules with large input spaces (IC format, dates, lockout transitions, reference numbers, masking, route guard, heir list operations, case validation, ownership filtering). Those get property-based tests. The rest is wiring, UI rendering, Docker Compose and cookie attributes. Those use example-based, integration and smoke tests, because 100 iterations would not find more bugs than two or three examples.

### Libraries and configuration

- Backend: `pytest` with `hypothesis`. Run with `docker compose exec backend pytest`.
- Frontend: `vitest`, `@testing-library/react`, `fast-check`. Run with `docker compose exec frontend npm test -- --run`.
- Each property is one property-based test with at least 100 iterations (`max_examples=100` in Hypothesis, `numRuns: 100` in fast-check).
- Each test carries a comment in the form `Feature: login-and-registration, Property N: <property text>`.
- Property-based tests are never written from scratch; they use the libraries above.
- Database-backed tests use a separate database named `${POSTGRES_DB}_test`, created by a pytest fixture on the `db` service and migrated with Alembic. Each example runs in a transaction that is rolled back. Argon2 uses minimal cost parameters in tests.
- All test data is fictional (Req 18.6). Generators produce synthetic names and IC-shaped strings only.

### Unit and example tests (required by Req 18)

Backend:

- Login: success, wrong password, unknown email, lockout after 5 failures, lock end (with an injected clock) (Req 18.1).
- Case validation: malformed IC, future date, empty heirs, missing Relationship (Req 18.2).
- Authorization: Applicant cannot read or list another Applicant's case; Officer sees submitted cases and no drafts (Req 18.3).
- Endpoint and role matrix: 401 without a session, 403 with the wrong role, for every non-public endpoint.
- Cookie attributes: `HttpOnly`, `SameSite=Lax`, `Max-Age=28800`, `Secure` only when `COOKIE_SECURE=true`. Logout clears the cookie and the session row.
- CORS and Origin check: allowed origin passes, other origin rejected.
- Reference counter: 20 sequential submissions in one year yield `0001` to `0020`; a new year restarts at `0001`.
- Seed script: runs twice and leaves four users; password hashes differ from the plain values.
- Log filter: an IC number in a log message appears masked.

Frontend:

- Login form validation and error display, including the shared-area message for 401 and 423 (Req 18.4).
- Case form validation, heir add and remove, disabled "Remove" with one row.
- Route redirects after login for each role, and the `/login` redirect when a session exists.
- My cases and work queue empty states, "Draft" shown in place of a reference number, no status controls on the work queue.

### Integration and smoke tests

- `docker compose up -d` brings `db`, `backend` and `frontend` to healthy. The existing smoke-check scripts still print `OK:` for the database (Req 17.13). The scripts are not modified.
- With the stack running, `curl http://localhost:5173/api/health` returns 200 through the proxy, and the `backend` port is not reachable from the host.
- Removing a required variable from `.env` makes `docker compose config` fail with a message naming it.

### Tooling note

`tech.md` says to update it when test commands change. This design uses the commands already listed there (`cd backend && pytest`, `cd frontend && npm test -- --run`) plus the `docker compose exec` forms from Req 18.5, so no change is needed. The README note that no frontend or backend exists should be updated when the code lands.
