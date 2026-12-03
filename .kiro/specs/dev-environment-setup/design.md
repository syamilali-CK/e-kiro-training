# Design Document

## Overview

This design describes the development environment for the e-Faraid Inheritance Module training prototype. The deliverable is a set of configuration files and two scripts. It contains no application code.

The environment has one runtime component: a PostgreSQL 16 container started by Docker Compose. Everything else supports it: an environment template, an optional Codespaces devcontainer, ignore and line-ending files, two smoke-check scripts (Bash and PowerShell), and a README.

Design decisions:

| Decision | Rationale |
|---|---|
| One Compose service named `db`, official `postgres:16` image, tag pinned to major version `16-alpine` | Meets Requirement 1.1 with a small image. Same image on laptop, Codespaces and Linux server. |
| All values come from `${VAR}` interpolation, required ones use `${VAR:?message}` | Compose itself prints the missing variable name (Requirement 1.6). No custom validation code. |
| Port bound as `127.0.0.1:${POSTGRES_PORT}:5432` | Database is not reachable from other hosts (Requirement 1.7). Codespaces port forwarding still works for the loopback port. |
| Healthcheck uses `pg_isready` with the container's own `POSTGRES_USER` and `POSTGRES_DB` | Credentials are defined once in the Env_File. |
| Smoke check reads health via `docker inspect`, not by connecting to PostgreSQL | No `psql` client is needed on the host. |
| Smoke-check scripts take no configuration variables | The Env_Template lists only the variables Compose uses, and the scripts need none. |
| Devcontainer uses the `docker-outside-of-docker` feature | Gives Docker access in Codespaces without nested daemons. The stack is not dependent on it (Requirement 3.4). |

Research notes (Compose behavior relied on): Compose reads a `.env` file in the project directory automatically for interpolation, and `${VAR:?err}` aborts with the given message when `VAR` is unset or empty. `$$` escapes a literal `$` so the shell inside the container expands the variable. A `healthcheck` with `CMD-SHELL` runs inside the container, where the official image already exports `POSTGRES_USER` and `POSTGRES_DB`. See the [Compose interpolation reference](https://docs.docker.com/reference/compose-file/interpolation/) and the [PostgreSQL image documentation](https://hub.docker.com/_/postgres).

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|cp .env.example .env| Env[.env]
    Dev -->|run| Smoke[scripts/smoke-check.sh or .ps1]
    Smoke -->|docker compose up -d| Compose[docker-compose.yml]
    Env -->|interpolation| Compose
    Compose --> DB[(db: postgres 16)]
    DB --- Vol[(named volume: pgdata)]
    Smoke -->|docker inspect health| DB
    Dev -->|Codespaces| DC[.devcontainer/devcontainer.json]
    DC -.optional, provides Docker.-> Compose
```

The smoke check flow:

```mermaid
flowchart TD
    A[Start] --> B{docker and compose v2 available?}
    B -- no --> F1[FAIL: Docker is available, exit 1]
    B -- yes --> C[OK: Docker is available]
    C --> D{.env exists?}
    D -- no --> F2[FAIL: .env file exists + copy hint, exit 1]
    D -- yes --> E[OK: .env file exists]
    E --> G[docker compose up -d]
    G -- error --> F3[FAIL: Compose stack starts, exit 1]
    G -- ok --> H[OK: Compose stack starts]
    H --> I[Poll health every 2 s, up to 60 s]
    I -- healthy --> J[OK: PostgreSQL is healthy, exit 0]
    I -- timeout --> F4[FAIL: PostgreSQL is healthy, exit 1]
```

Repository layout produced by this feature:

```
.
├── docker-compose.yml
├── .env.example
├── .gitignore          (extended)
├── .gitattributes
├── .kiroignore
├── README.md
├── .devcontainer/
│   └── devcontainer.json
└── scripts/
    ├── smoke-check.sh
    └── smoke-check.ps1
```

`docs/kiro/` and `sample-data/` are not touched (Requirement 9.1).

## Components and Interfaces

### docker-compose.yml

One service, one volume, no network overrides, no build step.

```yaml
services:
  db:
    image: postgres:16-alpine
    restart: unless-stopped
    environment:
      POSTGRES_DB: ${POSTGRES_DB:?POSTGRES_DB is not set, copy .env.example to .env}
      POSTGRES_USER: ${POSTGRES_USER:?POSTGRES_USER is not set, copy .env.example to .env}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?POSTGRES_PASSWORD is not set, copy .env.example to .env}
    ports:
      - "127.0.0.1:${POSTGRES_PORT:?POSTGRES_PORT is not set, copy .env.example to .env}:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 5s
      timeout: 5s
      retries: 10
      start_period: 10s

