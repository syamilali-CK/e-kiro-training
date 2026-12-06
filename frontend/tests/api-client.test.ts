import { QueryClient } from "@tanstack/react-query";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, configureClient, mapFieldErrors, request } from "../src/api/client";

function mockFetch(status: number, body?: unknown) {
  const fn = vi.fn().mockResolvedValue(
    new Response(body === undefined ? null : JSON.stringify(body), { status }),
  );
  vi.stubGlobal("fetch", fn);
  return fn;
}

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("maps errors array to field errors", () => {
    expect(
      mapFieldErrors([
        { field: "email", message: "Email is required" },
        { field: "heirs[2].name", message: "Name is required" },
        { field: "email", message: "ignored" },
      ]),
    ).toEqual({ email: "Email is required", "heirs[2].name": "Name is required" });
  });

  it("throws ApiError carrying field errors on 422", async () => {
    mockFetch(422, { errors: [{ field: "password", message: "Password is required" }] });
    await expect(request("/api/x", { method: "POST", body: {} })).rejects.toMatchObject({
      status: 422,
      fieldErrors: { password: "Password is required" },
    });
  });

  it("clears the cache and navigates to /login on 401", async () => {
    const queryClient = new QueryClient();
    queryClient.setQueryData(["k"], 1);
    const navigate = vi.fn();
    configureClient({ queryClient, navigate });
    mockFetch(401, { message: "x" });
    await expect(request("/api/cases")).rejects.toBeInstanceOf(ApiError);
    expect(navigate).toHaveBeenCalledWith("/login");
    expect(queryClient.getQueryData(["k"])).toBeUndefined();
  });

  it("does not redirect on 401 when skipUnauthorizedRedirect is set", async () => {
    const navigate = vi.fn();
    configureClient({ queryClient: new QueryClient(), navigate });
    mockFetch(401, { message: "Invalid email or password" });
    await expect(
      request("/api/auth/login", { method: "POST", skipUnauthorizedRedirect: true }),
    ).rejects.toMatchObject({ status: 401, message: "Invalid email or password" });
    expect(navigate).not.toHaveBeenCalled();
  });
});
