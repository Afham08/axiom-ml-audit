import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:5173",
    channel: process.env.BROWSER_CHANNEL || undefined,
  },
  webServer: [
    {
      command:
        (process.env.DATALEAK_PYTHON || "python") +
        " -m uvicorn dataleak.api:app --port 8000",
      cwd: "..",
      env: { DATALEAK_DB: ".local/ui-test.sqlite" },
      url: "http://127.0.0.1:8000/api/health",
    },
    { command: "npm run dev", url: "http://127.0.0.1:5173" },
  ],
});
