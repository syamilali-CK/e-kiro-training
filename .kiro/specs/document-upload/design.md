# Design Document

## Overview

This design adds document upload, mock AI extraction and three checks to the e-Faraid prototype, and a read-only review page for the Officer. It builds on `login-and-registration` and reuses its sessions, `require_role`, shared error shape, Origin middleware, IC masking and Compose stack.

Product rules kept by this design:

- The extractor is a mock that reads a sample file. No OCR or AI call exists. The extractor and the checks live in `backend/app/services/` and return every field with its source text.
- No code sets a Case_Status or calculates shares. No endpoint changes or deletes an extracted value.
- Test data is fictional.

### Key design decisions

| Decision | Choice | Reason |
|---|---|---|
| Mock lookup key | Uploaded file name, compared without case | The mock must not read the file (Req 4.7). The file name is the only stable link between an upload and a sample entry |
| Unknown file name | No fields returned, so every Required_Field is flagged `missing` | Predictable, needs no extra error path, and shows the Missing_Check on real use |
| Validation order | Session, role, case ownership, case status, document count, document type, file | Cheap and authoritative checks run before the file is read |
| File acceptance | Extension plus content signature, client content type ignored | A client controls the extension and content type. A signature check stops a renamed file at no real cost |
| Size limit | Read in chunks, stop at Max_File_Size + 1 | Rejects oversized files without holding them in memory |
| Persist flags | Stored at upload in `document_flags` | Case values cannot change after submit, so flags are stable, and the Officer sees exactly what the Applicant saw |
| File storage | Local named volume, server-generated name | Prototype scope. Client names never reach a path |
| Where results come from | Only Mock_Extractor and Check_Service | The upload request body carries no values, so a client cannot inject them (Req 7.4) |
| Checks as pure functions | `run_checks(document_type, fields, registered_name, registered_ic)` | Directly property-testable |
| Frontend tests | None added | The request asks for backend tests only. Frontend gets a small pure helper for the pre-check |

## Architecture

```mermaid
flowchart LR
    Browser -->|":5173"| FE["frontend (Vite)"]
    FE -->|"/api proxy, multipart"| BE["backend (FastAPI)"]
    BE --> DB[("db (postgres)")]
    BE --> UP[("uploads volume")]
    BE -.->|"read only"| SD["sample-data/expected-fields.json"]
```

### Upload sequence

```mermaid
sequenceDiagram
    participant F as Frontend
    participant A as Upload API
    participant V as Upload_Validator
    participant M as Mock_Extractor
    participant C as Check_Service
    participant D as Database + uploads
    F->>F: pre-check extension, size
    F->>A: POST /api/cases/{id}/documents (file, document_type)
    A->>A: session, role, owner, status, count, type
    A->>V: read file in chunks (max 5 MB + 1)
    alt invalid
        V-->>F: 413 / 415 / 422, nothing stored
    else valid
        A->>M: file name
        M-->>A: fields (value, source_text, confidence)
        A->>C: run_checks(type, fields, case name, case IC)
        C-->>A: flags
        A->>D: write file, insert document, fields, flags (one transaction)
        A-->>F: 201 document + fields + flags
    end
```

Nothing is written until validation, extraction and checks have all succeeded. The file is written first, then rows are inserted and committed. If the database write fails, the file is removed and the response is a generic 500. If extraction fails (invalid sample file), nothing is written. The Case row is never touched.

## Components and Interfaces

### Backend (`backend/app/`)

