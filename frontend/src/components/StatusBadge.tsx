import type { CaseStatus } from "../api/types";

interface StatusBadgeProps {
  status: CaseStatus;
  /** Label from the backend, for example "Submitted - awaiting documents". */
  label?: string;
}

const FALLBACK_LABELS: Record<CaseStatus, string> = {
  draft: "Draft",
  submitted_awaiting_documents: "Submitted - awaiting documents",
};

/** Read-only status pill. It has no controls and never changes a status. */
export function StatusBadge({ status, label }: StatusBadgeProps) {
  const color =
    status === "draft" ? "bg-gray-100 text-gray-800" : "bg-blue-100 text-blue-800";
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-xs font-medium ${color}`}>
      {label ?? FALLBACK_LABELS[status]}
    </span>
  );
}
