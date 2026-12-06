import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LoginForm } from "../src/features/auth/LoginForm";

const navigateMock = vi.fn(async (_options: unknown) => {});

vi.mock("@tanstack/react-router", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@tanstack/react-router")>();
  return { ...actual, useNavigate: () => navigateMock };
});

const fetchMock = vi.fn();

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status });
}

function renderForm() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <LoginForm />
    </QueryClientProvider>,
  );
}

function fill(email: string, password: string) {
  fireEvent.change(screen.getByLabelText("Email"), { target: { value: email } });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: password } });
}

function submit() {
  fireEvent.click(screen.getByRole("button", { name: "Log in" }));
}

beforeEach(() => {
  fetchMock.mockReset();
  navigateMock.mockClear();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("LoginForm field validation (Req 1.1, 1.2, 1.3, 18.4)", () => {
  it("shows required errors and sends no request when both fields are empty", async () => {
    renderForm();
    submit();
    expect(await screen.findByText("Email is required")).toBeTruthy();
    expect(screen.getByText("Password is required")).toBeTruthy();
    expect(fetchMock).not.toHaveBeenCalled();
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it("shows an email format error and sends no request", async () => {
    renderForm();
    fill("not-an-email", "pass-1234");
    submit();
    expect(await screen.findByText("Enter a valid email address")).toBeTruthy();
    expect(screen.queryByText("Password is required")).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("shows a password error only when the password is empty", async () => {
    renderForm();
    fill("siti@example.test", "");
    submit();
    expect(await screen.findByText("Password is required")).toBeTruthy();
    expect(screen.queryByText("Email is required")).toBeNull();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe("LoginForm shared message area (Req 2.5, 3.6)", () => {
  it("shows the 401 message in the alert above the fields", async () => {
    fetchMock.mockResolvedValue(jsonResponse(401, { message: "Invalid email or password" }));
    renderForm();
    fill("siti@example.test", "wrong-pass");
    submit();

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("Invalid email or password");
    const emailInput = screen.getByLabelText("Email");
    expect(
      alert.compareDocumentPosition(emailInput) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it("shows the 423 message in the same alert area", async () => {
    fetchMock.mockResolvedValue(
      jsonResponse(423, { message: "Account locked. Try again later." }),
    );
    renderForm();
    fill("siti@example.test", "pass-1234");
    submit();

    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("Account locked. Try again later.");
    expect(screen.getAllByRole("alert")).toHaveLength(1);
    expect(navigateMock).not.toHaveBeenCalled();
  });
});

describe("LoginForm redirect per Role (Req 1.1)", () => {
  it.each([
    ["applicant", "/my-cases"],
    ["officer", "/work-queue"],
    ["administrator", "/admin"],
  ])("sends a %s to %s after login", async (role, path) => {
    fetchMock.mockResolvedValue(jsonResponse(200, { name: "Aminah Test", role }));
    renderForm();
    fill("aminah@example.test", "pass-1234");
    submit();

    await waitFor(() => expect(navigateMock).toHaveBeenCalledTimes(1));
    expect(navigateMock).toHaveBeenCalledWith({ to: path });
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/auth/login");
  });
});
