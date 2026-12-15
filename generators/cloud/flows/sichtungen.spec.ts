/**
 * Guide: docs/cloud/sichtungen.md – Locktopf-Sichtungen ansehen und filtern,
 * Sichtungsbild öffnen, Einzelsichtungen im Verein.
 *
 * Own bait station sightings: club admin demo@hivora.example (owns Demo Sense 1-3).
 * Club list "Einzelsichtungen": club member docs-demo@hivora.example.
 * All shots are cropped to the main area or the dialog. Nothing is deleted.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   sichtungen-liste            /my/sightings
 *   sichtungen-bild             image dialog of the newest sighting ("Bild ansehen"), EN only.
 *                               The DE image is a real sighting screenshot supplied by the
 *                               maintainer (docs/_assets/cloud/de/sichtungen-bild.webp); the flow
 *                               must not overwrite it.
 *   sichtungen-einzelsichtungen /dashboard/sightings (club view), member
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, mainArea, settle, startSession, USERS } from './support'

const SHOTS = ['sichtungen-liste', 'sichtungen-bild', 'sichtungen-einzelsichtungen']

const TEXT = {
    de: { viewImage: 'Bild ansehen' },
    en: { viewImage: 'View image' },
} as const

for (const lang of LANGS) test.describe(`Sichtungen (${lang})`, () => {
    test('station sightings and image', async ({ page }) => {
        const since = Date.now()
        await startSession(page, lang, USERS.clubAdmin)

        await page.goto('/my/sightings')
        await settle(page)
        const viewImage = page.locator('main').getByRole('button', { name: TEXT[lang].viewImage }).first()
        await shot(page, 'sichtungen-liste', { lang, ...mainArea(page), highlight: viewImage })

        if (lang === 'de') {
            // DE keeps the hand-picked real sighting screenshot (see header).
            expectShots(lang, SHOTS.slice(0, 1), since)
            return
        }
        await viewImage.click()
        const dialog = page.getByRole('dialog')
        await dialog.waitFor()
        await dialog.locator('img').first().waitFor()
        await settle(page)
        await shot(page, 'sichtungen-bild', { lang, clip: dialog })
        await page.keyboard.press('Escape')

        expectShots(lang, SHOTS.slice(0, 2), since)
    })

    test('club sightings list', async ({ page }) => {
        const since = Date.now()
        await startSession(page, lang, USERS.member)
        await page.goto('/dashboard/sightings')
        await settle(page)
        await shot(page, 'sichtungen-einzelsichtungen', { lang, ...mainArea(page) })
        expectShots(lang, SHOTS.slice(2), since)
    })
})
