# Page Audit

Rigorous, code-grounded audit of the five existing pages (`web/src/app/{dashboard,graph,timeline,planner,report}/page.tsx` and their `features/*` views) against `DESIGN_LANGUAGE.md` and `DESIGN_SYSTEM.md`. Every finding below traces to a specific file — nothing here is a general impression.

## Dashboard (`/dashboard`)

| | |
|---|---|
| **Purpose** | "What's the current state of this engagement, and is a report ready?" — the landing page and orientation point. |
| **Current layout** | `PageContainer` (max-w-5xl, centered) → `PageHeader` → a vertical stack of four `Card`s: Engagement summary, Planner status, Recent Events, Report. |
| **Strengths** | Clean four-state query handling (loading/error/empty/success) is genuinely well-built and consistent underneath — worth preserving exactly, just re-skinning. Sensible section grouping. |
| **Pain points** | The engagement-summary card, Planner card, and Report card all reinvent the same "label column + value" row pattern independently (`w-32 shrink-0 text-muted-foreground` repeated three times across `DashboardView.tsx` and `PlannerStatusSection.tsx`) — no shared `DetailRow` component. The Report card duplicates `ReportView.tsx`'s raw-markdown rendering verbatim. |
| **Cognitive load** | Four cards of roughly equal visual weight, all in a single-column stack — nothing tells the eye which card matters most right now. A `draft` engagement with no report yet looks exactly as visually "important" as a `completed` one with a full report. |
| **Information hierarchy** | Inverted for the product's stated purpose: engagement metadata (status, planner state, created-at) leads, and the thing a founder actually came for — is there a report, what does it say — is buried at the bottom of a vertical scroll, inside a `<pre>` block. |
| **Decision support** | **This is the page's biggest gap, and it's not a visual one.** There is no way to create a new engagement anywhere in the UI — `EngagementIdForm.tsx` only accepts a pre-existing UUID pasted in by hand. A founder cannot start using this product without out-of-band access to the API. No "Run" action exists on this page either (it's on `/planner`), so the natural first action a founder wants — "start the analysis" — isn't here. |
| **AI presentation** | Report content is raw, unrendered Markdown in a `<pre>` tag (`ReportSection.tsx:50`) — no facts/reasoning/recommendation distinction, no confidence, no visual treatment at all. This is the most severe instance of the facts/reasoning/recommendation principle (`DESIGN_LANGUAGE.md` §10) being violated anywhere in the app. |
| **Accessibility** | No landmark differentiation between the four cards beyond visual stacking; `StatusBadge`'s hardcoded Tailwind color utilities (`emerald-700`/`amber-700`/etc., not the theme's contrast-checked tokens) haven't been contrast-audited against either theme. Keyboard flow is linear and fine; nothing currently traps focus. |
| **Mobile responsiveness** | `PageContainer`'s `max-w-5xl` collapses fine at narrow widths since everything is already a single column — no actual breakpoint logic exists to test, which is itself the finding: nothing has been designed for mobile, it just happens not to break. |
| **Priority** | High |
| **Implementation effort** | Medium |

## Strategy Graph (`/graph`)

