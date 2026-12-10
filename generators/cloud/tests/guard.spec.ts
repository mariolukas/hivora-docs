/**
 * Hermetic tests for the capture foundation. They never touch the real dev
 * stack: the "backend" is a tiny fake HTTP server on 127.0.0.1 that answers
 * the two calls the guard makes (admin login + tenant list).
 */
import { test, expect } from '@playwright/test'
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { mkdtempSync, existsSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import sharp from 'sharp'

import { assertDocsEnvironment, DEMO_TENANT_NAME } from '../lib/guard'
import { preparePage, shot } from '../lib/capture'

// Mimics DashboardLayout: header, OTP reminder bar, main content.
const DEMO_PAGE = `<!doctype html><html><body style="margin:0">
<header style="height:60px">Header</header>
<div class="border-b" id="mfa" style="height:40px;background:#ff0000">Not protected <a href="/account/settings/security">Enable now</a></div>
<main id="main" style="padding:20px"><h1>Demo</h1><button id="b">Button</button><div id="secret" style="width:80px;height:80px;background:#0000ff"></div></main>
</body></html>`

async function startFakeBackend(tenantNames: string[]): Promise<{ url: string; server: Server }> {
    const server = createServer((req, res) => {
        res.setHeader('Content-Type', 'application/json')
        if (req.method === 'POST' && req.url === '/api/v1/auth/jwt/login') {
            res.end(JSON.stringify({ access_token: 'fake-admin-token' }))
            return
        }
        if (req.method === 'GET' && req.url?.startsWith('/api/v1/admin/tenants')) {
            if (req.headers.authorization !== 'Bearer fake-admin-token') {
                res.statusCode = 401
                res.end('{}')
                return
            }
            res.end(JSON.stringify(tenantNames.map((name, i) => ({ id: `t-${i}`, name }))))
            return
        }
        if (req.method === 'GET' && req.url === '/page') {
            res.setHeader('Content-Type', 'text/html')
            res.end(DEMO_PAGE)
            return
        }
        res.statusCode = 404
        res.end('{}')
    })
    await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
    const { port } = server.address() as AddressInfo
    return { url: `http://127.0.0.1:${port}`, server }
}

test('guard rejects remote host', async () => {
    await expect(assertDocsEnvironment('https://hivora.eu', 'http://localhost:8000')).rejects.toThrow(
        /localhost/,
    )
    await expect(assertDocsEnvironment('http://localhost:5173', 'https://api.hivora.eu')).rejects.toThrow(
        /localhost/,
    )
})

test('guard rejects lookalike hosts', async () => {
    for (const url of ['http://localhost.evil.com', 'http://127.0.0.1.evil.com', 'http://evil.com/localhost']) {
        await expect(assertDocsEnvironment(url, 'http://localhost:8000')).rejects.toThrow(/localhost/)
        await expect(assertDocsEnvironment('http://localhost:5173', url)).rejects.toThrow(/localhost/)
    }
})

test('guard rejects missing demo tenant', async () => {
    const { url, server } = await startFakeBackend(['Some Real Club', 'e2e-verein-1'])
    try {
        await expect(assertDocsEnvironment('http://localhost:5173', url)).rejects.toThrow(
            new RegExp(DEMO_TENANT_NAME),
        )
    } finally {
        server.close()
    }
})

test('shot writes webp under lang folder', async ({ page }) => {
    const { url, server } = await startFakeBackend([DEMO_TENANT_NAME])
    const outRoot = mkdtempSync(path.join(tmpdir(), 'hivora-shot-'))
    process.env.DOCS_CLOUD_ASSET_ROOT = outRoot
    try {
        await assertDocsEnvironment('http://localhost:5173', url)
        await preparePage(page)
        await page.goto(`${url}/page`)
        await shot(page, 'sample-page', { lang: 'en', highlight: page.locator('#b') })

        const file = path.join(outRoot, 'en', 'sample-page.webp')
        expect(existsSync(file)).toBe(true)
        const bytes = readFileSync(file)
        // RIFF....WEBP container header
        expect(bytes.subarray(0, 4).toString('ascii')).toBe('RIFF')
        expect(bytes.subarray(8, 12).toString('ascii')).toBe('WEBP')
        // Highlight overlay is removed after the shot.
        await expect(page.locator('[data-docs-highlight]')).toHaveCount(0)
        expect(page.viewportSize()).toEqual({ width: 1440, height: 900 })
        // The OTP reminder bar is hidden only for the shot.
        await expect(page.locator('#mfa')).toBeVisible()
        const meta = await sharp(file).metadata()
        expect([meta.width, meta.height]).toEqual([1440, 900])
    } finally {
        delete process.env.DOCS_CLOUD_ASSET_ROOT
        rmSync(outRoot, { recursive: true, force: true })
        server.close()
    }
})

test('shot hides the OTP reminder and clips to a region', async ({ page }) => {
    const { url, server } = await startFakeBackend([DEMO_TENANT_NAME])
    const outRoot = mkdtempSync(path.join(tmpdir(), 'hivora-shot-'))
    process.env.DOCS_CLOUD_ASSET_ROOT = outRoot
    try {
        await assertDocsEnvironment('http://localhost:5173', url)
        await preparePage(page)
        await page.goto(`${url}/page`)

        // Full shot: the red reminder bar (y 60..100) must not be in the image.
        await shot(page, 'no-banner', { lang: 'de' })
        const { data, info } = await sharp(path.join(outRoot, 'de', 'no-banner.webp'))
            .raw()
            .toBuffer({ resolveWithObject: true })
        const px = (x: number, y: number) => {
            const i = (y * info.width + x) * info.channels
            return [data[i], data[i + 1], data[i + 2]]
        }
        const [r, g, b] = px(5, 80)
        expect(r > 200 && g < 60 && b < 60).toBe(false)

        // Opting out keeps the bar.
        await shot(page, 'with-banner', { lang: 'de', hideMfaBanner: false })
        const withBanner = await sharp(path.join(outRoot, 'de', 'with-banner.webp')).raw().toBuffer({ resolveWithObject: true })
        const i = (80 * withBanner.info.width + 5) * withBanner.info.channels
        expect(withBanner.data[i]).toBeGreaterThan(200)
        expect(withBanner.data[i + 1]).toBeLessThan(60)

        // Clip: image is the <main> box plus margin, not the full viewport.
        await shot(page, 'clipped', { lang: 'de', clip: page.locator('#main') })
        const meta = await sharp(path.join(outRoot, 'de', 'clipped.webp')).metadata()
        expect(meta.height).toBeLessThan(300)
        await expect(page.locator('#mfa')).toBeVisible()
    } finally {
        delete process.env.DOCS_CLOUD_ASSET_ROOT
        rmSync(outRoot, { recursive: true, force: true })
        server.close()
    }
})

test('shot hides listed elements for the shot only', async ({ page }) => {
    const { url, server } = await startFakeBackend([DEMO_TENANT_NAME])
    const outRoot = mkdtempSync(path.join(tmpdir(), 'hivora-shot-'))
    process.env.DOCS_CLOUD_ASSET_ROOT = outRoot
    try {
        await assertDocsEnvironment('http://localhost:5173', url)
        await preparePage(page)
        await page.goto(`${url}/page`)
        const box = await page.locator('#secret').boundingBox()
        if (!box) throw new Error('fixture element not visible')
        await shot(page, 'hidden', { lang: 'de', hide: [page.locator('#secret')] })
        const { data, info } = await sharp(path.join(outRoot, 'de', 'hidden.webp'))
            .raw()
            .toBuffer({ resolveWithObject: true })
        const x = Math.round(box.x + box.width / 2)
        const y = Math.round(box.y + box.height / 2)
        const i = (y * info.width + x) * info.channels
        // The blue box is gone from the image ...
        expect(data[i + 2] > 200 && data[i] < 60).toBe(false)
        // ... and visible again afterwards.
        await expect(page.locator('#secret')).toBeVisible()
        expect(await page.locator('[data-docs-invisible]').count()).toBe(0)
    } finally {
        delete process.env.DOCS_CLOUD_ASSET_ROOT
        rmSync(outRoot, { recursive: true, force: true })
        server.close()
    }
})

test('shot refuses pages that are not on localhost', async ({ page }) => {
    const { url, server } = await startFakeBackend([DEMO_TENANT_NAME])
    try {
        await assertDocsEnvironment('http://localhost:5173', url)
        await preparePage(page)
        await page.route('http://localhost.evil.com/**', (route) =>
            route.fulfill({ contentType: 'text/html', body: '<p>remote</p>' }),
        )
        await page.goto('http://localhost.evil.com/dashboard')
        await expect(shot(page, 'remote', { lang: 'de' })).rejects.toThrow(/not on localhost/)
        await page.setContent('<p>blank</p>')
        await expect(shot(page, 'blank', { lang: 'de' })).rejects.toThrow(/not on localhost/)
    } finally {
        server.close()
    }
})

test('shot refuses to run while an error toast is visible', async ({ page }) => {
    const { url, server } = await startFakeBackend([DEMO_TENANT_NAME])
    try {
        await assertDocsEnvironment('http://localhost:5173', url)
        await preparePage(page)
        await page.goto(`${url}/page`)
        await page.evaluate(() => {
            const t = document.createElement('li')
            t.setAttribute('data-sonner-toast', '')
            t.setAttribute('data-type', 'error')
            t.textContent = 'Failed to load'
            document.body.appendChild(t)
        })
        await expect(shot(page, 'toast', { lang: 'de' })).rejects.toThrow(/Error toast/)
    } finally {
        server.close()
    }
})

test('shot refuses to run before the guard passed', async ({ page }) => {
    const { resetGuardForTests } = await import('../lib/guard')
    resetGuardForTests()
    await preparePage(page)
    await page.goto('about:blank')
    await expect(shot(page, 'never', { lang: 'de' })).rejects.toThrow(/assertDocsEnvironment/)
})
