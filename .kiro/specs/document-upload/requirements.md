# Requirements Document

## Introduction

This feature covers steps 3 and 4 of use case UC-01 of the e-Faraid Inheritance Module, a training prototype, plus a read-only view for the Officer. An Applicant opens a submitted Case, uploads a Document (PDF, JPG, PNG or TXT, at most 5 MB) and chooses its Document_Type. A mock extractor returns the fields of the Document with their source text and a confidence label. Three checks then flag fields that are missing, fields that are uncertain, and fields that do not match the registered Case (name and IC number). The Applicant sees the result and cannot change it. An Officer opens a Case from the work queue and sees each Document's fields, source text and flags.

The feature builds on `login-and-registration`: Cases, users, sessions, roles, the work queue and the Docker Compose stack already exist.

Product rules this feature must keep:

- AI extracts and checks. It never decides a Case and never calculates shares. This feature sets no Case_Status and adds no status.
- Every extracted field shows its source text.
- An Officer validates every Case. This feature gives the Officer no control that changes a Case or a Document.
- Fictional data only.

AI extraction is a mock in this course. The Mock_Extractor reads `sample-data/expected-fields.json` and never calls a real OCR or AI service.

Out of scope: real OCR or AI calls, officer corrections, officer validation or rejection of a Case (Module 3), Faraid calculation, investigation reports, estate distribution, deleting or replacing an uploaded Document, downloading or previewing the uploaded file, virus scanning, cloud storage and production deployment.

Open point: the `sample-data/` folder and `sample-data/expected-fields.json` do not exist in the workspace today (the `login-and-registration` spec noted the same). Requirement 4 and the "Done when" check depend on that file. The design proposes its structure in "Expected fields file". Task 1 stops and asks the user when the file is missing or differs from that structure.

## Glossary

- **e-Faraid**: The inheritance module prototype.
- **Frontend**: The React and TypeScript application in `frontend/`.
- **Backend**: The FastAPI application in `backend/`, exposing the API under `/api`.
- **Database**: The PostgreSQL 16 service defined in `docker-compose.yml`.
- **Applicant**: A User with the Applicant Role who owns Cases.
- **Officer**: A User with the Officer Role (MAIS officer).
- **Case**: An inheritance case from `login-and-registration`, with a Case_Status of `draft` or `submitted_awaiting_documents`, a registered Deceased full name and a registered IC_Number.
- **Submitted_Case**: A Case with the Case_Status `submitted_awaiting_documents`.
- **IC_Number**: A fictional Malaysian identity number in the format `000000-00-0000`.
- **Masked_IC_Number**: An IC_Number with all digits hidden except the last four, for example `******-**-1234`.
- **Document**: One uploaded file attached to one Case, with a Document_Type.
- **Document_Type**: One of `death_certificate`, `ic_copy` or `other`. Labels: "Death certificate", "IC copy", "Other".
- **Allowed_File_Type**: PDF (`.pdf`), JPG (`.jpg`, `.jpeg`), PNG (`.png`) or TXT (`.txt`).
- **Max_File_Size**: 5 MB, which is 5 242 880 bytes. A file of exactly that size is accepted.
- **Upload_Service**: The Backend component that validates an upload and stores the Document.
- **Upload_Validator**: The pure Backend function that decides whether a file is acceptable.
- **Mock_Extractor**: The Backend component that returns Extracted_Fields for a Document by reading the Expected_Fields_File. It calls no external service.
- **Expected_Fields_File**: `sample-data/expected-fields.json`, the file that holds the mock extraction results and the expected flags for each sample Document.
- **Extracted_Field**: One field returned by the Mock_Extractor: a field name, a value, a Source_Text and a Confidence_Label.
- **Field_Name**: One of `full_name`, `ic_number` or `date_of_death`. These are the only fields the checks look at.
- **Source_Text**: The exact text from the Document that the value was read from.
- **Confidence_Label**: One of `high`, `medium` or `low`, shown as "High", "Medium" or "Low".
- **Check_Service**: The Backend component that runs the Checks and returns Flags.
- **Check**: One of three rules: the Missing_Check, the Uncertain_Check and the Mismatch_Check.
- **Required_Fields**: The Field_Names that a Document of a given Document_Type must contain: `death_certificate` requires `full_name`, `ic_number` and `date_of_death`; `ic_copy` requires `full_name` and `ic_number`; `other` requires none.
- **Flag**: A result of a Check on one Field_Name of one Document, with a code `missing`, `uncertain` or `mismatch` and a short message.
- **Review_Page**: The Frontend page at `/work-queue/{case_id}`.
- **Case_Documents_Page**: The Frontend page at `/my-cases/{case_id}` where an Applicant uploads Documents and sees results.
- **Upload_Form**: The Frontend form on the Case_Documents_Page.
- **Sample_Document**: One entry of the Expected_Fields_File.
- **My_Cases_Page**, **Work_Queue_Page**, **Reference_Number**, **Case_Status**, **Session**, **Role**: As defined in `login-and-registration`.
- **Dev_Stack**: The Docker Compose services started by `docker compose up -d`.

