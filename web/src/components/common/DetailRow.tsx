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
    <div
      className={cn(
        "flex gap-2 text-sm",
        align === "center" ? "items-center" : "items-start",
      )}
    >
      <span className="w-32 shrink-0 text-muted-foreground">{label}</span>
      {children}
    </div>
  );
}
