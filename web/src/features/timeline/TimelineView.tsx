"use client";

import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { useEvents } from "@/features/timeline/useEvents";
import { useEngagementId } from "@/hooks/useEngagementId";
import { describeApiError } from "@/lib/api";

/**
 * The Timeline page — GET /engagements/{id}/events as the page's one query,
 * in the order the backend returns it (oldest first, the append-only audit
 * log itself, ADR-010) rather than the Dashboard's newest-first summary.
 */
export function TimelineView() {
  const { engagementId, setEngagementId } = useEngagementId();
  const query = useEvents(engagementId);

  if (engagementId === null) {
    return (
      <EmptyState
        title="No engagement selected"
        description="Paste an existing engagement ID to view its timeline."
        action={<EngagementIdForm onSubmit={setEngagementId} />}
      />
    );
  }

  if (query.isPending) {
    return <LoadingState lines={6} />;
  }

  if (query.isError) {
    const { title, message } = describeApiError(query.error);
    return <ErrorState title={title} message={message} onRetry={() => query.refetch()} />;
  }

  const events = query.data;
  if (events.length === 0) {
    return (
      <EmptyState
        title="No events yet"
        description="Events appear here once the Planner starts dispatching agents."
      />
    );
  }

  return (
    <ol className="flex flex-col gap-4 border-l pl-4">
      {events.map((event, index) => (
        <li key={`${event.timestamp}-${index}`} className="relative">
          <span
            className="absolute top-1.5 -left-[21px] h-2 w-2 rounded-full bg-border"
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
          <p className="mt-0.5 text-sm text-muted-foreground">{event.message}</p>
        </li>
      ))}
    </ol>
  );
}
