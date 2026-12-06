# Requirements Document

## Introduction

This feature covers the first step of use case UC-01 of the e-Faraid Inheritance Module, a training prototype. Seeded users log in with email and password and land on a page for their role. An Applicant registers an inheritance case (deceased details, relationship, declared heirs), saves it as a draft or submits it, and sees their own cases. An Officer sees submitted cases in a read-only work queue. An Administrator reaches a placeholder page only.

The feature also adds the `backend` and `frontend` services to the existing Docker Compose setup, so the whole stack runs with `docker compose up -d`.

Out of scope: account self-sign-up, forgot or reset password, social login, document upload, AI extraction, officer validation, Faraid calculation, investigation reports, estate distribution, user-management features, production deployment and cloud resources. Test data is fictional.

Note: the `sample-data/` folder mentioned in the request does not exist in the workspace, so no requirement depends on it.

## Glossary

- **e-Faraid**: The inheritance module prototype described in this document.
- **Frontend**: The React and TypeScript web application in `frontend/`, served by Vite.
- **Backend**: The FastAPI application in `backend/` that exposes the API under `/api`.
- **Database**: The PostgreSQL 16 service defined in `docker-compose.yml`.
- **Dev_Stack**: The Docker Compose services `db`, `backend` and `frontend` started by `docker compose up -d`.
- **User**: A person with an account in e-Faraid. Each User has exactly one Role.
- **Role**: One of Applicant, Officer or Administrator.
- **Applicant**: A User with the Applicant Role who registers cases.
- **Officer**: A User with the Officer Role (MAIS officer) who views submitted cases.
- **Administrator**: A User with the Administrator Role. This feature gives the Administrator a login and a placeholder page only.
- **Login_Form**: The Frontend form that collects email and password.
- **Auth_Service**: The Backend component that verifies credentials, tracks failed attempts, and creates and ends Sessions.
- **Session**: The authenticated state of a User, held in an HTTP-only cookie issued by the Backend.
- **Lockout**: A 15-minute period during which the Auth_Service rejects login for an account after 5 consecutive failed attempts.
- **Case**: An inheritance case record owned by one Applicant.
- **Case_Form**: The Frontend form used to create a Case.
- **Case_Service**: The Backend component that validates, stores and lists Cases.
- **Deceased**: The person whose estate is the subject of a Case, described by full name, IC number, date of death and state of last residence.
- **IC_Number**: A Malaysian identity number written in the format `000000-00-0000` (six digits, hyphen, two digits, hyphen, four digits). Only fictional IC numbers are used.
- **Masked_IC_Number**: An IC_Number with all digits hidden except the last four, for example `******-**-1234`.
- **Declared_Heir**: A person the Applicant states as an heir, with a name and a relationship to the Deceased.
- **Relationship**: The relationship of a person to the Deceased, chosen from a fixed list defined in the design.
- **Case_Status**: The state of a Case. This feature uses `Draft` and `Submitted - awaiting documents`.
- **Reference_Number**: The unique Case identifier in the format `EF-YYYY-NNNN`, where YYYY is the year of submission and NNNN is a zero-padded sequence number that starts at 0001 each year.
- **My_Cases_Page**: The Frontend page at `/my-cases`.
- **Work_Queue_Page**: The Frontend page at `/work-queue`.
- **Admin_Page**: The placeholder Frontend page at `/admin`.
- **Seed_Script**: The script that creates one fictional test User per Role.
- **Public_Route**: A Frontend route reachable without a Session. Only `/login` is a Public_Route.
- **Protected_Route**: Any Frontend route that is not a Public_Route.
- **Codespace_Host**: A host name ending in `.app.github.dev`, used when the Frontend is opened through GitHub Codespaces.

## Requirements

### Requirement 1: Login form validation

**User Story:** As a User, I want clear errors next to the login fields, so that I can correct my input before signing in.

#### Acceptance Criteria

1. WHEN a User submits the Login_Form with an empty email, THE Login_Form SHALL display a "required" error next to the email field and send no request to the Backend.
2. WHEN a User submits the Login_Form with an email that is not a valid email address, THE Login_Form SHALL display an "invalid email" error next to the email field and send no request to the Backend.
3. WHEN a User submits the Login_Form with an empty password, THE Login_Form SHALL display a "required" error next to the password field and send no request to the Backend.
4. WHEN the Backend receives a login request with a missing or malformed email or password, THE Auth_Service SHALL respond with HTTP 422 and one error entry per invalid field.
5. WHEN the Backend responds with field errors, THE Login_Form SHALL display each error next to the field it names.

