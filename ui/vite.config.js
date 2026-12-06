import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run dev` serves on :5173 and forwards API calls to the API on :8000.
// `npm run build` writes to src/static/ui, which the API serves at http://127.0.0.1:8000/ui/
const api = "http://127.0.0.1:8000";
export default defineConfig({
  plugins: [react()],
  base: "/ui/",
  build: { outDir: "../src/static/ui", emptyOutDir: true },
  server: { proxy: { "/tickets": api, "/queue": api, "/corrections": api, "/health": api, "/admin": api } },
});
