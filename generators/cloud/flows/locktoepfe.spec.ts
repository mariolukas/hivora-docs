/**
 * Guide: docs/cloud/locktoepfe.md – Meine Locktöpfe: Liste, hinzufügen,
 * vorbereiteten Locktopf übernehmen, anpassen, Offline-Betrieb (App), Statistik.
 *
 * Captured as the club admin demo@hivora.example, who owns Demo Sense 1-3.
 * All shots are cropped to the main area or the dialog, so the club-admin-only
 * sidebar entries are not part of the images.
 * Nothing is created or changed: the add wizard is closed before its first
 * "create" step, the claim form is never submitted, the edit dialog is cancelled.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   locktoepfe-liste            /my/traps, "Locktopf hinzufügen" highlighted
 *   locktoepfe-hinzufuegen      wizard start: choose "new" or "pre-provisioned"
 *   locktoepfe-uebernehmen      wizard, pre-provisioned path: device ID + PIN form
 *   locktoepfe-anpassen         edit dialog of Demo Sense 1, "Einstellungen" tab
 *   locktoepfe-offline-betrieb  edit dialog, "Offline-Betrieb" tab (QR code for the HornetLog app)
 *   locktoepfe-statistik        /my/dashboard, upper part (KPI cards, top stations, detections per day)
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, mainArea, settle, startSession, USERS } from './support'

const SHOTS = [
    'locktoepfe-liste',
    'locktoepfe-hinzufuegen',
    'locktoepfe-uebernehmen',
    'locktoepfe-anpassen',
    'locktoepfe-offline-betrieb',
    'locktoepfe-statistik',
]

const TEXT = {
    de: {
        add: 'Locktopf hinzufügen',
        workshop: 'Vorbereiteter Locktopf mit QR-Code',
        next: 'Weiter',
        settings: 'Einstellungen',
        offline: 'Offline-Betrieb',
        cancel: 'Abbrechen',
    },
    en: {
        add: 'Add bait station',
        workshop: 'Pre-provisioned bait station with QR code',
        next: 'Next',
        settings: 'Settings',
        offline: 'Offline mode',
        cancel: 'Cancel',
    },
} as const

for (const lang of LANGS) test.describe(`Locktöpfe (${lang})`, () => {
    test('list, add wizard, edit dialog, statistics', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.clubAdmin)

        await page.goto('/my/traps')
        await settle(page)
        const addButton = page.locator('main').getByRole('button', { name: tx.add })
        await shot(page, 'locktoepfe-liste', { lang, ...mainArea(page), highlight: addButton })

        // Add wizard: opening screen, then the pre-provisioned (claim) path.
        await addButton.click()
        const dialog = page.getByRole('dialog')
        await dialog.waitFor()
        const workshopCard = dialog.getByRole('button', { name: tx.workshop })
        await shot(page, 'locktoepfe-hinzufuegen', { lang, clip: dialog })
        await workshopCard.click()
        await dialog.getByRole('button', { name: tx.next, exact: true }).click()
        await dialog.locator('#claimDeviceId').waitFor()
        await shot(page, 'locktoepfe-uebernehmen', { lang, clip: dialog })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        // Edit dialog of Demo Sense 1 (pencil button in its row).
        const row = page.locator('main tr', { hasText: 'Demo Sense 1' })
        await row.locator('button:has(svg.lucide-pencil)').click()
        await dialog.waitFor()
        await dialog.getByRole('tab', { name: tx.settings }).click()
        await settle(page)
        await shot(page, 'locktoepfe-anpassen', { lang, clip: dialog })
        await dialog.getByRole('tab', { name: tx.offline }).click()
        await settle(page)
        await shot(page, 'locktoepfe-offline-betrieb', { lang, clip: dialog })
        await dialog.getByRole('button', { name: tx.cancel }).click()
        await dialog.waitFor({ state: 'detached' })

        await page.goto('/my/dashboard')
        await settle(page)
        // Top part only: KPI cards, top stations, detections per day.
        await shot(page, 'locktoepfe-statistik', { lang, ...mainArea(page), clipMaxHeight: 680 })

        expectShots(lang, SHOTS, since)
    })
})
