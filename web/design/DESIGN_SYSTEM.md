# Design System

Concrete tokens and component contracts for `DESIGN_LANGUAGE.md`'s principles. Grounded in what the frontend already runs — Tailwind v4, shadcn (base-nova style, `@base-ui/react`), OKLCH CSS variables in `web/src/app/globals.css` — extending that token architecture rather than replacing it, so this is implementable incrementally, page by page, without a framework swap.

Anywhere this doc says "new token," it's an addition to the existing `:root` / `.dark` variable blocks in `globals.css`, following the pattern already established there.

## Typography

Font stack unchanged: `--font-sans` (already in use) for UI text, `--font-mono` for code/IDs/timestamps where monospaced alignment matters.

| Role | Size | Line height | Weight | Letter spacing | Use |
|---|---|---|---|---|---|
| H1 | 28px / 1.75rem | 1.2 | 600 (semibold) | -0.01em | Page title, one per page |
| H2 | 20px / 1.25rem | 1.3 | 600 | -0.01em | Section heading |
| H3 | 16px / 1rem | 1.4 | 600 | 0 | Card / subsection title |
| Body | 14px / 0.875rem | 1.5 | 400 | 0 | Default UI text |
| Body large | 16px / 1rem | 1.5 | 400 | 0 | Report prose, long-form reading |
| Caption | 12px / 0.75rem | 1.4 | 400 | 0 | Metadata, timestamps, helper text |
| Label | 12px / 0.75rem | 1.2 | 500 (medium) | 0.02em, uppercase | Field labels, table headers, status pill text |
| Code | 13px / 0.8125rem | 1.5 | 400 | 0 | `--font-mono`; region names, confidence values in debug contexts |

Two weights only: 400 and 600 (medium 500 reserved for Label and interactive-emphasis text like active nav items). No 700 anywhere — at this scale, size and color carry more hierarchy signal than heavier weight, and a hard weight ceiling keeps the type calm per `DESIGN_LANGUAGE.md` §1.

## Spacing scale

4 / 8 / 12 / 16 / 20 / 24 / 32 / 40 / 48 / 64 / 80 / 96 (px), exposed as Tailwind's default `1`–`24` spacing steps (Tailwind v4's default scale already matches this 4px base unit — no custom scale needed, just discipline about which steps are used where):

| Step | Use |
|---|---|
| 4 | Icon-to-label gap, tightest inline spacing |
| 8 | Inline element gaps, badge padding |
| 12 | Compact card internal padding, form field gaps |
| 16 | Standard card padding, default gap between related elements |
| 20 | Comfortable card padding |
| 24 | Gap between cards in a grid, section internal padding |
| 32 | Gap between major sections within a page |
| 40 / 48 | Page-level top padding, gap above a page's first section |
| 64 / 80 / 96 | Empty-state vertical centering, marketing-adjacent surfaces (report cover) only |

## Border radius

New tokens alongside the existing `--radius` scale (`globals.css` already derives `sm`/`md`/`lg`/`xl`/`2xl`/`3xl`/`4xl` from one `--radius` base — this doc just prescribes which to use where, rather than adding more steps):

| Token | Value (existing `--radius: 0.625rem` base) | Use |
|---|---|---|
| xs | `--radius-sm` (0.375rem) | Badges, pills, small buttons |
| sm | `--radius-md` (0.5rem) | Inputs, default buttons |
| md | `--radius-lg` (0.625rem) | Cards |
| lg | `--radius-xl` (0.875rem) | Modals, drawers, popovers |
| xl | `--radius-2xl` (1.125rem) | Large surface containers only (report cover, empty-state illustration frame) |

## Shadows

Not currently defined in `globals.css` — new tokens. Kept deliberately subtle (`DESIGN_LANGUAGE.md` §1, §7: elevation signals interactivity, not decoration) and near-absent in dark mode (replaced by a lighter border instead, since shadows read poorly on dark surfaces):

```css
--shadow-sm: 0 1px 2px 0 oklch(0 0 0 / 0.04);
--shadow-md: 0 2px 8px -2px oklch(0 0 0 / 0.08), 0 1px 2px -1px oklch(0 0 0 / 0.04);
--shadow-lg: 0 8px 24px -4px oklch(0 0 0 / 0.10), 0 2px 6px -2px oklch(0 0 0 / 0.05);
--shadow-overlay: 0 16px 48px -8px oklch(0 0 0 / 0.18);
```

| Token | Use |
|---|---|
| sm | Resting card *only if* it needs to lift off a busy background (rare — most cards use a border instead) |
| md | Hovered interactive card, dropdown menu |
| lg | Popover, non-modal floating panel |
| overlay | Modal/dialog, sheet |

Dark mode: `sm`/`md` unused (borders only); `lg`/`overlay` keep a reduced-opacity version of the same values so floating surfaces still separate from dark backgrounds.

## Color tokens

Existing neutral scale (`--background`, `--foreground`, `--card`, `--popover`, `--secondary`, `--muted`, `--accent`, `--border`, `--input`, `--ring`) stays as-is — it's already a clean OKLCH neutral ramp. What's missing, and net-new here:

