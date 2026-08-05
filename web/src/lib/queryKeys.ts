/**
 * Centralized React Query key factory (docs/web_architecture.md §4) — cache
 * invalidation after `POST /run` shouldn't rely on hand-typed key arrays
 * scattered across `features/`.
 */
export const queryKeys = {
  engagement: (id: string) => ["engagement", id] as const,
  graph: (id: string) => ["engagement", id, "graph"] as const,
  region: (id: string, region: string) => ["engagement", id, "region", region] as const,
  events: (id: string) => ["engagement", id, "events"] as const,
  planner: (id: string) => ["engagement", id, "planner"] as const,
  reportMarkdown: (id: string) => ["engagement", id, "report", "markdown"] as const,
};