### Requirement 2: Credential verification

**User Story:** As a User, I want to log in with my email and password, so that I can reach the pages for my role.

#### Acceptance Criteria

1. WHEN the Auth_Service receives a login request with an email and password that match an active User, THE Auth_Service SHALL create a Session and respond with the User's name and Role.
2. IF the email matches no User, THEN THE Auth_Service SHALL respond with HTTP 401 and the message "Invalid email or password".
3. IF the password does not match the stored hash of the User, THEN THE Auth_Service SHALL respond with HTTP 401 and the same message "Invalid email or password".
4. WHEN the Auth_Service rejects a login for an unknown email or a wrong password, THE Auth_Service SHALL return responses that have the same status code, body and message for both causes.
5. THE Login_Form SHALL display the message returned by the Auth_Service for a rejected login in a single area above the form fields.
6. THE Auth_Service SHALL compare the submitted password with the stored hash and SHALL NOT compare plain-text passwords.

### Requirement 3: Account lockout

**User Story:** As an administrator of the prototype, I want repeated failed logins to lock the account, so that password guessing is slowed down.

#### Acceptance Criteria

1. WHEN the Auth_Service records the 5th consecutive failed login for an existing User, THE Auth_Service SHALL start a Lockout of 15 minutes for that User.
2. WHEN the Auth_Service receives a login request for a User under Lockout, THE Auth_Service SHALL respond with HTTP 423 and a message that states the account is locked and for how many minutes, rounded up.
3. WHILE a User is under Lockout, THE Auth_Service SHALL reject login requests for that User even when the password is correct.
4. WHEN a Lockout ends, THE Auth_Service SHALL accept login requests for that User and reset the failed-attempt count to 0.
5. WHEN a login succeeds, THE Auth_Service SHALL reset the failed-attempt count of that User to 0.
6. WHEN the Backend responds with the locked message, THE Login_Form SHALL display that message in the area above the form fields.
7. THE Auth_Service SHALL store the failed-attempt count and the Lockout end time in the Database.

### Requirement 4: Role-based redirect after login

**User Story:** As a User, I want to land on the page for my role, so that I can start work immediately.

#### Acceptance Criteria

1. WHEN an Applicant logs in successfully, THE Frontend SHALL navigate to `/my-cases`.
2. WHEN an Officer logs in successfully, THE Frontend SHALL navigate to `/work-queue`.
3. WHEN an Administrator logs in successfully, THE Frontend SHALL navigate to `/admin`.
4. THE Admin_Page SHALL display a placeholder message and no user-management features.
5. WHEN a User with a Session opens `/login`, THE Frontend SHALL navigate to the landing page for the Role of that User.

### Requirement 5: Session persistence and logout

**User Story:** As a User, I want to stay logged in across page refreshes and to log out when I choose, so that I do not sign in repeatedly and can end my session safely.

#### Acceptance Criteria

1. WHEN the Auth_Service creates a Session, THE Auth_Service SHALL deliver the Session in a cookie with the HttpOnly and SameSite=Lax attributes.
2. WHERE the Backend runs with the environment variable that marks the deployment as using HTTPS, THE Auth_Service SHALL add the Secure attribute to the Session cookie.
3. WHEN the Frontend loads, THE Frontend SHALL request the current User from the Backend and restore the logged-in state when the Backend confirms a valid Session.
4. WHEN a User refreshes the browser on a Protected_Route with a valid Session, THE Frontend SHALL show the same page without displaying the Login_Form.
5. THE Auth_Service SHALL end a Session 8 hours after it was created.
6. WHEN a User selects "Log out", THE Auth_Service SHALL end the Session and clear the Session cookie, and THE Frontend SHALL navigate to `/login`.
7. WHILE a User is logged in, THE Frontend SHALL display the User's name and a "Log out" control on every Protected_Route.
8. IF the Backend responds with HTTP 401 to a request from a Protected_Route, THEN THE Frontend SHALL clear the logged-in state and navigate to `/login`.

### Requirement 6: Route protection and authorization

**User Story:** As a User, I want pages and data limited to the right roles, so that private case data stays private.

