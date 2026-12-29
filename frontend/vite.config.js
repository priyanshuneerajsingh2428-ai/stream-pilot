import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
const config = {
  host: "127.0.0.1",
  port: 5173,
  strictPort: true,
  proxy: { "/api": { target: "http://127.0.0.1:8000", ws: true } },
};
export default defineConfig({
  plugins: [react()],
  server: config,
  preview: config,
});
