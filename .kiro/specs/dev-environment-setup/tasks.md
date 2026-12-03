# Implementation Plan: Dev Environment Setup

## Overview

This plan creates the e-Faraid development environment as configuration files and two scripts: a PostgreSQL 16 Docker Compose stack, an environment template, repository hygiene files, an optional devcontainer, Bash and PowerShell smoke checks, and a README. No application code is written. Files under `docs/kiro/` and `sample-data/` must not change. The design has no Correctness Properties section, so verification uses example-based checks only.

## Tasks

- [x] 1. Create the Compose stack and environment template
  - [x] 1.1 Create `docker-compose.yml`
    - Define one service `db` using `postgres:16-alpine`, a named volume `pgdata`, and `restart: unless-stopped`
    - Read `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_PORT` with `${VAR:?message}` so a missing variable is named in the error
    - Bind the port as `127.0.0.1:${POSTGRES_PORT}:5432`
    - Add a `CMD-SHELL` healthcheck using `pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB` with interval 5s, timeout 5s, retries 10, start_period 10s
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.6, 1.7, 8.3, 8.4_

  - [x] 1.2 Create `.env.example`
    - Add `POSTGRES_DB=efaraid_dev`, `POSTGRES_USER=efaraid_user`, `POSTGRES_PASSWORD=training-only-not-a-secret`, `POSTGRES_PORT=5432`
    - Put a one-line comment above each variable
    - Use only fictional training values, no Secret
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 8.1, 8.2_

  - [x]* 1.3 Verify the Compose configuration
    - Run `docker compose config` with a `.env` copied from the template and confirm success, `127.0.0.1` binding and the named volume
    - Remove one variable and confirm the error names it
    - _Requirements: 1.2, 1.4, 1.6, 1.7, 2.5_

- [x] 2. Create repository hygiene files
  - [x] 2.1 Extend `.gitignore`
    - Keep every existing line and append the block: `.env.*`, `!.env.example` (after it), `node_modules/`, `dist/`, `.vite/`, `npm-debug.log*`
    - _Requirements: 4.1, 4.2, 4.3_

  - [x] 2.2 Create `.gitattributes`
    - Add `* text=auto eol=lf`, `*.sh text eol=lf`, `*.ps1 text eol=lf`
    - _Requirements: 4.4, 4.5_

  - [x] 2.3 Create `.kiroignore`
    - List `.env`, `.env.*`, `!.env.example`, `*.pem`, `*.key`
    - _Requirements: 4.6, 4.7_

  - [x]* 2.4 Verify ignore rules
    - Confirm `git check-ignore .env .env.local` reports both ignored and `.env.example` not ignored
    - Confirm the `.gitignore` diff shows additions only
    - _Requirements: 4.1, 4.2_

- [x] 3. Create `.devcontainer/devcontainer.json`
  - Use the `mcr.microsoft.com/devcontainers/base:ubuntu` image and the `docker-outside-of-docker` feature
  - Set `forwardPorts` to `[5432]` and `postCreateCommand` to `cp -n .env.example .env`
  - Include no Secret, and keep every other file independent of it
  - _Requirements: 3.1, 3.2, 3.3, 3.4_

- [x] 4. Create the smoke-check scripts
  - [x] 4.1 Create `scripts/smoke-check.sh`
    - Resolve the repo root from `BASH_SOURCE`, and call Compose with `--project-directory "$ROOT"`
    - Run checks in order: Docker and Compose v2 available, `.env` exists (with copy hint on failure), `docker compose up -d`, then poll `docker inspect` health every 2 s for up to 60 s
    - Print `OK: <check>` or `FAIL: <check>` per check, print `OK: PostgreSQL is healthy` on success, `FAIL: PostgreSQL is healthy` on timeout
    - Exit 0 when all pass and 1 on any failure; treat an empty container id or inspect error as not healthy yet
    - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9_

  - [x] 4.2 Create `scripts/smoke-check.ps1`
    - Use `$Root = Split-Path -Parent $PSScriptRoot` and `--project-directory $Root` so the working directory does not matter
    - Reproduce the same checks, output strings, order and exit codes as the Bash script, using `$LASTEXITCODE`, a `Stopwatch` and `Start-Sleep -Seconds 2`
    - _Requirements: 6.1, 6.2, 6.3_

  - [x]* 4.3 Run static checks on the scripts
    - Run `shellcheck scripts/smoke-check.sh` and `Invoke-ScriptAnalyzer` on the PowerShell script if available
    - Confirm `git ls-files --eol scripts/smoke-check.sh` reports LF
    - _Requirements: 4.5, 5.1, 6.1_

- [x] 5. Checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 6. Create `README.md`
  - Cover in order: overview (training prototype for MAIS officers and applicants), UC-01 scope and out-of-scope list, planned stack with a note that frontend and backend code are not yet present, prerequisites (Docker with Compose v2, Git), quick start (copy env, `docker compose up -d`, smoke check on Bash and PowerShell, `docker compose down`), running on laptop, Codespaces and Linux server, data and secrets policy, and the `docker compose down -v` note for password changes
  - Add a file list with a one-sentence purpose for every file created by this feature
  - _Requirements: 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 8.1, 8.2, 9.2, 9.3, 9.4, 10.1, 10.2_

- [x] 7. Final checkpoint - Ensure all tests pass
  - Confirm `git diff --stat` shows no changes under `docs/kiro/` or `sample-data/`
  - Ensure all tests pass, ask the user if questions arise.
  - _Requirements: 9.1_

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Checkpoints ensure incremental validation
- The design has no Correctness Properties, so no property tests are planned

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2", "2.1", "2.2", "2.3", "3"] },
    { "id": 1, "tasks": ["1.3", "2.4", "4.1", "4.2"] },
    { "id": 2, "tasks": ["4.3"] },
    { "id": 3, "tasks": ["5"] },
    { "id": 4, "tasks": ["6"] },
    { "id": 5, "tasks": ["7"] }
  ]
}
```
