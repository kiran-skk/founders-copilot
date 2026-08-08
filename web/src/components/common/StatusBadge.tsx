import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

type Tone = "success" | "warning" | "danger" | "info" | "needs-input" | "neutral";

/**
 * Every status string the backend can emit (`PlannerState`, `EngagementStatus`,
 * `RecordStatus`, `DispatchStatus`, Red Team's `IssueSeverity`, Investor's
 * `AlignmentLevel`, ...) maps to one of six tones. Anything unrecognized falls
 * back to "neutral" rather than throwing — a future backend enum value should
 * degrade gracefully here, not break the page (docs/web_architecture.md §5).
 *
 * "needs-input" is deliberately its own tone, not folded into "warning"
 * (DESIGN_LANGUAGE.md §4): AWAITING_FOUNDER_INPUT means the system needs a
 * decision, which is a different signal from "this is stale" or "this
 * failed" — conflating them (as this mapping used to) misleads a founder
 * reading the page fast.
 */
const STATUS_TONE: Record<string, Tone> = {
  success: "success",
  current: "success",
  completed: "success",
  complete: "success", // PlannerState.COMPLETE — distinct string from EngagementStatus.COMPLETED, same tone
  accept: "success",
  full: "success",

  low_confidence: "warning",
  warning: "warning",
  partial: "warning",
  retry: "warning",
  stale: "warning",

  awaiting_founder_input: "needs-input",

  dispatch: "info",
  validate: "info",
  in_progress: "info",

  failed: "danger",
  needs_human: "danger",
  blocking: "danger",
  none: "danger",
  aborted: "danger",
  invalidated: "danger",
  blocked: "danger",

  candidate: "neutral",
  superseded: "neutral",
  draft: "neutral",
};

// Same tint pattern the base Badge component already uses for its
// "destructive" variant (bg-X/10 text-X) — extended here with the app's own
// success/warning/needs-input tokens instead of hardcoded Tailwind colors,
// so these badges pick up theme changes (e.g. --primary's accent hue)
// automatically instead of needing their own maintenance.
const TONE_CLASSES: Record<Tone, string> = {
  success: "border-success/30 bg-success/10 text-success",
  // text-warning-foreground, not text-warning: --warning is a light gold
  // (oklch L≈0.77) that fails WCAG AA as text on a light background —
  // --warning-foreground is the token already built for this exact pairing.
  warning: "border-warning/40 bg-warning/15 text-warning-foreground",
  info: "border-primary/30 bg-primary/10 text-primary",
  "needs-input": "border-needs-input/30 bg-needs-input/10 text-needs-input",
  danger: "",
  neutral: "",
};

export function StatusBadge({ status, label }: { status: string; label?: string }) {
  const tone = STATUS_TONE[status] ?? "neutral";
  const text = label ?? status.replaceAll("_", " ");

  if (tone === "danger") {
    return (
      <Badge variant="destructive" className="capitalize">
        {text}
      </Badge>
    );
  }

  return (
    <Badge variant="outline" className={cn("capitalize", TONE_CLASSES[tone])}>
      {text}
    </Badge>
  );
}
