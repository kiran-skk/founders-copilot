"use client";

import { useQuery } from "@tanstack/react-query";

import { getReportMarkdown } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * The Dashboard's fourth query (Phase B.6) — wraps
 * `GET /engagements/{id}/report?format=markdown`. `enabled` is passed in by
 * the caller (`ReportSection`), which decides whether it's even worth
 * asking yet based on the engagement's status — not every "no report"
 * case is an error, most are just "nothing has run" (docs/web_architecture.md §5).
 */
export function useReport(engagementId: string | null, enabled: boolean) {
  return useQuery({
    queryKey: queryKeys.reportMarkdown(engagementId ?? ""),
    queryFn: () => getReportMarkdown(engagementId as string),
    enabled: engagementId !== null && enabled,
  });
}
