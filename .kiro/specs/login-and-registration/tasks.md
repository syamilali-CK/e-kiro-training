# Implementation Plan: Login and Registration

## Overview

This plan builds the backend (FastAPI, SQLAlchemy, Alembic) and frontend (React, TypeScript, Vite) for login, role-based landing pages and case registration, and adds both services to Docker Compose. The backend is built first (pure rules, then API), then the frontend. The design uses Python and TypeScript, so no language choice is needed.

Conventions for every task:

- Run all commands non-interactively and inside the containers: `docker compose exec backend pytest` and `docker compose exec frontend npm test -- --run`. Never run watch mode.
- Use fictional data only. No real names, IC numbers or secrets in code, fixtures, tests or logs. `.env.example` holds placeholders only.
- Do not modify `scripts/smoke-check.sh` or `scripts/smoke-check.ps1`, and keep the existing `db` service settings and `pgdata` volume.
- Write no AI extraction code, no share calculation code and no status other than `draft` and `submitted_awaiting_documents`.
- Property tests use Hypothesis (backend) or fast-check (frontend) with at least 100 iterations and a comment `Feature: login-and-registration, Property N: <text>`. Each test task writes its own test file, named in the task.

## Tasks

- [x] 1. Scaffold services and Docker Compose
  - [x] 1.1 Create the backend scaffold
    - Create `backend/` with `Dockerfile` (python slim), `requirements.txt` (fastapi, uvicorn, sqlalchemy, psycopg, alembic, pydantic, argon2-cffi, itsdangerous, pytest, hypothesis, httpx), `pytest.ini`, `alembic.ini` and `alembic/env.py`
    - Add `app/main.py` (app factory), `app/config.py` (reads `DATABASE_URL`, `SESSION_SECRET`, `FRONTEND_ORIGIN`, `COOKIE_SECURE`; fails at start when one is missing), `app/db.py`, and `app/api/health.py` with `GET /api/health`
    - Add `tests/conftest.py` with the `${POSTGRES_DB}_test` database fixture, migration at setup, per-example rollback and minimal argon2 cost
    - _Requirements: 7.5, 16.1, 17.3, 18.5_

  - [x] 1.2 Create the frontend scaffold
    - Create `frontend/` with `Dockerfile` (node alpine), `package.json` (react, @tanstack/react-router, @tanstack/react-query, tailwindcss, vite, vitest, @testing-library/react, fast-check), `tsconfig.json`, `tailwind.config`, `index.html`, `src/main.tsx` and a minimal router
    - Configure `vite.config.ts` with `server.host = "0.0.0.0"`, `server.allowedHosts = [".app.github.dev"]` and `server.proxy["/api"]` to `process.env.BACKEND_URL ?? "http://backend:8000"`
    - Configure Vitest (jsdom) so `npm test -- --run` finishes and exits
    - _Requirements: 7.4, 17.4, 17.7, 17.8, 18.5_

  - [x] 1.3 Add `backend` and `frontend` to Compose and `.env.example`
    - Edit `docker-compose.yml`: `backend` depends on `db` healthy, no `ports`, command `sh -c "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"`, Python health check on `/api/health`, bind mount for reload
    - `frontend` depends on `backend` healthy, publishes only `5173:5173`, command `npm run dev -- --host 0.0.0.0`, `wget` health check, `node_modules` in a named volume
    - Use `${VAR:?VAR is not set, copy .env.example to .env}` for every variable, and build `DATABASE_URL` from `POSTGRES_*` with host `db`
    - Add `SESSION_SECRET`, `FRONTEND_ORIGIN`, `COOKIE_SECURE` and the four `SEED_*_PASSWORD` variables to `.env.example` as placeholders
    - Leave the `db` service, the `pgdata` volume and both smoke-check scripts unchanged
    - _Requirements: 17.1, 17.2, 17.3, 17.4, 17.5, 17.6, 17.9, 17.10, 17.11, 17.12, 17.13, 15.4_

