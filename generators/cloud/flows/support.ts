/**
 * Shared steps for the handbook flows (flows/*.spec.ts). Not a spec itself.
 *
 *   startSession(page, lang, user?)  guard + prepare + (login) + UI language
 *   settle(page)                     wait until data is loaded and toasts are gone
 *   expectShots(lang, names, since)  assert the flow (re)wrote every listed image
 *   serveFixture(file, values)       serve an HTML fixture on localhost (embed demo page)
 */
import { expect, type Page } from '@playwright/test'
import { existsSync, readFileSync, statSync } from 'node:fs'
import http from 'node:http'
import type { AddressInfo } from 'node:net'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

import { assetRoot, preparePage, setUiLanguage, type DocsLang } from '../lib/capture'
import { loginViaForm } from '../lib/e2e-helpers'
import { assertDocsEnvironment, isLocalHost } from '../lib/guard'

export const BASE_URL = process.env.DOCS_BASE_URL ?? 'http://localhost:5173'
export const BACKEND_URL = process.env.DOCS_BACKEND_URL ?? 'http://localhost:8000'
export const DEMO_PASSWORD = process.env.DOCS_DEMO_PASSWORD ?? 'HivoraDemo-2026!'

/** Demo identities created by seed/demo_seed.py. */
export const USERS = {
    /** Club admin of "Hivora Demo-Verein", owns the bait stations Demo Sense 1-3. */
    clubAdmin: 'demo@hivora.example',
    /** Plain club member (role operations_member), no bait stations. */
    member: 'docs-demo@hivora.example',
    /** New account without a chosen plan: first login shows the plan picker. */
    fresh: 'neu-demo@hivora.example',
    /** Workshop organiser (role workshop_organizer), minted the pool Demo-Workshop 1-4. */
    workshop: 'werkstatt-demo@hivora.example',
} as const

export const LANGS: DocsLang[] = ['de', 'en']

/** HTML fixtures served by serveFixture(). */
const FIXTURES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../fixtures')

/** Local MinIO (docker-compose maps it to :9000). */
const LOCAL_MEDIA = process.env.DOCS_MEDIA_URL ?? 'http://127.0.0.1:9000'

/**
 * Sighting images are presigned MinIO URLs on the backend's
 * S3_EXTERNAL_ENDPOINT_URL, which on a dev machine is often a LAN IP that is
 * stale after a network change (the request then hangs). Serve such requests
 * from the local MinIO instead, keeping the original Host header so the
 * presigned signature still matches. Only :9000 URLs on non-local hosts are
 * touched; the data comes from the same local MinIO.
 */
async function routeMediaToLocalMinio(page: Page): Promise<void> {
    const local = new URL(LOCAL_MEDIA)
    await page.route(
        (url) => url.port === local.port && !isLocalHost(url.hostname),
        async (route) => {
            const url = new URL(route.request().url())
            const body = await new Promise<{ status: number; headers: Record<string, string>; data: Buffer }>(
                (resolve, reject) => {
                    const req = http.get(
                        {
                            host: local.hostname,
                            port: local.port,
                            path: url.pathname + url.search,
                            headers: { Host: url.host },
                            timeout: 15_000,
                        },
                        (res) => {
                            const chunks: Buffer[] = []
                            res.on('data', (c: Buffer) => chunks.push(c))
                            res.on('end', () =>
                                resolve({
                                    status: res.statusCode ?? 502,
                                    headers: { 'content-type': String(res.headers['content-type'] ?? '') },
                                    data: Buffer.concat(chunks),
                                }),
                            )
                        },
                    )
                    req.on('timeout', () => req.destroy(new Error('local MinIO timeout')))
                    req.on('error', reject)
                },
            )
            await route.fulfill({ status: body.status, headers: body.headers, body: body.data })
        },
    )
}

export async function startSession(page: Page, lang: DocsLang, user?: string): Promise<void> {
    await assertDocsEnvironment(BASE_URL, BACKEND_URL)
    await preparePage(page)
    await routeMediaToLocalMinio(page)
    if (user) {
        await loginViaForm(page, { email: user, password: DEMO_PASSWORD })
        await setUiLanguage(page, lang)
    } else {
        await page.goto('/login')
        await setUiLanguage(page, lang)
    }
    await settle(page)
}

/**
 * Network idle, no skeleton/spinner left, no toast on screen. Fails instead of
 * capturing a half-loaded page.
 */
export async function settle(page: Page): Promise<void> {
    await page.waitForLoadState('networkidle').catch(() => undefined)
    await expect(page.locator('.animate-spin:visible, .animate-pulse:visible')).toHaveCount(0, { timeout: 20_000 })
    await expect(page.locator('[data-sonner-toast]')).toHaveCount(0, { timeout: 15_000 })
}

export function expectShots(lang: DocsLang, names: string[], since: number): void {
    for (const name of names) {
        const file = path.join(assetRoot(), lang, `${name}.webp`)
        expect(existsSync(file), `${file} missing`).toBe(true)
        const st = statSync(file)
        expect(st.size).toBeGreaterThan(1000)
        expect(st.mtimeMs, `${file} was not rewritten by this run`).toBeGreaterThanOrEqual(since - 1000)
    }
}

/** Main content area right of the sidebar, below the header (no margin). */
export function mainArea(page: Page) {
    return { clip: page.locator('main'), clipMargin: 0 }
}

/** The innermost settings card (shadcn Card) that contains `inner`. */
export function cardOf(page: Page, inner: ReturnType<Page['locator']>) {
    return page.locator('main div.rounded-lg.border.bg-card').filter({ has: inner }).last()
}

/**
 * Serve one HTML fixture (generators/cloud/fixtures/<file>) on localhost with
 * the given {{PLACEHOLDER}} replacements, e.g. a fictional club website with an
 * embed snippet copied from the Hivora Cloud. Close it with `close()`.
 */
export async function serveFixture(
    file: string,
    replacements: Record<string, string>,
): Promise<{ url: string; close: () => Promise<void> }> {
    let html = readFileSync(path.join(FIXTURES, file), 'utf8')
    for (const [key, value] of Object.entries(replacements)) {
        const token = `{{${key}}}`
        if (!html.includes(token)) throw new Error(`Fixture ${file} has no ${token}`)
        html = html.split(token).join(value)
    }
    const server = http.createServer((_req, res) => {
        res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' })
        res.end(html)
    })
    await new Promise<void>((resolve) => server.listen(0, 'localhost', () => resolve()))
    const { port } = server.address() as AddressInfo
    return {
        url: `http://localhost:${port}/`,
        close: () => new Promise<void>((resolve) => server.close(() => resolve())),
    }
}
