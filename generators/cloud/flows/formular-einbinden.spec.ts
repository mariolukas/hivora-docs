/**
 * Guide: docs/cloud/formular-einbinden.md – Meldeformular auf der
 * Vereinswebseite einbinden: Einbetten-Dialog, Vorschau, eingebundenes
 * Formular auf einer Webseite.
 *
 * Captured as the club admin demo@hivora.example with the seed's active form
 * "Demo-Vereinswebsite" (allowed domains include "localhost").
 * The website shot uses fixtures/demo-verein.html, a fictional club site served
 * on localhost, with the "Erweitert" (custom element) snippet copied from the
 * dialog unchanged. The local frontend (nginx on :5173) does not proxy /api, so
 * the one-line snippet, which derives the API address from the script URL, only
 * works where the Hivora Cloud serves both (production); the advanced snippet
 * names the API address explicitly. Nothing is sent from the form.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   formular-einbinden-dialog    "Meldeformular einbetten" dialog, "Schnipsel kopieren" highlighted
 *   formular-einbinden-vorschau  "Meldeformular-Vorschau" dialog (desktop)
 *   formular-einbinden-webseite  fictional club website with the embedded form
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, serveFixture, settle, startSession, USERS } from './support'

const SHOTS = ['formular-einbinden-dialog', 'formular-einbinden-vorschau', 'formular-einbinden-webseite']

const FORM = 'Demo-Vereinswebsite'

const TEXT = {
    de: { copySnippet: 'Schnipsel kopieren', advanced: 'Erweitert' },
    en: { copySnippet: 'Copy snippet', advanced: 'Advanced' },
} as const

/** The demo form's language is German, so the form itself says "Weiter" in both runs. */
const FORM_NEXT = 'Weiter'

for (const lang of LANGS) test.describe(`Formular einbinden (${lang})`, () => {
    test('embed dialog, preview, embedded on a website', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.clubAdmin)

        await page.goto('/tenant/widget-forms')
        await settle(page)
        await page.getByTestId(`widget-embed-${FORM}`).click()
        const dialog = page.getByRole('dialog')
        await dialog.waitFor()
        await dialog.locator('#widget-embed-snippet-simple').waitFor()
        await shot(page, 'formular-einbinden-dialog', {
            lang,
            clip: dialog,
            highlight: dialog.getByRole('button', { name: tx.copySnippet }),
        })
        await dialog.getByRole('tab', { name: tx.advanced }).click()
        const snippet = await dialog.locator('#widget-embed-snippet-advanced').inputValue()
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        await page.getByTestId(`widget-preview-${FORM}`).click()
        await dialog.waitFor()
        await dialog.getByTestId('widget-preview-body').getByText(FORM_NEXT, { exact: true }).waitFor()
        await shot(page, 'formular-einbinden-vorschau', { lang, clip: dialog })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        // The fictional club website with the snippet as copied from the dialog.
        const site = await serveFixture('demo-verein.html', { LANG: lang, SNIPPET: snippet })
        try {
            await page.goto(site.url)
            const widget = page.locator('hivora-report-widget')
            // The form (its language is set in the form, here German) is ready when "Weiter" shows.
            await widget.getByText(FORM_NEXT, { exact: true }).waitFor({ timeout: 30_000 })
            await shot(page, 'formular-einbinden-webseite', { lang, clip: page.locator('body'), clipMargin: 0, clipMaxHeight: 560 })
        } finally {
            await site.close()
        }

        expectShots(lang, SHOTS, since)
    })
})
