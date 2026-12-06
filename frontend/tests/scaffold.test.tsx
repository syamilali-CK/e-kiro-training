import { QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { queryClient } from "../src/query-client";
import { router } from "../src/router";

afterEach(() => {
  vi.unstubAllGlobals();
  queryClient.clear();
});

describe("frontend scaffold", () => {
  it("sends a signed-out visitor to the login form", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ message: "x" }), { status: 401 })),
    );
    render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    );
    expect(await screen.findByRole("heading", { name: "Log in" })).toBeTruthy();
  });
});
