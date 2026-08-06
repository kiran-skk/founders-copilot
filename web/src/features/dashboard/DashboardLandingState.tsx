"use client";

import { useState } from "react";

import { CreateEngagementForm } from "@/features/dashboard/CreateEngagementForm";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";

/**
 * The Dashboard's first-run state, and the fix for PAGE_AUDIT.md's
 * highest-priority finding: there was no way to start using the product
 * without an out-of-band UUID pasted in by hand. "Create Engagement" is the
 * primary path; loading an existing ID is kept, but demoted to a secondary,
 * collapsed option — Dashboard is deliberately the one create-and-view-one
 * entry point (Sidebar.tsx), not duplicated across every page.
 */
export function DashboardLandingState({ onReady }: { onReady: (id: string) => void }) {
  const [showExisting, setShowExisting] = useState(false);

  return (
    <div className="flex flex-col items-center gap-6 rounded-lg border border-dashed py-16 text-center">
      <div className="flex flex-col items-center gap-1 px-6">
        <p className="text-sm font-medium">Start a new engagement</p>
        <p className="max-w-sm text-sm text-muted-foreground">
          Give your company a name and a founder brief — the Planner&apos;s agents take it from
          there.
        </p>
      </div>

      <CreateEngagementForm onCreated={onReady} />

      <div className="flex flex-col items-center gap-2">
        <button
          type="button"
          className="text-xs text-muted-foreground underline underline-offset-2 hover:text-foreground"
          onClick={() => setShowExisting((value) => !value)}
        >
          {showExisting ? "Hide" : "Already have an engagement ID?"}
        </button>
        {showExisting && <EngagementIdForm onSubmit={onReady} />}
      </div>
    </div>
  );
}
