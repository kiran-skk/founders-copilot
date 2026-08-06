import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Standalone output for Docker (Milestone 12.7) — a self-contained server
  // bundle that doesn't need the full node_modules copied into the runtime
  // image. Vercel manages its own output tracing and this conflicts with it
  // (build fails looking for .next/next-server.js.nft.json), so it's skipped
  // when building on Vercel — `VERCEL` is set automatically in that
  // environment, unset everywhere else including Docker.
  ...(process.env.VERCEL ? {} : { output: "standalone" as const }),
};

export default nextConfig;
