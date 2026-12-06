import { createRoute } from "@tanstack/react-router";
import { Route as rootRoute } from "./__root";

// The root guard redirects "/" to /login or the landing path, so this is never shown.
export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/",
  component: () => null,
});
