/**
 * Guide: docs/cloud/meldeformulare.md – Meldeformulare anlegen: Liste,
 * Assistent "Meldeformular erstellen" (Formular-Typ, Allgemein, Inhalt,
 * Domains, Design), Status und Einbettungsschlüssel im Bearbeiten-Dialog.
 *
 * Captured as the club admin demo@hivora.example (only club admins see
 * "Meldeformulare"). Shots are cropped to the main area or the dialog.
 * The seed's form "Demo-Vereinswebsite" is listed; the wizard is filled with a
 * fictional name and domain but never sent, the edit dialog is cancelled.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   meldeformulare-liste      /tenant/widget-forms, "Meldeformular erstellen" highlighted
 *   meldeformulare-typ        wizard step 1 "Formular-Typ"
 *   meldeformulare-allgemein  wizard step 2 "Allgemein" (internal name, public title, language)
 *   meldeformulare-inhalt     wizard step 3 "Inhalt" (what can be reported, location required)
 *   meldeformulare-domains    wizard step 4 "Domains" with a fictional club domain
 *   meldeformulare-design     wizard step 5 "Design" (brand colours)
 *   meldeformulare-status     edit dialog, tab "Allgemein", section "Verwaltung", status select highlighted
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, mainArea, settle, startSession, USERS } from './support'

const SHOTS = [
    'meldeformulare-liste',
    'meldeformulare-typ',
    'meldeformulare-allgemein',
    'meldeformulare-inhalt',
    'meldeformulare-domains',
    'meldeformulare-design',
    'meldeformulare-status',
]

const FORM = 'Demo-Vereinswebsite'

const TEXT = {
    de: { create: 'Meldeformular erstellen', name: 'Vereinswebsite', save: 'Speichern' },
    en: { create: 'Create report form', name: 'Club website', save: 'Save' },
} as const

for (const lang of LANGS) test.describe(`Meldeformulare (${lang})`, () => {
    test('list, create wizard, status in the edit dialog', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.clubAdmin)

        await page.goto('/tenant/widget-forms')
        await settle(page)
        await page.getByTestId(`widget-row-${FORM}`).waitFor()
        const create = page.getByTestId('widget-create-button')
        await shot(page, 'meldeformulare-liste', { lang, ...mainArea(page), highlight: create })

        await create.click()
        const dialog = page.getByRole('dialog')
        await dialog.waitFor()
        const next = page.getByTestId('widget-create-next')
        await shot(page, 'meldeformulare-typ', { lang, clip: dialog, highlight: page.getByTestId('widget-type-card-report_form') })

        await next.click()
        await dialog.locator('#widget-form-name').fill(tx.name)
        await shot(page, 'meldeformulare-allgemein', { lang, clip: dialog })

        await next.click()
        await page.getByTestId('widget-report-kind-nest_report').waitFor()
        await shot(page, 'meldeformulare-inhalt', { lang, clip: dialog })

        await next.click()
        await dialog.locator('#widget-form-domains').fill('www.demo-imkerverein.example')
        await shot(page, 'meldeformulare-domains', { lang, clip: dialog })

        await next.click()
        await page.getByTestId('widget-create-submit').waitFor()
        await shot(page, 'meldeformulare-design', { lang, clip: dialog })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        // Edit dialog of the demo form: "Allgemein" tab holds status and embed key.
        await page.getByTestId(`widget-edit-${FORM}`).click()
        await dialog.waitFor()
        await page.getByTestId('widget-tab-general').click()
        const status = page.getByTestId('widget-status-target')
        // Scroll the "Verwaltung" section (status + embed key) into view; the
        // select stays closed (its list would overflow the dialog).
        await page.getByTestId('widget-rotate-key').scrollIntoViewIfNeeded()
        await shot(page, 'meldeformulare-status', { lang, clip: dialog, highlight: status })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        expectShots(lang, SHOTS, since)
    })
})
