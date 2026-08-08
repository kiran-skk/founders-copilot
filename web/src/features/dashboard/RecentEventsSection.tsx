"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { EventList } from "@/components/common/EventRow";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { useEvents } from "@/features/dashboard/useEvents";

const MAX_EVENTS_SHOWN = 10;

/**
 * Phase B.5 — `GET /engagements/{id}/events` as its own query, its own
 * loading/error/success states. "No events yet" is a legitimate, expected
 * state for a freshly created engagement, not an error
 * (docs/web_architecture.md §5) — rendered via EmptyState, not ErrorState.
 */
export function RecentEventsSection({ engagementId }: { engagementId: string }) {
  const query = useEvents(engagementId);

  if (query.isPending) {
    return <LoadingState lines={3} />;
  }

  if (query.isError) {
    return <ErrorState message="Could not load events." onRetry={() => query.refetch()} />;
  }

  const events = query.data;
  return (
    <FadeIn>
      <Card>
        <CardHeader>
          <CardTitle>Recent Events</CardTitle>
        </CardHeader>
        <CardContent>
          {events.length === 0 ? (
            <EmptyState
              title="No events yet"
              description="Events appear here once the Planner starts dispatching agents."
            />
          ) : (
            // repository.get_events returns oldest-first; most recent first
            // reads better on a dashboard summary. Same EventList used on the
            // full Timeline page (PAGE_AUDIT.md: this used to be a second,
            // independently-styled event list) — just a shorter slice.
            <EventList events={[...events].reverse().slice(0, MAX_EVENTS_SHOWN)} />
          )}
        </CardContent>
      </Card>
    </FadeIn>
  );
}
