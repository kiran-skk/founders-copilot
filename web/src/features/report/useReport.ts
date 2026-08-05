"use client";

import { useQuery } from "@tanstack/react-query";

import { getReportMarkdown } from "@/lib/api";
import { queryKeys } from "@/lib/queryKeys";

/**
 * The Report page's one query. Unlike the Dashboard's `ReportSection`
 * (which skips the request entirely while `engagement.status === "draft"`,
 * a frontend-owned heuristic — see docs/roadmap.md's Phase B.6 follow-up),
 * this dedicated page always fetches: the backend's projection is valid for
 * any engagement (ADR-026), even one that's mostly "Not available" — that's
 * the real content of the full report experience, not an error to avoid.
 */
export function useReport(engagementId: string | null) {
  return useQuery({
    queryKey: queryKeys.reportMarkdown(engagementId ?? ""),
    queryFn: () => getReportMarkdown(engagementId as string),
    enabled: engagementId !== null,
  });
}
