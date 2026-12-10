/**
 * Guide: docs/cloud/workshop-locktoepfe.md – Locktöpfe für einen Workshop
 * vorbereiten (Workshop-Pool): Menü, Pool minten, Flashen, Etiketten,
 * Pool-Liste und Filter, Übernahme durch Teilnehmende.
 *
 * Captured as the workshop organiser werkstatt-demo@hivora.example (role
 * workshop_organizer in the demo club), who minted the pool Demo-Workshop 1-4
 * (seed). The claim page is captured logged out.
 * Nothing is created or changed: the mint form is filled but not sent, the
 * flash dialog is cancelled before "Installation starten" (no USB hardware), no
 * "provisioniert" box is ticked, the label export only downloads a PDF, and the
 * claim page is opened without a session, so nothing is claimed.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   workshop-pool-menue     full page, menu entry "Locktopf Pools" highlighted
 *   workshop-pool-minten    card "Pool minten" with demo values, button highlighted
 *   workshop-pool-flashen   flash dialog of Demo-Workshop 3 (footer cut off: the
 *                           local stack has no firmware, so "Installation starten"
 *                           is disabled there)
 *   workshop-pool-liste     card "Pool-Geräte (offen)", all selected, Dymo export highlighted
 *   workshop-pool-filter    filter panel opened
 *   workshop-uebernehmen    /claim page from the sticker QR, logged out
 * Label images (de only, the label text is language-neutral; EN falls back):
 *   workshop-etikett-dymo   first page of the Dymo label PDF (Demo-Workshop 1)
 *   workshop-etiketten-a4   top of the first A4 sheet (all four demo devices)
 */
import { expect, test, type APIRequestContext, type Page } from '@playwright/test'

import { shot } from '../lib/capture'
import { pdfPageToWebp } from '../lib/pdf'
import { BACKEND_URL, BASE_URL, DEMO_PASSWORD, expectShots, LANGS, settle, startSession, USERS } from './support'

const SHOTS = [
    'workshop-pool-menue',
    'workshop-pool-minten',
    'workshop-pool-flashen',
    'workshop-pool-liste',
    'workshop-pool-filter',
]
const LABEL_SHOTS = ['workshop-etikett-dymo', 'workshop-etiketten-a4']

const TEXT = {
    de: {
        nav: 'Locktopf Pools',
        mint: 'Pool minten',
        program: 'Programmieren',
        dymo: 'Etiketten (Dymo) exportieren',
        a4: 'Etiketten (A4) exportieren',
        selectAll: 'Alle auswählen',
        listTitle: 'Pool-Geräte (offen)',
        filter: 'Filter',
        cancel: 'Abbrechen',
        login: 'Anmelden',
    },
    en: {
        nav: 'Bait Station Pools',
        mint: 'Mint pool',
        program: 'Program',
        dymo: 'Export labels (Dymo)',
        a4: 'Export labels (A4)',
        selectAll: 'Select all',
        listTitle: 'Pool devices (open)',
        filter: 'Filter',
        cancel: 'Cancel',
        login: 'Log in',
    },
} as const

/** Demo values of the mint form (same as the seed's DEMO_POOL; fictional Wi-Fi). */
const MINT_FORM = {
    count: '4',
    prefix: 'Demo-Workshop',
    ssid: 'Demo-Workshop-WLAN',
    pass: 'Beispiel-Passwort',
}

/** The shadcn Card in <main> whose title is `title`. */
function card(page: Page, title: string) {
    return page
        .locator('main div.rounded-lg.border.bg-card')
        .filter({ has: page.getByText(title, { exact: true }) })
        .last()
}

/** One row of the pool list. */
function poolRow(page: Page, name: string) {
    return page.locator('main div.flex.items-center.gap-3').filter({ hasText: name }).last()
}

async function downloadLabels(page: Page, button: string): Promise<string> {
    const [download] = await Promise.all([
        page.waitForEvent('download'),
        page.locator('main').getByRole('button', { name: button }).click(),
    ])
    const file = test.info().outputPath(download.suggestedFilename())
    await download.saveAs(file)
    return file
}

