// @lovable.dev/vite-tanstack-config already includes the following — do NOT add them manually
// or the app will break with duplicate plugins:
//   - TanStack devtools (dev-only, first), tanstackStart, viteReact, tailwindcss, tsConfigPaths,
//     nitro (build-only using cloudflare as a default target), VITE_* env injection, @ path alias,
//     React/TanStack dedupe, error logger plugins, and sandbox detection (port/host/strictPort).
// Never set ssr.external or resolve.external: the Worker has no runtime module resolution, so
// the build fails. Never add compression (compressPublicAssets, vite-plugin-compression):
// hosting already compresses at the edge.
// You can pass additional config via defineConfig({ vite: { ... }, etc... }) if needed.
import { defineConfig } from "@lovable.dev/vite-tanstack-config";

// Production on Vercel: the browser only ever talks to the Vercel domain. Every /api/* request is rewritten at
// Vercel's edge to the Render backend (API_URL = https://<your-service>.onrender.com, set in Vercel's
// Environment Variables). Same origin => the httpOnly session cookie works in every browser, no cross-site cookies.
const apiUrl = (process.env["API_URL"] ?? "").trim().replace(/\/+$/, "");
if (process.env["VERCEL"] && !apiUrl) {
  console.warn("\n[skillcv] WARNING: API_URL is not set, so /api/* will NOT be forwarded to the backend. Set API_URL in Vercel > Settings > Environment Variables and redeploy.\n");
}

export default defineConfig({
  // The Python API (backend/) is reached through the same origin so the httpOnly session
  // cookie "just works". In production, route /api/* to the API at your reverse proxy.
  vite: {
    server: { proxy: { "/api": { target: process.env["API_URL"] ?? "http://127.0.0.1:8000", changeOrigin: false } } },
  },
  // Only affects the Vercel build; local dev uses the Vite proxy above.
  nitro: process.env["VERCEL"] && apiUrl ? { routeRules: { "/api/**": { proxy: `${apiUrl}/api/**` } } } : undefined,
  tanstackStart: {
    // Redirect TanStack Start's bundled server entry to src/server.ts (our SSR error wrapper).
    // nitro/vite builds from this
    server: { entry: "server" },
  },
});
