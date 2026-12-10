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

import { assertDocsEnvironment, DEMO_TENANT_NAME } from '../lib/guard'
import { preparePage, shot } from '../lib/capture'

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
        await page.setContent('<main><h1>Demo</h1><button id="b">Button</button></main>')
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
    } finally {
        delete process.env.DOCS_CLOUD_ASSET_ROOT
        rmSync(outRoot, { recursive: true, force: true })
        server.close()
    }
})

test('shot refuses to run before the guard passed', async ({ page }) => {
    const { resetGuardForTests } = await import('../lib/guard')
    resetGuardForTests()
    await preparePage(page)
    await page.setContent('<p>x</p>')
    await expect(shot(page, 'never', { lang: 'de' })).rejects.toThrow(/assertDocsEnvironment/)
})
