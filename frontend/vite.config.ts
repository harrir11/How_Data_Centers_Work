import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Django serves the pages. Vite serves the scripts and styles while developing,
// and builds them into dist/ for Django to serve as static files.
export default defineConfig({
  plugins: [react()],
  base: "/static/", // matches STATIC_URL in Django
  server: {
    port: 5173,
    strictPort: true,
    origin: "http://localhost:5173",
  },
  build: {
    manifest: "manifest.json",
    rollupOptions: {
      input: ["src/main.tsx", "src/sass/styles.scss"],
    },
  },
});
