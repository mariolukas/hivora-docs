/**
 * Guide: docs/cloud/verein.md – Verein in der Hivora Cloud: Mitglieder ansehen,
 * Mitglied hinzufügen bzw. einladen, Rollen.
 *
 * Captured as the club admin demo@hivora.example of "Hivora Demo-Verein".
 * Shots are cropped to the main area or the dialog. The add-member form is
 * filled but never sent (no invitation e-mail, no new membership).
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   verein-mitglieder            /tenant/users, "Benutzer hinzufügen" highlighted
 *   verein-mitglied-hinzufuegen  add dialog with a fictional address and role "Operations-Mitglied"
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, mainArea, settle, startSession, USERS } from './support'

const SHOTS = ['verein-mitglieder', 'verein-mitglied-hinzufuegen']

const TEXT = {
    de: { add: 'Benutzer hinzufügen', role: 'Operations-Mitglied' },
    en: { add: 'Add User', role: 'Operations Member' },
} as const

for (const lang of LANGS) test.describe(`Verein (${lang})`, () => {
    test('members and add dialog', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.clubAdmin)

        await page.goto('/tenant/users')
        await settle(page)
        const addButton = page.locator('main').getByRole('button', { name: tx.add })
        await shot(page, 'verein-mitglieder', { lang, ...mainArea(page), highlight: addButton })

        await addButton.click()
        const dialog = page.getByRole('dialog')
        await dialog.waitFor()
        await dialog.getByPlaceholder('user@example.com').fill('neues.mitglied@hivora.example')
        await dialog.getByRole('combobox').click()
        await page.getByRole('option', { name: tx.role, exact: true }).click()
        await shot(page, 'verein-mitglied-hinzufuegen', {
            lang,
            clip: dialog,
            highlight: dialog.getByRole('button', { name: tx.add }),
        })
        await page.keyboard.press('Escape')

        expectShots(lang, SHOTS, since)
    })
})