## Requirements

### Requirement 1: Upload only to your own submitted case

**User Story:** As an Applicant, I want to upload documents only to my own submitted cases, so that documents are attached to the right case at the right time.

#### Acceptance Criteria

1. WHEN an Applicant opens the Case_Documents_Page for a Submitted_Case that the Applicant created, THE Frontend SHALL display the Upload_Form and the list of Documents already uploaded for that Case.
2. WHEN an Applicant opens the Case_Documents_Page for a Case with the Case_Status `draft`, THE Frontend SHALL display a message that documents can be uploaded after the Case is submitted and SHALL NOT display the Upload_Form.
3. IF the Upload_Service receives an upload for a Case that the requesting Applicant did not create, or for a Case that does not exist, THEN THE Upload_Service SHALL respond with HTTP 404 with the same body for both causes and SHALL store nothing.
4. IF the Upload_Service receives an upload for a Case with the Case_Status `draft`, THEN THE Upload_Service SHALL respond with HTTP 409 and a message that the Case must be submitted first, and SHALL store nothing.
5. IF the Backend receives an upload request without a valid Session, THEN THE Backend SHALL respond with HTTP 401. IF the user is not an Applicant, THEN THE Backend SHALL respond with HTTP 403.
6. THE Upload_Service SHALL accept at most 20 Documents per Case. IF a Case already has 20 Documents, THEN THE Upload_Service SHALL respond with HTTP 409 and a message that names the limit, and SHALL store nothing.
7. THE My_Cases_Page SHALL link each Submitted_Case to its Case_Documents_Page.

### Requirement 2: File type and size validation

**User Story:** As an Applicant, I want a clear message when my file is not accepted, so that I can fix it and try again without damaging my case.

#### Acceptance Criteria

1. THE Upload_Validator SHALL accept a file only when all of the following hold: its extension, compared without case, is one of `.pdf`, `.jpg`, `.jpeg`, `.png` or `.txt`; its size is at least 1 byte and at most the Max_File_Size; and its content matches the extension as defined in 2.2.
2. THE Upload_Validator SHALL check content as follows: a `.pdf` file begins with `%PDF-`; a `.jpg` or `.jpeg` file begins with the bytes `FF D8 FF`; a `.png` file begins with the 8-byte PNG signature; a `.txt` file is valid UTF-8 and contains no NUL byte.
3. THE Upload_Validator SHALL ignore the content type that the client declares.
4. IF the extension is not an Allowed_File_Type, THEN THE Upload_Service SHALL respond with HTTP 415 and the message "This file type is not accepted. Upload a PDF, JPG, PNG or TXT file."
5. IF the content does not match the extension, THEN THE Upload_Service SHALL respond with HTTP 415 and the message "The file content does not match its type. Upload a valid PDF, JPG, PNG or TXT file."
6. IF the file is larger than the Max_File_Size, THEN THE Upload_Service SHALL respond with HTTP 413 and the message "The file is larger than 5 MB. Upload a smaller file."
7. IF the file is empty, THEN THE Upload_Service SHALL respond with HTTP 422 and the message "The file is empty."
8. THE Upload_Service SHALL stop reading a file once it has read more than the Max_File_Size, so that an oversized file is never held in full.
9. WHEN the Upload_Service rejects an upload for any reason, THE Upload_Service SHALL store no Document row, no Extracted_Field, no Flag and no file, and SHALL leave the Case_Status and every other value of the Case unchanged.
10. WHEN the Upload_Service rejects an upload, THE Frontend SHALL display the message from the Backend next to the file field and SHALL keep the chosen Document_Type.
11. WHEN an Applicant chooses a file in the Upload_Form, THE Frontend SHALL check the extension and size first, display the same messages as 2.4 and 2.6 without sending a request, and THE Backend SHALL remain the only authority on acceptance.
12. THE Upload_Service SHALL return validation errors in the shared shape `{"errors": [{"field": "file", "message": "..."}]}`.

