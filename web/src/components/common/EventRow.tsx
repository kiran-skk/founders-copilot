import { memo } from "react";

import { Badge } from "@/components/ui/badge";
import { StatusBadge } from "@/components/common/StatusBadge";
import type { EventSnapshot } from "@/types/dto";

/** Event types that end a run in a state the founder needs to act on —
 * visually distinct from routine progress narration (PAGE_AUDIT.md's
 * Timeline finding: every event dot looked identical regardless of type,
 * even though an escalation is the one a founder most needs to find fast
 * on a halted run). */
const ATTENTION_EVENT_TYPES = new Set(["founder_input_requested"]);

// Memoized: EventList can render up to MAX_EVENTS_SHOWN rows, and `event`
// objects are stable references from React Query's cached array — no need
// to re-render every row when an unrelated parent re-render happens.
export const EventRow = memo(function EventRow({ event }: { event: EventSnapshot }) {
  const needsAttention = ATTENTION_EVENT_TYPES.has(event.event_type);

  return (
    <li className="relative">
      <span
        className={
          needsAttention
            ? "absolute top-1.5 -left-[21px] h-2.5 w-2.5 rounded-full bg-needs-input ring-4 ring-needs-input/15"
            : "absolute top-1.5 -left-[21px] h-2 w-2 rounded-full bg-border"
        }
        aria-hidden
      />
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <span className="font-medium">{event.event_type.replaceAll("_", " ")}</span>
        {event.agent && <Badge variant="outline">{event.agent}</Badge>}
        {event.planner_state && <StatusBadge status={event.planner_state} />}
        <span className="text-xs text-muted-foreground">
          {new Date(event.timestamp).toLocaleString()}
        </span>
      </div>
      <p
        className={
          needsAttention
            ? "mt-0.5 text-sm font-medium text-needs-input"
            : "mt-0.5 text-sm text-muted-foreground"
        }
      >
        {event.message}
      </p>
    </li>
  );
});

export function EventList({ events }: { events: EventSnapshot[] }) {
  return (
    <ol className="flex flex-col gap-4 border-l pl-4">
      {events.map((event, index) => (
        <EventRow key={`${event.timestamp}-${index}`} event={event} />
      ))}
    </ol>
  );
}
