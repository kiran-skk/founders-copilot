"use client";

import { useQuery } from "@tanstack/react-query";

import { getRegion } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * B.7.2 — the one documented exception to "pages own queries, children
 * don't fetch" (docs/frontend_architecture.md §4/§5): a `RegionCard`'s own
 * on-demand detail view. `enabled` is driven by the card's own
 * expanded/collapsed state, not by the page — one request per expansion,
 * not one request per region on page load.
 */
export function useRegionDetail(engagementId: string, region: string, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.region(engagementId, region),
    queryFn: () => getRegion(engagementId, region),
    enabled,
  });
}
