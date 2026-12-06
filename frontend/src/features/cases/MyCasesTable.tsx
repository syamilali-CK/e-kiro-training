import type { CaseSummary } from "../../api/types";
import { StatusBadge } from "../../components/StatusBadge";

interface MyCasesTableProps {
  cases: CaseSummary[];
}

export function MyCasesTable({ cases }: MyCasesTableProps) {
  if (cases.length === 0) {
    return <p>You have no cases yet.</p>;
  }
  return (
    <table className="w-full text-left text-sm">
      <thead>
        <tr>
          <th className="p-2">Reference</th>
          <th className="p-2">Deceased</th>
          <th className="p-2">IC number</th>
          <th className="p-2">Status</th>
        </tr>
      </thead>
      <tbody>
        {cases.map((c) => (
          <tr key={c.id} className="border-t">
            <td className="p-2">{c.reference_number ?? "Draft"}</td>
            <td className="p-2">{c.deceased_full_name}</td>
            <td className="p-2">{c.deceased_ic_masked}</td>
            <td className="p-2">
              <StatusBadge status={c.status} label={c.status_label} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
