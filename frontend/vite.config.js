import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// PixelTruth frontend Vite config.
// - Binds to 0.0.0.0 so the dev server is reachable from Replit's webview
//   (and any container/sandbox proxy) instead of only localhost.
// - Proxies /api/* to the FastAPI backend during local dev so the frontend
//   can call relative paths without hardcoding a host/port.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: false,
    proxy: {
      // Forwarded as-is (no path rewrite) since the FastAPI backend also
      // serves its routes under the "/api" prefix. This keeps dev and
      // production (single-server, backend serves the built frontend)
      // behavior identical.
      "/api": {
        target: process.env.BACKEND_URL || "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },
  preview: {
    host: "0.0.0.0",
    port: 5173,
  },
});
