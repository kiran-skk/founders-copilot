"""
Milestone 12.6 — a lightweight contract test, not full OpenAPI/Pact tooling:
for each backend DTO in `interface/schemas.py`, its exact set of field names
must match its counterpart TypeScript interface in `web/src/types/dto.ts`.
Catches the specific drift that matters here (a field renamed/added/removed
on one side and not the other) without needing a schema-validation library —
these are hand-written, consistently formatted files on both sides, not
generated, so a small regex-based field extraction is enough.
"""

import re
from pathlib import Path

from founders_copilot.interface import schemas

_DTO_TS_PATH = Path(__file__).parent.parent / "web" / "src" / "types" / "dto.ts"

# (Python model, TypeScript interface name) — request/response DTOs that
# should carry identical field names on both sides. CreateEngagementRequest
# has no response_model wrapper on the FastAPI side, but its shape is still
# the request contract the frontend must match.
_DTO_PAIRS: list[tuple[type, str]] = [
    (schemas.CreateEngagementRequest, "CreateEngagementRequest"),
    (schemas.EngagementSummaryDTO, "EngagementSummaryDTO"),
    (schemas.RunResultDTO, "RunResultDTO"),
    (schemas.RegionDispatchStatusDTO, "RegionDispatchStatusDTO"),
    (schemas.PlannerStatusDTO, "PlannerStatusDTO"),
    (schemas.RegionDetailDTO, "RegionDetailDTO"),
    (schemas.ReasoningStepDTO, "ReasoningStepDTO"),
    (schemas.RegionSnapshot, "RegionSnapshot"),
    (schemas.RegionHistoryEntry, "RegionHistoryEntry"),
    (schemas.RegionDebugInfo, "RegionDebugInfo"),
    (schemas.EventSnapshot, "EventSnapshot"),
    (schemas.GraphSnapshot, "GraphSnapshot"),
]


def _ts_interface_fields(source: str, interface_name: str) -> set[str]:
    match = re.search(rf"interface {re.escape(interface_name)}\s*\{{(.*?)\n\}}", source, re.DOTALL)
    assert match is not None, f"No `interface {interface_name}` found in {_DTO_TS_PATH}"
    body = match.group(1)
    return set(re.findall(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\??:", body, re.MULTILINE))


def test_every_backend_dto_matches_its_frontend_type() -> None:
    source = _DTO_TS_PATH.read_text(encoding="utf-8")
    mismatches = []
    for python_model, ts_name in _DTO_PAIRS:
        python_fields = set(python_model.model_fields)
        ts_fields = _ts_interface_fields(source, ts_name)
        if python_fields != ts_fields:
            mismatches.append(
                f"{python_model.__name__} (Python) vs {ts_name} (TypeScript): "
                f"python-only={sorted(python_fields - ts_fields)}, "
                f"typescript-only={sorted(ts_fields - python_fields)}"
            )
    assert not mismatches, "DTO field drift detected:\n" + "\n".join(mismatches)
