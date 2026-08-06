import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

type Tone = "success" | "warning" | "danger" | "info" | "neutral";

/**
 * Every status string the backend can emit (`PlannerState`, `EngagementStatus`,
 * `RecordStatus`, Red Team's `IssueSeverity`, Investor's `AlignmentLevel`, ...)
 * maps to one of five tones. Anything unrecognized falls back to "neutral"
 * rather than throwing — a future backend enum value should degrade
 * gracefully here, not break the page (docs/web_architecture.md §5).
 */
const STATUS_TONE: Record<string, Tone> = {
  success: "success",
  current: "success",
  completed: "success",
  accept: "success",
  full: "success",

  low_confidence: "warning",
  warning: "warning",
  partial: "warning",
  retry: "warning",
  awaiting_founder_input: "warning",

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

const TONE_CLASSES: Record<Tone, string> = {
  success:
    "border-emerald-600/30 bg-emerald-50 text-emerald-700 dark:bg-emerald-950/40 dark:text-emerald-400",
  warning:
    "border-amber-600/30 bg-amber-50 text-amber-700 dark:bg-amber-950/40 dark:text-amber-400",
  info: "border-blue-600/30 bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-400",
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
