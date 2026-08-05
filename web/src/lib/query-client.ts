import { QueryClient } from "@tanstack/react-query";

/**
 * Sensible defaults for a synchronous-execution backend (`POST /run` blocks
 * until the full chain finishes, docs/frontend_architecture.md §2): no
 * aggressive background refetching that would race a long-running run, but
 * data still isn't held stale forever.
 */
export function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
        retry: 1,
      },
    },
  });
}
