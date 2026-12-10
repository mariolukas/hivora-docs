/**
 * Copied (trimmed) from hivora-cloud e2e helpers:
 *   hivora-cloud/docker/hivora-frontend/e2e/_helpers/auth.ts     (seedCookieConsent, loginViaForm)
 *   hivora-cloud/docker/hivora-frontend/e2e/_helpers/admin.ts    (acquireAdminAccessToken, ADMIN_* defaults)
 *   hivora-cloud/docker/hivora-frontend/e2e/_helpers/mailhog.ts  (getOtpCode)
 *
 * Copied rather than imported because a relative import would load a second
 * @playwright/test instance from hivora-cloud's node_modules. Changes vs. the
 * originals: plain `fetch` + thrown Errors instead of `request`/`expect`, so
 * the guard can run outside the test runner too. Keep the flows in sync with
 * the originals when the cloud auth changes.
 */
import type { Page } from '@playwright/test'

export const ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL ?? 'admin@hivora.eu'
export const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'admin'
const MAILHOG_BASE = process.env.MAILHOG_URL ?? 'http://localhost:8025'

/** Pre-seed the cookie-consent entry so the GDPR banner never mounts. Install before the first goto. */
export async function seedCookieConsent(page: Page): Promise<void> {
    await page.context().addInitScript(() => {
        try {
            window.localStorage.setItem(
                'hivora-cookie-consent-v1',
                JSON.stringify({ value: 'denied', timestamp: new Date().toISOString() }),
            )
        } catch {
            // Storage unavailable — the banner would surface visibly in the shot.
        }
    })
}

export async function loginViaForm(page: Page, opts: { email: string; password: string }): Promise<void> {
    await seedCookieConsent(page)
    await page.goto('/login')
    await page.getByTestId('login-email').waitFor({ state: 'visible' })
    await page.getByTestId('login-email').fill(opts.email)
    await page.getByTestId('login-password').fill(opts.password)
    const sentAfter = Date.now()
    await page.getByTestId('login-submit').click()

    const otpField = page.getByTestId('login-otp')
    await Promise.race([
        page.waitForURL((url) => !url.pathname.endsWith('/login'), { timeout: 15_000 }),
        otpField.waitFor({ state: 'visible', timeout: 15_000 }),
    ])
    if (await otpField.isVisible().catch(() => false)) {
        const otp = await getOtpCode(opts.email, { sentAfter })
        await otpField.fill(otp)
        await page.getByTestId('login-otp-submit').click()
        await page.waitForURL((url) => !url.pathname.endsWith('/login'), { timeout: 15_000 })
    }
}

interface MailhogMessageItem {
    Content: { Body: string; Headers: Record<string, string[]> }
    MIME?: { Parts?: Array<{ Body: string }> }
}

function combinedBody(msg: MailhogMessageItem): string {
    const parts = (msg.MIME?.Parts ?? []).map((p) => p.Body ?? '').join('\n')
    return (parts || msg.Content.Body).replace(/=\r?\n/g, '').replace(/=3D/g, '=')
}

export async function getOtpCode(
    email: string,
    options: { timeoutMs?: number; sentAfter?: number } = {},
): Promise<string> {
    const deadline = Date.now() + (options.timeoutMs ?? 15_000)
    const sentAfter = options.sentAfter ?? Date.now() - 60_000
    while (Date.now() < deadline) {
        const res = await fetch(`${MAILHOG_BASE}/api/v2/search?kind=to&query=${encodeURIComponent(email)}`)
        if (!res.ok) throw new Error(`MailHog search failed: ${res.status}`)
        const items = ((await res.json()) as { items?: MailhogMessageItem[] }).items ?? []
        for (const msg of items) {
            const received = msg.Content.Headers['Received']?.[0] ?? ''
            const ts = Date.parse(received.slice(received.lastIndexOf(';') + 1).trim())
            if (Number.isFinite(ts) && ts < sentAfter - 1000) continue
            const match = combinedBody(msg).match(/\b(\d{6})\b/)
            if (match) return match[1]
        }
        await new Promise((r) => setTimeout(r, 500))
    }
    throw new Error(`No OTP mail for ${email} arrived in time`)
}

async function postJson(url: string, body: unknown): Promise<Response> {
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
}

/** Admin JWT via password (+ e-mail OTP through MailHog when MFA is on). */
export async function acquireAdminAccessToken(backendUrl: string): Promise<string> {
    const loginResp = await fetch(`${backendUrl}/api/v1/auth/jwt/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ username: ADMIN_EMAIL, password: ADMIN_PASSWORD }),
    })
    if (!loginResp.ok) throw new Error(`Admin login failed: ${loginResp.status} ${await loginResp.text()}`)
    const login = (await loginResp.json()) as { access_token?: string; status?: string; mfa_token?: string }
    if (login.access_token) return login.access_token
    if (login.status !== 'mfa_required' || !login.mfa_token) {
        throw new Error(`Unexpected admin login response: ${JSON.stringify(login)}`)
    }
    let sentAfter = Date.now() - 10_000
    let req = await postJson(`${backendUrl}/api/v1/auth/mfa/email/request`, { mfa_token: login.mfa_token })
    if (req.status === 429) {
        await new Promise((r) => setTimeout(r, 65_000))
        sentAfter = Date.now() - 10_000
        req = await postJson(`${backendUrl}/api/v1/auth/mfa/email/request`, { mfa_token: login.mfa_token })
    }
    if (!req.ok) throw new Error(`MFA request failed: ${req.status} ${await req.text()}`)
    const otp = await getOtpCode(ADMIN_EMAIL, { sentAfter })
    const verify = await postJson(`${backendUrl}/api/v1/auth/mfa/email/verify`, { mfa_token: login.mfa_token, otp })
    if (!verify.ok) throw new Error(`MFA verify failed: ${verify.status} ${await verify.text()}`)
    return ((await verify.json()) as { access_token: string }).access_token
}
