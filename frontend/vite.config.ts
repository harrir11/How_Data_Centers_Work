import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Django serves the pages. Vite serves the scripts and styles while developing,
// and builds them into dist/static/, to be served under /static/.
export default defineConfig({
  plugins: [react()],
  base: "/static/", // matches STATIC_URL in Django
  server: {
    port: 5173,
    strictPort: true,
    origin: `http://localhost:${process.env.DEV_ASSET_PORT ?? 5173}`,
  },
  build: {
    outDir: "dist/static",
    manifest: "manifest.json",
    rollupOptions: {
      input: ["src/main.tsx", "src/sass/styles.scss"],
      // Names without hashes, so Django's copy of the manifest stays correct.
      output: {
        entryFileNames: "assets/[name].js",
        chunkFileNames: "assets/[name].js",
        assetFileNames: "assets/[name][extname]",
      },
    },
  },
});
