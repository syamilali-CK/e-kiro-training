# e-Faraid Inheritance Module

e-Faraid Inheritance Module is a training prototype for MAIS officers and applicants. This repository holds a PostgreSQL 16 database, a FastAPI backend and a React frontend, all run by Docker Compose, plus configuration and smoke-check scripts.

## Scope

The prototype covers use case UC-01: an applicant registers an inheritance case and submits documents, AI extracts and checks document fields, and an officer validates every case.

Out of scope:

- Faraid calculation
- Investigation reports
- Estate distribution
- Any cloud resources

## Stack

- Frontend: React with TypeScript on Vite, TanStack Router and Query, Tailwind CSS
- Backend: FastAPI, Pydantic, SQLAlchemy, Alembic
- Database: PostgreSQL 16

All three run as Docker Compose services: `db`, `backend` and `frontend`.

## Prerequisites

- Docker with Docker Compose v2 (`docker compose version` must work)
- Git

## Quick start

1. Copy the environment template. The training values work without edits.

   Bash:

   ```bash
   cp .env.example .env
   ```

   PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Start the stack:

   ```bash
   docker compose up -d
   ```

3. Run the smoke check. It starts the stack if needed and waits up to 60 seconds for PostgreSQL to become healthy.

   Bash (Linux, macOS, Codespaces):

   ```bash
   ./scripts/smoke-check.sh
   ```

   PowerShell (Windows):

   ```powershell
   .\scripts\smoke-check.ps1
   ```

   Each check prints `OK: <check>` or `FAIL: <check>`. The script exits with code 0 when every check passes and 1 otherwise.

4. Run the tests and seed the fictional training users (the stack must be running):

   ```bash
   docker compose exec backend pytest
   docker compose exec frontend npm test -- --run
   docker compose exec backend python -m app.seed
   ```

5. Stop the stack:

   ```bash
   docker compose down
   ```

Data is kept in the named volume `pgdata`. PostgreSQL reads `POSTGRES_PASSWORD` only on first start. If you change the password, `POSTGRES_USER` or `POSTGRES_DB` in `.env` afterwards, run `docker compose down -v` to delete the volume and recreate the database. This deletes all data in it.

## Running the project

### Laptop

Install Docker (Docker Desktop on Windows and macOS, Docker Engine on Linux) and Git, clone the repository, then follow the quick start. Use the PowerShell script on Windows and the Bash script on Linux or macOS.

### GitHub Codespaces

Open the repository in a Codespace. The optional `.devcontainer/devcontainer.json` gives the Codespace Docker access and copies `.env.example` to `.env` if `.env` is missing. Then run `docker compose up -d` and `./scripts/smoke-check.sh`. The devcontainer is optional: the quick start steps work without it.

### Linux server

Install Docker Engine with the Compose v2 plugin and Git, clone the repository over SSH, then follow the quick start with the Bash script. The database port is bound to `127.0.0.1` only, so it is not reachable from other hosts. Use an SSH tunnel to reach it from your machine.

## Data and secrets policy

All data in this repository is fictional. No real person, IC number or document is used. No Secret (real password, token, API key or credential) belongs in the repository. The values in `.env.example` are training placeholders. Your local `.env` is ignored by Git and Kiro.

## Files created by this feature

| File | Purpose |
|---|---|
| `docker-compose.yml` | Defines the PostgreSQL 16 `db` service with a named volume, a healthcheck and a loopback-only port. |
| `.env.example` | Template listing every environment variable with fictional training values. |
| `.gitignore` | Keeps `.env` files, Node.js and Vite build output out of Git, while keeping `.env.example` tracked. |
| `.gitattributes` | Forces LF line endings so scripts run on every platform. |
| `.kiroignore` | Stops Kiro from reading `.env` files, private keys and certificates. |
| `.devcontainer/devcontainer.json` | Optional GitHub Codespaces setup that provides Docker and copies the environment template. |
| `scripts/smoke-check.sh` | Bash script that starts the stack and checks that PostgreSQL is healthy. |
| `scripts/smoke-check.ps1` | PowerShell version of the smoke check with the same checks, output and exit codes. |
| `README.md` | This file: project overview, setup steps and the list of created files. |
