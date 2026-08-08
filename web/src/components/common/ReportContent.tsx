import ReactMarkdown, { type Components } from "react-markdown";
import remarkBreaks from "remark-breaks";

/**
 * Real Markdown rendering, replacing the raw `<pre>{markdown}</pre>` that
 * both ReportView and Dashboard's ReportSection used independently
 * (PAGE_AUDIT.md: the most severe instance of losing the report's own
 * structure — headings, lists, emphasis all collapsed to identical
 * monospace text). Element styling here follows DESIGN_SYSTEM.md's
 * typography scale exactly rather than a generic `prose` class, so report
 * headings match the rest of the app's H1/H2/H3 treatment.
 *
 * remark-breaks: markdown_renderer.py emits one labeled fact per line
 * separated by single newlines (e.g. "**Decision:** ...\n**Expected
 * Upside:** ..."), which is a soft line break under plain CommonMark —
 * rendered as a space, collapsing every field in a section onto one run-on
 * line. remark-breaks treats single newlines as real breaks instead,
 * matching how this content actually reads (and how the old
 * `white-space: pre-wrap` raw text happened to preserve it).
 *
 * Only `children` (and `href` for links) are pulled off each element's
 * props — react-markdown also passes a `node` (the underlying mdast node),
 * which isn't needed here and is deliberately not spread onto the DOM.
 *
 * Rendering is presentation only — the Markdown string itself is an
 * unmodified passthrough of what the deterministic backend renderer
 * produced (ADR-026); nothing here reinterprets content.
 *
 * Security (Phase 5e review): `markdown` ultimately originates from LLM
 * output. No `rehype-raw` plugin is used, so raw HTML embedded in the
 * Markdown source is never rendered as HTML (react-markdown escapes it to
 * text) — this is a deliberate XSS boundary. Do not add `rehype-raw` here
 * without re-establishing a sanitization step (e.g. `rehype-sanitize`)
 * first. Link `href`s also go through react-markdown's default URL
 * transform, which strips dangerous schemes (e.g. `javascript:`) — no
 * custom `urlTransform` is passed, so that default stays in effect.
 */
const components: Components = {
  h1: ({ children }) => (
    <h1 className="mt-8 mb-3 text-[1.75rem] leading-[1.2] font-semibold tracking-tight first:mt-0">
      {children}
    </h1>
  ),
  h2: ({ children }) => (
    <h2 className="mt-6 mb-2 text-xl leading-[1.3] font-semibold tracking-tight">{children}</h2>
  ),
  h3: ({ children }) => (
    <h3 className="mt-5 mb-2 text-base leading-[1.4] font-semibold">{children}</h3>
  ),
  p: ({ children }) => <p className="mb-3 text-sm leading-relaxed text-foreground">{children}</p>,
  ul: ({ children }) => <ul className="mb-3 ml-5 list-disc space-y-1 text-sm">{children}</ul>,
  ol: ({ children }) => <ol className="mb-3 ml-5 list-decimal space-y-1 text-sm">{children}</ol>,
  li: ({ children }) => <li className="leading-relaxed">{children}</li>,
  strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
  hr: () => <hr className="my-6 border-border" />,
  a: ({ children, href }) => (
    <a
      href={href}
      rel="noopener noreferrer"
      className="text-primary underline underline-offset-2"
    >
      {children}
    </a>
  ),
  code: ({ children }) => (
    <code className="rounded bg-muted px-1 py-0.5 font-mono text-xs">{children}</code>
  ),
  blockquote: ({ children }) => (
    <blockquote className="my-3 border-l-2 border-border pl-3 text-sm text-muted-foreground">
      {children}
    </blockquote>
  ),
  // No table/th/td overrides: the backend renderer never emits GFM table
  // syntax, and plain react-markdown doesn't parse it without the
  // remark-gfm plugin — adding a dependency for a feature that doesn't
  // exist yet isn't worth it (revisit if the backend renderer ever does).
};

export function ReportContent({ markdown }: { markdown: string }) {
  return (
    <div className="max-w-none">
      <ReactMarkdown components={components} remarkPlugins={[remarkBreaks]}>
        {markdown}
      </ReactMarkdown>
    </div>
  );
}
