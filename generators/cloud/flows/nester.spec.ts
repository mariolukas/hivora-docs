/**
 * Guide: docs/cloud/nester.md – Nestmeldungen im Verein bearbeiten: Liste,
 * Filter, Übernehmen, Detailansicht, Nest-Status und Bearbeitungsstatus,
 * abgeschlossenes Nest, Nest selbst anlegen.
 *
 * Users: the club member docs-demo@hivora.example (list and filter, plain
 * member sidebar) and the club admin demo@hivora.example (dialogs, cropped).
 * Demo nests from the seed, found by their (reverse-geocoded) place:
 *   Demo-Nest A  Walzbachtal        open, unclaimed (citizen report via the demo form)
 *   Demo-Nest B  76356 Berghausen   in progress, claimed by demo
 *   Demo-Nest C  75045 Jöhlingen    in progress, claimed by docs-demo
 *   Demo-Nest D  76327 Berghausen   removed / done
 * Nothing is changed: no claim, selects are opened and closed with Escape, the
 * create wizard is filled but cancelled.
 * The local map has no tile upstream, so shots are cropped above map areas.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   nester-liste              /dashboard/nests as member, "Übernehmen" of Demo-Nest A highlighted
 *   nester-filter             filter card expanded
 *   nester-uebersicht         Demo-Nest B dialog, "Übersicht" tab (upper part)
 *   nester-neststatus         Demo-Nest B, "Nest-Status" select open
 *   nester-bearbeitungsstatus Demo-Nest B, "Bearbeitungsstatus" select open
 *   nester-abgeschlossen      Demo-Nest D dialog (removed / done), "Wieder öffnen" highlighted
 *   nester-anlegen            create wizard, step 2 "Allgemein" with a demo description
 */
import { test, type Page } from '@playwright/test'

import { shot } from '../lib/capture'
import { expectShots, LANGS, mainArea, settle, startSession, USERS } from './support'

const SHOTS_MEMBER = ['nester-liste', 'nester-filter']
const SHOTS_ADMIN = [
    'nester-uebersicht',
    'nester-neststatus',
    'nester-bearbeitungsstatus',
    'nester-abgeschlossen',
    'nester-anlegen',
]

const PLACE = { a: 'Walzbachtal', b: '76356 Berghausen', d: '76327 Berghausen' }

const TEXT = {
    de: {
        takeOver: 'Übernehmen',
        filters: 'Filter',
        edit: 'Bearbeiten',
        reopen: 'Wieder öffnen',
        newNest: 'Neues Nest',
        next: 'Weiter',
        description: 'Demo: Nest in einer Hecke am Feldweg, gut erreichbar.',
    },
    en: {
        takeOver: 'Take over',
        filters: 'Filters',
        edit: 'Edit',
        reopen: 'Reopen',
        newNest: 'New nest',
        next: 'Next',
        description: 'Demo: nest in a hedge along a field path, easy to reach.',
    },
} as const

function row(page: Page, place: string) {
    return page.locator('main tr', { hasText: place })
}

for (const lang of LANGS) test.describe(`Nester (${lang})`, () => {
    test('list and filter as club member', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.member)

        await page.goto('/dashboard/nests')
        await settle(page)
        const takeOver = row(page, PLACE.a).getByRole('button', { name: tx.takeOver })
        await shot(page, 'nester-liste', { lang, highlight: takeOver })

        await page.locator('main').getByText(tx.filters, { exact: true }).click()
        const filterCard = page.locator('main div.rounded-lg.border').filter({ has: page.locator('input') }).first()
        await filterCard.getByRole('checkbox').nth(1).waitFor()
        // Let the collapsible finish expanding before measuring the card.
        await page.waitForTimeout(600)
        await shot(page, 'nester-filter', { lang, clip: filterCard })

        expectShots(lang, SHOTS_MEMBER, since)
    })

    test('detail dialog, status selects, closed nest, create wizard as club admin', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]
        await startSession(page, lang, USERS.clubAdmin)

        await page.goto('/dashboard/nests')
        await settle(page)

        // Demo-Nest B (claimed by demo): overview with both status cards.
        await row(page, PLACE.b).getByRole('button', { name: tx.edit }).click()
        const dialog = page.getByRole('dialog')
        // While a select is open the dialog is aria-hidden, so getByRole() no longer finds it.
        const dialogBox = page.locator('[role="dialog"]')
        await dialog.waitFor()
        await settle(page)
        // Upper part only: header, tabs, contact buttons, status cards (the map below cannot load locally).
        await shot(page, 'nester-uebersicht', { lang, clip: dialog, clipMaxHeight: 440 })

        const [nestStatus, workflowStatus] = [dialog.getByRole('combobox').nth(0), dialog.getByRole('combobox').nth(1)]
        await nestStatus.click()
        await page.getByRole('listbox').waitFor()
        await shot(page, 'nester-neststatus', { lang, clip: dialogBox, clipMaxHeight: 565 })
        await page.keyboard.press('Escape')
        await page.getByRole('listbox').waitFor({ state: 'detached' })

        await workflowStatus.click()
        await page.getByRole('listbox').waitFor()
        await shot(page, 'nester-bearbeitungsstatus', { lang, clip: dialogBox, clipMaxHeight: 565 })
        await page.keyboard.press('Escape')
        await page.getByRole('listbox').waitFor({ state: 'detached' })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        // Demo-Nest D (removed): closed, offers "Wieder öffnen".
        await row(page, PLACE.d).getByRole('button', { name: tx.edit }).click()
        await dialog.waitFor()
        await settle(page)
        await shot(page, 'nester-abgeschlossen', {
            lang,
            clip: dialog,
            clipMaxHeight: 330,
            highlight: dialog.getByRole('button', { name: tx.reopen }),
        })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        // Create wizard: pick the position via the place search, then step 2.
        await page.getByRole('button', { name: tx.newNest }).click()
        await dialog.waitFor()
        await dialog.locator('#nest-wizard-place-search').fill('Walzbachtal')
        await dialog.getByRole('listbox').getByRole('button').first().click()
        await dialog.getByRole('button', { name: tx.next, exact: true }).click()
        await dialog.locator('textarea').first().fill(tx.description)
        await dialog.locator('#nest-wizard-height').fill('3')
        await shot(page, 'nester-anlegen', { lang, clip: dialog })
        await page.keyboard.press('Escape')
        await dialog.waitFor({ state: 'detached' })

        expectShots(lang, SHOTS_ADMIN, since)
    })
})