| Module | Responsibility |
|---|---|
| `models/document.py`, `models/extracted_field.py`, `models/document_flag.py` | SQLAlchemy models. Export from `models/__init__.py` |
| `schemas/document.py` | Pydantic response models (`DocumentOut`, `ExtractedFieldOut`, `FlagOut`, `ReviewCaseOut`) and the `DocumentType`, `FieldName`, `Confidence`, `FlagCode` value lists |
| `services/upload_validation.py` | Pure `validate_upload(filename, data)` returning `None` or an `UploadError(status, message)`, and `read_limited(stream, limit)` that reads in chunks |
| `services/mock_extractor.py` | `load_expected(path)`, `extract(filename)`. Reads the Expected_Fields_File. Validates entries (Req 4.5). No network access |
| `services/document_checks.py` | Pure `run_checks`, `missing_flags`, `uncertain_flags`, `mismatch_flags`, `normalise_name`, `normalise_ic` |
| `services/document_service.py` | Orchestrates upload (checks, extraction, storage, rollback), lists documents for a Case |
| `api/documents.py` | `POST` and `GET /api/cases/{case_id}/documents` (Applicant). Registers `405` for other methods |
| `api/work_queue.py` | Adds `GET /api/work-queue/{case_id}` (Officer) |
| `config.py` | Adds `UPLOAD_DIR` and `SAMPLE_DATA_DIR` (fail at start when missing, like the other variables) |

Existing `services/masking.py` already masks IC patterns in logs. The new code logs only ids and counts, and never values or file contents.

### HTTP API

| Method and path | Role | Success | Errors |
|---|---|---|---|
| `POST /api/cases/{case_id}/documents` | Applicant | 201 `DocumentOut` | 401, 403, 404, 409, 413, 415, 422, 500 |
| `GET /api/cases/{case_id}/documents` | Applicant | 200 `DocumentOut[]`, oldest first | 401, 403, 404 |
| `GET /api/work-queue/{case_id}` | Officer | 200 `ReviewCaseOut` | 401, 403, 404 |
| `PUT`, `PATCH`, `DELETE` on `/api/cases/{case_id}/documents` and `/{document_id}` | any | none | 405 |

The upload is `multipart/form-data` with two parts: `file` and `document_type`. No other part is read.

Error bodies use the shared shape:

```json
{ "errors": [ { "field": "file", "message": "The file is larger than 5 MB. Upload a smaller file." } ] }
```

Status codes: 404 for a missing or foreign Case (same body); 409 for a Draft or a Case at the 20 Document limit; 413 size; 415 type or content; 422 empty file or bad `document_type`; 500 generic (`{"message": "Something went wrong. Try again later."}`).

Response shape:

```json
{
  "id": "uuid",
  "document_type": "death_certificate",
  "file_name": "sample-death-certificate-01.txt",
  "size_bytes": 812,
  "uploaded_at": "2026-12-06T08:00:00Z",
  "fields": [
    { "field_name": "full_name", "label": "Full name", "value": "...", "source_text": "...", "confidence": "high" }
  ],
  "missing_fields": ["date_of_death"],
  "flags": [
    { "field_name": "date_of_death", "code": "missing", "message": "Date of death was not found in this document." }
  ]
}
```

`missing_fields` lists Required_Fields that have no usable value, so the Frontend can show "Not found" (Req 5.5). `ReviewCaseOut` holds `case_id`, `reference_number`, `status`, `deceased_full_name`, `deceased_ic_number` and `documents: DocumentOut[]`. The Officer detail returns the full registered IC_Number because the Officer must compare it with the document. Only Officers and the owning Applicant can read it, and logs stay masked.

### Expected fields file

The file does not exist in the workspace yet. This is the structure the design assumes. Task 1 checks the real file against it and stops for a decision when they differ.

```json
{
  "documents": [
    {
      "file_name": "sample-death-certificate-01.txt",
      "document_type": "death_certificate",
      "registered_case": { "full_name": "FICTIONAL NAME", "ic_number": "000000-00-0000" },
      "fields": [
        { "field_name": "full_name", "value": "FICTIONAL NAME", "source_text": "Name of deceased: FICTIONAL NAME", "confidence": "high" }
      ],
      "expected_flags": [
        { "field_name": "date_of_death", "code": "missing" }
      ]
    }
  ]
}
```

