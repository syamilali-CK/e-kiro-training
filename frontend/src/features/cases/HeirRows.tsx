import type { FieldErrors } from "../../api/types";
import { FieldError } from "../../components/FieldError";
import type { HeirInput } from "./case-validation";
import { addHeirRow, canRemove, removeHeirRow } from "./heir-rows";
import { MAX_HEIRS, RELATIONSHIP_OPTIONS } from "./options";

interface HeirRowsProps {
  rows: HeirInput[];
  onChange: (rows: HeirInput[]) => void;
  errors: FieldErrors;
}

export function HeirRows({ rows, onChange, errors }: HeirRowsProps) {
  function update(index: number, patch: Partial<HeirInput>) {
    onChange(rows.map((row, i) => (i === index ? { ...row, ...patch } : row)));
  }

  return (
    <fieldset className="space-y-3">
      <legend className="text-sm font-medium">Declared heirs</legend>
      <FieldError id="heirs-error" message={errors.heirs} />
      {rows.map((row, index) => {
        const nameError = errors[`heirs[${index}].name`];
        const relError = errors[`heirs[${index}].relationship`];
        return (
          <div key={index} className="flex flex-wrap items-start gap-3">
            <div>
              <label htmlFor={`heir-name-${index}`} className="block text-sm">
                Heir {index + 1} name
              </label>
              <input
                id={`heir-name-${index}`}
                type="text"
                value={row.name}
                onChange={(e) => update(index, { name: e.target.value })}
                aria-invalid={nameError ? true : undefined}
                aria-describedby={nameError ? `heir-name-${index}-error` : undefined}
                className="mt-1 rounded border px-3 py-2"
              />
              <FieldError id={`heir-name-${index}-error`} message={nameError} />
            </div>
            <div>
              <label htmlFor={`heir-rel-${index}`} className="block text-sm">
                Heir {index + 1} relationship
              </label>
              <select
                id={`heir-rel-${index}`}
                value={row.relationship}
                onChange={(e) => update(index, { relationship: e.target.value })}
                aria-invalid={relError ? true : undefined}
                aria-describedby={relError ? `heir-rel-${index}-error` : undefined}
                className="mt-1 rounded border px-3 py-2"
              >
                <option value="">Select</option>
                {RELATIONSHIP_OPTIONS.map((o) => (
                  <option key={o.code} value={o.code}>
                    {o.label}
                  </option>
                ))}
              </select>
              <FieldError id={`heir-rel-${index}-error`} message={relError} />
            </div>
            <button
              type="button"
              onClick={() => onChange(removeHeirRow(rows, index))}
              disabled={!canRemove(rows)}
              className="mt-6 rounded border px-3 py-2 disabled:opacity-50"
            >
              Remove
            </button>
          </div>
        );
      })}
      <button
        type="button"
        onClick={() => onChange(addHeirRow(rows))}
        disabled={rows.length >= MAX_HEIRS}
        className="rounded border px-3 py-2 disabled:opacity-50"
      >
        Add heir
      </button>
    </fieldset>
  );
}