#### Acceptance Criteria

1. WHEN a visitor without a Session opens a Protected_Route, THE Frontend SHALL navigate to `/login`.
2. WHEN a User opens a Protected_Route that belongs to a different Role, THE Frontend SHALL navigate to the landing page for the Role of that User.
3. IF the Backend receives a request to a non-public endpoint without a valid Session, THEN THE Backend SHALL respond with HTTP 401.
4. IF the Backend receives a request to an endpoint that requires a Role the User does not have, THEN THE Backend SHALL respond with HTTP 403.
5. THE Backend SHALL accept cross-origin requests only from the origin set in the environment variable for the Frontend origin.

### Requirement 7: Password and sensitive data handling

**User Story:** As a stakeholder, I want passwords and personal identifiers protected, so that the prototype follows basic security practice.

#### Acceptance Criteria

1. THE Auth_Service SHALL store passwords only as argon2 or bcrypt hashes.
2. THE Backend SHALL exclude passwords and password hashes from every API response and every log entry.
3. THE Backend SHALL write an IC_Number to logs only as a Masked_IC_Number.
4. THE Frontend SHALL contain no secrets, and THE Frontend SHALL receive configuration only through variables that are safe to expose in a browser.
5. THE Backend SHALL read the Session signing key, database credentials and Frontend origin from environment variables.

### Requirement 8: Register a case entry point

**User Story:** As an Applicant, I want a clear way to start a new case, so that I can begin registration.

#### Acceptance Criteria

1. WHEN an Applicant opens the My_Cases_Page, THE Frontend SHALL display a "Register a new case" button.
2. WHEN an Applicant selects "Register a new case", THE Frontend SHALL open the Case_Form.
3. WHEN a User with the Officer Role or the Administrator Role opens the My_Cases_Page, THE Frontend SHALL navigate to the landing page for that Role.

### Requirement 9: Deceased and relationship fields

**User Story:** As an Applicant, I want to enter the deceased person's details and my relationship to them, so that the case describes the estate correctly.

#### Acceptance Criteria

1. THE Case_Form SHALL provide fields for the Deceased full name, IC_Number, date of death and state of last residence, and a field for the Applicant's Relationship to the Deceased.
2. WHEN an Applicant submits the Case_Form with the full name empty or longer than 200 characters, THE Case_Form SHALL display an error next to the full name field.
3. WHEN an Applicant enters an IC_Number that does not match the format `000000-00-0000`, THE Case_Form SHALL display an error next to the IC_Number field that states the required format.
4. WHEN an Applicant enters a date of death later than the current date, THE Case_Form SHALL display an error next to the date of death field.
5. WHEN an Applicant submits the Case_Form with no state of last residence selected, THE Case_Form SHALL display an error next to the state field.
6. THE Case_Form SHALL offer the 13 Malaysian states and 3 federal territories as the choices for the state of last residence.
7. WHEN an Applicant submits the Case_Form with no Relationship selected, THE Case_Form SHALL display an error next to the Relationship field.
8. WHEN the Case_Service receives a Case with an invalid full name, IC_Number, date of death, state or Relationship, THE Case_Service SHALL respond with HTTP 422 and one error entry per invalid field.
9. FOR ALL valid Deceased details, saving a Case and then reading it back SHALL return the same IC_Number, full name, date of death, state and Relationship (round-trip property).

### Requirement 10: Declared heirs

**User Story:** As an Applicant, I want to add and remove declared heirs, so that the case lists everyone I declare.

#### Acceptance Criteria

1. THE Case_Form SHALL display one Declared_Heir row with a name field and a Relationship field when the form opens.
2. WHEN an Applicant selects "Add heir", THE Case_Form SHALL add an empty Declared_Heir row.
3. WHEN an Applicant selects "Remove" on a Declared_Heir row, THE Case_Form SHALL remove that row.
4. WHILE the Case_Form has exactly one Declared_Heir row, THE Case_Form SHALL disable the "Remove" control on that row.
5. WHEN an Applicant submits the Case_Form with a Declared_Heir name that is empty or longer than 200 characters, THE Case_Form SHALL display an error next to that name field.
6. WHEN an Applicant submits the Case_Form with a Declared_Heir that has no Relationship, THE Case_Form SHALL display an error next to that Relationship field.
7. IF the Case_Service receives a Case with no Declared_Heir, THEN THE Case_Service SHALL respond with HTTP 422 with an error that names the heirs list.
8. WHEN the Case_Service receives a Case with more than 30 Declared_Heirs, THE Case_Service SHALL respond with HTTP 422 with an error that names the heirs list.
9. FOR ALL valid Cases, THE Case_Service SHALL return the Declared_Heirs in the same order and with the same names and Relationships as were saved (round-trip property).

