"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";

import { runEngagement } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * The Planner page's execution control — POST /engagements/{id}/run.
 * Synchronous and blocking (docs/frontend_architecture.md §2's named
 * limitation: no job queue, no polling) — the mutation's own pending state
 * covers the wait. On success, invalidates every query for this engagement
 * (queryKeys.all), since a run can touch the whole Strategy Graph, not just
 * the Planner's own region.
 */
export function useRunEngagement(engagementId: string) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => runEngagement(engagementId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.all(engagementId) });
    },
  });
}
