import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * The label-column + value row pattern that was independently reimplemented
 * across DashboardView, PlannerStatusSection, PlannerView, and RegionCard
 * (PAGE_AUDIT.md's "repeated UI patterns" finding) — one component instead
 * of four slightly-different copies of the same `w-32 shrink-0` markup.
 */
export function DetailRow({
  label,
  children,
  align = "center",
}: {
  label: string;
  children: ReactNode;
  align?: "center" | "start";
}) {
  return (
    // @container, not a viewport breakpoint: DetailRow is reused inside both
    // full-width cards (Dashboard, Planner) and narrow grid cells
    // (RegionCard, up to 3 columns) — the same viewport-vs-container bug
    // class already found and fixed once in StructuredDataView, fixed here
    // with the correct tool instead of just avoiding the row layout
    // altogether. Stacked by default; row layout once *this* element's own
    // rendered width (not the viewport) is wide enough.
    <div className="@container/detail-row">
      <div
        className={cn(
          "flex flex-col gap-0.5 text-sm @sm/detail-row:flex-row @sm/detail-row:gap-2",
          align === "center" ? "@sm/detail-row:items-center" : "@sm/detail-row:items-start",
        )}
      >
        <span className="text-muted-foreground @sm/detail-row:w-32 @sm/detail-row:shrink-0">
          {label}
        </span>
        {/* min-w-0 lets wide/wrapping content (e.g. ConfidenceIndicator)
            actually shrink and wrap within the row instead of overflowing —
            a flex item defaults to min-width: auto otherwise. */}
        <div className="min-w-0 @sm/detail-row:flex-1">{children}</div>
      </div>
    </div>
  );
}
