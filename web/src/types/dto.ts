/**
 * Mirrors `interface/schemas.py` field-for-field — nothing else. The frontend
 * only ever knows these shapes, never a backend domain model
 * (`StrategyGraphRecord`, `AgentOutput`, `Engagement`), per ADR-027 and
 * docs/frontend_architecture.md §2a. If a field here doesn't match the
 * backend DTO exactly, that's a bug in this file, not a reinterpretation.
 */

export type RecordStatus = "candidate" | "current" | "superseded" | "invalidated";

export type PlannerState = "dispatch" | "validate" | "retry" | "accept" | "complete";

export type EngagementStatus =
  | "draft"
  | "in_progress"
  | "awaiting_founder_input"
  | "completed"
  | "aborted";

export type DispatchStatus = "success" | "retry" | "failed" | "blocked";

export type EventType =
  | "agent_started"
  | "agent_completed"
  | "record_candidate_created"
  | "record_promoted"
  | "record_superseded"
  | "record_invalidated"
  | "planner_state_changed"
  | "retry_triggered"
  | "founder_input_requested"
  | "report_generated";

export interface RegionSnapshot {
  version: number;
  record_status: RecordStatus;
  confidence: number;
}

export interface RegionHistoryEntry {
  version: number;
  record_status: RecordStatus;
  confidence: number;
}

export interface RegionDebugInfo {
  region: string;
  current: RegionSnapshot | null;
  history: RegionHistoryEntry[];
}

export interface EventSnapshot {
  event_type: EventType;
  timestamp: string;
  agent: string | null;
  planner_state: PlannerState | null;
  message: string;
}

export interface GraphSnapshot {
  engagement_id: string;
  planner_state: PlannerState;
  regions: RegionDebugInfo[];
  stale_regions: string[];
  capability_graph: Record<string, string[]>;
  events: EventSnapshot[];
}

export interface CreateEngagementRequest {
  company_name: string;
  founder_brief: string;
}

export interface EngagementSummaryDTO {
  engagement_id: string;
  company_name: string;
  status: EngagementStatus;
  planner_state: PlannerState;
  created_at: string;
}

export interface RegionDispatchStatusDTO {
  region: string;
  status: DispatchStatus;
}

export interface RunResultDTO {
  engagement_id: string;
  status: EngagementStatus;
  dispatched_regions: RegionDispatchStatusDTO[];
  red_team_verdict: string | null;
  proceed_to_report: boolean | null;
  stale_regions: string[];
}

export interface PlannerStatusDTO {
  engagement_id: string;
  status: EngagementStatus;
  planner_state: PlannerState;
  stale_regions: string[];
}

export interface ReasoningStepDTO {
  statement: string;
  evidence: string[];
  confidence: number;
}

export interface RegionDetailDTO {
  region: string;
  available: boolean;
  current: RegionSnapshot | null;
  facts: Record<string, unknown> | null;
  recommendation: Record<string, unknown> | null;
  confidence_reason: string | null;
  assumptions: string[];
  open_questions: string[];
  reasoning: ReasoningStepDTO[];
  source_versions: Record<string, number>;
  history: RegionHistoryEntry[];
}

export type ReportFormat = "markdown" | "pdf";
