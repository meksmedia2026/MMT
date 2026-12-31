import preact from "@preact/preset-vite";
import { defineConfig } from "vite";

// One isolated entry per frontend. Add a new dashboard by adding its index.tsx here.
export default defineConfig({
  base: "/static/dist/",
  publicDir: false,
  plugins: [preact()],
  build: {
    outDir: "static/dist",
    emptyOutDir: true,
    manifest: true,
    target: "es2022",
    assetsInlineLimit: 0,
    rollupOptions: {
      input: ["frontend-src/site/main.ts", "frontend-src/dashboards/admin/index.tsx"],
    },
  },
});
