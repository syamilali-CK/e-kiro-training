---
inclusion: always
---

# Structure

## Today

```
docker-compose.yml   .env.example   README.md
scripts/             smoke-check.sh, smoke-check.ps1
.devcontainer/       optional Codespaces setup
.kiro/               specs and steering
```

## Planned layout

Create `frontend/` and `backend/` at the repo root only when code is added. Why: the two halves deploy and test separately, so they stay separate.

```
frontend/
  src/
    routes/        one file per page (TanStack Router)
    components/    shared UI, PascalCase.tsx
    features/      one folder per area: cases/, documents/, review/
    api/           typed calls to the backend
  tests/
backend/
  app/
    api/           FastAPI routers, one per resource
    models/        SQLAlchemy models
    schemas/       Pydantic schemas
    services/      business logic, including extraction and checks
  alembic/         database migrations
  tests/
```

## Naming

- Folders and Python files: `snake_case`. Why: Python convention.
- React components: `PascalCase.tsx`. Other frontend files: `kebab-case.ts`. Why: React convention, and it separates components from helpers.
- Database tables: plural `snake_case` (`cases`, `documents`). Why: one predictable style.
- Every schema change is an Alembic migration. Never edit the database by hand. Why: migrations make the schema reproducible on every machine.

## Placement rules

- AI extraction code lives in `backend/app/services/` and returns each field with its source text. Why: product rule 2 needs the source text stored, not only the value.
- No share calculation code anywhere. Why: product rule 1.
- Test data lives in `backend/tests/` or `frontend/tests/` and is fictional. Why: product rule 4.
