import { motion } from "framer-motion";

import { cn } from "@/lib/utils";

type ConfidenceBand = "high" | "moderate" | "low";

function bandFor(confidence: number): ConfidenceBand {
  if (confidence >= 70) return "high";
  if (confidence >= 40) return "moderate";
  return "low";
}

// The four-tier model: High/Moderate/Low map to an actual confidence score;
// "Blocked" (insufficient evidence — no record produced yet) is handled by
// the caller rendering something else entirely, not by this component with
// a confidence value it doesn't have.
const BAND_LABEL: Record<ConfidenceBand, string> = {
  high: "High confidence",
  moderate: "Moderate confidence",
  low: "Low confidence",
};

const BAND_HINT: Record<ConfidenceBand, string> = {
  high: "Proceed",
  moderate: "Review assumptions",
  low: "Requires founder input",
};

// moderate uses text-warning-foreground, not text-warning: --warning is a
// light gold (oklch L≈0.77) that fails WCAG AA as text on a light
// background — --warning-foreground is the token already built for this.
const BAND_TEXT_CLASSES: Record<ConfidenceBand, string> = {
  high: "text-success",
  moderate: "text-warning-foreground",
  low: "text-needs-input",
};

const BAND_FILL_CLASSES: Record<ConfidenceBand, string> = {
  high: "bg-success",
  moderate: "bg-warning",
  low: "bg-needs-input",
};

/**
 * The same confidence presentation everywhere it appears — Strategy Graph,
 * eventually Report/Dashboard/Planner — so confidence reads as one
 * consistent system primitive instead of a bare number with different
 * meaning-by-implication on each page.
 */
export function ConfidenceIndicator({
  confidence,
  reason,
  compact = false,
}: {
  confidence: number;
  reason?: string | null;
  /** Bar + number only, no band label/hint text — for tight spaces (a
   * DetailRow's value column next to a fixed-width label, inside an
   * already-narrow grid card) where a full sentence has nowhere to go.
   * The full description is one click away once the card is expanded;
   * this is progressive disclosure (DESIGN_LANGUAGE.md §2), not lost
   * information. */
  compact?: boolean;
}) {
  const band = bandFor(confidence);
  const bar = (
    <div className="flex shrink-0 items-center gap-2">
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-muted" aria-hidden>
        {/* Progress animation (Phase 5d): fills from 0 on mount rather than
            appearing already at its final width — the one place in the app
            that's literally a progress indicator. */}
        <motion.div
          className={cn("h-full rounded-full", BAND_FILL_CLASSES[band])}
          initial={{ width: 0 }}
          animate={{ width: `${confidence}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        />
      </div>
      <span className={cn("text-sm font-medium tabular-nums", BAND_TEXT_CLASSES[band])}>
        {confidence}
      </span>
    </div>
  );

  if (compact) {
    return bar;
  }

  return (
    <div className="flex flex-col gap-1">
      <div className="flex flex-col gap-0.5">
        {bar}
        <span className="text-xs text-muted-foreground">
          {BAND_LABEL[band]} — {BAND_HINT[band]}
        </span>
      </div>
      {reason && <p className="text-xs text-muted-foreground">{reason}</p>}
    </div>
  );
}
