import type { NextConfig } from "next";
import bundleAnalyzer from "@next/bundle-analyzer";

// Phase 5e: a missing API base URL in a real Vercel production build fails
// silently today — `lib/api.ts` just falls back to `http://localhost:8000`,
// which only surfaces as a confusing runtime network error after deploy.
// Fail the build instead, loudly, at the one place that already knows this
// is a real production build (not a preview or local build).
if (process.env.VERCEL === "1" && process.env.VERCEL_ENV === "production" && !process.env.NEXT_PUBLIC_API_BASE_URL) {
  throw new Error(
    "NEXT_PUBLIC_API_BASE_URL is not set for this production build. " +
      "Set it in the Vercel project's environment variables — without it, " +
      "the deployed app would silently try to reach http://localhost:8000.",
  );
}

// The Railway backend origin, parsed once for the CSP `connect-src` below —
// falls back to allowing any origin (`connect-src *`) when the env var
// isn't set (local dev against a local backend), rather than guessing or
// hardcoding the production URL here.
const apiOrigin = (() => {
  try {
    return process.env.NEXT_PUBLIC_API_BASE_URL
      ? new URL(process.env.NEXT_PUBLIC_API_BASE_URL).origin
      : null;
  } catch {
    return null;
  }
})();

// 'unsafe-eval' only in dev: React's dev mode calls eval() to reconstruct
// call stacks for its debugging overlay (confirmed via a real CSP violation
// that broke `next dev` — React's own error message: "React will never use
// eval() in production mode"). Production gets the stricter policy.
const isProduction = process.env.NODE_ENV === "production";

const contentSecurityPolicy = [
  "default-src 'self'",
  // 'unsafe-inline' on both: Next.js's own hydration bootstrap and
  // framer-motion's inline `style` attribute animations both need it —
  // neither is wired for CSP nonces in this app. Real, not ideal; revisit
  // if a stricter policy becomes a requirement.
  `script-src 'self' 'unsafe-inline'${isProduction ? "" : " 'unsafe-eval'"}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "font-src 'self' data:",
  `connect-src 'self' ${apiOrigin ?? "*"}`,
  "frame-ancestors 'none'",
  "base-uri 'self'",
  "form-action 'self'",
].join("; ");

const nextConfig: NextConfig = {
  // Standalone output for Docker (Milestone 12.7) — a self-contained server
  // bundle that doesn't need the full node_modules copied into the runtime
  // image. Vercel manages its own output tracing and this conflicts with it
  // (build fails looking for .next/next-server.js.nft.json), so it's skipped
  // when building on Vercel — `VERCEL` is set automatically in that
  // environment, unset everywhere else including Docker.
  ...(process.env.VERCEL ? {} : { output: "standalone" as const }),

  // Phase 5e security headers — applied to every route.
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: contentSecurityPolicy },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
          { key: "X-Content-Type-Options", value: "nosniff" },
        ],
      },
    ];
  },
};

// Dev-only tooling, no runtime cost: `ANALYZE=true npm run build` opens an
// interactive bundle-size treemap. No-op (identity function) otherwise.
const withBundleAnalyzer = bundleAnalyzer({ enabled: process.env.ANALYZE === "true" });

export default withBundleAnalyzer(nextConfig);
