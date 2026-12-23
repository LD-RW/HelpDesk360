import { defineConfig } from "@playwright/test";
export default defineConfig({
  testMatch: "journey.spec.ts",
  timeout: 90000,
  workers: 1,
  use: {
    baseURL: "https://localhost:8443",
    ignoreHTTPSErrors: true,
    actionTimeout: 8000,
  },
  projects: ["chromium", "firefox", "webkit"].map((name) => ({
    name,
    use: { browserName: name as "chromium" | "firefox" | "webkit" },
  })),
});
