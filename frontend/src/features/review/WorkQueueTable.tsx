import type { CaseSummary } from "../../api/types";
import { StatusBadge } from "../../components/StatusBadge";

interface WorkQueueTableProps {
  cases: CaseSummary[];
}

/** Read-only list. It has no control that changes a case status (Req 14.3). */
export function WorkQueueTable({ cases }: WorkQueueTableProps) {
  if (cases.length === 0) {
    return <p>The work queue is empty.</p>;
  }
  return (
    <table className="w-full text-left text-sm">
      <thead>
        <tr>
          <th className="p-2">Reference</th>
          <th className="p-2">Deceased</th>
          <th className="p-2">IC number</th>
          <th className="p-2">Submitted</th>
          <th className="p-2">Status</th>
        </tr>
      </thead>
      <tbody>
        {cases.map((c) => (
          <tr key={c.id} className="border-t">
            <td className="p-2">{c.reference_number}</td>
            <td className="p-2">{c.deceased_full_name}</td>
            <td className="p-2">{c.deceased_ic_masked}</td>
            <td className="p-2">{c.submitted_at ?? ""}</td>
            <td className="p-2">
              <StatusBadge status={c.status} label={c.status_label} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
