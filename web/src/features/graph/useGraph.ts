"use client";

import { useQuery } from "@tanstack/react-query";

import { getGraph } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/** The Strategy Graph page's one page-level query (B.7.1) — GET /graph. */
export function useGraph(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.graph(engagementId ?? ""),
    queryFn: () => getGraph(engagementId as string),
    enabled: engagementId !== null,
  });
}
