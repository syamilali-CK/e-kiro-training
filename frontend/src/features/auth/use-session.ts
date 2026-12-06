import { queryOptions, useQuery } from "@tanstack/react-query";
import { ApiError } from "../../api/client";
import { fetchMe } from "../../api/auth";
import type { User } from "../../api/types";

/** Resolves to the signed-in user, or null on 401 (not signed in). */
export async function loadSession(): Promise<User | null> {
  try {
    return await fetchMe();
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null;
    throw error;
  }
}

export const sessionQueryKey = ["me"] as const;

export const sessionQueryOptions = queryOptions({
  queryKey: sessionQueryKey,
  queryFn: loadSession,
  staleTime: Infinity,
  retry: false,
});

export function useSession() {
  return useQuery(sessionQueryOptions);
}