| | |
|---|---|
| **Purpose** | "What has each analytical region concluded, and is anything stale?" — the closest thing to a full state-of-the-reasoning view. |
| **Current layout** | Planner-state line → responsive card grid (1/2/3 columns) of collapsed `RegionCard`s → a "Capability Graph" card of plain text below the fold. |
| **Strengths** | The expand-in-place `RegionCard` interaction (click header to reveal detail, one request per expansion) is the right interaction pattern for progressive disclosure (`DESIGN_LANGUAGE.md` §2) — keep the mechanism, redesign the content inside it. |
| **Pain points** | `RegionCard.tsx`'s `JsonBlock` renders `facts`/`recommendation` via `JSON.stringify(data, null, 2)` in a `<pre>` block (lines 13-22) — the single clearest violation of "facts, reasoning, and recommendation are visually distinct" in the entire product, on the page whose whole purpose is showing reasoning. The Capability Graph card at the bottom (`GraphView.tsx:69-83`) is a raw `name: reads: a, b, c` text dump — reads as a leftover developer debug view shipped into a founder-facing page. |
| **Cognitive load** | Low at rest (collapsed cards are appropriately quiet) but spikes hard on expansion — a raw JSON blob is the highest-cognitive-load way to present any information to a non-engineer. |
| **Information hierarchy** | Confidence — arguably the single most decision-relevant number per region — is rendered as a plain `<span>{confidence}</span>` (`RegionCard.tsx:71`) with the same visual weight as the version number next to it. Nothing distinguishes "this region is confidently done" from "this region barely scraped by." |
| **Decision support** | Weak. A founder looking at a JSON dump of `facts`/`recommendation` cannot use this page to make a decision without mentally re-parsing structured data — exactly the work this product exists to do *for* them. |
| **AI presentation** | Facts and recommendation are at least visually separated into two labeled sections (a real strength to build on) but each section's *content* has zero typographic treatment — a nested object with an array of scored segments (see ICP Scoring's real output) is unreadable as raw JSON. Reasoning isn't shown at all. |
| **Accessibility** | `<pre>` blocks of JSON are not meaningfully readable by screen readers — semantically it's "here is some preformatted text," not "here is a recommendation with these three points." The stale badge's amber-on-amber contrast should be re-verified once `--needs-input` exists (see cross-page color findings). |
| **Mobile responsiveness** | The 1/2/3-column grid degrades reasonably, but `JsonBlock`'s `<pre>` content does not wrap gracefully for deeply nested objects at narrow widths — horizontal scroll inside a card inside a narrow viewport is a poor experience. |
| **Priority** | High |
| **Implementation effort** | Large |

## Timeline (`/timeline`)

| | |
|---|---|
| **Purpose** | "What happened, in what order, and why?" — the audit trail / narrative view of a run. |
| **Current layout** | A single vertical rail (`border-l` + absolutely-positioned dots) of event rows, oldest-first. |
| **Strengths** | Structurally the best-aligned page to `DESIGN_LANGUAGE.md` already — a real timeline primitive exists (`TimelineView.tsx:52-70`), not a table or card grid pretending to be one. This is mostly a re-skin, not a rebuild. |
| **Pain points** | Every event dot is the same neutral `bg-border` gray (`TimelineView.tsx:56`) regardless of event type — a routine `record_candidate_created` and a `founder_input_requested` escalation (the single most important event type in the whole system, per the Milestone 12.5/DispatchResult work) look visually identical. |
| **Cognitive load** | Low — this is a genuinely calm, scannable page as-is. The main risk on a long-running engagement is an undifferentiated wall of near-identical rows once event count grows past a screen height, with no filtering. |
| **Information hierarchy** | Flat — every event has equal visual weight. The escalation event that actually explains *why* a run stopped is not distinguished from routine progress events, even though it's the one a founder most needs to find quickly on a halted run. |
| **Decision support** | Currently low, but this is the natural home for "why did this stop, and what do I do next" — the escalation reason message is already present in the data (`event.message`), just not visually surfaced as different from routine narration. |
| **AI presentation** | N/A directly — this page shows Planner/system events, not agent reasoning content. No violation here, but an opportunity: linking an event to the region/record it produced would connect this page to the Graph page. |
| **Accessibility** | The rail's connecting line and dots are `aria-hidden` (correct), but event type/severity is conveyed by text alone right now, which is actually the *accessible* baseline — the risk is only in how color gets added later (must not become the only signal). |
| **Mobile responsiveness** | Already close to mobile-friendly by virtue of being single-column and text-first. Lowest-risk page in the redesign. |
| **Priority** | Medium |
| **Implementation effort** | Small |

## Planner (`/planner`)

