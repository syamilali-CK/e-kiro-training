---
inclusion: always
---

# Tech

## Stack

- Frontend: React + TypeScript on Vite, TanStack Router and Query, Tailwind CSS.
- Backend: FastAPI, Pydantic, SQLAlchemy, Alembic.
- Database: PostgreSQL 16 (`postgres:16-alpine`).

Status: only the database and its tooling exist today. Frontend and backend code are not present yet. Do not assume they exist. Why: the README states this, and wrong assumptions lead to commands that fail.

## Run everything

Docker Compose is the only supported way to run services. Why: it gives every laptop, Codespace and Linux server the same setup.

```bash
cp .env.example .env              # PowerShell: Copy-Item .env.example .env
docker compose up -d              # start
docker compose ps                 # status and health
docker compose down               # stop, keep data
docker compose down -v            # stop and delete the pgdata volume
```

The database listens on `127.0.0.1:${POSTGRES_PORT}` only. Why: it must not be reachable from other hosts.

## Smoke check

```bash
./scripts/smoke-check.sh          # Linux, macOS, Codespaces
```
```powershell
.\scripts\smoke-check.ps1         # Windows
```

It starts the stack if needed, waits up to 60 s for PostgreSQL to be healthy, prints `OK:` or `FAIL:` per check, and exits 0 or 1.

## Tests

No test suite exists yet. When the code is added, use these commands and update this file if they change. Run them from inside the folder named.

```bash
cd backend && pytest              # backend
cd frontend && npm test -- --run  # frontend, single run, no watch mode
```

Why `--run`: watch mode never exits and blocks automated runs.

## Rules

- Secrets live only in `.env`, which Git and Kiro ignore. Never put a real secret in the repo. Why: `.env.example` is committed and must stay placeholder-only.
- Config comes from environment variables, not hardcoded values. Why: the same code runs on laptop, Codespaces and server.
- Scripts use LF line endings (`.gitattributes` enforces it). Why: CRLF breaks `.sh` scripts on Linux.