### Requirement 3: Document type

**User Story:** As an Applicant, I want to say what kind of document I am uploading, so that the right checks run.

#### Acceptance Criteria

1. THE Upload_Form SHALL offer exactly three Document_Types: "Death certificate", "IC copy" and "Other".
2. THE Upload_Form SHALL require the Applicant to choose a Document_Type before the upload is sent, and SHALL display an error next to the field when none is chosen.
3. IF the Upload_Service receives an upload with a missing Document_Type or a value outside `death_certificate`, `ic_copy` and `other`, THEN THE Upload_Service SHALL respond with HTTP 422 with an error entry for the field `document_type` and SHALL store nothing.
4. THE Upload_Service SHALL store the Document_Type with the Document and THE Backend SHALL return it in every response that describes the Document.

### Requirement 4: Mock extraction

**User Story:** As a trainer, I want extraction to come from a sample file, so that the course needs no real OCR or AI service and results are predictable.

#### Acceptance Criteria

1. WHEN the Upload_Service has accepted a file, THE Mock_Extractor SHALL return the Extracted_Fields of the Sample_Document in the Expected_Fields_File whose file name equals the uploaded file name, compared without case.
2. IF no Sample_Document has the uploaded file name, THEN THE Mock_Extractor SHALL return no Extracted_Fields, so that the Missing_Check flags every Required_Field of the Document_Type.
3. THE Mock_Extractor SHALL read the Expected_Fields_File and SHALL make no network call and no call to any OCR or AI service.
4. THE Mock_Extractor SHALL return each Extracted_Field with its value, its Source_Text and its Confidence_Label exactly as the Expected_Fields_File states them.
5. IF an entry of the Expected_Fields_File gives a value without a Source_Text, or gives a Confidence_Label outside `high`, `medium` and `low`, THEN THE Mock_Extractor SHALL treat the file as invalid, THE Upload_Service SHALL respond with HTTP 500 and a generic message, and THE Upload_Service SHALL store nothing.
6. IF the Expected_Fields_File is missing or is not valid JSON, THEN THE Upload_Service SHALL respond with HTTP 500 and a generic message that names no file path, and SHALL store nothing.
7. THE Mock_Extractor SHALL NOT read the contents of the uploaded file to decide its result.
8. THE Backend SHALL NOT calculate shares, SHALL NOT set a Case_Status and SHALL NOT decide a Case in any part of the extraction or the Checks.

### Requirement 5: Show extracted fields with source text and confidence

**User Story:** As an Applicant, I want to see what the system read from my document and where it read it, so that I can tell whether the document was understood.

#### Acceptance Criteria

1. WHEN the Upload_Service stores a Document, THE Upload_Service SHALL respond with HTTP 201 and the Document, its Extracted_Fields and its Flags in one response.
2. WHEN an upload succeeds, THE Frontend SHALL display, for each Extracted_Field, the field label, the value, the Source_Text and the Confidence_Label.
3. THE Frontend SHALL display the Confidence_Label as text ("High", "Medium", "Low") and SHALL NOT rely on colour alone.
4. THE Backend SHALL return a Source_Text for every Extracted_Field that has a value.
5. WHEN a Required_Field of the Document_Type has no Extracted_Field, THE Frontend SHALL display that field with the text "Not found" in place of a value and a Source_Text.
6. WHEN an Applicant opens the Case_Documents_Page, THE Frontend SHALL list every Document of the Case with its file name, Document_Type, upload time, Extracted_Fields and Flags.
7. THE Frontend SHALL display file names, values and Source_Text as plain text, so that content in them is never interpreted as markup.
8. FOR ALL Documents, reading a stored Document back SHALL return the same value, Source_Text and Confidence_Label for each Extracted_Field as the Mock_Extractor returned at upload (round-trip property).

### Requirement 6: Checks and flags

**User Story:** As an Applicant, I want to see which fields look wrong, so that I know what an officer will question.

#### Acceptance Criteria

