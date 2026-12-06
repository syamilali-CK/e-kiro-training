import { useQuery } from "@tanstack/react-query";
import { createRoute, useNavigate } from "@tanstack/react-router";
import { listCases } from "../api/cases";
import { FormAlert } from "../components/FormAlert";
import { MyCasesTable } from "../features/cases/MyCasesTable";
import { Route as rootRoute } from "./__root";

function MyCasesPage() {
  const navigate = useNavigate();
  const { data, isPending, isError } = useQuery({
    queryKey: ["cases"],
    queryFn: listCases,
  });

  return (
    <main className="space-y-4 p-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">My cases</h1>
        <button
          type="button"
          onClick={() => void navigate({ to: "/my-cases/new" as "/" })}
          className="rounded bg-blue-700 px-3 py-2 text-white"
        >
          Register a new case
        </button>
      </div>
      {isError ? <FormAlert message="Your cases could not be loaded." /> : null}
      {isPending ? <p>Loading...</p> : null}
      {data ? <MyCasesTable cases={data} /> : null}
    </main>
  );
}

export const Route = createRoute({
  getParentRoute: () => rootRoute,
  path: "/my-cases",
  component: MyCasesPage,
});
