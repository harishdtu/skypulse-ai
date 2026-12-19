import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  testMatch: "**/*.spec.ts",
  workers: 1,
  webServer: process.env.DEMO_URL
    ? undefined
    : {
        command: "node tests/serve.mjs",
        url: "http://127.0.0.1:4173/skypulse-ai/",
      },
  use: {
    baseURL: process.env.DEMO_URL || "http://127.0.0.1:4173/skypulse-ai/",
    channel: "chrome",
    headless: true,
  },
  reporter: "line",
});