1. WHEN the Upload_Service has the Extracted_Fields of a Document, THE Check_Service SHALL run the Missing_Check, the Uncertain_Check and the Mismatch_Check and THE Upload_Service SHALL store the resulting Flags with the Document.
2. THE Missing_Check SHALL raise a Flag with the code `missing` for each Required_Field of the Document_Type that has no Extracted_Field, or whose value is empty or contains only white space.
3. THE Uncertain_Check SHALL raise a Flag with the code `uncertain` for each Extracted_Field that has a non-empty value and the Confidence_Label `low`.
4. THE Mismatch_Check SHALL compare the `full_name` value with the Deceased full name of the Case and the `ic_number` value with the IC_Number of the Case, and SHALL raise a Flag with the code `mismatch` for each pair that differs.
5. WHEN the Mismatch_Check compares names, THE Mismatch_Check SHALL treat names as equal when they are equal after Unicode NFKC normalisation, conversion to lower case without regard to locale, and replacement of every run of white space by one space with leading and trailing white space removed.
6. WHEN the Mismatch_Check compares IC numbers, THE Mismatch_Check SHALL treat them as equal when they are equal after removing hyphens and white space.
7. THE Mismatch_Check SHALL skip a field that has no value, so that a missing field never also gets a `mismatch` Flag.
8. THE Mismatch_Check SHALL apply to every Document_Type, including `other`, for each of `full_name` and `ic_number` that the Document contains.
9. THE Check_Service SHALL give each Flag the Field_Name it concerns and a message that states the problem in plain words and names no IC_Number.
10. THE Check_Service SHALL return Flags in a fixed order: by Field_Name in the order `full_name`, `ic_number`, `date_of_death`, then by code in the order `missing`, `uncertain`, `mismatch`.
11. A single Extracted_Field MAY carry both an `uncertain` Flag and a `mismatch` Flag.
12. THE Check_Service SHALL NOT change any Extracted_Field and SHALL NOT change the Case. Running the Checks twice on the same input SHALL return the same Flags.
13. WHEN a Document has no Flags, THE Frontend SHALL display the text "No issues found by the automatic checks."
14. THE Frontend SHALL display each Flag next to its field with its code as text ("Missing", "Uncertain", "Mismatch") and its message.
15. THE Frontend SHALL state on the Case_Documents_Page that the flags come from an automatic check and that an Officer reviews every Case.

### Requirement 7: Applicant is read-only

**User Story:** As an Officer, I want applicants unable to edit extracted values, so that the officer sees what the extraction really returned.

#### Acceptance Criteria

1. THE Frontend SHALL display Extracted_Fields and Flags as read-only text with no input, edit or delete control.
2. THE Backend SHALL provide no endpoint that changes or deletes an Extracted_Field, a Flag or a Document.
3. IF the Backend receives a `PUT`, `PATCH` or `DELETE` request to a Document path, THEN THE Backend SHALL respond with HTTP 405.
4. THE Backend SHALL ignore any extracted value, Source_Text, Confidence_Label or Flag that a client sends in an upload request, and SHALL take these only from the Mock_Extractor and the Check_Service.
5. WHEN an Applicant requests the Documents of a Case that another Applicant created, THE Backend SHALL respond with HTTP 404.

### Requirement 8: Officer review (read-only)

**User Story:** As an Officer, I want to open a case from the work queue and see each document's fields, source text and flags, so that I can see what the AI found before I decide.

#### Acceptance Criteria

1. WHEN an Officer selects a Case in the Work_Queue_Page, THE Frontend SHALL open the Review_Page for that Case.
2. THE Review_Page SHALL display the Reference_Number, the Case_Status, the registered Deceased full name and IC_Number, and each Document with its file name, Document_Type, upload time, Extracted_Fields (value, Source_Text and Confidence_Label) and Flags.
3. WHEN the Case has no Documents, THE Review_Page SHALL display a message that no documents have been uploaded yet.
4. THE Review_Page SHALL provide no control that changes a Case, a Document, an Extracted_Field, a Flag or a Case_Status.
5. THE Backend SHALL provide `GET /api/work-queue/{case_id}` for the Officer Role only, and SHALL respond with HTTP 403 to an Applicant or an Administrator and HTTP 401 without a Session.
6. IF the Officer requests a Case that does not exist or has the Case_Status `draft`, THEN THE Backend SHALL respond with HTTP 404 with the same body for both causes.
7. THE Review_Page SHALL show the Flags in the same order and wording as the Case_Documents_Page.
8. THE Work_Queue_Page SHALL continue to list Submitted_Cases as before and SHALL add a link to the Review_Page for each.

### Requirement 9: Storage and schema

**User Story:** As a developer, I want uploads and results stored in a reproducible way, so that every machine behaves the same.

#### Acceptance Criteria

