import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the app calls /api/... and Vite forwards it to the FastAPI server,
// so the browser sees one origin and there are no CORS problems.
export default defineConfig({
  plugins: [react()],
  server: {
    // Codespaces serves the app on a *.app.github.dev address; allow it in development.
    allowedHosts: [".app.github.dev", "localhost"],
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
