import type { NextConfig } from "next";

const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  /** Emit .next/standalone, the self-contained server the Dockerfile runs. */
  output: "standalone",

  /**
   * The floating dev badge sits in the bottom-left corner, directly on top of
   * this app's sidebar controls. Dev-only UI, so turning it off costs nothing.
   */
  devIndicators: false,

  /**
   * Tailwind v4 runs as a Turbopack loader, not a PostCSS plugin, so there is
   * no postcss.config / tailwind.config file in this project -- this block is
   * the entire wiring. Remove it and every utility class silently stops
   * existing: the page still renders, just with no styles at all.
   */
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },

  /**
   * Send /api/* to FastAPI.
   *
   * This is why lib/api.ts can use relative paths: as far as the browser is
   * concerned every request goes to localhost:3000, so there is no cross-origin
   * request and no CORS preflight to satisfy. Deploying means repointing
   * API_URL, not rebuilding the client with a different base URL.
   *
   * 127.0.0.1 rather than localhost on purpose: on Windows, localhost often
   * resolves to ::1 first, uvicorn binds IPv4 by default, and the proxy then
   * fails with ECONNREFUSED while curl works fine.
   */
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }];
  },
};

export default nextConfig;
