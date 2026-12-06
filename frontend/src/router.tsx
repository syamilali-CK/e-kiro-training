import { createRouter } from "@tanstack/react-router";
import { queryClient } from "./query-client";
import { Route as rootRoute } from "./routes/__root";
import { Route as adminRoute } from "./routes/admin";
import { Route as indexRoute } from "./routes/index";
import { Route as loginRoute } from "./routes/login";
import { Route as myCasesRoute } from "./routes/my-cases";
import { Route as myCasesNewRoute } from "./routes/my-cases.new";
import { Route as workQueueRoute } from "./routes/work-queue";

const routeTree = rootRoute.addChildren([
  indexRoute,
  loginRoute,
  myCasesRoute,
  myCasesNewRoute,
  workQueueRoute,
  adminRoute,
]);

export const router = createRouter({ routeTree, context: { queryClient } });

declare module "@tanstack/react-router" {
  interface Register {
    router: typeof router;
  }
}