- `file_name` and `fields` drive the Mock_Extractor.
- `document_type`, `registered_case` and `expected_flags` drive the sample test (Req 12.4): the test creates a submitted Case with `registered_case`, uploads the sample with `document_type`, and compares stored Flags with `expected_flags` as a set of `(field_name, code)` pairs.
- Names in `field_name` and `confidence` use the codes in this design. Sample files themselves live in `sample-data/` next to the JSON and carry the text "FICTIONAL SAMPLE".
- Assumption that needs confirmation: "uncertain" means confidence `low`. If the real file marks `medium` as uncertain, change Req 6.3 and the Uncertain_Check before implementation.

### Checks

```python
REQUIRED = {
  "death_certificate": ("full_name", "ic_number", "date_of_death"),
  "ic_copy": ("full_name", "ic_number"),
  "other": (),
}
```

| Check | Rule |
|---|---|
| Missing | For each Required_Field of the type: no field returned, or `value.strip() == ""`, gives `missing` |
| Uncertain | For each returned field with a non-empty value and confidence `low`: `uncertain` |
| Mismatch | For `full_name` and `ic_number` with a non-empty value: compare to the registered value with the normalisers below. Differs gives `mismatch` |

Normalisers:

- `normalise_name(s)`: NFKC, `casefold()`, `" ".join(s.split())`.
- `normalise_ic(s)`: remove `-` and all white space.

Messages (fixed text, no values in them): "`<Label>` was not found in this document.", "`<Label>` was read with low confidence. Check it against the document.", "`<Label>` does not match the registered case." Sorting follows Req 6.10.

### Frontend (`frontend/src/`)

| Path | Content |
|---|---|
| `routes/my-cases.$caseId.tsx` | Case_Documents_Page. Draft shows a message only. Submitted shows the Upload_Form and the Document list |
| `routes/work-queue.$caseId.tsx` | Review_Page (read-only) |
| `features/documents/UploadForm.tsx` | File input, Document_Type select, submit button, error next to the file field, keeps type on error |
| `features/documents/upload-precheck.ts` | Pure `precheckFile(name, size)` returns a message or `null`. Same rules and wording as Req 2.4 and 2.6 |
| `features/documents/DocumentCard.tsx` | One Document: header, `FieldRow` list, `FlagList` or "No issues found by the automatic checks." |
| `features/documents/FieldRow.tsx` | Label, value or "Not found", Source_Text, Confidence text |
| `features/documents/FlagList.tsx` | Code text ("Missing", "Uncertain", "Mismatch") plus message |
| `api/documents.ts` | `uploadDocument` (FormData), `listDocuments`, `getReviewCase` |
| `features/cases/MyCasesTable.tsx` | Adds a link to `/my-cases/$caseId` for Submitted_Cases |
| `features/review/WorkQueueTable.tsx` | Adds a link to `/work-queue/$caseId`. Still no status control |

Behaviours:

- `UploadForm` sends `FormData` and no `Content-Type` header, so the browser sets the multipart boundary. After success it invalidates the TanStack Query list for the Case.
- All values render as React text nodes, never as HTML (Req 5.7).
- The page text states: "These flags come from an automatic check. An officer reviews every case."
- The route guard from `login-and-registration` owns `/my-cases/*` for Applicants and `/work-queue/*` for Officers. Task 8 confirms dynamic paths are covered.

### Environment and Compose

New variables (`.env.example`): `UPLOAD_DIR=/data/uploads` and `SAMPLE_DATA_DIR=/sample-data`. Both are paths, not secrets.

`docker-compose.yml`, `backend` service:

- volumes: `./sample-data:/sample-data:ro` and `uploads:/data/uploads`.
- environment: `UPLOAD_DIR` and `SAMPLE_DATA_DIR` in the `${VAR:?...}` form.
- top-level `volumes:` gains `uploads:`.

Tests set `UPLOAD_DIR` to a pytest temporary directory and use the real `SAMPLE_DATA_DIR` for the sample test.

## Data Models

