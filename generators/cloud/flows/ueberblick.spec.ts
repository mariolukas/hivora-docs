/**
 * Guide: docs/cloud/ueberblick.md – Aufbau der Oberfläche, Dashboard, Benutzermenü.
 *
 * The map (/live-map) is not captured: its base map is served through the
 * backend's map proxy, which has no tile upstream on the local dev stack
 * (style request answers 502), so the map stays blank.
 *
 * Captured as the club member docs-demo (plain member: the sidebar shows only
 * what a normal member sees).
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   ueberblick-dashboard      /dashboard, whole window (sidebar, header, KPI cards)
 *   ueberblick-benutzermenue  user menu opened from the header, "Kontoeinstellungen" highlighted
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, settle, startSession, USERS } from './support'

const SHOTS = ['ueberblick-dashboard', 'ueberblick-benutzermenue']

const TEXT = {
    de: { accountSettings: 'Kontoeinstellungen' },
    en: { accountSettings: 'Account Settings' },
} as const

for (const lang of LANGS) test.describe(`Überblick (${lang})`, () => {
    test('dashboard, user menu', async ({ page }) => {
        const since = Date.now()
        await startSession(page, lang, USERS.member)

        await page.goto('/dashboard')
        await settle(page)
        // Cut just above the next card row, whose chart is still a lazy-load
        // placeholder at the bottom edge of the window.
        await shot(page, 'ueberblick-dashboard', { lang, clip: page.locator('body'), clipMargin: 0, clipMaxHeight: 870 })

        await page.locator('header button', { hasText: USERS.member }).click()
        const item = page.getByRole('menuitem', { name: TEXT[lang].accountSettings })
        await item.waitFor()
        await shot(page, 'ueberblick-benutzermenue', { lang, highlight: item })
        await page.keyboard.press('Escape')

        expectShots(lang, SHOTS, since)
    })
})