| | |
|---|---|
| **Purpose** | "What's the planner doing, and let me start or re-trigger the analysis." — the one page with a real write action (`POST /run`). |
| **Current layout** | Status card (engagement status, planner state, stale regions, the Run button) → a conditional Run Result card that appears after a run completes. |
| **Strengths** | The disabled-during-mutation Run button with a "Running…" label and an explanatory helper line about synchronous execution is honest and appropriately cautious UX for a genuinely slow, expensive action — keep that honesty in the redesign (don't hide how long this takes). |
| **Pain points** | `PlannerView.tsx:105-108` renders **every** `dispatched_regions` entry with `status="success"`, unconditionally — this is now factually wrong against the backend's current behavior (this same session's `DispatchResult` work): a halted run can return `dispatched_regions` where the *last* entry is the one that actually failed and triggered escalation, but the UI paints it green like everything else. This is a correctness bug that reads as a design bug, and it's the most urgent single fix in this entire audit. |
| **Cognitive load** | Low in the resting state; the post-run result card is reasonably scannable. |
| **Information hierarchy** | The Run button — the page's entire reason for existing — sits at the bottom of the status card, below three read-only detail rows, rather than being the obvious primary action at the top. |
| **Decision support** | Good bones (this is literally the "take an action" page) undermined by the dispatched-regions bug above — right now this page can *tell a founder their run succeeded when it didn't*, which is the worst possible failure mode for a trust-focused product. |
| **AI presentation** | `red_team_verdict` is shown as a plain string with no visual distinction from a routine label (`PlannerView.tsx:110-115`) despite being the single highest-stakes piece of content on a successful run — Red Team's entire purpose is catching contradictions before a founder sees them, and its verdict deserves the same visual weight as a KPI. |
| **Accessibility** | The Run button's only state feedback is text content change ("Run" → "Running…") plus `disabled` — fine functionally, but no `aria-live` region announces the run's eventual success/failure to a screen reader user who isn't watching the button. |
| **Mobile responsiveness** | Unremarkable — single card, single column, no specific mobile issues beyond the app-wide lack of any mobile-specific treatment. |
| **Priority** | High (the correctness bug alone forces this) |
| **Implementation effort** | Medium |

## Report (`/report`)

| | |
|---|---|
| **Purpose** | "Show me the finished, presentable output." The page a founder would actually screenshot or forward to an investor. |
| **Current layout** | A "Download PDF" link above a full raw-Markdown `<pre>` block. |
| **Strengths** | The PDF-as-plain-link (never fetched or rendered client-side) is the right architectural call — don't touch it, a real PDF download is a legitimate escape hatch and should stay exactly as simple as it is. |
| **Pain points** | The entire page is one `<pre>` tag. Headings, lists, emphasis, and section breaks in the underlying Markdown are all rendered as identical monospace plain text — none of the typographic hierarchy the report itself contains survives to the screen. This is functionally a `.md` file opened in Notepad, on the page meant to be this product's flagship deliverable. |
| **Cognitive load** | High for a document that's likely hundreds of lines — no way to jump to a section, no visual separation between an executive summary and supporting detail, no way to tell where you are in a long scroll. |
| **Information hierarchy** | None survives — a report's own author (`reporting/markdown_renderer.py`) already produced real structure (headings, sections); the frontend discards all of it by rendering as preformatted text. |
| **Decision support** | This is the weakest page in the product relative to its stated purpose. The report is the actual executive artifact — the thing meant to answer "do I understand my company's GTM position in 30 seconds" — and today it fails that test purely on presentation, independent of the underlying content's quality. |
| **AI presentation** | Same violation as Dashboard's `ReportSection`, at higher stakes: zero visual distinction between facts, reasoning, and recommendation content that the Markdown itself likely already sections (assuming the renderer's output follows the facts/reasoning/recommendation shape used everywhere else in the architecture). |
| **Accessibility** | A giant `<pre>` block is one of the worst possible structures for assistive technology — no heading landmarks to navigate by, no semantic list/paragraph structure, everything read as one undifferentiated block. |
| **Mobile responsiveness** | Monospace preformatted text at 12px inside a bordered box is actively hard to read on a narrow viewport — no reflow, and horizontal scroll is likely for any wide content (tables, if the report has them). |
| **Priority** | High |
| **Implementation effort** | Large (needs real Markdown rendering, not just re-skinning existing markup) |

---

## Cross-page analysis

