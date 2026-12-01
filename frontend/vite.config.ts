import { defineConfig } from "vite";
import tailwind from "@tailwindcss/vite";
export default defineConfig({
  esbuild: { jsx: "automatic" },
  plugins: [tailwind()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: process.env.API_URL || "http://127.0.0.1:8000",
        changeOrigin: true,
        headers: { host: "127.0.0.1:8000" },
      },
    },
  },
});
