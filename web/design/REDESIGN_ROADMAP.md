# Redesign Roadmap

Implementation plan derived from `PAGE_AUDIT.md`'s findings, structured as five checkpointed phases. Each phase ends with the same gate used for every milestone in this project so far: `npm run lint`, `npm run build`, and the relevant Playwright suite passing, plus a manual check against the running dev server — before moving to the next phase, not after several phases have piled up.

Phase 4 is reordered from a generic page list to this product's actual five pages, sequenced by `PAGE_AUDIT.md`'s recommended order (severity + shared-dependency, not alphabetical) — see that document's "Recommended implementation order" for the reasoning.

## Phase 1 — Global design tokens

**Scope:** Typography, color, spacing, radius, and shadow tokens from `DESIGN_SYSTEM.md`, applied to `web/src/app/globals.css` only. No component or page files touched.

- **Files affected:** `web/src/app/globals.css`
- **Estimated complexity:** Small (one file, additive for most tokens)
- **Dependencies:** None — this is the foundation everything else builds on
- **Visual risk:** **Medium-high, concentrated in one specific change.** Every other token addition here is purely additive (new `--success`, `--warning`, `--needs-input` variables nothing currently references). But redefining `--primary` from its current neutral gray to the new accent hue changes the color of every primary button and active-nav-item across all five pages simultaneously, in one commit — that's the one line in this phase that needs a full visual pass across the whole app, not just a token-file review.
- **Regression risk:** Low functionally (pure CSS custom properties, no logic) but real visually, for the reason above.
- **Rollback strategy:** Single-file revert. Land the `--primary` redefinition as its own commit, separate from the additive tokens, so it can be reverted independently if it reads wrong in practice without losing the rest of the phase.

## Phase 2 — Shared components

**Scope:** Build the consolidation targets `PAGE_AUDIT.md` identified, plus the new components `DESIGN_SYSTEM.md`'s component table calls out as prerequisites for Phase 4.

- **Files affected:**
  - New: `components/common/DetailRow.tsx` (replaces 4 duplicated implementations)
  - New: `components/common/EventList.tsx` / `EventRow.tsx` (replaces 2 duplicated implementations)
  - New: `components/common/ReportContent.tsx` (real Markdown rendering — replaces 2 duplicated `<pre>` blocks)
  - New: `components/common/AIResponseCard.tsx`, `RecommendationCard.tsx`, `InsightCard.tsx`, `ExecutiveSummaryCard.tsx` (replace `JsonBlock`)
  - New: `components/ui/table.tsx`, `components/ui/dialog.tsx`, `components/ui/progress.tsx`, `components/ui/tooltip.tsx`, `components/ui/tabs.tsx`
  - Rewrite: `components/common/StatusBadge.tsx` (token-based, adds the `needs-input` tone)
  - New dependency: a Markdown-to-React renderer for `ReportContent` (evaluate `react-markdown` or equivalent — pick the smallest option that handles headings/lists/emphasis; no plugin ecosystem needed for a deterministic, backend-controlled Markdown source)
- **Estimated complexity:** Medium-large — most components are new, but each is small and independently testable; `StatusBadge` is the one genuine rewrite of existing, widely-used code.
- **Dependencies:** Phase 1 tokens must exist first — every new component consumes them directly.
- **Visual risk:** Low for the net-new components (nothing references them yet, so they can be built and Storybook/manually verified in isolation before any page adopts them). **Higher for `StatusBadge`**, since it's already rendered on every single page today — its rewrite needs a side-by-side check against every current `status` value the backend emits (`PlannerState`, `EngagementStatus`, `RecordStatus`, `IssueSeverity`, `AlignmentLevel`) to confirm no tone silently changed for values that weren't supposed to.
- **Regression risk:** `StatusBadge`'s public prop shape (`status`, `label`) must stay identical — every call site across all five pages depends on it unchanged. If Playwright tests assert on badge text or `data-testid`s, confirm the rewrite preserves them.
- **Rollback strategy:** Net-new components: delete the file, zero blast radius (nothing imports them yet). `StatusBadge`: keep the rewrite in its own commit so a revert doesn't also undo unrelated Phase 2 work.

## Phase 3 — Layout shell

**Scope:** `Sidebar`, `TopBar`, `AppShell`, `PageContainer`, plus the new command palette.