| Token | Light (OKLCH) | Dark (OKLCH) | Use |
|---|---|---|---|
| `--primary` (redefine) | `oklch(0.42 0.16 264)` | `oklch(0.72 0.14 264)` | The one accent hue (§4): primary buttons, active nav, links, focus ring emphasis |
| `--primary-foreground` | `oklch(0.98 0 0)` | `oklch(0.15 0 0)` | Text/icon on primary |
| `--success` | `oklch(0.60 0.14 155)` | `oklch(0.72 0.15 155)` | Promoted / SUCCESS status, positive deltas |
| `--success-foreground` | `oklch(0.98 0 0)` | `oklch(0.15 0 0)` | Text on success fill |
| `--warning` | `oklch(0.77 0.15 80)` | `oklch(0.80 0.14 80)` | Stale regions, retryable/non-blocking issues |
| `--warning-foreground` | `oklch(0.20 0.05 80)` | `oklch(0.15 0 0)` | Text on warning fill |
| `--danger` (alias existing `--destructive`) | *(unchanged)* | *(unchanged)* | Errors, BLOCKING Red Team issues, FAILED status |
| `--needs-input` | `oklch(0.62 0.10 210)` | `oklch(0.74 0.10 210)` | Low-confidence / AWAITING_FOUNDER_INPUT — deliberately distinct from danger and warning (`DESIGN_LANGUAGE.md` §4): this is "the system needs a decision," not "something is broken" |
| `--needs-input-foreground` | `oklch(0.98 0 0)` | `oklch(0.15 0 0)` | Text on needs-input fill |
| `--disabled` (alias `--muted`) | *(unchanged)* | *(unchanged)* | Disabled control fill |
| `--disabled-foreground` (alias `--muted-foreground`) | *(unchanged)* | *(unchanged)* | Disabled control text |
| `--selection` | `oklch(0.42 0.16 264 / 0.12)` | `oklch(0.72 0.14 264 / 0.16)` | Selected row/item background |

Mapping to the vocabulary in the prompt: **Primary** = `--primary`; **Secondary** = existing `--secondary`; **Surface** = existing `--card`/`--popover`; **Background** = existing `--background`; **Muted** = existing `--muted`; **Success/Warning/Danger** = above; **Border** = existing `--border`; **Text** = existing `--foreground`/`--muted-foreground`; **Disabled/Interactive/Hover/Active/Selection** = existing hover/active utility conventions (Tailwind state variants on the tokens above) plus the new `--selection` token.

## Component library

Status column reflects what's already in `web/src/components/`.

| Component | Status | Spec notes |
|---|---|---|
| Button | Exists (`ui/button.tsx`) | Keep; add a `subtle` variant (text + hover background, no border) for low-emphasis actions — currently only default/outline/ghost/destructive |
| Input | Exists (`ui/input.tsx`) | Keep as-is |
| Dropdown | New | base-ui `Menu` primitive, styled to match Popover shadow/radius tokens above |
| Table | New | Sticky header, row hover = `--muted`, row height 40px compact / 56px comfortable (§6), sort affordance in header cell, no default checkbox column |
| Card | Exists (`ui/card.tsx`) | Keep; codify padding as `md` (16px) default / `lg` (20px) for primary content cards — currently inconsistent across pages per the audit |
| Dialog | New | base-ui `Dialog`, `shadow-overlay`, `radius-lg` |
| Toast | New | Bottom-right stack, `shadow-lg`, auto-dismiss 4s, status-colored left border (success/warning/danger) |
| Tooltip | New | 4px offset, `shadow-sm`, 150ms delay-in / 0ms delay-out |
| Tabs | New | Underline style (not pill/boxed) — matches the "type does the organizing" principle, §1 |
| Timeline | New | Vertical rail + node component — the actual `/timeline` page needs a purpose-built version of this, not a generic library one, since nodes map to `EventType` |
| Status Pill | Exists (`common/StatusBadge.tsx`) | Extend to cover the new `--needs-input` token — currently only maps to existing badge variants |
| Progress Bar | New | Determinate by default (§5); indeterminate variant only for genuinely-unknown-duration waits |
| Charts | New | Confidence-over-region and timeline visualizations; flat fills from `--chart-1..5` (already defined), no gradients per §7 (Step 7 constraint: avoid heavy gradients) |
| KPI | New | Big number (H1 scale) + label (Caption) + optional trend, per §2's "so what" layer |
| AI Response Card | New | The facts / reasoning / recommendation split (§10) as three visually distinct sub-sections within one card, not three separate cards |
| Executive Summary Card | New | Top-of-dashboard synthesis — the single "so what" element §2 requires above the rest of the page |
| Decision Card | New | Founder Decision agent's output — decision, why, expected upside/downside, revisit-if, rendered as a scannable structured card, not prose paragraphs |
| Insight Card | New | Single-finding card (a Red Team issue, a stale-region flag) — severity-colored left border using the status tokens above |
| Recommendation Card | New | Shared shape for any agent's `recommendation` field — used inside the AI Response Card and standalone (e.g., report page) |

## What this doc deliberately does not do

No component visual mockups, no Figma-equivalent asset library, and no attempt to spec every prop of every base-ui primitive — those get decided at implementation time against these tokens, not prescribed here. This doc is the contract implementation is checked against, not a replacement for building it.
