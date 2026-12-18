import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  timeout: 35000,
  use: {
    baseURL: process.env.TEST_ORIGIN || "http://localhost:3000",
    viewport: { width: 1440, height: 960 },
    reducedMotion: "reduce",
  },
  reporter: "list",
});