### Requirement 11: Save a draft

**User Story:** As an Applicant, I want to save a case as a draft, so that I can finish it later.

#### Acceptance Criteria

1. WHEN an Applicant selects "Save as draft" with a valid Case_Form, THE Case_Service SHALL store the Case with the Case_Status `Draft` and without a Reference_Number.
2. WHEN an Applicant selects "Save as draft", THE Case_Service SHALL apply the same field validation as for a submission.
3. WHEN a Case is created, THE Case_Service SHALL record the creating Applicant and the creation time in UTC.
4. WHEN an Applicant saves a draft successfully, THE Frontend SHALL navigate to the My_Cases_Page and display the Case with the status `Draft`.

### Requirement 12: Submit a case

**User Story:** As an Applicant, I want to submit my case, so that MAIS can start processing it.

#### Acceptance Criteria

1. WHEN an Applicant selects "Submit" with a valid Case_Form, THE Case_Service SHALL store the Case, assign a Reference_Number and set the Case_Status to `Submitted - awaiting documents`.
2. THE Case_Service SHALL assign Reference_Numbers that are unique and follow the format `EF-YYYY-NNNN`.
3. WHEN two Cases are submitted in the same year, THE Case_Service SHALL give the later submission the higher sequence number.
4. WHEN an Applicant submits a Case, THE Case_Service SHALL record the submission time in UTC.
5. WHEN an Applicant submits a Case successfully, THE Frontend SHALL display the Reference_Number and the Case_Status.
6. IF a field of the Case_Form is invalid on submit, THEN THE Case_Service SHALL store no Case and assign no Reference_Number.
7. IF the Case_Service fails to store a Case, THEN THE Frontend SHALL display an error message and keep the entered values in the Case_Form.
8. THE Case_Service SHALL set no Case_Status other than `Draft` and `Submitted - awaiting documents`, so that no Case reaches a final status without an Officer action.

### Requirement 13: My cases list

**User Story:** As an Applicant, I want to see my own cases, so that I can follow their progress.

#### Acceptance Criteria

1. WHEN an Applicant opens the My_Cases_Page, THE Frontend SHALL list the Cases created by that Applicant, each with Reference_Number, Deceased full name, Case_Status and date.
2. THE Case_Service SHALL return to an Applicant only the Cases created by that Applicant.
3. IF an Applicant requests a Case created by another Applicant, THEN THE Case_Service SHALL respond with HTTP 404.
4. WHEN an Applicant has no Cases, THE My_Cases_Page SHALL display a message that no cases exist yet.
5. WHEN an Applicant refreshes the My_Cases_Page, THE Frontend SHALL list the same Cases as before the refresh.
6. THE My_Cases_Page SHALL show a Draft Case with the text "Draft" in place of a Reference_Number.
7. THE Frontend SHALL display the IC_Number of the Deceased only as a Masked_IC_Number in list views.

### Requirement 14: Officer work queue

**User Story:** As an Officer, I want to see submitted cases, so that I know which cases are waiting.

#### Acceptance Criteria

1. WHEN an Officer opens the Work_Queue_Page, THE Frontend SHALL list all Cases with the Case_Status `Submitted - awaiting documents`, each with Reference_Number, Deceased full name, Case_Status and submission date.
2. THE Case_Service SHALL exclude Cases with the Case_Status `Draft` from the Officer list.
3. THE Work_Queue_Page SHALL provide no control that changes the Case_Status of a Case.
4. WHEN there are no submitted Cases, THE Work_Queue_Page SHALL display a message that the queue is empty.
5. IF an Applicant or an Administrator requests the Officer work queue endpoint, THEN THE Backend SHALL respond with HTTP 403.

### Requirement 15: Seeded test users

**User Story:** As a trainer, I want one fictional test user per role, so that I can demonstrate each role without sign-up.

#### Acceptance Criteria

