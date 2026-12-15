import { defineConfig } from "vitest/config";

export default defineConfig({ test: { include: ["core/test/**/*.test.ts", "poc/test/**/*.test.ts", "widget/test/**/*.test.ts"] } });
