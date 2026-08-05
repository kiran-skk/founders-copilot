/**
 * The one typed API client (docs/web_architecture.md §4). No component calls
 * `fetch` directly and no component constructs a URL string — everything
 * goes through the functions below, which return `types/dto.ts` shapes only.
 */
import type {
  CreateEngagementRequest,
  EngagementSummaryDTO,
  EventSnapshot,
  GraphSnapshot,
  PlannerStatusDTO,
  RegionDetailDTO,
  ReportFormat,
  RunResultDTO,
} from "@/types/dto";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

/** Distinguishes a real API error (with the backend's status + detail) from a
 * network-level failure, so the four query states in web_architecture.md §5
 * can render a meaningful message instead of a generic "something broke." */
export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/**
 * The title/message an `ErrorState` should show for a given query error.
 * Extracted once this logic showed up identically in a third place
 * (Dashboard, Graph, and Report all distinguish a 404 the same way) —
 * three real call sites is the point past which this stopped being
 * premature to share.
 */
export function describeApiError(error: unknown): { title: string; message: string } {
  const isNotFound = error instanceof ApiError && error.status === 404;
  if (isNotFound) {
    return { title: "Engagement not found", message: "No engagement exists with that ID." };
  }
  return {
    title: "Something went wrong",
    message: error instanceof ApiError ? error.message : "Could not reach the Application API.",
  };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : response.statusText;
    throw new ApiError(detail, response.status);
  }

  return response.json() as Promise<T>;
}

export function createEngagement(
  request_: CreateEngagementRequest,
): Promise<EngagementSummaryDTO> {
  return request<EngagementSummaryDTO>("/engagements", {
    method: "POST",
    body: JSON.stringify(request_),
  });
}

export function getEngagement(engagementId: string): Promise<EngagementSummaryDTO> {
  return request<EngagementSummaryDTO>(`/engagements/${engagementId}`);
}

export function runEngagement(engagementId: string): Promise<RunResultDTO> {
  return request<RunResultDTO>(`/engagements/${engagementId}/run`, { method: "POST" });
}

export function getGraph(engagementId: string): Promise<GraphSnapshot> {
  return request<GraphSnapshot>(`/engagements/${engagementId}/graph`);
}

export function getRegion(engagementId: string, region: string): Promise<RegionDetailDTO> {
  return request<RegionDetailDTO>(`/engagements/${engagementId}/regions/${region}`);
}

export function getEvents(engagementId: string): Promise<EventSnapshot[]> {
  return request<EventSnapshot[]>(`/engagements/${engagementId}/events`);
}

export function getPlannerStatus(engagementId: string): Promise<PlannerStatusDTO> {
  return request<PlannerStatusDTO>(`/engagements/${engagementId}/planner`);
}

export async function getReportMarkdown(engagementId: string): Promise<string> {
  const response = await fetch(
    `${API_BASE_URL}/engagements/${engagementId}/report?format=markdown`,
  );
  if (!response.ok) {
    // Mirrors request()'s error parsing — a plain fetch here (not through
    // request()) because a successful response is text, not JSON, but an
    // error response is still JSON and should be parsed the same way.
    const body = await response.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : response.statusText;
    throw new ApiError(detail, response.status);
  }
  return response.text();
}

/** Not fetched via JS — used directly as an `<a href>` for the PDF download
 * link (docs/frontend_architecture.md §4's `ReportViewer`), no client-side
 * rendering of the PDF. */
export function getReportDownloadUrl(engagementId: string, format: ReportFormat): string {
  return `${API_BASE_URL}/engagements/${engagementId}/report?format=${format}`;
}
