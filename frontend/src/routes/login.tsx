import { createRoute } from "@tanstack/react-router";
import { LoginForm } from "../features/auth/LoginForm";
import { Route as rootRoute } from "./__root";

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/login",
  component: () => (
    <main className="flex justify-center p-6">
      <LoginForm />
    </main>
  ),
});