```mermaid
erDiagram
    cases ||--o{ documents : has
    users ||--o{ documents : uploads
    documents ||--o{ extracted_fields : has
    documents ||--o{ document_flags : has
    documents {
        uuid id PK
        uuid case_id FK
        uuid uploaded_by FK
        text document_type
        text file_name
        text content_type
        int size_bytes
        text storage_key UK
        timestamptz uploaded_at
    }
    extracted_fields {
        uuid id PK
        uuid document_id FK
        int position
        text field_name
        text value
        text source_text
        text confidence
    }
    document_flags {
        uuid id PK
        uuid document_id FK
        int position
        text field_name
        text code
        text message
    }
```

Alembic migration `0002_documents_and_fields` (revises `0001_users_sessions_cases`):

- `documents`: `case_id` and `uploaded_by` not null foreign keys; `case_id` has `ON DELETE CASCADE`. Check `document_type IN ('death_certificate','ic_copy','other')`. Check `size_bytes BETWEEN 1 AND 5242880`. `storage_key` is a server-generated UUID string, unique. `content_type` is the type the Backend derives from the extension, never the client value. Index on `(case_id, uploaded_at)`.
- `extracted_fields`: `ON DELETE CASCADE` from `documents`. Check `confidence IN ('high','medium','low')`. Unique `(document_id, position)`. `value` and `source_text` not null; a missing field has no row (it appears in `missing_fields` only).
- `document_flags`: `ON DELETE CASCADE`. Check `code IN ('missing','uncertain','mismatch')`. Unique `(document_id, position)`. `position` keeps the fixed order of Req 6.10.
- No change to `cases`. No new status.

A sample entry whose value is empty or white space only is dropped by the Mock_Extractor, so it is never stored and the Missing_Check flags it. Every stored field therefore has a non-empty value and, by Req 4.5, a non-empty source text. `run_checks` still treats an empty value as missing, so it is correct for any input.

Stored file path: `UPLOAD_DIR / <storage_key>`. The extension is not part of the path.

## Correctness Properties

A correctness property is a characteristic that should hold across all valid executions of a system. Properties connect the requirements to machine-checked tests. Sample-file results and access rules are example tests, because input variety adds nothing there.

### Property 1: Upload acceptance

For any file name and byte string, `validate_upload` accepts exactly when the lower-cased extension is one of `.pdf`, `.jpg`, `.jpeg`, `.png`, `.txt`, the length is between 1 and 5 242 880 inclusive, and the content matches the extension (PDF, JPEG and PNG signatures; TXT is valid UTF-8 without NUL). For a rejection it returns 415 for an extension or content problem, 413 for an oversized file and 422 for an empty file.

**Validates: Requirements 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 12.8**

### Property 2: Rejected upload changes nothing

For any Case and any rejected upload (bad type, bad content, oversize, empty, bad Document_Type, Draft Case, foreign Case, Case at the limit), the number of rows in `documents`, `extracted_fields` and `document_flags`, the number of files in the upload directory, and every column of the Case are the same before and after.

**Validates: Requirements 1.3, 1.4, 1.6, 2.9, 3.3, 9.7**

### Property 3: Missing check

For any Document_Type, any list of extracted fields and any registered values, the Missing_Check returns a `missing` Flag for a Field_Name exactly when it is a Required_Field of the type and no field has that name or its value is empty or white space only. It returns no other `missing` Flag.

**Validates: Requirements 6.2, 12.9**

### Property 4: Uncertain check

For any list of extracted fields, the Uncertain_Check returns an `uncertain` Flag for a Field_Name exactly when a field with that name has a non-empty value and confidence `low`. It returns no other `uncertain` Flag.

**Validates: Requirements 6.3, 12.9**

### Property 5: Mismatch check

For any registered name and IC_Number and any extracted values, the Mismatch_Check returns a `mismatch` Flag for `full_name` exactly when a non-empty `full_name` value differs from the registered name after `normalise_name`, and for `ic_number` exactly when a non-empty `ic_number` value differs from the registered IC_Number after `normalise_ic`. It returns no `mismatch` Flag for a field without a value, and none for `date_of_death`. A value that differs from the registered one only by case, white-space runs or hyphens is not flagged.

**Validates: Requirements 6.4, 6.5, 6.6, 6.7, 6.8, 12.9**

### Property 6: Check composition

