# Implementation Plan: Document Upload

## Overview

This plan adds document upload, the mock extractor, three checks and the officer review page to e-Faraid. It builds on `login-and-registration`. The backend is built first (pure rules, then storage and API), then the frontend. The design uses Python and TypeScript, so no language choice is needed.

Conventions for every task:

- Run all commands non-interactively and inside the containers: `docker compose exec backend pytest` and `docker compose exec frontend npm test -- --run`. Never run watch mode.
- Use fictional data only. No real names, IC numbers, documents or secrets in code, fixtures, tests, logs or screenshots. Sample files carry the text "FICTIONAL SAMPLE" where the format allows.
- The extractor is a mock. Write no code that calls an OCR or AI service or any network address. Write no share calculation code. Set no Case_Status and add no status.
- Provide no endpoint that edits or deletes a Document, an Extracted_Field or a Flag, and no endpoint that serves the uploaded file.
- Do not modify `scripts/smoke-check.sh` or `scripts/smoke-check.ps1`. Keep the `db` service, the `pgdata` volume and the unpublished `backend` port.
- Every schema change is an Alembic migration.
- Property tests use Hypothesis with at least 100 examples and a comment `Feature: document-upload, Property N: <text>`. Each test task writes its own file, named in the task.
- No frontend tests are written in this spec (the request asks for backend tests).

## Tasks

- [x] 1. Confirm the sample data contract
  - Check that `sample-data/expected-fields.json` exists and matches the structure in the design section "Expected fields file" (`documents[]` with `file_name`, `document_type`, `registered_case`, `fields[]`, `expected_flags[]`), and that each listed sample file exists next to it
  - If the file or a sample file is missing, or the structure or the meaning of "uncertain" differs from the design, stop and ask the user. Do not invent expected flags
  - Confirm every sample uses fictional names and IC numbers
  - _Requirements: 4.1, 4.4, 10.5, 12.4_

- [x] 2. Configuration, Compose and dependencies
  - [x] 2.1 Add configuration and Compose settings
    - Add `UPLOAD_DIR=/data/uploads` and `SAMPLE_DATA_DIR=/sample-data` to `.env.example` (and to the local `.env` only if the user agrees)
    - Edit `docker-compose.yml`: `backend` gets volumes `./sample-data:/sample-data:ro` and `uploads:/data/uploads`, both variables in the `${VAR:?VAR is not set, copy .env.example to .env}` form, and the top-level `uploads:` volume
    - Add `UPLOAD_DIR` and `SAMPLE_DATA_DIR` to `app/config.py` with the same fail-at-start behaviour as the other variables
    - Add `python-multipart` to `backend/requirements.txt`
    - Leave the `db` service, `pgdata`, the unpublished `backend` port and both smoke-check scripts unchanged
    - _Requirements: 9.2, 10.6, 11.1, 11.2, 11.3, 11.4, 11.5_

- [x] 3. Create the database schema
  - [x] 3.1 Add models and the Alembic migration
    - Create `app/models/document.py`, `extracted_field.py`, `document_flag.py` and export them from `app/models/__init__.py`
    - Create `alembic/versions/0002_documents_and_fields.py` (revises `0001_users_sessions_cases`) with the tables, check constraints, unique keys, indexes and `ON DELETE CASCADE` from the design. Do not change `cases`
    - _Requirements: 3.4, 9.1, 9.5, 9.6, 9.7_

