"use client";

import { useQuery } from "@tanstack/react-query";

import { getEvents } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * The Dashboard's third query (Phase B.5) — wraps
 * `GET /engagements/{id}/events`. Same dependency rule as
 * usePlannerStatus: only enabled once useEngagement has already confirmed
 * the ID is valid, so an unknown ID produces one error card, not three.
 * No polling — a manual retry via ErrorState is all B.5 needs.
 */
export function useEvents(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.events(engagementId ?? ""),
    queryFn: () => getEvents(engagementId as string),
    enabled: engagementId !== null,
  });
}