- **Files affected:** `components/layout/Sidebar.tsx`, `TopBar.tsx`, `AppShell.tsx`, `PageContainer.tsx`; new `components/layout/CommandPalette.tsx`
- **Estimated complexity:** Medium
- **Dependencies:** Phase 1 (tokens), Phase 2 (`Dialog` primitive backs the command palette)
- **Visual risk:** **High relative to its size** — this shell wraps every page, so any regression here is visible everywhere at once, not contained to one route the way Phase 4's page work is.
- **Regression risk:** The one piece of this that is *functional*, not visual, and must not break: `Sidebar.tsx`'s `?id=` carry-through (`withId()`), which is how the active engagement survives navigation across all five pages. This needs an explicit regression check (navigate between all five pages with an engagement loaded, confirm the ID persists) as part of this phase's gate, not just a visual review.
- **Rollback strategy:** Revert the shell files as one set (they're interdependent — `AppShell` composes `Sidebar` + `TopBar`); re-run the five-page navigation check immediately after rollback to confirm the revert itself didn't break the carry-through.

## Phase 4 — Page-by-page redesign

Reordered from a generic template to this product's actual five pages, in `PAGE_AUDIT.md`'s recommended sequence: tokens/shared-components first (Phases 1-3, above) → **Planner** → **Report + Dashboard** together → **Strategy Graph** → **Timeline**.

### 4a. Planner (`/planner`)
- **Files affected:** `app/planner/page.tsx`, `features/planner/PlannerView.tsx`
- **Estimated complexity:** Medium
- **Dependencies:** Phases 1-3; `DetailRow`, `StatusBadge` (Phase 2)
- **Visual risk:** Low — single page, contained
- **Regression risk:** **This phase includes a real bug fix, not just a re-skin**: `dispatched_regions` must stop rendering every entry as `status="success"` unconditionally (`PlannerView.tsx:105-108`) and instead reflect the actual per-region outcome. This needs the run-result data model checked against what `RunResultDTO` actually provides today (it may only carry `dispatched_regions: string[]`, not per-region status — if so, this fix may need a small DTO addition, which is a backend touch-point to flag before starting, not discover mid-redesign).
- **Rollback strategy:** Single page/component revert; the bug fix should land as its own commit separate from the visual redesign, so a visual-only rollback never reintroduces the correctness bug.

### 4b. Report (`/report`) + Dashboard (`/dashboard`)
- **Files affected:** `app/report/page.tsx`, `features/report/ReportView.tsx`, `app/dashboard/page.tsx`, `features/dashboard/DashboardView.tsx`, `ReportSection.tsx`, `PlannerStatusSection.tsx`, `RecentEventsSection.tsx`
- **Estimated complexity:** Large
- **Dependencies:** Phase 2's `ReportContent`, `DetailRow`, `EventList` are prerequisites, not optional — both pages are directly fixing the duplication `PAGE_AUDIT.md` found, so building the shared component first and only then touching these pages is the point.
- **Visual risk:** Medium-high on Report specifically — real Markdown rendering (headings, lists, emphasis) replacing a raw `<pre>` block is a visible, structural change to the app's flagship page, not a subtle re-skin.
- **Regression risk:** Confirm the Markdown renderer doesn't alter or reinterpret content the deterministic backend renderer produced (ADR-026's "faithful passthrough" guarantee needs to survive — rendering *presentation*, not content, must change). PDF download link behavior is unaffected and shouldn't be touched.
- **Rollback strategy:** Report and Dashboard can be reverted independently even though built together, since each is still one page's file set; `ReportContent` itself only needs one rollback if the shared component is the actual problem.

### 4c. Strategy Graph (`/graph`)
- **Files affected:** `app/graph/page.tsx`, `features/graph/GraphView.tsx`, `features/graph/RegionCard.tsx`
- **Estimated complexity:** Large — the biggest single-page effort in the redesign
- **Dependencies:** Phase 2's `AIResponseCard`/`RecommendationCard` (replacing `JsonBlock` entirely), `StatusBadge`
- **Visual risk:** High — this page's core content (facts/recommendation display) is being structurally rebuilt, not restyled; a bad rebuild reads as *less* trustworthy than the current honest-but-ugly JSON dump, so this page's gate should include a content-accuracy check (does the new card actually show everything the JSON blob did?), not just a visual one.
- **Regression risk:** The expand-on-click, one-request-per-expansion interaction (`RegionCard.tsx`'s `useRegionDetail(..., expanded)`) must be preserved exactly — it's good, deliberate architecture (avoids fetching every region's detail up front) and easy to accidentally break while restructuring the card's internal content.
- **Rollback strategy:** Revert `RegionCard.tsx` alone if the new card types are the problem; `GraphView.tsx`'s Capability Graph redesign is independent and revertable separately.

### 4d. Timeline (`/timeline`)
- **Files affected:** `app/timeline/page.tsx`, `features/timeline/TimelineView.tsx`
- **Estimated complexity:** Small
- **Dependencies:** Phase 1 tokens (event-type-to-color mapping), Phase 2's `EventRow` if Dashboard's Recent Events was consolidated onto the same component in 4b
- **Visual risk:** Low — smallest, most contained change in Phase 4, deliberately sequenced last as the low-risk close-out per `PAGE_AUDIT.md`.
- **Regression risk:** Minimal — mostly a color/token change to existing markup, not a structural rebuild.
- **Rollback strategy:** Single-file revert, lowest-stakes rollback in the entire roadmap.

## Phase 5 — Polish

**Scope:** Animation, accessibility, responsive fixes, performance — cross-cutting, applied after every page already works correctly with the new design system.

- **Files affected:** Cross-cutting — Framer Motion usage across Phase 2-4 components, `aria-live` regions (Planner's run mutation, per `PAGE_AUDIT.md`), a contrast audit pass on the new color tokens in both themes, responsive breakpoint work on any page that didn't already degrade gracefully (Report's Markdown content, Graph's card grid at narrow widths)
- **Estimated complexity:** Medium
- **Dependencies:** All of Phases 1-4 — polish has nothing to attach to until the structural work exists
- **Visual risk:** Low — additive refinement, not structural change, by this point
- **Regression risk:** Motion timing changes can introduce Playwright flakiness if any e2e test relies on fixed waits rather than state-based waiting — audit existing `web/e2e/*` specs for that pattern before adding animation, not after tests start failing intermittently.
- **Rollback strategy:** Lowest-risk phase to roll back piecemeal — animation, a11y, and responsive fixes are largely independent of each other and of the structural phases before them.

## Cross-phase notes

- **No phase changes backend contracts** except the possible small `RunResultDTO` addition flagged in 4a — if that turns out to be needed, it gets scoped and approved as its own small backend change before 4a starts, not discovered mid-implementation.
- **Every phase ends at a real gate**, matching this project's existing discipline: `npm run lint`, `npm run build`, `npm run test:e2e` (or the relevant subset), and a manual pass against the dev server pointed at the live Railway backend — not just "the code compiles."
- **Nothing in this roadmap is implemented yet.** This document and `PAGE_AUDIT.md` are the last checkpoint before any UI code changes — per the explicit instruction that started this workstream, implementation begins only after both are reviewed.
