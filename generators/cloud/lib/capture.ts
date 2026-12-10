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
import { guardHasPassed, isLocalHost } from './guard'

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
    /**
     * Crop the shot to this element's box (plus a small margin), e.g. the main
     * content area or a dialog. Default: the whole 1440x900 viewport.
     */
    clip?: Locator
    /** Margin around `clip` in px (default 12, room for dialog shadows). */
    clipMargin?: number
    /** Cut the clipped region off after this many px (keeps a shot focused). */
    clipMaxHeight?: number
    /**
     * Hide the "not protected by two-factor authentication" reminder bar. The
     * demo users have OTP off, so the bar would sit on every shot. Default true.
     */
    hideMfaBanner?: boolean
    /**
     * Elements made invisible (visibility: hidden, layout kept) for the shot
     * only, e.g. the "API vunknown" line in the sidebar footer of the local stack.
     */
    hide?: Locator[]
}

// DashboardLayout.tsx renders the OTP reminder as a bar right below the header
// whose only link points at the security settings.
const MFA_BANNER_HIDE = `(() => {
    for (const link of document.querySelectorAll('a[href="/account/settings/security"]')) {
        const bar = link.closest('div.border-b')
        if (bar && bar.previousElementSibling && bar.previousElementSibling.tagName === 'HEADER') {
            bar.setAttribute('data-docs-hidden', '')
            bar.style.display = 'none'
        }
    }
})()`
const MFA_BANNER_RESTORE = `document.querySelectorAll('[data-docs-hidden]').forEach((n) => { n.style.display = ''; n.removeAttribute('data-docs-hidden') })`

/** Throws unless the page is served from localhost / 127.0.0.1. */
export function assertLocalPage(url: string): void {
    let host = ''
    try {
        host = new URL(url).hostname
    } catch {
        /* about:blank and friends have no host */
    }
    if (!isLocalHost(host)) {
        throw new Error(`Refusing to capture a page that is not on localhost/127.0.0.1: ${url}`)
    }
}

const NAME_RE = /^[a-z0-9][a-z0-9-]*$/

export async function shot(page: Page, name: string, opts: ShotOptions): Promise<void> {
    if (!guardHasPassed()) {
        throw new Error('shot() called before assertDocsEnvironment() passed. Refusing to capture.')
    }
    if (!prepared.has(page)) throw new Error('shot() needs preparePage(page) before the first navigation.')
    if (!NAME_RE.test(name)) throw new Error(`Invalid shot name "${name}" (use lowercase kebab-case).`)
    if (opts.lang !== 'de' && opts.lang !== 'en') throw new Error(`Unsupported lang "${opts.lang}"`)
    assertLocalPage(page.url())

    // An error toast in a handbook screenshot is always a capture bug.
    const errorToasts = await page.locator('[data-sonner-toast][data-type="error"]').count()
    if (errorToasts > 0) {
        const text = await page.locator('[data-sonner-toast][data-type="error"]').first().innerText()
        throw new Error(`Error toast visible while capturing "${name}": ${text}`)
    }

    await page.setViewportSize(VIEWPORT)
    await page.emulateMedia({ colorScheme: 'light' })
    // Park the pointer in the bottom-left corner (sidebar footer) so no hover
    // tooltip from the last click (e.g. a chart tooltip) ends up in the shot.
    await page.mouse.move(1, VIEWPORT.height - 1)

    const hideBanner = opts.hideMfaBanner ?? true
    if (hideBanner) await page.evaluate(MFA_BANNER_HIDE)

    for (const loc of opts.hide ?? []) {
        if ((await loc.count()) === 0) throw new Error(`Element to hide for "${name}" not found: ${loc}`)
        await loc.evaluateAll((nodes) =>
            nodes.forEach((n) => {
                const el = n as HTMLElement
                el.setAttribute('data-docs-invisible', el.style.visibility)
                el.style.visibility = 'hidden'
            }),
        )
    }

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
        let clip: { x: number; y: number; width: number; height: number } | undefined
        if (opts.clip) {
            const box = await opts.clip.boundingBox()
            if (!box) throw new Error(`Clip target for "${name}" is not visible.`)
            const m = opts.clipMargin ?? 12
            const x = Math.max(0, Math.floor(box.x - m))
            const y = Math.max(0, Math.floor(box.y - m))
            clip = {
                x,
                y,
                width: Math.min(VIEWPORT.width, Math.ceil(box.x + box.width + m)) - x,
                height: Math.min(VIEWPORT.height, Math.ceil(box.y + box.height + m)) - y,
            }
            if (opts.clipMaxHeight) clip.height = Math.min(clip.height, opts.clipMaxHeight)
        }
        const png = await page.screenshot({ type: 'png', animations: 'disabled', caret: 'hide', clip })
        const dir = path.join(assetRoot(), opts.lang)
        mkdirSync(dir, { recursive: true })
        await sharp(png).webp({ quality: 85 }).toFile(path.join(dir, `${name}.webp`))
    } finally {
        if (overlayAdded) {
            await page.evaluate(() => document.querySelectorAll('[data-docs-highlight]').forEach((n) => n.remove()))
        }
        if (hideBanner) await page.evaluate(MFA_BANNER_RESTORE)
        if (opts.hide?.length) {
            await page.evaluate(() =>
                document.querySelectorAll<HTMLElement>('[data-docs-invisible]').forEach((n) => {
                    n.style.visibility = n.getAttribute('data-docs-invisible') ?? ''
                    n.removeAttribute('data-docs-invisible')
                }),
            )
        }
    }
}