- [x] 2. Create the database schema
  - [x] 2.1 Add SQLAlchemy models and the Alembic migration
    - Create `app/models/` with `user.py`, `user_session.py`, `case.py`, `declared_heir.py`, `reference_counter.py`
    - Create migration `0001_users_sessions_cases` for `users`, `sessions`, `cases`, `declared_heirs`, `reference_counters` with the columns, check constraints (role, status, reference number and `submitted_at` null for drafts only), unique keys, indexes and `ON DELETE CASCADE` from the design
    - _Requirements: 3.7, 12.8, 16.1, 16.2, 16.4_

- [x] 3. Implement authentication on the backend
  - [x] 3.1 Implement password hashing
    - Create `app/services/security.py` with `hash_password`, `verify_password` (argon2id) and `DUMMY_HASH`
    - _Requirements: 2.6, 7.1_

  - [x] 3.2 Write property test for password hashing
    - File: `backend/tests/test_security_props.py`
    - **Property 3: Password hashing**
    - **Validates: Requirements 2.6, 7.1, 15.5**

  - [x] 3.3 Implement lockout rules as pure functions
    - Create `app/services/lockout.py` with `register_failure`, `is_locked` and `remaining_minutes`, taking `now` as a parameter
    - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

  - [x] 3.4 Write property test for the lockout state machine
    - File: `backend/tests/test_lockout_props.py`
    - **Property 4: Lockout state machine**
    - **Validates: Requirements 3.1, 3.3, 3.4, 3.5**

  - [x] 3.5 Write property test for remaining lockout minutes
    - File: `backend/tests/test_lockout_minutes_props.py`
    - **Property 5: Remaining lockout minutes round up**
    - **Validates: Requirements 3.2**

  - [x] 3.6 Implement session service and dependencies
    - Create `app/services/session_service.py`: random token, `itsdangerous` signed cookie value, SHA-256 `token_hash` stored, 8-hour absolute expiry, create, resolve and delete, expired rows removed
    - Create `app/deps.py` with `get_db`, `current_user` (401) and `require_role` (403)
    - _Requirements: 5.1, 5.2, 5.5, 6.3, 6.4_

  - [x] 3.7 Write property test for session expiry
    - File: `backend/tests/test_session_expiry_props.py`
    - **Property 7: Session expiry**
    - **Validates: Requirements 5.5**

  - [x] 3.8 Implement login, logout, me and shared error handling
    - Create `schemas/auth.py`, `schemas/errors.py` and `services/auth_service.py` (lookup `FOR UPDATE`, dummy-hash check for unknown or inactive email, 5th failure starts the 15-minute lock and returns 401, locked returns 423 with minutes, success resets counters)
    - Create `api/auth.py` (`POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`) with cookie `efaraid_session` (HttpOnly, SameSite=Lax, Max-Age 28800, Secure when `COOKIE_SECURE=true`)
    - In `main.py`: register routers, CORS for `FRONTEND_ORIGIN` only with credentials, Origin-check middleware for state-changing requests, and a handler turning `RequestValidationError` into `{"errors": [{field, message}]}`; make sure no response or log includes passwords or hashes
    - _Requirements: 1.4, 2.1, 2.2, 2.3, 2.4, 3.1, 3.2, 3.3, 3.4, 3.5, 3.7, 5.1, 5.2, 5.6, 6.5, 7.2_

  - [x] 3.9 Write property test for login input validation
    - File: `backend/tests/test_login_validation_props.py`
    - **Property 1: Login input validation** (backend schema side)
    - **Validates: Requirements 1.1, 1.2, 1.3, 1.4**

  - [x] 3.10 Write property test for identical rejection
    - File: `backend/tests/test_login_rejection_props.py`
    - **Property 2: Identical rejection for unknown email and wrong password**
    - **Validates: Requirements 2.2, 2.3, 2.4**

  - [x] 3.11 Write unit tests for authentication
    - File: `backend/tests/test_auth_api.py`
    - Cover login success, wrong password, unknown email, lockout after 5 failures, lock end with an injected clock, cookie attributes including `Secure` toggle, logout clearing cookie and session row, 401 without session, 403 with wrong role, allowed and rejected Origin
    - _Requirements: 18.1, 2.1, 2.2, 2.3, 3.1, 3.2, 3.4, 5.1, 5.2, 5.6, 6.3, 6.4, 6.5_

