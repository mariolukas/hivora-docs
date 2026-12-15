import { defineConfig } from "vitest/config";

export default defineConfig({ test: { include: ["poc/test/**/*.test.ts", "widget/test/**/*.test.ts"] } });
