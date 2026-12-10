/**
 * Screenshot helpers for the Hivora Cloud handbook.
 *
 *   preparePage(page)        once per page/context, before the first goto
 *   setUiLanguage(page, l)   switch the web UI to "de" | "en"
 *   shot(page, name, opts)   -> docs/_assets/cloud/<lang>/<name>.webp
 *
 * shot() refuses to run until assertDocsEnvironment() (lib/guard.ts) passed.
 */
import type { Locator, Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'

import { seedCookieConsent } from './e2e-helpers'
import { guardHasPassed } from './guard'

export type DocsLang = 'de' | 'en'

export const VIEWPORT = { width: 1440, height: 900 } as const

const HERE = path.dirname(fileURLToPath(import.meta.url))
const DEFAULT_ASSET_ROOT = path.resolve(HERE, '../../../docs/_assets/cloud')

/** Output root; DOCS_CLOUD_ASSET_ROOT overrides it (used by the tests). */
export function assetRoot(): string {
    return process.env.DOCS_CLOUD_ASSET_ROOT ?? DEFAULT_ASSET_ROOT
}

const BACKEND_URL = () => process.env.DOCS_BACKEND_URL ?? 'http://localhost:8000'

// Cloud frontend storage keys (hivora-cloud/docker/hivora-frontend/src):
//   App.tsx           ThemeProvider storageKey="hivora-theme"
//   i18n/index.ts     language cookie "hivora_lang" (profile language wins after login)
const THEME_KEY = 'hivora-theme'
const LANG_COOKIE = 'hivora_lang'

const prepared = new WeakSet<Page>()

/** Fixed viewport, light theme, cookie banner suppressed. Call before the first goto. */
export async function preparePage(page: Page): Promise<void> {
    await page.setViewportSize(VIEWPORT)
    await page.emulateMedia({ colorScheme: 'light', reducedMotion: 'reduce' })
    await seedCookieConsent(page)
    await page.context().addInitScript((key) => {
        try {
            window.localStorage.setItem(key, 'light')
        } catch {
            /* storage unavailable */
        }
    }, THEME_KEY)
    prepared.add(page)
}

/**
 * Switch the UI language. The cloud frontend reads the "hivora_lang" cookie on
 * load, but after login the user's profile `preferred_language` wins, so for a
 * logged-in page the profile is updated too (PATCH /users/me via the session's
 * refresh cookie). Reloads the current page and waits for <html lang>.
 */
export async function setUiLanguage(page: Page, lang: DocsLang): Promise<void> {
    const current = page.url()
    const origin = current.startsWith('http') ? new URL(current).origin : (process.env.DOCS_BASE_URL ?? 'http://localhost:5173')
    await page.context().addCookies([{ name: LANG_COOKIE, value: lang, url: origin }])

    const refresh = await page.request.post(`${BACKEND_URL()}/api/v1/auth/jwt/refresh`, {
        data: {},
        headers: { Origin: origin },
        failOnStatusCode: false,
    })
    if (refresh.ok()) {
        const { access_token } = (await refresh.json()) as { access_token?: string }
        if (access_token) {
            const patch = await page.request.patch(`${BACKEND_URL()}/api/v1/users/me`, {
                data: { preferred_language: lang },
                headers: { Authorization: `Bearer ${access_token}`, Origin: origin },
                failOnStatusCode: false,
            })
            if (!patch.ok()) {
                throw new Error(`Setting preferred_language failed: ${patch.status()} ${await patch.text()}`)
            }
        }
    }

    if (current.startsWith('http')) {
        await page.reload()
        await page.waitForFunction((l) => document.documentElement.lang === l, lang, { timeout: 15_000 })
    }
}

export interface ShotOptions {
    lang: DocsLang
    /** Draws an outline overlay around this element for the shot only. */
    highlight?: Locator
}

const NAME_RE = /^[a-z0-9][a-z0-9-]*$/

export async function shot(page: Page, name: string, opts: ShotOptions): Promise<void> {
    if (!guardHasPassed()) {
        throw new Error('shot() called before assertDocsEnvironment() passed. Refusing to capture.')
    }
    if (!prepared.has(page)) throw new Error('shot() needs preparePage(page) before the first navigation.')
    if (!NAME_RE.test(name)) throw new Error(`Invalid shot name "${name}" (use lowercase kebab-case).`)
    if (opts.lang !== 'de' && opts.lang !== 'en') throw new Error(`Unsupported lang "${opts.lang}"`)

    await page.setViewportSize(VIEWPORT)
    await page.emulateMedia({ colorScheme: 'light' })
    // Park the pointer in the bottom-left corner (sidebar footer) so no hover
    // tooltip from the last click (e.g. a chart tooltip) ends up in the shot.
    await page.mouse.move(1, VIEWPORT.height - 1)

    let overlayAdded = false
    if (opts.highlight) {
        await opts.highlight.scrollIntoViewIfNeeded()
        const box = await opts.highlight.boundingBox()
        if (!box) throw new Error(`Highlight target for "${name}" is not visible.`)
        await page.evaluate((b) => {
            const el = document.createElement('div')
            el.setAttribute('data-docs-highlight', '')
            const pad = 6
            Object.assign(el.style, {
                position: 'fixed',
                left: `${b.x - pad}px`,
                top: `${b.y - pad}px`,
                width: `${b.width + 2 * pad}px`,
                height: `${b.height + 2 * pad}px`,
                border: '3px solid #e8590c',
                borderRadius: '8px',
                boxShadow: '0 0 0 4px rgba(232, 89, 12, 0.25)',
                pointerEvents: 'none',
                zIndex: '2147483647',
            })
            document.body.appendChild(el)
        }, box)
        overlayAdded = true
    }

    try {
        const png = await page.screenshot({ type: 'png', animations: 'disabled', caret: 'hide' })
        const dir = path.join(assetRoot(), opts.lang)
        mkdirSync(dir, { recursive: true })
        await sharp(png).webp({ quality: 85 }).toFile(path.join(dir, `${name}.webp`))
    } finally {
        if (overlayAdded) {
            await page.evaluate(() => document.querySelectorAll('[data-docs-highlight]').forEach((n) => n.remove()))
        }
    }
}
