import type { QueryClient } from "@tanstack/react-query";
import {
  createRootRouteWithContext,
  Outlet,
  redirect,
  useNavigate,
} from "@tanstack/react-router";
import { useState } from "react";
import { logout } from "../api/auth";
import { AppHeader } from "../components/AppHeader";
import { resolveRoute } from "../features/auth/route-guard";
import {
  loadSession,
  sessionQueryKey,
  sessionQueryOptions,
  useSession,
} from "../features/auth/use-session";

export interface RouterContext {
  queryClient: QueryClient;
}

function RootComponent() {
  const { data: user } = useSession();
  const navigate = useNavigate();
  const [loggingOut, setLoggingOut] = useState(false);
  const queryClient = Route.useRouteContext({ select: (c) => c.queryClient });

  async function handleLogout() {
    setLoggingOut(true);
    try {
      await logout();
    } catch {
      // Even if the call fails (for example the session already expired), leave the app.
    }
    queryClient.clear();
    queryClient.setQueryData(sessionQueryKey, null);
    setLoggingOut(false);
    await navigate({ to: "/login" });
  }

  return (
    <>
      {user ? <AppHeader user={user} onLogout={handleLogout} loggingOut={loggingOut} /> : null}
      <Outlet />
    </>
  );
}

export const Route = createRootRouteWithContext<RouterContext>()({
  // Load `me` before anything renders (Req 5.3, 5.4), then apply the route guard.
  beforeLoad: async ({ context, location }) => {
    const user = await context.queryClient.ensureQueryData({
      ...sessionQueryOptions,
      queryFn: loadSession,
    });
    const target = resolveRoute(user, location.pathname);
    if (target !== location.pathname) {
      throw redirect({ to: target as "/" });
    }
  },
  component: RootComponent,
});
