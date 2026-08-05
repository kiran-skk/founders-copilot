"use client";

import { useQuery } from "@tanstack/react-query";

import { getEngagement } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * The Dashboard's one owned query (docs/frontend_architecture.md §5) — wraps
 * `GET /engagements/{id}` through `lib/api.ts`. Disabled until an ID exists,
 * so there's no request to a nonsense URL while the Empty state is showing.
 */
export function useEngagement(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.engagement(engagementId ?? ""),
    queryFn: () => getEngagement(engagementId as string),
    enabled: engagementId !== null,
  });
}