1. WHEN the Seed_Script runs, THE Seed_Script SHALL create one User for each of the Roles Applicant, Officer and Administrator, with fictional names and `example.test` email addresses.
2. WHEN the Seed_Script runs a second time, THE Seed_Script SHALL create no duplicate Users.
3. WHEN the Seed_Script runs, THE Seed_Script SHALL create a second Applicant so that case ownership can be demonstrated.
4. THE Seed_Script SHALL read the seed passwords from environment variables defined in `.env.example` with placeholder values.
5. THE Seed_Script SHALL store the seed passwords only as hashes.
6. THE Seed_Script SHALL use only fictional names and fictional IC numbers.

### Requirement 16: Database schema management

**User Story:** As a developer, I want every schema change in a migration, so that the database is the same on every machine.

#### Acceptance Criteria

1. THE Backend SHALL create the tables for Users, Cases and Declared_Heirs through Alembic migrations.
2. THE Backend SHALL name database tables in plural snake_case.
3. WHEN the `backend` service starts, THE Backend SHALL apply all pending Alembic migrations before it accepts requests.
4. THE Case_Service SHALL store the Applicant who created each Case as a reference to a User.

### Requirement 17: Docker Compose development environment

**User Story:** As a developer, I want one command to start the whole stack, so that I get the same setup on a laptop, in a Codespace and on a Linux server.

#### Acceptance Criteria

1. WHEN a developer runs `docker compose up -d` with a valid `.env`, THE Dev_Stack SHALL start the `db`, `backend` and `frontend` services.
2. THE `backend` service SHALL start only after the `db` service reports healthy.
3. THE `backend` service SHALL run uvicorn with auto-reload and SHALL provide a health check that succeeds when the Backend answers a health endpoint.
4. THE `frontend` service SHALL run the Vite dev server with hot reload, listening on `0.0.0.0` and SHALL provide a health check that succeeds when the dev server answers on port 5173.
5. THE Dev_Stack SHALL publish only port 5173 of the `frontend` service for browser use, and THE `db` service SHALL remain bound to `127.0.0.1` only.
6. THE Dev_Stack SHALL keep the `backend` port unpublished to the host network, reachable only from other Compose services.
7. WHEN the Frontend sends a request to a path beginning with `/api`, THE Vite dev server SHALL proxy it to `backend:8000`.
8. WHERE the Frontend is opened through a Codespace_Host, THE Vite dev server SHALL accept requests whose host name ends in `.app.github.dev`.
9. THE Dev_Stack SHALL read all configuration from environment variables supplied by `.env`, and `.env.example` SHALL list every variable with placeholder values only.
10. IF a required variable is missing from `.env`, THEN THE Dev_Stack SHALL fail with a message that names the variable.
11. THE repository SHALL keep `.env` out of Git.
12. THE Dev_Stack SHALL preserve the existing `db` service settings, the `pgdata` volume and the existing smoke-check scripts.
13. WHEN the smoke-check scripts run against a running Dev_Stack, THE smoke-check scripts SHALL continue to report `OK:` for the database health check.

### Requirement 18: Automated tests

**User Story:** As a developer, I want automated tests that run inside the containers, so that I can check the feature on any machine.

#### Acceptance Criteria

1. THE Backend SHALL include tests for login success, wrong password, unknown email, lockout after 5 failed attempts, and the end of a Lockout.
2. THE Backend SHALL include tests for Case validation, including a malformed IC_Number, a future date of death, an empty Declared_Heir list and a missing Relationship.
3. THE Backend SHALL include tests that an Applicant cannot read or list another Applicant's Case and that an Officer sees submitted Cases but not Drafts.
4. THE Frontend SHALL include tests for the Login_Form validation and error display, and for the Case_Form validation and Declared_Heir add and remove behavior.
5. WHEN a developer runs `docker compose exec backend pytest` and `docker compose exec frontend npm test -- --run`, THE test commands SHALL run non-interactively, finish, and exit with code 0 when all tests pass.
6. THE Backend tests and Frontend tests SHALL use fictional data only.
7. FOR ALL strings that match the pattern of six digits, a hyphen, two digits, a hyphen and four digits, THE IC_Number validator SHALL accept the string, and FOR ALL other strings THE IC_Number validator SHALL reject the string.
8. FOR ALL dates strictly later than the current date, THE date-of-death validator SHALL reject the date, and FOR ALL dates on or before the current date THE date-of-death validator SHALL accept the date.
