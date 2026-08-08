"use client";

import { useEffect } from "react";

import { reportError } from "@/lib/errorReporting";

/**
 * Catches errors in `layout.tsx` itself (rare — the providers/shell
 * failing, not a page). Next.js requires this to render its own
 * `<html>`/`<body>` since the root layout that would normally provide them
 * is what may have failed — deliberately dependency-light (no design
 * system components, no framer-motion) so this fallback can't itself fail
 * for the same reason the thing it's catching did.
 */
export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    reportError(error, { route: "root-layout", digest: error.digest });
  }, [error]);

  return (
    <html lang="en">
      <body
        style={{
          display: "flex",
          minHeight: "100vh",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          gap: "0.75rem",
          fontFamily: "system-ui, sans-serif",
          padding: "1.5rem",
          textAlign: "center",
        }}
      >
        <p style={{ fontSize: "1rem", fontWeight: 600 }}>Something went wrong</p>
        <p style={{ fontSize: "0.875rem", color: "#666", maxWidth: "24rem" }}>
          The application failed to load. Please try again.
        </p>
        <button
          onClick={reset}
          style={{
            marginTop: "0.5rem",
            padding: "0.5rem 1rem",
            borderRadius: "0.5rem",
            border: "1px solid #ccc",
            background: "white",
            cursor: "pointer",
            fontSize: "0.875rem",
          }}
        >
          Retry
        </button>
      </body>
    </html>
  );
}