- [x] 4. Implement the pure rules
  - [x] 4.1 Implement the upload validator
    - Create `app/services/upload_validation.py` with `ALLOWED_EXTENSIONS`, `MAX_FILE_SIZE = 5 * 1024 * 1024`, `validate_upload(filename, data)` returning `None` or an `UploadError(status, message)` with the exact messages in Req 2.4 to 2.7, and `read_limited(stream, limit)` that reads in chunks and stops at `limit + 1` bytes
    - Check content signatures for PDF, JPEG, PNG and valid UTF-8 without NUL for TXT. Ignore the client content type
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8_

  - [x] 4.2 Write property test for upload acceptance
    - File: `backend/tests/test_upload_validation_props.py`
    - **Property 1: Upload acceptance**
    - **Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 12.8**

  - [x] 4.3 Write unit tests for upload validation
    - File: `backend/tests/test_upload_validation.py`
    - Cover each Allowed_File_Type accepted, an unsupported extension, exactly 5 MB accepted, 5 MB plus one byte rejected, an empty file, a PNG with a `.pdf` name, `.JPG` upper case, and `read_limited` stopping after `limit + 1` bytes
    - _Requirements: 12.1, 2.8_

  - [x] 4.4 Implement the checks
    - Create `app/services/document_checks.py` with `REQUIRED`, `normalise_name`, `normalise_ic`, `missing_flags`, `uncertain_flags`, `mismatch_flags` and `run_checks(document_type, fields, registered_name, registered_ic)` returning Flags in the fixed order, with fixed messages that contain no values
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 6.8, 6.9, 6.10, 6.11, 6.12_

  - [x] 4.5 Write property test for the missing check
    - File: `backend/tests/test_check_missing_props.py`
    - **Property 3: Missing check**
    - **Validates: Requirements 6.2, 12.9**

  - [x] 4.6 Write property test for the uncertain check
    - File: `backend/tests/test_check_uncertain_props.py`
    - **Property 4: Uncertain check**
    - **Validates: Requirements 6.3, 12.9**

  - [x] 4.7 Write property test for the mismatch check
    - File: `backend/tests/test_check_mismatch_props.py`
    - **Property 5: Mismatch check**
    - **Validates: Requirements 6.4, 6.5, 6.6, 6.7, 6.8, 12.9**

  - [x] 4.8 Write property test for check composition
    - File: `backend/tests/test_check_composition_props.py`
    - **Property 6: Check composition**
    - **Validates: Requirements 6.1, 6.7, 6.9, 6.10, 6.11, 6.12**

  - [x] 4.9 Write unit tests for the three checks
    - File: `backend/tests/test_document_checks.py`
    - For each of the Missing_Check, Uncertain_Check and Mismatch_Check: one input that raises a Flag and one that does not. Also cover a name that differs only by case and spacing, an IC without hyphens, a field with both `uncertain` and `mismatch`, and the `other` type with no Required_Fields
    - _Requirements: 12.3_

  - [x] 4.10 Implement the mock extractor
    - Create `app/services/mock_extractor.py` with `load_expected(path)` (validates every entry: non-empty value needs a source text, confidence in `high|medium|low`, known field names) and `extract(filename)` (file name match without case, empty-value entries dropped, unknown file name returns no fields). Read only the Expected_Fields_File. No network access and no reading of the uploaded bytes
    - Raise one `ExtractionConfigError` for a missing file, invalid JSON or an invalid entry
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7, 4.8_

  - [x] 4.11 Write unit tests for the mock extractor
    - File: `backend/tests/test_mock_extractor.py`
    - Cover a match without case, an unknown file name, a value without source text, a bad confidence label, a missing file, invalid JSON, and that no socket is opened (patch `socket.socket` to fail)
    - _Requirements: 4.1, 4.2, 4.3, 4.5, 4.6_

- [x] 5. Checkpoint - Pure rules
  - Ensure all tests pass with `docker compose exec backend pytest`, ask the user if questions arise.

