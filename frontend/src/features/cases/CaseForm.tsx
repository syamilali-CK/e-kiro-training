import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import { createCase } from "../../api/cases";
import type { CaseDetail, FieldErrors } from "../../api/types";
import { FieldError } from "../../components/FieldError";
import { FormAlert } from "../../components/FormAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { validateCase, type CaseInput } from "./case-validation";
import { HeirRows } from "./HeirRows";
import { emptyHeirRow } from "./heir-rows";
import { RELATIONSHIP_OPTIONS, STATE_OPTIONS } from "./options";

/** Browser local calendar date as YYYY-MM-DD. */
function localToday(): string {
  const d = new Date();
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

function initialValues(): CaseInput {
  return {
    deceased: { full_name: "", ic_number: "", date_of_death: "", state: "" },
    applicant_relationship: "",
    heirs: [emptyHeirRow()],
  };
}

export function CaseForm() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [values, setValues] = useState<CaseInput>(initialValues);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [submitted, setSubmitted] = useState<CaseDetail | null>(null);

  function setDeceased(patch: Partial<CaseInput["deceased"]>) {
    setValues((v) => ({ ...v, deceased: { ...v.deceased, ...patch } }));
  }

  async function save(submit: boolean) {
    setFormError(null);
    const found = validateCase(values, localToday());
    const errors: FieldErrors = {};
    for (const e of found) if (!(e.field in errors)) errors[e.field] = e.message;
    setFieldErrors(errors);
    if (found.length > 0) return;

    setSaving(true);
    try {
      const saved = await createCase({
        submit,
        deceased: values.deceased,
        applicant_relationship: values.applicant_relationship,
        heirs: values.heirs,
      });
      await queryClient.invalidateQueries({ queryKey: ["cases"] });
      if (submit) {
        setSubmitted(saved);
      } else {
        await navigate({ to: "/my-cases" as "/" });
      }
    } catch (error) {
      // Values stay in state so nothing the applicant typed is lost (Req 12.7).
      if (error instanceof ApiError && error.status === 422) {
        setFieldErrors(error.fieldErrors);
        setFormError("Please correct the errors below.");
      } else {
        setFormError("The case could not be saved. Your entries are kept. Please try again.");
      }
    } finally {
      setSaving(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault();
    void save(true);
  }

  if (submitted) {
    return (
      <section className="max-w-xl space-y-3">
        <h1 className="text-xl font-semibold">Case submitted</h1>
        <p>
          Reference number: <strong>{submitted.reference_number}</strong>
        </p>
        <p>
          Status: <StatusBadge status={submitted.status} label={submitted.status_label} />
        </p>
        <button
          type="button"
          onClick={() => void navigate({ to: "/my-cases" as "/" })}
          className="rounded border px-3 py-2"
        >
          Back to my cases
        </button>
      </section>
    );
  }

  const err = fieldErrors;
  return (
    <form onSubmit={handleSubmit} noValidate className="max-w-xl space-y-4">
      <h1 className="text-xl font-semibold">Register a new case</h1>
      <FormAlert message={formError} />

      <div>
        <label htmlFor="full-name" className="block text-sm font-medium">
          Deceased full name
        </label>
        <input
          id="full-name"
          type="text"
          value={values.deceased.full_name}
          onChange={(e) => setDeceased({ full_name: e.target.value })}
          aria-invalid={err["deceased.full_name"] ? true : undefined}
          aria-describedby={err["deceased.full_name"] ? "full-name-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        />
        <FieldError id="full-name-error" message={err["deceased.full_name"]} />
      </div>

      <div>
        <label htmlFor="ic-number" className="block text-sm font-medium">
          Deceased IC number
        </label>
        <input
          id="ic-number"
          type="text"
          placeholder="000000-00-0000"
          value={values.deceased.ic_number}
          onChange={(e) => setDeceased({ ic_number: e.target.value })}
          aria-invalid={err["deceased.ic_number"] ? true : undefined}
          aria-describedby={err["deceased.ic_number"] ? "ic-number-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        />
        <FieldError id="ic-number-error" message={err["deceased.ic_number"]} />
      </div>

      <div>
        <label htmlFor="date-of-death" className="block text-sm font-medium">
          Date of death
        </label>
        <input
          id="date-of-death"
          type="date"
          value={values.deceased.date_of_death}
          onChange={(e) => setDeceased({ date_of_death: e.target.value })}
          aria-invalid={err["deceased.date_of_death"] ? true : undefined}
          aria-describedby={err["deceased.date_of_death"] ? "date-of-death-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        />
        <FieldError id="date-of-death-error" message={err["deceased.date_of_death"]} />
      </div>

      <div>
        <label htmlFor="state" className="block text-sm font-medium">
          State of last residence
        </label>
        <select
          id="state"
          value={values.deceased.state}
          onChange={(e) => setDeceased({ state: e.target.value })}
          aria-invalid={err["deceased.state"] ? true : undefined}
          aria-describedby={err["deceased.state"] ? "state-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        >
          <option value="">Select</option>
          {STATE_OPTIONS.map((o) => (
            <option key={o.code} value={o.code}>
              {o.label}
            </option>
          ))}
        </select>
        <FieldError id="state-error" message={err["deceased.state"]} />
      </div>

      <div>
        <label htmlFor="applicant-relationship" className="block text-sm font-medium">
          Your relationship to the deceased
        </label>
        <select
          id="applicant-relationship"
          value={values.applicant_relationship}
          onChange={(e) => setValues((v) => ({ ...v, applicant_relationship: e.target.value }))}
          aria-invalid={err.applicant_relationship ? true : undefined}
          aria-describedby={err.applicant_relationship ? "applicant-relationship-error" : undefined}
          className="mt-1 w-full rounded border px-3 py-2"
        >
          <option value="">Select</option>
          {RELATIONSHIP_OPTIONS.map((o) => (
            <option key={o.code} value={o.code}>
              {o.label}
            </option>
          ))}
        </select>
        <FieldError id="applicant-relationship-error" message={err.applicant_relationship} />
      </div>

      <HeirRows
        rows={values.heirs}
        onChange={(heirs) => setValues((v) => ({ ...v, heirs }))}
        errors={err}
      />

      <div className="flex gap-3">
        <button
          type="button"
          disabled={saving}
          onClick={() => void save(false)}
          className="rounded border px-3 py-2 disabled:opacity-50"
        >
          Save as draft
        </button>
        <button
          type="submit"
          disabled={saving}
          className="rounded bg-blue-700 px-3 py-2 text-white disabled:opacity-50"
        >
          Submit
        </button>
      </div>
    </form>
  );
}
