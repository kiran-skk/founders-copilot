# Design Language

Founder's Copilot is an Executive Decision Intelligence surface, not a chatbot and not a generic analytics dashboard. Every screen exists to answer one question fast: *what is the state of my company's go-to-market reasoning, and what does it recommend I do next?* This document is the reusable set of principles behind that goal — synthesized from the visual language of a range of best-in-class productivity, developer-tool, and AI-research products, described generically here rather than attributed, since the goal is the underlying pattern, not any one product's specific look.

`DESIGN_SYSTEM.md` turns these principles into concrete tokens and components. This document explains *why* those choices exist.

## 1. Visual hierarchy

- **Typography does the organizing, not boxes and borders.** A page's structure should be legible with all background color and borders stripped away, from type size, weight, and spacing alone. Borders and surfaces reinforce hierarchy; they don't create it.
- **One dominant weight contrast, not a ladder of five.** Premium tools tend to use two weights (regular, medium/semibold) and lean on size and color for the rest of the range, rather than jumping between light/regular/medium/semibold/bold across a page. Restraint here is what reads as "designed" rather than "default browser styles."
- **Size steps are large enough to be unambiguous, close enough to stay calm.** A ratio around 1.25-1.333 between adjacent heading steps is legible without producing the ransom-note effect of oversized display type.
- **Every section has exactly one visual anchor.** A page is a stack of sections, each with one clear heading, one clear primary metric or action, and supporting content that is visibly secondary (smaller, muted color, or both).

## 2. Information density

- **Dense but never cramped.** Executive tools show a lot of information per screen (that's the point — "know the state of the company in 30 seconds") but achieve it through tight, consistent spacing and small, confident type rather than by cramming default-sized components together. Density is a spacing decision, not a font-size decision.
- **Progressive disclosure over pagination.** Summary first, detail on demand (expand, drawer, or drill-in navigation) rather than routing to a new page for every layer of depth. The user should rarely feel "lost" one click deep.
- **Every dashboard has a "so what" layer above the raw data.** Numbers and tables are necessary but not sufficient — the best executive tools put a one-line synthesized takeaway *above* the chart or table that produced it, not below or absent.

## 3. Navigation

- **Persistent structural navigation (sidebar), not a fresh mental model per page.** A fixed, narrow sidebar for top-level sections keeps the user oriented; the content area is where density lives.
- **Command palette as the power-user shortcut, not the primary path.** A `Cmd+K`-style search/action palette is now table stakes for tools aimed at fast-moving operators, but it augments click navigation rather than replacing it — first-time and infrequent users still need discoverable sidebar items.
- **Shallow depth.** Two clicks from anywhere to anywhere relevant. Nesting is a smell, not a feature.
- **The current location is never ambiguous.** Active nav state, breadcrumb, or page title — always at least one unambiguous "you are here" signal on screen.

## 4. Color

- **Near-neutral base, color as signal.** Backgrounds and surfaces live in a tight, low-saturation gray/near-black range; hue is reserved almost entirely for status (success/warning/danger), the single brand accent, and data visualization. A page that is 90% neutral and 10% intentional color reads as more trustworthy than one that is 40% color.
- **Exactly one accent hue used sparingly** — primary actions, active/selected states, links, brand touches. Everything else is neutral.
- **Status color is a strict, small vocabulary**: success, warning, danger, and (for this product specifically) a distinct "needs decision / low confidence" tone that is neither error nor warning — a confidence gap is not the same signal as a failure, and conflating them would mislead a founder reading the screen fast.
- **Dark mode is a first-class palette, not an inverted filter.** Surfaces in dark mode get their own step values (not `background * -1`), and shadows are replaced or reduced since they read poorly on dark backgrounds — border/elevation contrast does the separation work instead.

## 5. Progress, confidence, and "AI thinking"

- **Determinate over indeterminate whenever the system knows more than "loading."** A named-stage progress indicator ("Researching market → Scoring ICP → Reviewing for contradictions") is dramatically more trustworthy than a spinner, because it demonstrates the system understands its own process.
- **Confidence is a first-class visual primitive, not a buried number.** Because this product's core value is *reasoning* under uncertainty, confidence needs the same visual weight as a KPI: a small inline meter or labeled band (e.g., High / Moderate / Needs Input), not a plain percentage in a table cell.
- **Streaming/generation states show structure appearing, not text typing character-by-character as the primary metaphor.** For a reasoning product, revealing section-by-section (facts, then reasoning, then recommendation) communicates the shape of the answer faster than a raw token stream and is calmer to watch.
- **Every wait state explains what's happening and roughly how long it takes.** A blank spinner longer than ~2 seconds is a trust failure in this category, since the user is explicitly waiting on a claimed reasoning process, not a network call.

## 6. Tables

- **Tables are for comparison, not just storage.** Sortable columns, obvious hover rows, and a sticky header when the table is the primary content — but only reach for a table when the data is genuinely tabular (comparable rows/columns); a list of narrative agent outputs is not a table.
- **Row density defaults to compact for operational data, comfortable for anything a user reads prose-length content in.** One row height does not fit every table in the product.
- **Selection and bulk action affordances (checkboxes, row menus) only appear when there's something to do with a selection** — an empty affordance is visual noise.

## 7. Cards

- **A card is a single idea, not a container of convenience.** If a card needs an internal divider to separate two unrelated things, it should be two cards.
- **Consistent internal rhythm**: a fixed padding scale, a title treatment used identically everywhere, and a consistent pattern for "primary value + supporting metadata" (e.g., big number top-left, trend/context bottom-left or top-right).
- **Elevation is used to indicate interactivity or layering, not decoration.** A flat card with a 1px border is the resting state; shadow/elevation is reserved for things that float above content (menus, modals, hovering an actionable card) — not applied by default to every card on a page.

## 8. Empty states

- **Never a blank page.** Every empty state explains what will appear here, why it's empty right now, and offers the one action that fills it (or explains what triggers it to fill, if the action isn't the user's to take — e.g., "waiting on the next agent run").
- **Empty states match the tone of the product.** For an executive tool, that's calm and informative, not playful illustration-heavy filler.

## 9. Motion

- **Motion communicates state change, not decoration.** Fades and subtle position shifts (150-250ms, standard easing) on mount/update; nothing bounces, nothing loops, nothing calls attention to itself gratuitously.
- **Layout shift is animated, not instant, when it's user-triggered** (expanding a card, opening a drawer) — instant when it's data arriving unprompted (don't animate a background refresh into view; it reads as unstable).
- **Motion is the first thing turned off for reduced-motion preferences**, with zero loss of information — motion is polish here, never the only carrier of meaning.

## 10. AI interaction presentation

- **Facts, reasoning, and recommendation are visually distinct**, matching this product's actual architecture (`AgentOutput`'s facts/reasoning/recommendation split) — a founder should be able to tell at a glance which part of an agent's output is observed, which is inferred, and which is the actual ask.
- **Every claim traces to its source.** Confidence scores, provenance (which upstream agent/version fed this), and "why" are always reachable from the claim itself, not buried in a separate debug view only engineers use.
- **Disagreement is shown, not resolved silently.** When Red Team flags a contradiction, or two agents' recommendations are in tension, the UI shows both sides and the resolution path — hiding it would undermine the exact trust the product exists to build.
- **Follow-up is always a specific action, not a generic "ask anything" box.** Because this product's reasoning is structured (agents, regions, a planner state machine), the right next actions are always knowable in context — "rerun Pricing," "provide missing input," "view Red Team's evidence" — not a freeform chat prompt bolted onto a dashboard.
