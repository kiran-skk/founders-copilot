/**
 * Centralized React Query key factory (docs/web_architecture.md §4) — cache
 * invalidation after `POST /run` shouldn't rely on hand-typed key arrays
 * scattered across `features/`.
 */
export const queryKeys = {
  /** Prefix shared by every query below — invalidating this key invalidates
   * all of an engagement's data at once (React Query matches by prefix),
   * which is what a run/mutation that touches the whole Strategy Graph
   * needs, rather than invalidating each key individually. */
  all: (id: string) => ["engagement", id] as const,
  engagement: (id: string) => ["engagement", id] as const,
  graph: (id: string) => ["engagement", id, "graph"] as const,
  region: (id: string, region: string) => ["engagement", id, "region", region] as const,
  events: (id: string) => ["engagement", id, "events"] as const,
  planner: (id: string) => ["engagement", id, "planner"] as const,
  reportMarkdown: (id: string) => ["engagement", id, "report", "markdown"] as const,
};
