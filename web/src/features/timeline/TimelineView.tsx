"use client";

import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { EventList } from "@/components/common/EventRow";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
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
        description="Paste an existing engagement ID to view its timeline, or create one from the Dashboard."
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
    <FadeIn>
      <EventList events={events} />
    </FadeIn>
  );
}
