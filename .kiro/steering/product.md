---
inclusion: always
---

# Product: e-Faraid Inheritance Module

e-Faraid is a training prototype for MAIS officers and applicants. It is not a production system.

## Scope: UC-01 only

An applicant registers an inheritance case and submits documents. AI extracts and checks the document fields. An officer validates every case.

Out of scope: faraid calculation, investigation reports, estate distribution, cloud resources. Do not build these, even as stubs. Why: the prototype teaches one flow, and extra features blur what is being taught.

## Users

- **Applicant**: logs in, registers a case, submits documents, sees case status.
- **Officer (MAIS)**: reviews the AI output for a case and validates or rejects it.

## Main flow

1. Applicant logs in.
2. Applicant registers a case.
3. Applicant submits documents.
4. AI extracts and checks the fields.
5. Officer reviews and validates the case.

## Rules that never change

1. **AI extracts and checks. It never decides a case and never calculates shares.** Why: a ruling on inheritance carries religious and legal weight, so only a human officer may make it.
2. **Every extracted field shows its source text.** Why: the officer must be able to see where a value came from and catch an AI mistake.
3. **An officer validates every case.** No case reaches a final status without an officer action. Why: this is the control that makes AI assistance acceptable.
4. **Fictional data only.** No real names, IC numbers, documents or secrets in code, fixtures, tests, logs or screenshots. Why: this is a training repository and real personal data must not enter it.

If a request conflicts with one of these rules, stop and ask before continuing.
