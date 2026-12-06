import { useQuery } from "@tanstack/react-query";
import { createRoute } from "@tanstack/react-router";
import { fetchWorkQueue } from "../api/cases";
import { FormAlert } from "../components/FormAlert";
import { WorkQueueTable } from "../features/review/WorkQueueTable";
import { Route as rootRoute } from "./__root";

function WorkQueuePage() {
  const { data, isPending, isError } = useQuery({
    queryKey: ["work-queue"],
    queryFn: fetchWorkQueue,
  });

  return (
    <main className="space-y-4 p-6">
      <h1 className="text-xl font-semibold">Work queue</h1>
      {isError ? <FormAlert message="The work queue could not be loaded." /> : null}
      {isPending ? <p>Loading...</p> : null}
      {data ? <WorkQueueTable cases={data} /> : null}
    </main>
  );
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/work-queue",
  component: WorkQueuePage,
});
