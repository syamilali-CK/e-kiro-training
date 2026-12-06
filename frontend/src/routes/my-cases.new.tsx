import { createRoute } from "@tanstack/react-router";
import { CaseForm } from "../features/cases/CaseForm";
import { Route as rootRoute } from "./__root";

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/my-cases/new",
  component: () => (
    <main className="p-6">
      <CaseForm />
    </main>
  ),
});