For any input, `run_checks` returns exactly the union of the three checks, sorted by Req 6.10, with no duplicate `(field_name, code)` pair. It does not modify its input, and two calls with the same input return the same list. No Flag has code `uncertain` or `mismatch` for a field that carries `missing`. No Flag message contains a digit sequence shaped like an IC_Number.

**Validates: Requirements 6.1, 6.7, 6.9, 6.10, 6.11, 6.12**

### Property 7: Stored result round trip

For any accepted upload whose extraction returns a list of fields, reading the Document back (by `GET` as the owner and as an Officer) returns the same list of `(field_name, value, source_text, confidence)` in the same order and the same Flags that the upload response returned. Every returned field with a non-empty value has a non-empty `source_text`.

**Validates: Requirements 4.4, 5.1, 5.4, 5.8, 8.2**

### Property 8: Visibility

For any set of Cases owned by different Applicants, each with Documents: an Applicant lists exactly the Documents of the Cases the Applicant owns and gets 404 for another's Case; an Officer gets the detail of every Submitted_Case with all of its Documents and 404 for a Draft.

**Validates: Requirements 1.3, 7.5, 8.2, 8.5, 8.6**

## Error Handling

| Situation | Response |
|---|---|
| No Session / wrong Role | 401 / 403 |
| Case missing or owned by another Applicant | 404, same body |
| Case is a Draft | 409 "Submit the case before uploading documents." |
| 20 Documents already | 409 "This case already has the maximum of 20 documents." |
| `document_type` missing or unknown | 422 with field `document_type` |
| Extension not allowed / content mismatch | 415 with the messages in Req 2.4, 2.5 |
| Over 5 MB | 413 with the message in Req 2.6 |
| Empty file | 422 "The file is empty." |
| Expected_Fields_File missing, invalid JSON or invalid entry | 500 generic. The real cause goes to the log without values or paths of uploaded files |
| Database or disk failure | Transaction rolled back, file removed, 500 generic |
| `PUT`, `PATCH`, `DELETE` on Document paths | 405 |

Error messages never include file contents, extracted values, IC numbers or server paths.

## Testing Strategy

### Why property-based testing applies in part

`validate_upload`, the three checks, the normalisers and `run_checks` are pure functions with large input spaces, so they get property tests. Sample-file results, access rules, status codes, Compose settings and storage cleanup are example or integration tests.

### Libraries and configuration

- Backend only: `pytest` and `hypothesis` (already installed). Run `docker compose exec backend pytest`.
- Each property test uses at least 100 examples (`max_examples=100`) and carries a comment `Feature: document-upload, Property N: <text>`.
- Database-backed tests reuse the `${POSTGRES_DB}_test` fixture and rollback pattern from `login-and-registration`. Upload tests set `UPLOAD_DIR` to a pytest `tmp_path`.
- Generators produce synthetic names and IC-shaped strings only. Sample files in `tests/` carry the text "FICTIONAL SAMPLE".
- For Property 1, generate file bytes with the right signature plus random tails, and wrong-signature bytes, near the size limit (5 242 879 to 5 242 881 bytes) to cover the boundary. The generator for large inputs builds the bytes once per example size, not per field.

### Example tests

- Each Allowed_File_Type accepted; unsupported extension rejected; exactly 5 MB accepted; 5 MB plus one byte rejected; empty file rejected; PNG content with `.pdf` name rejected.
- Rejected upload leaves no rows and no files (also covered by Property 2).
- Missing, uncertain and mismatch: one raising case and one clean case each.
- Every Sample_Document through the endpoint, stored Flags equal `expected_flags`.
- Access: 401, 403, 404, 409, 405.
- Case row and Case_Status are the same after a successful upload.

### Verification of the Done-when list

| Done-when item | Evidence |
|---|---|
| Each sample document gives the flags in the file | Sample test (Req 12.4) |
| Unsupported type or file over 5 MB rejected, nothing saved | Property 1, Property 2 and the example tests |
| Backend tests pass inside the containers | `docker compose exec backend pytest` exits 0 |
