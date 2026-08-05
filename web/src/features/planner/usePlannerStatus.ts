"use client";

import { useQuery } from "@tanstack/react-query";

import { getPlannerStatus } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/** The Planner page's status query — GET /engagements/{id}/planner. */
export function usePlannerStatus(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.planner(engagementId ?? ""),
    queryFn: () => getPlannerStatus(engagementId as string),
    enabled: engagementId !== null,
  });
}
