# Requirements Document

## Introduction

e-Faraid Inheritance Module is a training prototype for MAIS officers and applicants. The proof of concept covers use case UC-01: an applicant registers an inheritance case and submits documents, AI extracts and checks document fields, and an officer validates every case.

This feature sets up the development environment only. It delivers a Docker Compose stack with a PostgreSQL 16 database, environment-based configuration, repository hygiene files, smoke-check scripts and a README. The planned stack (React with TypeScript on Vite, TanStack Router and Query, Tailwind CSS, FastAPI, Pydantic, SQLAlchemy and Alembic) is documented but not implemented here. The environment must behave the same on a laptop, in GitHub Codespaces and on a Linux server.

Out of scope: frontend code, backend code, Faraid calculation, investigation reports, estate distribution, and any cloud resources.

## Glossary

- **Dev_Environment**: The set of files created by this feature in the repository root, `.devcontainer/` and `scripts/`.
- **Compose_Stack**: The services defined in `docker-compose.yml`, run with `docker compose`.
- **Database_Service**: The PostgreSQL 16 service in the Compose_Stack.
- **Env_Template**: The `.env.example` file that lists every environment variable with fictional training values.
- **Env_File**: The developer's local `.env` file, copied from the Env_Template and never committed.
- **Devcontainer_Config**: The `.devcontainer/devcontainer.json` file used by GitHub Codespaces.
- **Smoke_Check**: The pair of scripts `scripts/smoke-check.sh` (Bash) and `scripts/smoke-check.ps1` (PowerShell) that verify the Compose_Stack.
- **Ignore_Files**: The `.gitignore`, `.gitattributes` and `.kiroignore` files.
- **Kiro_Ignore**: The `.kiroignore` file that lists paths Kiro must not read.
- **README**: The `README.md` file in the repository root.
- **Protected_Paths**: The existing course directories `docs/kiro/` and `sample-data/`.
- **Fictional_Data**: Invented names, identifiers and values that do not correspond to any real person, IC number or document.
- **Secret**: Any real password, token, API key or credential.

## Requirements

### Requirement 1: PostgreSQL service in Docker Compose

**User Story:** As a developer, I want a PostgreSQL 16 database started by Docker Compose, so that I have a consistent database on any machine.

#### Acceptance Criteria

1. THE Compose_Stack SHALL define a single service, the Database_Service, that uses a PostgreSQL 16 image.
2. THE Database_Service SHALL store its data in a named Docker volume.
3. THE Database_Service SHALL define a healthcheck that runs `pg_isready` against the configured database user and database name.
4. THE Compose_Stack SHALL read the database name, user, password and published port from environment variables.
5. WHEN `docker compose up -d` is run with a valid Env_File, THE Database_Service SHALL start and report the status "healthy".
6. IF a required database environment variable is missing, THEN THE Compose_Stack SHALL fail with an error message that names the missing variable.
7. THE Compose_Stack SHALL publish the database port on the loopback interface only.

### Requirement 2: Environment variable template

**User Story:** As a developer, I want a template of all configuration values, so that I can create my local configuration without guessing.

#### Acceptance Criteria

1. THE Dev_Environment SHALL include an Env_Template at `.env.example`.
2. THE Env_Template SHALL list every environment variable used by the Compose_Stack and the Smoke_Check.
3. THE Env_Template SHALL contain only Fictional_Data and placeholder training values.
4. THE Env_Template SHALL contain no Secret.
5. WHEN a developer copies the Env_Template to `.env` without edits, THE Compose_Stack SHALL start with the training values.
6. THE Env_Template SHALL document each variable with a one-line comment.

### Requirement 3: Optional Codespaces devcontainer

**User Story:** As a developer, I want an optional devcontainer, so that I can work in GitHub Codespaces without local setup.

#### Acceptance Criteria

1. THE Dev_Environment SHALL include a Devcontainer_Config at `.devcontainer/devcontainer.json`.
2. THE Devcontainer_Config SHALL provide Docker access so that `docker compose up -d` runs inside Codespaces.
3. THE Devcontainer_Config SHALL contain no Secret.
4. THE Compose_Stack, the Smoke_Check and the README instructions SHALL run without the Devcontainer_Config.

### Requirement 4: Repository ignore and line-ending files

**User Story:** As a developer, I want ignore and line-ending rules, so that secrets stay out of the repository and scripts work on every platform.

#### Acceptance Criteria