1. THE Backend SHALL create the tables for Documents, Extracted_Fields and Flags through an Alembic migration named `0002_documents_and_fields`, with plural snake_case table names.
2. THE Backend SHALL store the uploaded file in the directory named by the environment variable for the upload directory, under a name that the Backend generates, and SHALL NOT use the client file name in any file path.
3. THE Backend SHALL store the client file name only as display text, with any path part removed and at most 255 characters kept.
4. THE Upload_Service SHALL write the file and the database rows so that a failure leaves neither: IF the database write fails, THEN THE Upload_Service SHALL remove the written file and respond with HTTP 500 and a generic message.
5. THE Upload_Service SHALL record the upload time in UTC and the Applicant who uploaded the Document.
6. WHEN a Case is deleted, THE Database SHALL delete its Documents, Extracted_Fields and Flags (`ON DELETE CASCADE`).
7. THE Upload_Service SHALL set no Case_Status, so that a Case stays `submitted_awaiting_documents` after any upload.

### Requirement 10: Privacy, security and logging

**User Story:** As a stakeholder, I want uploaded personal data handled with care, so that the prototype follows basic security practice.

#### Acceptance Criteria

1. THE Backend SHALL write an IC_Number to logs only as a Masked_IC_Number, including IC numbers inside Extracted_Fields and Source_Text.
2. THE Backend SHALL NOT write file contents, Source_Text or extracted values to logs.
3. THE Upload_Service SHALL apply the Origin check for state-changing requests from `login-and-registration` to the upload endpoint.
4. THE Backend SHALL send the header `X-Content-Type-Options: nosniff` on every Document response and SHALL provide no endpoint that serves the uploaded file.
5. THE repository, its tests and its fixtures SHALL contain only fictional names, IC numbers and documents. Sample files SHALL show the text "FICTIONAL SAMPLE" where the format allows.
6. THE Backend SHALL read the upload directory and the sample data directory from environment variables, with no value hardcoded.

### Requirement 11: Docker Compose and configuration

**User Story:** As a developer, I want the feature to run with `docker compose up -d`, so that it works the same on every machine.

#### Acceptance Criteria

1. THE `backend` service SHALL mount the `sample-data/` folder read-only and SHALL receive its path through an environment variable.
2. THE `backend` service SHALL keep uploads in a named volume, so that `docker compose down` keeps them and `docker compose down -v` removes them.
3. THE `.env.example` file SHALL list every new variable with a placeholder or safe default value, and `docker-compose.yml` SHALL use the `${VAR:?VAR is not set, copy .env.example to .env}` form for each.
4. THE Dev_Stack SHALL keep the existing `db` service settings, the `pgdata` volume, the unpublished `backend` port and the existing smoke-check scripts.
5. THE `backend` requirements SHALL include the multipart parsing package that FastAPI needs for file uploads.

### Requirement 12: Automated tests

**User Story:** As a developer, I want automated backend tests that run inside the containers, so that the feature can be checked on any machine.

#### Acceptance Criteria

1. THE Backend SHALL include tests for upload validation: each Allowed_File_Type accepted, an unsupported extension rejected, a file of exactly the Max_File_Size accepted, a file one byte larger rejected, an empty file rejected, and a content and extension mismatch rejected.
2. THE Backend SHALL include tests that a rejected upload stores no Document row, no Extracted_Field, no Flag and no file, and leaves the Case unchanged.
3. THE Backend SHALL include tests for the Missing_Check, the Uncertain_Check and the Mismatch_Check, each with a case that raises a Flag and a case that does not.
4. THE Backend SHALL include a test that runs every Sample_Document of the Expected_Fields_File through the upload endpoint and compares the stored Flags with the expected flags listed in that file.
5. THE Backend SHALL include tests for access: 401 without a Session, 403 for the wrong Role, 404 for another Applicant's Case, 409 for a Draft, and 405 for `PUT`, `PATCH` and `DELETE`.
6. WHEN a developer runs `docker compose exec backend pytest`, THE test command SHALL run non-interactively, finish, and exit with code 0 when all tests pass.
7. THE tests SHALL use fictional data only and SHALL write uploads to a temporary directory that the tests remove.
8. FOR ALL file names and byte contents, THE Upload_Validator SHALL accept the file exactly when Requirement 2.1 holds.
9. FOR ALL Extracted_Fields and registered Case values, THE Check_Service SHALL return Flags that follow Requirement 6.2 to 6.8 exactly.
