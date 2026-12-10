/**
 * Safety guard for screenshot capture: screenshots may only be taken against
 * a LOCAL dev stack that carries the demo seed (seed/demo_seed.py). This keeps
 * real customer data out of the handbook.
 */
import { acquireAdminAccessToken } from './e2e-helpers'

export const DEMO_TENANT_NAME = 'Hivora Demo-Verein'

const LOCAL_HOSTS = new Set(['localhost', '127.0.0.1'])

/** True for exactly "localhost" / "127.0.0.1" (no lookalike hosts). */
export function isLocalHost(host: string): boolean {
    return LOCAL_HOSTS.has(host)
}

let guardPassed = false

export function guardHasPassed(): boolean {
    return guardPassed
}

/** Test hook only. */
export function resetGuardForTests(): void {
    guardPassed = false
}

function assertLocal(label: string, url: string): void {
    let host: string
    try {
        host = new URL(url).hostname
    } catch {
        throw new Error(`${label} is not a valid URL: ${url}`)
    }
    if (!isLocalHost(host)) {
        throw new Error(`${label} must point at localhost or 127.0.0.1, got "${host}" (${url}). Refusing to capture.`)
    }
}

/**
 * Throws unless both URLs are local AND the demo tenant exists. Must run
 * before any `shot()`; `shot()` refuses to write otherwise.
 */
export async function assertDocsEnvironment(baseURL: string, backendURL: string): Promise<void> {
    guardPassed = false
    assertLocal('baseURL', baseURL)
    assertLocal('backendURL', backendURL)

    const token = await acquireAdminAccessToken(backendURL)
    const resp = await fetch(`${backendURL}/api/v1/admin/tenants`, {
        headers: { Authorization: `Bearer ${token}` },
    })
    if (!resp.ok) throw new Error(`Listing tenants failed: ${resp.status} ${await resp.text()}`)
    const body = (await resp.json()) as unknown
    const rows = Array.isArray(body) ? body : ((body as { items?: unknown[] })?.items ?? [])
    const found = rows.some((row) => (row as { name?: string }).name === DEMO_TENANT_NAME)
    if (!found) {
        throw new Error(
            `Demo tenant "${DEMO_TENANT_NAME}" not found on ${backendURL}. ` +
                `Run: python3 generators/cloud/seed/demo_seed.py --backend ${backendURL}`,
        )
    }
    guardPassed = true
}
