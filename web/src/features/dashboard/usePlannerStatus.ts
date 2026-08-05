"use client";

import { useQuery } from "@tanstack/react-query";

import { getPlannerStatus } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * The Dashboard's second query (Phase B.4) — wraps
 * `GET /engagements/{id}/planner`. Only enabled once the engagement query
 * has already confirmed the ID is valid, so an unknown ID produces one
 * error card (from useEngagement), not two redundant ones for the same
 * underlying 404.
 */
export function usePlannerStatus(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.planner(engagementId ?? ""),
    queryFn: () => getPlannerStatus(engagementId as string),
    enabled: engagementId !== null,
  });
}
