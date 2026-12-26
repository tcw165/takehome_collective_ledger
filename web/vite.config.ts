import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    watch: { usePolling: true }, // file events don't reach the container from Windows drives
    proxy: {
      "/api": {
        target: process.env.API_URL ?? "http://ledger_api:8000",
        changeOrigin: true,
        configure(proxy) {
          proxy.on("proxyReq", (proxy_req) => {
            // Django rejects Host values with underscores, and the Compose
            // service name ledger_api is not a valid HTTP host.
            proxy_req.setHeader("host", "localhost:8000");
          });
        },
      },
      "/agent-api": {
        target: process.env.AGENT_API_URL ?? "http://agent_api:8010",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/agent-api/, ""),
      },
    },
  },
});