**Repeated UI patterns (candidates for shared components).**
- The "label column + value" detail row (`w-32 shrink-0 text-muted-foreground` + value) appears independently in `DashboardView.tsx`, `PlannerStatusSection.tsx`, `PlannerView.tsx`, and `RegionCard.tsx` — four separate implementations of what should be one `DetailRow` component.
- Raw event-list rendering exists twice with different markup: `TimelineView.tsx`'s rail-and-dot pattern and `RecentEventsSection.tsx`'s border-bottom list — same data shape (`Event`), two different presentations, neither reused by the other.
- Raw-Markdown-in-`<pre>` report rendering is duplicated verbatim between `ReportSection.tsx` (Dashboard) and `ReportView.tsx` (Report page) — one `ReportContent` component should back both.
- Raw-JSON-in-`<pre>` rendering (`JsonBlock` in `RegionCard.tsx`) is a one-off today but is exactly the shape the new AI Response Card / Recommendation Card components (`DESIGN_SYSTEM.md`) need to replace everywhere agent output appears.
- Every page independently implements its own "no engagement selected" empty state wired to the same `EngagementIdForm` — already consistent, no action needed, just confirming it should stay a shared pattern.

**Inconsistent spacing.** No major violations at the layout level — `PageContainer` and the shared `Card` component's `--card-spacing` token keep outer rhythm consistent across all five pages. The inconsistency is entirely at the content level: ad hoc `gap-2`/`gap-3`/`gap-4` choices between near-identical row structures across the four detail-row implementations above, which a shared `DetailRow` component would resolve as a side effect.

**Duplicate components.** `DetailRow` (see above, 4x), `EventList`/`EventRow` (2x), `ReportContent` (2x) — three clear consolidation targets before any visual redesign work, since fixing them once in a shared component avoids re-fixing the same pattern four times across pages.

**Navigation inconsistencies.** None found — `Sidebar.tsx`'s five-item nav and the `?id=` carry-through via `useEngagementId` is applied uniformly across all five pages. This is a genuine strength to preserve exactly.

**Color inconsistencies.** `StatusBadge.tsx` hardcodes raw Tailwind color utilities (`emerald-*`, `amber-*`, `blue-*`) instead of theme CSS variables — the only component in the app that bypasses the token system, which also means it can't pick up the new `--needs-input` tone from `DESIGN_SYSTEM.md` without a rewrite anyway. Separately, `awaiting_founder_input` and generic `warning`/`stale` currently map to the identical amber tone (`STATUS_TONE` in `StatusBadge.tsx:24`) — per `DESIGN_LANGUAGE.md` §4, these are different signals ("needs a decision" vs. "this is stale/retryable") and should not look identical once `--needs-input` exists.

**Typography inconsistencies.** Minimal — `PageHeader`'s H1 treatment and `CardTitle`'s treatment are applied consistently everywhere via the shared components (a real strength). The gap is coverage, not inconsistency: nothing on any page currently distinguishes Body from Body-large, and Report/Dashboard's raw-Markdown rendering has no typographic scale applied to it at all (see per-page findings).

**Opportunities for shared components.** `DetailRow`, `EventList`/`EventRow`, `ReportContent` (Phase 2 shared-component candidates, immediately actionable); the four new AI-output card types from `DESIGN_SYSTEM.md` (AI Response Card, Executive Summary Card, Decision Card, Insight Card) subsume `JsonBlock` entirely once built.

**Opportunities to simplify the overall IA.** The five-page structure itself is sound and shouldn't change — the real IA gap is upstream of all five pages: **there is no engagement-creation flow anywhere in the product.** Every page's empty state assumes a UUID already exists. This isn't a visual redesign item, but it's the single highest-leverage product gap this audit surfaced, and it should be scoped and decided on (in or out of this redesign's boundaries) before Phase 4 implementation ordering is finalized.

**Recommended implementation order**, driven by (a) severity of finding, (b) dependency between pages, (c) effort: tokens/shared-components first (blocks everything else) → **Planner** (the correctness bug is a live trust issue, not just a visual one) → **Report** and **Dashboard** together (they share the duplicated `ReportContent` fix and are both "AI presentation" failures at the highest stakes) → **Strategy Graph** (largest effort, most content-shape work — the new card types need to exist first) → **Timeline** (smallest, lowest-risk, do last as a confidence-building close-out). This ordering is reflected in `REDESIGN_ROADMAP.md`.