volumes:
  pgdata:
```

Notes:
- The healthcheck budget (10 s start period plus 10 retries at 5 s) fits the 60 s smoke-check wait on normal hardware.
- The `postgres:16-alpine` image tag is a design choice. The requirement only asks for PostgreSQL 16.
- The snippet above is the design target. Implementation may adjust formatting but not the behavior.

### .env.example

Four variables, each preceded by a one-line comment. All values are fictional training values, not Secrets.

| Variable | Training value | Purpose |
|---|---|---|
| `POSTGRES_DB` | `efaraid_dev` | Database name created on first start. |
| `POSTGRES_USER` | `efaraid_user` | Database role created on first start. |
| `POSTGRES_PASSWORD` | `training-only-not-a-secret` | Placeholder password for the local training database. |
| `POSTGRES_PORT` | `5432` | Host port bound on 127.0.0.1. |

Copying the file to `.env` without edits starts the stack (Requirement 2.5). The password value is an obvious placeholder so it is never mistaken for a real credential.

### .devcontainer/devcontainer.json

```json
{
  "name": "e-faraid-dev",
  "image": "mcr.microsoft.com/devcontainers/base:ubuntu",
  "features": {
    "ghcr.io/devcontainers/features/docker-outside-of-docker:1": {}
  },
  "forwardPorts": [5432],
  "postCreateCommand": "cp -n .env.example .env"
}
```

It contains no Secrets. `postCreateCommand` copies the template only if `.env` is missing, which is safe because the template holds only training values. Without this file, the README steps work unchanged (Requirement 3.4).

### .gitignore (extended, not replaced)

All existing lines stay. Append a block:

```
# e-Faraid dev environment
.env.*
!.env.example

# Node.js / Vite
node_modules/
dist/
.vite/
npm-debug.log*
```

The existing file already ignores `.env` and `dist/`. The new lines are explicit so intent is clear, and `!.env.example` keeps the template tracked. Order matters: the negation comes after `.env.*`.

### .gitattributes

```
* text=auto eol=lf
*.sh text eol=lf
*.ps1 text eol=lf
```

`* text=auto eol=lf` sets LF for all text files (Requirement 4.4). The explicit `*.sh` rule guarantees Bash scripts keep LF after a Windows checkout (Requirement 4.5). PowerShell 5.1 and 7 both accept LF.

### .kiroignore

```
.env
.env.*
!.env.example
*.pem
*.key
```

### scripts/smoke-check.sh (Bash)

Interface: no arguments. Exit code 0 when all checks pass, 1 otherwise. Output is one line per check, `OK: <name>` or `FAIL: <name>`.

Logic, in order:
1. `set -u`. Resolve the repo root: `ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"`.
2. Check Docker: `docker compose version >/dev/null 2>&1`. On failure print `FAIL: Docker is available`, exit 1. Otherwise print `OK: Docker is available`.
3. Check `"$ROOT/.env"` exists. On failure print `FAIL: .env file exists` followed by `Copy .env.example to .env and run again.`, exit 1. Otherwise print `OK: .env file exists`.
4. Run `docker compose --project-directory "$ROOT" up -d`. On failure print `FAIL: Compose stack starts`, exit 1. Otherwise print `OK: Compose stack starts`.
5. Get the container id: `docker compose --project-directory "$ROOT" ps -q db`.
6. Poll every 2 s until 60 s elapse: `docker inspect -f '{{.State.Health.Status}}' <id>`. If the value is `healthy`, print `OK: PostgreSQL is healthy` (the output contains the required phrase "PostgreSQL is healthy") and exit 0.
7. On timeout print `FAIL: PostgreSQL is healthy`, exit 1.

### scripts/smoke-check.ps1 (PowerShell)

Same checks, same output strings, same exit codes, same order.
- Repo root: `$Root = Split-Path -Parent $PSScriptRoot`. This makes the script independent of the working directory (Requirement 6.3).
- Compose is always called with `--project-directory $Root`.
- Docker check uses `docker compose version *> $null` and `$LASTEXITCODE`.
- Timing uses a `Stopwatch` and `Start-Sleep -Seconds 2`.
- Exit with `exit 1` or `exit 0` explicitly.

Because `docker compose` is invoked with `--project-directory`, both scripts find `docker-compose.yml` and `.env` in the repo root regardless of the caller's directory.

### README.md

