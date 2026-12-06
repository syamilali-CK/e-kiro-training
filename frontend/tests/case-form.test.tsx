import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { CaseSummary } from "../src/api/types";
import { CaseForm } from "../src/features/cases/CaseForm";
import { MyCasesTable } from "../src/features/cases/MyCasesTable";
import { WorkQueueTable } from "../src/features/review/WorkQueueTable";

const navigateMock = vi.fn(async (_options: unknown) => {});

vi.mock("@tanstack/react-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@tanstack/react-router")>();
  return { ...actual, useNavigate: () => navigateMock };
});

const fetchMock = vi.fn();

function renderForm() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <CaseForm />
    </QueryClientProvider>,
  );
}

function clickSubmit() {
  fireEvent.click(screen.getByRole("button", { name: "Submit" }));
}

function summary(overrides: Partial<CaseSummary>): CaseSummary {
  return {
    id: "case-1",
    status: "draft",
    status_label: "Draft",
    reference_number: null,
    deceased_full_name: "Ahmad Contoh",
    deceased_ic_masked: "******-**-1234",
    created_at: "2024-01-10T08:00:00Z",
    submitted_at: null,
    ...overrides,
  };
}

beforeEach(() => {
  fetchMock.mockReset();
  navigateMock.mockClear();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("CaseForm validation errors next to fields (Req 18.4)", () => {
  it("shows an error beside each invalid field and sends no request", async () => {
    renderForm();
    clickSubmit();

    const nameError = await screen.findByText("Enter a full name of 1 to 200 characters");
    const icError = screen.getByText("Use the format 000000-00-0000");
    const dateError = screen.getByText("Enter a valid date of death");
    expect(screen.getAllByText("Select a state")).toHaveLength(1);
    expect(screen.getAllByText("Select a relationship").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("Enter a name of 1 to 200 characters")).toBeTruthy();

    // Each error is linked to its input and follows it in the document.
    const fullName = screen.getByLabelText("Deceased full name");
    expect(fullName.getAttribute("aria-invalid")).toBe("true");
    expect(fullName.getAttribute("aria-describedby")).toBe(nameError.id);
    expect(screen.getByLabelText("Deceased IC number").getAttribute("aria-describedby")).toBe(
      icError.id,
    );
    expect(screen.getByLabelText("Date of death").getAttribute("aria-describedby")).toBe(
      dateError.id,
    );
    expect(
      fullName.compareDocumentPosition(nameError) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("flags only the IC field when the other fields are valid", async () => {
    renderForm();
    fireEvent.change(screen.getByLabelText("Deceased full name"), {
      target: { value: "Ahmad Contoh" },
    });
    fireEvent.change(screen.getByLabelText("Deceased IC number"), {
      target: { value: "12345" },
    });
    fireEvent.change(screen.getByLabelText("Date of death"), {
      target: { value: "2020-01-15" },
    });
    clickSubmit();

    expect(await screen.findByText("Use the format 000000-00-0000")).toBeTruthy();
    expect(screen.queryByText("Enter a full name of 1 to 200 characters")).toBeNull();
    expect(screen.queryByText("Enter a valid date of death")).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("CaseForm heir rows (Req 10.2, 10.3, 10.4)", () => {
  it("starts with one row and a disabled Remove button", () => {
    renderForm();
    expect(screen.getAllByLabelText(/^Heir \d+ name$/)).toHaveLength(1);
    const remove = screen.getByRole("button", { name: "Remove" }) as HTMLButtonElement;
    expect(remove.disabled).toBe(true);
  });

  it("adds a row and enables Remove on every row", () => {
    renderForm();
    fireEvent.click(screen.getByRole("button", { name: "Add heir" }));
    expect(screen.getAllByLabelText(/^Heir \d+ name$/)).toHaveLength(2);
    const removes = screen.getAllByRole("button", { name: "Remove" }) as HTMLButtonElement[];
    expect(removes).toHaveLength(2);
    expect(removes.every((b) => !b.disabled)).toBe(true);
  });

  it("removes the chosen row, keeps the others, and disables Remove again at one row", () => {
    renderForm();
    fireEvent.click(screen.getByRole("button", { name: "Add heir" }));
    fireEvent.change(screen.getByLabelText("Heir 1 name"), { target: { value: "Siti Contoh" } });
    fireEvent.change(screen.getByLabelText("Heir 2 name"), { target: { value: "Omar Contoh" } });

    fireEvent.click(screen.getAllByRole("button", { name: "Remove" })[0]);

    const names = screen.getAllByLabelText(/^Heir \d+ name$/) as HTMLInputElement[];
    expect(names).toHaveLength(1);
    expect(names[0].value).toBe("Omar Contoh");
    expect((screen.getByRole("button", { name: "Remove" }) as HTMLButtonElement).disabled).toBe(
      true,
    );
  });
});

describe("MyCasesTable (Req 13.4, 13.6)", () => {
  it("shows an empty message when there are no cases", () => {
    render(<MyCasesTable cases={[]} />);
    expect(screen.getByText("You have no cases yet.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it('shows "Draft" in place of a reference number for a draft', () => {
    render(
      <MyCasesTable
        cases={[
          summary({}),
          summary({
            id: "case-2",
            status: "submitted_awaiting_documents",
            status_label: "Submitted - awaiting documents",
            reference_number: "EF-2024-000001",
            submitted_at: "2024-01-11T08:00:00Z",
          }),
        ]}
      />,
    );
    const rows = screen.getAllByRole("row");
    const draftCells = within(rows[1]).getAllByRole("cell");
    expect(draftCells[0].textContent).toBe("Draft");
    expect(draftCells[2].textContent).toBe("******-**-1234");
    const submittedCells = within(rows[2]).getAllByRole("cell");
    expect(submittedCells[0].textContent).toBe("EF-2024-000001");
  });
});

describe("WorkQueueTable (Req 14.3, 14.4)", () => {
  it("shows an empty message when the queue is empty", () => {
    render(<WorkQueueTable cases={[]} />);
    expect(screen.getByText("The work queue is empty.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("lists cases read-only with no buttons, links, or form controls", () => {
    render(
      <WorkQueueTable
        cases={[
          summary({
            status: "submitted_awaiting_documents",
            status_label: "Submitted - awaiting documents",
            reference_number: "EF-2024-000001",
            submitted_at: "2024-01-11T08:00:00Z",
          }),
        ]}
      />,
    );
    expect(screen.getByText("EF-2024-000001")).toBeTruthy();
    expect(screen.getByText("Submitted - awaiting documents")).toBeTruthy();
    expect(screen.queryAllByRole("button")).toHaveLength(0);
    expect(screen.queryAllByRole("link")).toHaveLength(0);
    expect(screen.queryAllByRole("combobox")).toHaveLength(0);
    expect(screen.queryAllByRole("checkbox")).toHaveLength(0);
    expect(screen.queryAllByRole("textbox")).toHaveLength(0);
  });
});
