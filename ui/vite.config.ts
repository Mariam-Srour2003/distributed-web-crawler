import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In development the API is reached through the same /api prefix that
// nginx uses in the container, so the code never names a host.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
