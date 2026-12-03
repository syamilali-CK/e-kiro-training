#!/usr/bin/env bash
# Smoke check for the e-Faraid dev environment (fictional training data only).
# Starts the Compose stack and waits up to 60 s for the database to be healthy.
# Exit code: 0 when all checks pass, 1 otherwise.

set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TIMEOUT=60
INTERVAL=2

# Check 1: Docker and Compose v2
if ! docker compose version >/dev/null 2>&1; then
  echo "FAIL: Docker is available"
  exit 1
fi
echo "OK: Docker is available"

# Check 2: .env exists
if [ ! -f "$ROOT/.env" ]; then
  echo "FAIL: .env file exists"
  echo "Copy .env.example to .env and run again."
  exit 1
fi
echo "OK: .env file exists"

# Check 3: start the stack
if ! docker compose --project-directory "$ROOT" up -d; then
  echo "FAIL: Compose stack starts"
  exit 1
fi
echo "OK: Compose stack starts"

# Check 4: wait for healthy
elapsed=0
while [ "$elapsed" -lt "$TIMEOUT" ]; do
  cid="$(docker compose --project-directory "$ROOT" ps -q db 2>/dev/null || true)"
  if [ -n "$cid" ]; then
    status="$(docker inspect -f '{{.State.Health.Status}}' "$cid" 2>/dev/null || true)"
    if [ "$status" = "healthy" ]; then
      echo "OK: PostgreSQL is healthy"
      exit 0
    fi
  fi
  sleep "$INTERVAL"
  elapsed=$((elapsed + INTERVAL))
done

echo "FAIL: PostgreSQL is healthy"
exit 1