Sections, in order: Overview (training prototype for MAIS officers and applicants), Scope of UC-01 and out-of-scope list, Planned stack (React with TypeScript on Vite, TanStack Router and Query, Tailwind CSS, FastAPI, Pydantic, SQLAlchemy, Alembic; frontend and backend code not yet present), Prerequisites (Docker with Compose v2, Git), Quick start (copy env, `docker compose up -d`, smoke check on Bash and PowerShell, `docker compose down`), Running on a laptop / Codespaces / Linux server, Data and secrets policy (all data fictional, no Secret in the repo), File list with one sentence per created file.

The README file list is also the one-sentence explanation required by Requirement 10.

### Requirements coverage

| Requirement | Satisfied by |
|---|---|
| 1 | `docker-compose.yml` |
| 2 | `.env.example` |
| 3 | `.devcontainer/devcontainer.json` |
| 4 | `.gitignore`, `.gitattributes`, `.kiroignore` |
| 5 | `scripts/smoke-check.sh` |
| 6 | `scripts/smoke-check.ps1` |
| 7, 10 | `README.md` |
| 8, 9 | Whole change set: no real data, no secrets, no app code, no edits to `docs/kiro/` or `sample-data/` |

## Data Models

There is no application data model. The only persistent state is the PostgreSQL data directory in the named volume `pgdata`. No schema, table or migration is created by this feature.

Configuration data model (the Env_File): four `KEY=value` lines as listed under `.env.example`.

## Error Handling

| Situation | Behavior |
|---|---|
| Required variable missing or empty | `docker compose` aborts and prints the message from `${VAR:?message}`, which names the variable (Requirement 1.6). |
| Docker or Compose v2 missing | Smoke check prints `FAIL: Docker is available`, exits 1. |
| `.env` missing | Smoke check prints `FAIL: .env file exists` and the copy instruction, exits 1. It checks this before calling Compose. |
| `docker compose up -d` fails (for example port in use) | Smoke check prints `FAIL: Compose stack starts` after Compose's own error text, exits 1. |
| Database not healthy in 60 s | Smoke check prints `FAIL: PostgreSQL is healthy`, exits 1. |
| Container id empty or `docker inspect` fails during polling | Treated as "not healthy yet" and retried until the timeout. |
| Changed `POSTGRES_PASSWORD` after first start | The volume keeps the old password. The README notes that `docker compose down -v` resets the data. |

## Testing Strategy

Property-based testing does not apply to this feature. The deliverables are declarative configuration (Compose, devcontainer, ignore files), a documentation file, and two short scripts with fixed behavior and no input space. There is no pure function with universal properties, so the Correctness Properties section is omitted.

Planned verification, all example-based:

- **Static checks**
  - `docker compose config` succeeds with the training `.env` and fails naming the variable when one is removed (Requirements 1.4, 1.6).
  - `docker compose config` output shows port binding `127.0.0.1` and a named volume (1.2, 1.7).
  - `shellcheck scripts/smoke-check.sh` passes. PowerShell script passes `Invoke-ScriptAnalyzer` if available.
  - `devcontainer.json` parses as valid JSON.
- **Repository hygiene checks**
  - `git check-ignore .env .env.local` reports ignored. `git check-ignore .env.example` reports not ignored.
  - Every pre-existing `.gitignore` line is still present (diff shows additions only).
  - `git ls-files --eol scripts/smoke-check.sh` shows `eol=lf`.
  - Search for secrets and real-looking IC numbers returns nothing. `git diff --stat` shows no changes under `docs/kiro/` or `sample-data/`.
- **Smoke-check scenarios (run both scripts)**
  1. Happy path: `.env` copied unchanged. Expect `OK:` lines, `OK: PostgreSQL is healthy`, exit 0.
  2. `.env` removed. Expect `FAIL: .env file exists` with hint, exit non-zero.
  3. Docker unavailable (for example `PATH` without docker). Expect `FAIL: Docker is available`, exit non-zero.
  4. Timeout: temporarily set an invalid healthcheck or an unreachable condition. Expect `FAIL: PostgreSQL is healthy` after about 60 s, exit non-zero.
  5. Run the PowerShell script from a different working directory and confirm it succeeds (Requirement 6.3).
  6. Compare the output text of both scripts for the same scenario. They must match.
- **Environment checks**
  - Laptop: run the README quick start on Windows (PowerShell) and Linux or macOS (Bash).
  - Codespaces: open the repo, confirm `docker compose up -d` works and the smoke check passes. Also confirm the steps work without the devcontainer.
  - Linux server: run the README steps over SSH.
- **README review**: confirm the file list covers every created file with one sentence each (Requirements 7.8, 10).
