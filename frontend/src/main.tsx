import { QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import React from "react";
import ReactDOM from "react-dom/client";
import { configureClient } from "./api/client";
import "./index.css";
import { queryClient } from "./query-client";
import { router } from "./router";

// A 401 on any protected call clears the cache and returns to /login (Req 5.8).
configureClient({
  queryClient,
  navigate: (path) => {
    void router.navigate({ to: path as "/login" });
  },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </React.StrictMode>,
);