- [x] 4. Implement IC masking and log filter
  - [x] 4.1 Implement masking
    - Create `app/services/masking.py` with `mask_ic_number` and a logging filter that masks `\d{6}-\d{2}-(\d{4})` to `******-**-\1`; install the filter in `main.py`
    - _Requirements: 7.3, 13.7_

  - [x] 4.2 Write property test for IC masking
    - File: `backend/tests/test_masking_props.py`
    - **Property 15: IC masking**
    - **Validates: Requirements 7.3, 13.7**

- [x] 5. Checkpoint - Backend authentication
  - Ensure all tests pass with `docker compose exec backend pytest`, ask the user if questions arise.

- [x] 6. Implement case registration on the backend
  - [x] 6.1 Implement case validation
    - Create `app/services/case_validation.py`: `validate_ic_number`, `validate_date_of_death(d, today)` using `Asia/Kuala_Lumpur` for today, `validate_case_payload` returning one error per invalid field (full name 1 to 200, state in the 16 codes, relationship in the 12 codes, 1 to 30 heirs, heir name 1 to 200, heir relationship)
    - Create `schemas/case.py` with the request and response models and the fixed value lists
    - _Requirements: 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8, 10.5, 10.6, 10.7, 10.8, 11.2_

  - [x] 6.2 Write property test for IC number format
    - File: `backend/tests/test_ic_props.py`
    - **Property 8: IC number format**
    - **Validates: Requirements 9.3, 18.7**

  - [x] 6.3 Write property test for date of death
    - File: `backend/tests/test_date_props.py`
    - **Property 9: Date of death is not in the future**
    - **Validates: Requirements 9.4, 18.8**

  - [x] 6.4 Write property test for case validation
    - File: `backend/tests/test_case_validation_props.py`
    - **Property 10: Case validation reports exactly the invalid fields**
    - **Validates: Requirements 9.2, 9.5, 9.7, 9.8, 10.5, 10.6, 10.7, 10.8, 11.2**

  - [x] 6.5 Implement reference numbers
    - Create `app/services/reference_number.py` with `format_reference`, `parse_reference` (`\d{4,}`) and `next_reference(db, year)` using `INSERT ... ON CONFLICT (year) DO UPDATE ... RETURNING` inside the submit transaction
    - _Requirements: 12.2, 12.3_

  - [x] 6.6 Write property test for reference numbers
    - File: `backend/tests/test_reference_props.py`
    - **Property 13: Reference number format and order**
    - **Validates: Requirements 12.2, 12.3**

  - [x] 6.7 Implement case service and endpoints
    - Create `app/services/case_service.py`: create draft or submission (UTC times, creating Applicant, reference number and `submitted_at` only on submit, rollback on failure), list own cases newest first, get own case (404 for another Applicant's or missing, same body), officer queue of submitted cases oldest first
    - Create `api/cases.py` (`POST /api/cases`, `GET /api/cases`, `GET /api/cases/{id}`, Applicant only) and `api/work_queue.py` (`GET /api/work-queue`, Officer only); list and queue responses return `deceased_ic_masked`, only `GET /api/cases/{id}` returns the full IC number
    - Register the routers in `main.py`; return a generic 500 message on database failure
    - Provide no endpoint that sets any other status
    - _Requirements: 9.8, 9.9, 10.7, 10.8, 10.9, 11.1, 11.2, 11.3, 12.1, 12.2, 12.3, 12.4, 12.6, 12.8, 13.2, 13.3, 13.7, 14.1, 14.2, 14.5, 16.4_

  - [x] 6.8 Write property test for case round trip
    - File: `backend/tests/test_case_roundtrip_props.py`
    - **Property 11: Case round trip**
    - **Validates: Requirements 9.9, 10.9**

  - [x] 6.9 Write property test for save outcome
    - File: `backend/tests/test_case_save_props.py`
    - **Property 12: Save outcome by action**
    - **Validates: Requirements 11.1, 11.3, 12.1, 12.4, 12.6, 12.8**

  - [x] 6.10 Write property test for case visibility
    - File: `backend/tests/test_case_visibility_props.py`
    - **Property 14: Case visibility**
    - **Validates: Requirements 13.2, 13.3, 14.1, 14.2**

  - [x] 6.11 Write unit tests for cases
    - File: `backend/tests/test_cases_api.py`
    - Cover malformed IC, future date, empty heirs, missing relationship, an Applicant unable to read or list another's case, Officer sees submitted but not drafts, 403 for Applicant and Administrator on the work queue, 20 sequential submissions yielding `0001` to `0020` and a new year restarting at `0001`
    - _Requirements: 18.2, 18.3, 12.2, 12.3, 13.3, 14.5_

- [x] 7. Implement the seed script
  - [x] 7.1 Create the idempotent seed script
    - Create `app/seed.py` (`python -m app.seed`) creating four fictional `example.test` users: two Applicants, one Officer, one Administrator, looked up by email so a second run adds nothing
    - Read passwords from the `SEED_*` variables and store only argon2id hashes; use fictional names only
    - _Requirements: 15.1, 15.2, 15.3, 15.4, 15.5, 15.6_

  - [x] 7.2 Write unit tests for the seed script
    - File: `backend/tests/test_seed.py`
    - Run twice and expect four users, and expect stored hashes to differ from the plain values
    - _Requirements: 15.1, 15.2, 15.3, 15.5_

- [x] 8. Checkpoint - Backend complete
  - Ensure all tests pass with `docker compose exec backend pytest`, ask the user if questions arise.

- [x] 9. Implement login and role pages on the frontend
  - [x] 9.1 Create the API client and types
    - Create `src/api/client.ts` (same-origin fetch, JSON, maps backend `errors` arrays to field errors, on 401 from any call except login and the initial `me` clears the query cache and navigates to `/login`), `src/api/auth.ts`, `src/api/cases.ts`, `src/api/types.ts`
    - _Requirements: 1.5, 5.8, 7.4_

  - [x] 9.2 Implement login validation, route guard and session hook
    - Create `src/features/auth/login-validation.ts`, `route-guard.ts` (`resolveRoute(user, path)` with landing paths `/my-cases`, `/work-queue`, `/admin`) and `use-session.ts` (TanStack Query `me` query)
    - _Requirements: 1.1, 1.2, 1.3, 4.1, 4.2, 4.3, 4.5, 5.3, 6.1, 6.2, 8.3_

  - [x] 9.3 Write property test for login validation
    - File: `frontend/tests/login-validation.props.test.ts`
    - **Property 1: Login input validation** (frontend side)
    - **Validates: Requirements 1.1, 1.2, 1.3**

  - [x] 9.4 Write property test for the route guard
    - File: `frontend/tests/route-guard.props.test.ts`
    - **Property 6: Route guard**
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.5, 6.1, 6.2, 8.3**

  - [x] 9.5 Build the login form, header and role routes
    - Create `components/AppHeader.tsx` (user name and "Log out"), `FieldError.tsx`, `FormAlert.tsx`, `features/auth/LoginForm.tsx` (field errors, one message area above the fields for 401 and 423)
    - Create routes `__root.tsx` (loads `me` before render, `beforeLoad` uses `resolveRoute`), `index.tsx`, `login.tsx`, `admin.tsx` (placeholder message only), with navigation after login by Role and logout to `/login`
    - _Requirements: 1.5, 2.5, 3.6, 4.1, 4.2, 4.3, 4.4, 4.5, 5.3, 5.4, 5.6, 5.7, 6.1, 6.2_

  - [x] 9.6 Write component tests for login
    - File: `frontend/tests/login-form.test.tsx`
    - Cover field validation errors without a request, display of 401 and 423 messages in the shared area, and redirect per Role
    - _Requirements: 18.4, 1.1, 1.2, 1.3, 2.5, 3.6_

- [x] 10. Implement case registration on the frontend
  - [x] 10.1 Implement case validation and heir row helpers
    - Create `features/cases/options.ts` (16 states, 12 relationships, labels), `case-validation.ts` (same rules as the backend, `today` as a parameter) and `heir-rows.ts` (add, remove, `canRemove`)
    - _Requirements: 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 10.1, 10.2, 10.3, 10.4, 10.5, 10.6_

  - [x] 10.2 Write property test for IC format
    - File: `frontend/tests/ic.props.test.ts`
    - **Property 8: IC number format** (frontend side)
    - **Validates: Requirements 9.3, 18.7**

  - [x] 10.3 Write property test for date of death
    - File: `frontend/tests/date.props.test.ts`
    - **Property 9: Date of death is not in the future** (frontend side)
    - **Validates: Requirements 9.4, 18.8**

  - [x] 10.4 Write property test for case validation
    - File: `frontend/tests/case-validation.props.test.ts`
    - **Property 10: Case validation reports exactly the invalid fields** (frontend side)
    - **Validates: Requirements 9.2, 9.5, 9.7, 10.5, 10.6**

  - [x] 10.5 Write property test for heir row operations
    - File: `frontend/tests/heir-rows.props.test.ts`
    - **Property 16: Heir row list operations**
    - **Validates: Requirements 10.2, 10.3, 10.4**

  - [x] 10.6 Build case pages
    - Create `CaseForm.tsx` and `HeirRows.tsx` ("Add heir", "Remove" disabled with one row, "Save as draft", "Submit", values kept on a failed save, reference number and status shown after submit), `MyCasesTable.tsx` ("Draft" in place of a reference number, masked IC, empty message), `features/review/WorkQueueTable.tsx` (read-only, no status controls, empty message), and `StatusBadge.tsx`
    - Create routes `my-cases.tsx` ("Register a new case" button), `my-cases.new.tsx` and `work-queue.tsx`; navigate to `/my-cases` after a draft save
    - _Requirements: 8.1, 8.2, 9.1, 10.1, 11.4, 12.5, 12.7, 13.1, 13.4, 13.5, 13.6, 13.7, 14.1, 14.3, 14.4_

  - [x] 10.7 Write component tests for the case form and lists
    - File: `frontend/tests/case-form.test.tsx`
    - Cover validation errors next to fields, heir add and remove, disabled "Remove" with one row, empty states, "Draft" label, and no status controls on the work queue
    - _Requirements: 18.4, 10.2, 10.3, 10.4, 13.4, 13.6, 14.3, 14.4_

- [x] 11. Update the README status note
  - Edit `README.md` so it no longer says no backend or frontend exists, and lists `docker compose exec backend pytest`, `docker compose exec frontend npm test -- --run` and the seed command `docker compose exec backend python -m app.seed`
  - _Requirements: 17.1, 18.5_

- [x] 12. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass with `docker compose exec backend pytest` and `docker compose exec frontend npm test -- --run`, and that `./scripts/smoke-check.sh` still prints `OK:` for the database. Ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- Property tests validate universal correctness properties from the design; each is its own sub-task in its own file
- Unit and component tests validate specific examples and edge cases
- Rules in `case-validation` and `login-validation` are implemented on both sides, so Properties 1, 8, 9 and 10 have a backend task and a frontend task

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2"] },
    { "id": 1, "tasks": ["1.3", "2.1"] },
    { "id": 2, "tasks": ["3.1", "3.3", "4.1"] },
    { "id": 3, "tasks": ["3.2", "3.4", "3.5", "3.6", "4.2"] },
    { "id": 4, "tasks": ["3.7", "3.8"] },
    { "id": 5, "tasks": ["3.9", "3.10", "3.11"] },
    { "id": 6, "tasks": ["5"] },
    { "id": 7, "tasks": ["6.1", "6.5", "7.1"] },
    { "id": 8, "tasks": ["6.2", "6.3", "6.4", "6.6", "6.7", "7.2"] },
    { "id": 9, "tasks": ["6.8", "6.9", "6.10", "6.11"] },
    { "id": 10, "tasks": ["8"] },
    { "id": 11, "tasks": ["9.1", "10.1"] },
    { "id": 12, "tasks": ["9.2", "10.2", "10.3", "10.4", "10.5"] },
    { "id": 13, "tasks": ["9.3", "9.4", "9.5"] },
    { "id": 14, "tasks": ["9.6", "10.6"] },
    { "id": 15, "tasks": ["10.7", "11"] },
    { "id": 16, "tasks": ["12"] }
  ]
}
```
