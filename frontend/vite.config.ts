import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import path from "node:path";
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), "VITE_");
  const target = env.VITE_DJANGO_URL || "http://127.0.0.1:8000";
  const proxy = Object.fromEntries(
    [
      "/api/",
      "/admin/",
      "/static/",
      "/private-media/",
      "/private-report/",
      "/download-invoice/",
      "/export-appointments-csv/",
      "/export-payments-csv/",
      "/export-medical-records-csv/",
      "/health/",
    ].map((prefix) => [prefix, { target, changeOrigin: false }]),
  );
  return {
    build: {
      rollupOptions: {
        output: {
          manualChunks: {
            charts: ["recharts"],
            motion: ["framer-motion"],
            forms: ["react-hook-form", "zod", "@hookform/resolvers/zod"],
          },
        },
      },
    },
    plugins: [react(), tailwindcss()],
    resolve: { alias: { "@": path.resolve(__dirname, "src") } },
    server: { host: "127.0.0.1", port: 5173, proxy },
    preview: { proxy },
  };
});