for (const lang of LANGS) test.describe(`Workshop-Locktöpfe (${lang})`, () => {
    test('workshop pool: menu, mint form, flash dialog, list, labels', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.workshop)

        await page.goto('/admin/locktoepfe-workshop')
        await settle(page)
        await expect(poolRow(page, 'Demo-Workshop 4')).toBeVisible()
        const footerApi = page.locator('aside p', { hasText: /^API\sv/ }) // "API&nbsp;v…"
        await footerApi.waitFor()
        await shot(page, 'workshop-pool-menue', {
            lang,
            highlight: page.getByRole('link', { name: tx.nav }),
            hide: [footerApi],
        })

        // Mint form, filled with the demo values but not sent.
        await page.locator('#poolCount').fill(MINT_FORM.count)
        await page.locator('#poolPrefix').fill(MINT_FORM.prefix)
        await page.locator('#poolSsid').fill(MINT_FORM.ssid)
        await page.locator('#poolPass').fill(MINT_FORM.pass)
        await page.locator('#poolPass').blur()
        const mintCard = card(page, tx.mint)
        await shot(page, 'workshop-pool-minten', {
            lang,
            clip: mintCard,
            highlight: mintCard.getByRole('button', { name: tx.mint }),
        })

        // Flash dialog of a pool device; cancelled, nothing is written.
        await poolRow(page, 'Demo-Workshop 3').getByRole('button', { name: tx.program }).click()
        const dialog = page.getByRole('dialog')
        await dialog.waitFor()
        await settle(page)
        const cancel = dialog.getByRole('button', { name: tx.cancel })
        const dBox = await dialog.boundingBox()
        const cBox = await cancel.boundingBox()
        if (!dBox || !cBox) throw new Error('flash dialog not visible')
        await shot(page, 'workshop-pool-flashen', {
            lang,
            clip: dialog,
            clipMaxHeight: Math.round(cBox.y - 8 - (dBox.y - 12)),
        })
        await cancel.click()
        await dialog.waitFor({ state: 'detached' })

        // Pool list: select all, Dymo export highlighted.
        const listCard = card(page, tx.listTitle)
        await listCard
            .locator('div.border-b')
            .filter({ hasText: tx.selectAll })
            .getByRole('checkbox')
            .click()
        await expect(listCard.getByRole('button', { name: tx.dymo })).toBeEnabled()
        await listCard.evaluate((el) => el.scrollIntoView({ block: 'start' }))
        await shot(page, 'workshop-pool-liste', {
            lang,
            clip: listCard,
            highlight: listCard.getByRole('button', { name: tx.dymo }),
        })

        if (lang === 'de') {
            // Labels: real exports of the demo devices, rendered for the handbook.
            const a4 = await downloadLabels(page, tx.a4)
            await pdfPageToWebp(a4, 'workshop-etiketten-a4', {
                lang,
                dpi: 200,
                cropMm: { left: 0, top: 0, width: 210, height: 72 },
                width: 1200,
                frame: true,
            })
            // Dymo: only Demo-Workshop 1 selected (one label per page).
            await listCard.locator('div.border-b').filter({ hasText: tx.selectAll }).getByRole('checkbox').click()
            await poolRow(page, 'Demo-Workshop 1').getByRole('checkbox').first().click()
            const dymo = await downloadLabels(page, tx.dymo)
            await pdfPageToWebp(dymo, 'workshop-etikett-dymo', { lang, dpi: 600, width: 760, frame: true })
            expectShots(lang, LABEL_SHOTS, since)
        }

        // Filter panel opened.
        const filterCard = page
            .locator('main div.rounded-lg.border')
            .filter({ has: page.getByText(tx.filter, { exact: true }) })
            .first()
        await filterCard.getByText(tx.filter, { exact: true }).click()
        await expect(page.locator('#filterStatus')).toBeVisible()
        await waitForStableBox(filterCard)
        await shot(page, 'workshop-pool-filter', { lang, clip: filterCard })

        expectShots(lang, SHOTS, since)
    })

    test('participant opens the sticker QR (claim page, logged out)', async ({ page, request }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        // Separate API context: the page's browser context must stay logged out.
        const deviceId = await demoPoolDeviceId(request, 'Demo-Workshop 4')
        // Belt and braces: this flow must never claim a pool device.
        await page.route('**/api/v1/my/traps/claim', (route) => route.abort())
        await startSession(page, lang)
        // The PIN in the fragment (a placeholder here) is only stored in the
        // browser; without a session the page shows the device ID and sends nothing.
        await page.goto(`${BASE_URL}/claim#d=${deviceId}&p=demo0000`)
        await settle(page)
        const cardBox = page.locator('div.rounded-lg.border.bg-card').first()
        await expect(cardBox.getByText(deviceId)).toBeVisible()
        await shot(page, 'workshop-uebernehmen', {
            lang,
            clip: cardBox,
            highlight: cardBox.locator('div.flex.gap-2').filter({ has: page.getByRole('link', { name: tx.login }) }),
        })
        await page.evaluate(() => window.localStorage.removeItem('hivora.claim.pending'))
        expectShots(lang, ['workshop-uebernehmen'], since)
    })
})

/** Wait until an expanding panel stops changing size (collapsible animation). */
async function waitForStableBox(loc: ReturnType<Page['locator']>): Promise<void> {
    let last = ''
    await expect
        .poll(async () => {
            const box = await loc.boundingBox()
            const now = JSON.stringify(box)
            const stable = now === last
            last = now
            return stable
        }, { intervals: [150], timeout: 5_000 })
        .toBe(true)
}

/** Device ID of an open demo pool device, read through the organiser's API view. */
async function demoPoolDeviceId(request: APIRequestContext, name: string): Promise<string> {
    const login = await request.post(`${BACKEND_URL}/api/v1/auth/jwt/login`, {
        form: { username: USERS.workshop, password: DEMO_PASSWORD },
    })
    expect(login.ok()).toBe(true)
    const { access_token } = (await login.json()) as { access_token?: string }
    if (!access_token) throw new Error('workshop organiser login needs no OTP in the demo seed')
    const res = await request.get(`${BACKEND_URL}/api/v1/admin/traps`, {
        params: { claimable: 'true', name_prefix: 'Demo-Workshop', page_size: '100' },
        headers: { Authorization: `Bearer ${access_token}` },
    })
    expect(res.ok()).toBe(true)
    const body = (await res.json()) as { items: { name: string | null; device_id: string }[] }
    const trap = body.items.find((t) => t.name === name)
    if (!trap) throw new Error(`${name} not in the demo pool; run seed/demo_seed.py`)
    return trap.device_id
}