- [ ] 6. Implement upload and review on the backend
  - [x] 6.1 Implement schemas and the document service
    - Create `app/schemas/document.py` (`DocumentOut`, `ExtractedFieldOut`, `FlagOut`, `ReviewCaseOut`, value lists, field labels, `missing_fields`)
    - Create `app/services/document_service.py`: check ownership (404), Draft (409), limit of 20 (409), `document_type` (422), read and validate the file, extract, run checks, write the file under a generated UUID name, insert Document, fields and flags in one transaction, remove the file when the database write fails; list Documents for an owned Case; build `ReviewCaseOut` for a submitted Case
    - Store the display file name with any path part removed and at most 255 characters. Derive `content_type` from the extension
    - Log only ids and counts
    - _Requirements: 1.3, 1.4, 1.6, 2.9, 3.3, 3.4, 5.1, 5.4, 6.1, 9.2, 9.3, 9.4, 9.5, 9.7, 10.1, 10.2_

  - [ ] 6.2 Implement the endpoints
    - Create `app/api/documents.py`: `POST` and `GET /api/cases/{case_id}/documents` (Applicant only, multipart with `file` and `document_type` only, errors in the shared shape), explicit 405 for `PUT`, `PATCH`, `DELETE` on the Document paths, header `X-Content-Type-Options: nosniff` on Document responses
    - Add `GET /api/work-queue/{case_id}` to `app/api/work_queue.py` (Officer only, 404 for a missing or Draft Case with the same body)
    - Register the router in `app/main.py`. Map `ExtractionConfigError` and database failures to the generic 500 body. Confirm the Origin middleware covers the upload
    - _Requirements: 1.3, 1.4, 1.5, 2.4, 2.5, 2.6, 2.7, 2.12, 7.2, 7.3, 7.4, 7.5, 8.5, 8.6, 10.3, 10.4_

  - [~] 6.3 Write property test for rejected uploads
    - File: `backend/tests/test_upload_rejection_props.py`
    - **Property 2: Rejected upload changes nothing**
    - **Validates: Requirements 1.3, 1.4, 1.6, 2.9, 3.3, 9.7**

  - [~] 6.4 Write property test for the stored result round trip
    - File: `backend/tests/test_document_roundtrip_props.py`
    - **Property 7: Stored result round trip**
    - **Validates: Requirements 4.4, 5.1, 5.4, 5.8, 8.2**

  - [~] 6.5 Write property test for visibility
    - File: `backend/tests/test_document_visibility_props.py`
    - **Property 8: Visibility**
    - **Validates: Requirements 1.3, 7.5, 8.2, 8.5, 8.6**

  - [~] 6.6 Write API tests for upload and access
    - File: `backend/tests/test_documents_api.py`
    - Cover a successful upload with fields, source text, confidence and flags in the 201 body; the Case_Status unchanged after upload; rejected uploads (415, 413, 422) leaving no rows and no files; 401, 403, 404 (foreign and missing, same body), 409 (Draft and the limit of 20), 405 for `PUT`, `PATCH`, `DELETE`; ignored client-sent values; stored file name never containing the client name; file removed when the database write is forced to fail
    - _Requirements: 12.2, 12.5, 1.3, 1.4, 1.5, 1.6, 2.9, 7.2, 7.3, 7.4, 9.2, 9.4, 9.7_

  - [~] 6.7 Write the sample document test
    - File: `backend/tests/test_sample_documents.py`
    - Parametrise over every Sample_Document in `sample-data/expected-fields.json`: create a submitted Case from `registered_case`, upload the sample with its `document_type` through the endpoint, and expect the stored Flags to equal `expected_flags` as a set of `(field_name, code)`. Fail with a clear message when the file or a sample is missing
    - _Requirements: 12.4, 4.1, 6.1_

  - [~] 6.8 Write unit tests for officer review
    - File: `backend/tests/test_review_api.py`
    - Cover `GET /api/work-queue/{case_id}` for an Officer with Documents and with none, 404 for a Draft and a missing Case, 403 for an Applicant and an Administrator, 401 without a Session, and the same Flags as the Applicant saw
    - _Requirements: 8.2, 8.3, 8.5, 8.6, 8.7_

- [~] 7. Checkpoint - Backend complete
  - Ensure all tests pass with `docker compose exec backend pytest`, ask the user if questions arise.

