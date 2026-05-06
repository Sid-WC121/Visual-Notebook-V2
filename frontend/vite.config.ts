import react from "@vitejs/plugin-react";
import path from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  resolve: {
    // Mirror the `@/*` alias from `tsconfig.json` so Vite can also
    // resolve them at build time. (TS only sees them at type-check.)
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    port: 5173,
    // Forward `/api/*` to the FastAPI backend so cookies and CORS Just Work.
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