1. THE `.gitignore` SHALL ignore the Env_File and every `.env.*` file except the Env_Template.
2. THE `.gitignore` SHALL retain all entries that exist in the current `.gitignore`.
3. THE `.gitignore` SHALL add entries for Node.js and Vite build output, including `node_modules/` and `dist/`.
4. THE `.gitattributes` SHALL set LF line endings for all text files.
5. THE `.gitattributes` SHALL set LF line endings for `*.sh` files so that Bash scripts run in Linux containers after a checkout on Windows.
6. THE Kiro_Ignore SHALL list the Env_File and every `.env.*` file except the Env_Template.
7. THE Kiro_Ignore SHALL list private key and certificate file patterns (`*.pem`, `*.key`).

### Requirement 5: Bash smoke check

**User Story:** As a developer on Linux, macOS or Codespaces, I want a Bash smoke check, so that I can verify the environment with one command.

#### Acceptance Criteria

1. THE Smoke_Check SHALL include `scripts/smoke-check.sh`.
2. WHEN `scripts/smoke-check.sh` is run, THE Smoke_Check SHALL start the Compose_Stack with `docker compose up -d`.
3. WHEN the Compose_Stack has started, THE Smoke_Check SHALL wait for the Database_Service to become healthy for up to 60 seconds.
4. THE Smoke_Check SHALL print one line per check in the form "OK: <check name>" or "FAIL: <check name>".
5. WHEN the Database_Service is healthy, THE Smoke_Check SHALL print "PostgreSQL is healthy".
6. IF the Database_Service is not healthy within 60 seconds, THEN THE Smoke_Check SHALL print "FAIL: PostgreSQL is healthy" and exit with a non-zero code.
7. IF Docker or Docker Compose is not installed, THEN THE Smoke_Check SHALL print "FAIL: Docker is available" and exit with a non-zero code.
8. IF the Env_File does not exist, THEN THE Smoke_Check SHALL print "FAIL: .env file exists" with an instruction to copy the Env_Template, and exit with a non-zero code.
9. WHEN every check passes, THE Smoke_Check SHALL exit with code 0.

### Requirement 6: PowerShell smoke check

**User Story:** As a developer on Windows, I want a PowerShell smoke check, so that I get the same verification without Bash.

#### Acceptance Criteria

1. THE Smoke_Check SHALL include `scripts/smoke-check.ps1`.
2. THE `scripts/smoke-check.ps1` script SHALL perform the same checks, print the same messages and use the same exit codes as `scripts/smoke-check.sh`.
3. WHEN `scripts/smoke-check.ps1` is run from any working directory, THE Smoke_Check SHALL run `docker compose` against the repository root.

### Requirement 7: README

**User Story:** As a new team member, I want a README, so that I understand the project and can run it.

#### Acceptance Criteria

1. THE README SHALL describe e-Faraid Inheritance Module as a training prototype for MAIS officers and applicants.
2. THE README SHALL state the scope of UC-01 and list the out-of-scope items.
3. THE README SHALL list the planned stack and state that frontend and backend code are not yet present.
4. THE README SHALL list the prerequisites: Docker with Docker Compose v2 and Git.
5. THE README SHALL give step-by-step commands to copy the Env_Template, start the Compose_Stack, run the Smoke_Check on Bash and PowerShell, and stop the Compose_Stack.
6. THE README SHALL explain how to run the project on a laptop, in GitHub Codespaces and on a Linux server.
7. THE README SHALL state that all data is fictional and that no Secret belongs in the repository.
8. THE README SHALL list each file created by this feature with a one-sentence purpose.

### Requirement 8: Fictional data and secret hygiene

**User Story:** As a project owner, I want the repository free of real data and secrets, so that the training prototype is safe to share.

#### Acceptance Criteria

1. THE Dev_Environment SHALL contain only Fictional_Data.
2. THE Dev_Environment SHALL contain no Secret.
3. THE Dev_Environment SHALL read every configuration value from environment variables.
4. THE Dev_Environment SHALL contain no hard-coded database credentials outside the Env_Template.

### Requirement 9: Protected course files and scope

**User Story:** As a course maintainer, I want the existing course files untouched and the scope limited, so that the environment setup does not affect other material.

#### Acceptance Criteria

1. THE Dev_Environment SHALL leave every file in the Protected_Paths unchanged.
2. THE Dev_Environment SHALL contain no frontend code and no backend application code.
3. THE Dev_Environment SHALL define no cloud resources.
4. THE Dev_Environment SHALL contain no Faraid calculation, investigation report or estate distribution content.

### Requirement 10: Reviewability

**User Story:** As a reviewer, I want each created file explained in one sentence, so that I can review the setup quickly.

#### Acceptance Criteria

1. WHEN the setup is complete, THE Dev_Environment SHALL provide a one-sentence explanation of each created file.
2. THE README SHALL contain the explanations required by criterion 1.
