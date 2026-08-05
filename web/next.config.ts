import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Standalone output for Docker (Milestone 12.7) — a self-contained server
  // bundle that doesn't need the full node_modules copied into the runtime
  // image.
  output: "standalone",
};

export default nextConfig;
