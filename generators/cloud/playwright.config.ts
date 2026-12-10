import { defineConfig, devices } from '@playwright/test'

/**
 * Capture config for the Hivora Cloud handbook screenshots.
 *
 * Runs ONLY against a local dev stack (see lib/guard.ts). Defaults match the
 * hivora-cloud docker-compose.yml stack: built frontend on :5173, FastAPI on
 * :8000. The dev-overlay Vite server (docker-compose.dev.yml) listens on
 * :5175 instead — point DOCS_BASE_URL there when that overlay is running.
 */
export const BASE_URL = process.env.DOCS_BASE_URL ?? 'http://localhost:5173'
export const BACKEND_URL = process.env.DOCS_BACKEND_URL ?? 'http://localhost:8000'

export default defineConfig({
    testDir: '.',
    testMatch: ['tests/**/*.spec.ts', 'flows/**/*.spec.ts'],
    outputDir: './test-results',
    fullyParallel: false,
    workers: 1,
    // One retry: the local backend occasionally stalls a login request.
    retries: 1,
    // Flows log in, switch the UI language and capture several pages.
    timeout: 120_000,
    reporter: 'list',
    use: {
        ...devices['Desktop Chrome'],
        baseURL: BASE_URL,
        viewport: { width: 1440, height: 900 },
        deviceScaleFactor: 1,
        colorScheme: 'light',
        locale: 'de-DE',
        timezoneId: 'Europe/Berlin',
        trace: 'off',
    },
})