- [ ] 8. Implement the frontend
  - [~] 8.1 Create the API client and pre-check
    - Create `src/api/documents.ts` (`uploadDocument` with `FormData` and no manual `Content-Type`, `listDocuments`, `getReviewCase`) and types in `src/api/types.ts`; map backend `errors` to the file field
    - Create `src/features/documents/upload-precheck.ts` with `precheckFile(name, size)` using the wording of Req 2.4 and 2.6
    - Confirm `route-guard.ts` treats `/my-cases/<id>` as an Applicant path and `/work-queue/<id>` as an Officer path. Extend it only if it does not
    - _Requirements: 2.10, 2.11, 3.2, 8.1_

  - [~] 8.2 Build the document components
    - Create `UploadForm.tsx`, `DocumentCard.tsx`, `FieldRow.tsx` and `FlagList.tsx` under `src/features/documents/`. Show value, Source_Text and Confidence as text, "Not found" for missing Required_Fields, Flag codes as text, "No issues found by the automatic checks." when there are none, and no edit or delete control. Render all values as plain text
    - _Requirements: 2.10, 3.1, 3.2, 5.2, 5.3, 5.5, 5.7, 6.13, 6.14, 7.1_

  - [~] 8.3 Build the pages and links
    - Create `routes/my-cases.$caseId.tsx` (Draft shows the message only; Submitted shows `UploadForm`, the Document list and the sentence "These flags come from an automatic check. An officer reviews every case.") and `routes/work-queue.$caseId.tsx` (Reference_Number, Case_Status, registered name and IC_Number, Documents, empty-state message, no controls that change anything)
    - Add links in `MyCasesTable.tsx` (Submitted_Cases only) and `WorkQueueTable.tsx`
    - _Requirements: 1.1, 1.2, 1.7, 5.6, 6.15, 7.1, 8.1, 8.2, 8.3, 8.4, 8.7, 8.8_

- [~] 9. Update the README
  - Edit `README.md`: add a short "Document upload" note (what the feature does, that extraction is a mock reading `sample-data/expected-fields.json`, the two new variables, and `docker compose exec backend pytest`)
  - _Requirements: 11.1, 12.6_

- [~] 10. Final checkpoint - Ensure all tests pass
  - Run `docker compose up -d`, `docker compose exec backend pytest` and `docker compose exec frontend npm test -- --run`, and `./scripts/smoke-check.sh` (or the PowerShell script on Windows). Confirm that every Sample_Document gives its expected flags, that an unsupported file type and a file over 5 MB are rejected with nothing saved, and that no Case_Status changed. Ask the user if questions arise.
  - _Requirements: 11.4, 12.4, 12.6_

## Notes

- Tasks marked with `*` are optional. None is marked here, because each test maps to a "Done when" item or a stated requirement.
- Task 1 is a gate: the sample file is a stated input and does not exist yet.
- Each task references requirements for traceability.
- Property tests validate the universal properties in the design. Sample-file, access and storage behaviour use example tests.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1"] },
    { "id": 1, "tasks": ["2.1", "3.1", "4.1", "4.4", "4.10"] },
    { "id": 2, "tasks": ["4.2", "4.3", "4.5", "4.6", "4.7", "4.8", "4.9", "4.11"] },
    { "id": 3, "tasks": ["5"] },
    { "id": 4, "tasks": ["6.1"] },
    { "id": 5, "tasks": ["6.2"] },
    { "id": 6, "tasks": ["6.3", "6.4", "6.5", "6.6", "6.7", "6.8"] },
    { "id": 7, "tasks": ["7"] },
    { "id": 8, "tasks": ["8.1"] },
    { "id": 9, "tasks": ["8.2"] },
    { "id": 10, "tasks": ["8.3", "9"] },
    { "id": 11, "tasks": ["10"] }
  ]
}
```
