import { createRoute } from "@tanstack/react-router";
import { Route as rootRoute } from "./__root";

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/admin",
  component: () => (
    <main className="p-6">
      <h1 className="text-xl font-semibold">Administration</h1>
      <p>Administration tools are not available in this prototype.</p>
    </main>
  ),
});
