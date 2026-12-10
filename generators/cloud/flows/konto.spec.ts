/**
 * Guide: docs/cloud/konto.md – Konto anlegen, anmelden, Nutzungsart, Kontoeinstellungen.
 *
 * Screenshot points (docs/_assets/cloud/<lang>/):
 *   konto-registrieren        /signup, form filled with a fictional person, submit highlighted (not sent)
 *   konto-anmelden            /login, e-mail filled, "Anmelden" highlighted
 *   konto-nutzung-waehlen     /choose-plan after the first login of neu-demo (no plan is picked)
 *   konto-einstellungen       /account/settings/profile (member), main area
 *   konto-sicherheit          /account/settings/security, password + OTP cards
 *   konto-sprache             /account/settings/preferences, language card
 */
import { test } from '@playwright/test'

import { shot } from '../lib/capture'
import { cardOf, expectShots, LANGS, mainArea, settle, startSession, USERS } from './support'

const SHOTS = [
    'konto-registrieren',
    'konto-anmelden',
    'konto-nutzung-waehlen',
    'konto-einstellungen',
    'konto-sicherheit',
    'konto-sprache',
]

const TEXT = {
    de: { userGroup: 'Imker/in' },
    en: { userGroup: 'Beekeeper' },
} as const

for (const lang of LANGS) test.describe(`Konto (${lang})`, () => {
    test('signup, login, plan picker, settings', async ({ page }) => {
        const since = Date.now()
        const tx = TEXT[lang]

        // Registrieren – the form is filled but never submitted.
        await startSession(page, lang)
        await page.goto('/signup')
        await settle(page)
        await page.locator('#first-name').fill('Erika')
        await page.locator('#last-name').fill('Muster')
        await page.locator('#email').fill('erika.muster@hivora.example')
        await page.locator('#password').fill('Beispiel-Passwort-2026')
        await page.locator('#password-confirm').fill('Beispiel-Passwort-2026')
        await page.getByTestId('signup-user-group').click()
        await page.getByRole('option', { name: tx.userGroup, exact: true }).click()
        await page.getByTestId('signup-privacy-accept').click()
        await shot(page, 'konto-registrieren', { lang, highlight: page.getByTestId('signup-submit') })

        // Anmelden
        await page.goto('/login')
        await settle(page)
        await page.getByTestId('login-email').fill('erika.muster@hivora.example')
        await shot(page, 'konto-anmelden', { lang, highlight: page.getByTestId('login-submit') })

        // Erste Anmeldung: Nutzungsart wählen (neu-demo never picks a plan).
        await page.context().clearCookies()
        await startSession(page, lang, USERS.fresh)
        await page.goto('/choose-plan')
        await settle(page)
        // The four plan cards with their buttons (heading scrolled away).
        await page.evaluate(() => window.scrollTo(0, 230))
        await shot(page, 'konto-nutzung-waehlen', { lang, clip: page.locator('div.grid.xl\\:grid-cols-4') })

        expectShots(lang, SHOTS.slice(0, 3), since)
    })

    test('account settings', async ({ page }) => {
        const since = Date.now()
        await startSession(page, lang, USERS.member)

        await page.goto('/account/settings/profile')
        await settle(page)
        await shot(page, 'konto-einstellungen', { lang, ...mainArea(page) })

        await page.goto('/account/settings/security')
        await settle(page)
        const otpToggle = page.getByTestId('otp-toggle')
        await shot(page, 'konto-sicherheit', { lang, clip: cardOf(page, otpToggle), highlight: otpToggle })

        await page.goto('/account/settings/preferences')
        await settle(page)
        await shot(page, 'konto-sprache', { lang, ...mainArea(page) })

        expectShots(lang, SHOTS.slice(3), since)
    })
})
