function humanizeKey(key: string): string {
  return key.replaceAll("_", " ");
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/**
 * A generic-but-readable renderer for the arbitrary `facts`/`recommendation`
 * objects each agent produces (`Record<string, unknown>`, sometimes nested —
 * e.g. ICP Scoring's scored segments with a breakdown per dimension).
 * Replaces `JSON.stringify(data, null, 2)` in a `<pre>` block
 * (PAGE_AUDIT.md's most severe "AI presentation" finding) with real labeled
 * structure, without needing a bespoke layout per agent type.
 */
function StructuredValue({ value }: { value: unknown }) {
  if (value === null || value === undefined || value === "") {
    return <span className="text-muted-foreground">—</span>;
  }

  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return <span>{String(value)}</span>;
  }

  if (Array.isArray(value)) {
    if (value.length === 0) {
      return <span className="text-muted-foreground">None</span>;
    }
    const isPrimitiveList = value.every((item) => !isPlainObject(item) && !Array.isArray(item));
    if (isPrimitiveList) {
      return (
        <ul className="list-disc space-y-0.5 pl-4">
          {value.map((item, index) => (
            <li key={index}>
              <StructuredValue value={item} />
            </li>
          ))}
        </ul>
      );
    }
    return (
      <div className="flex flex-col gap-2">
        {value.map((item, index) => (
          <div key={index} className="rounded-md border p-2">
            <StructuredValue value={item} />
          </div>
        ))}
      </div>
    );
  }

  if (isPlainObject(value)) {
    const entries = Object.entries(value);
    if (entries.length === 0) {
      return <span className="text-muted-foreground">None</span>;
    }
    // Label always above value, never side-by-side: this renders inside
    // RegionCards in a 1-3 column grid, so the *viewport* can be wide even
    // when the actual container is narrow — a `sm:` breakpoint (keyed to
    // viewport width) forced a row layout into a much narrower card and
    // collapsed deeply nested content (e.g. ICP Scoring's scored_segments)
    // into unreadable, near-blank space. Stacking is robust regardless of
    // container width or nesting depth.
    return (
      <dl className="flex flex-col gap-1.5">
        {entries.map(([key, entryValue]) => (
          <div key={key} className="flex flex-col gap-0.5">
            <dt className="text-xs font-medium text-muted-foreground capitalize">
              {humanizeKey(key)}
            </dt>
            <dd className="text-sm">
              <StructuredValue value={entryValue} />
            </dd>
          </div>
        ))}
      </dl>
    );
  }

  return <span>{String(value)}</span>;
}

export function StructuredDataView({ data }: { data: Record<string, unknown> }) {
  if (Object.keys(data).length === 0) {
    return <p className="text-sm text-muted-foreground">None</p>;
  }
  return <StructuredValue value={data} />;
}
