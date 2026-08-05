"use client";

import { useQuery } from "@tanstack/react-query";

import { getEvents } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/** The Timeline page's one page-level query — GET /engagements/{id}/events. */
export function useEvents(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.events(engagementId ?? ""),
    queryFn: () => getEvents(engagementId as string),
    enabled: engagementId !== null,
  });
}
