"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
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
          <ul className="flex flex-col gap-2">
            {/* repository.get_events returns oldest-first; most recent first
                reads better on a dashboard summary. */}
            {[...events]
              .reverse()
              .slice(0, MAX_EVENTS_SHOWN)
              .map((event, index) => (
                <li
                  key={`${event.timestamp}-${index}`}
                  className="flex items-baseline justify-between gap-3 border-b pb-2 text-sm last:border-b-0 last:pb-0"
                >
                  <div>
                    <span className="font-medium">{event.event_type.replaceAll("_", " ")}</span>
                    <span className="ml-2 text-muted-foreground">{event.message}</span>
                  </div>
                  <span className="shrink-0 text-xs text-muted-foreground">
                    {new Date(event.timestamp).toLocaleTimeString()}
                  </span>
                </li>
              ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
