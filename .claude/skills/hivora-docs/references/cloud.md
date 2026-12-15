# Cloud screenshots (Hivora Cloud)

Guides live in `docs/cloud/{index,konto,ueberblick,locktoepfe,sichtungen,verein,nester,meldeformulare,formular-einbinden,workshop-locktoepfe}.md`.
Their screenshots are produced by Playwright flows in `generators/cloud/` and
written to `docs/_assets/cloud/{de,en}/<name>.webp`. Pages reference them
neutrally (`/_assets/cloud/<name>.webp`); the EN build picks `en/`.

## Environment

- Local hivora-cloud dev stack only (`docker compose up` in hivora-cloud):
  frontend `http://localhost:5173`, backend `http://localhost:8000`, MinIO `:9000`,
  MailHog `:8025`. Override with `DOCS_BASE_URL`, `DOCS_BACKEND_URL`,
  `DOCS_MEDIA_URL`. The guard (`lib/guard.ts`) refuses any host other than
  exactly `localhost`/`127.0.0.1`, and `shot()` re-checks the page URL.
- Demo data from the seed (idempotent, only creates):

  ```bash
  cd generators/cloud
  python3 seed/demo_seed.py --backend http://localhost:8000
  ```

  Users (password `DOCS_DEMO_PASSWORD`, default `HivoraDemo-2026!`):
  `demo@hivora.example` (admin of club "Hivora Demo-Verein", owns Demo Sense 1-3
  with 10 sightings), `docs-demo@hivora.example` (plain club member),
  `neu-demo@hivora.example` (new account, no plan chosen: first login shows the
  plan picker; flows must never pick a plan for it),
  `werkstatt-demo@hivora.example` (role `workshop_organizer` in the demo club;
  minted the open workshop pool `Demo-Workshop 1..4` with the fictional Wi-Fi
  `Demo-Workshop-WLAN` / `Beispiel-Passwort`; 1 and 2 are ticked "provisioniert").
  The demo club also has fictional master data, the active report form
  `Demo-Vereinswebsite` (domains `www.demo-imkerverein.example`, `localhost`) and
  four nests `Demo-Nest A..D`: A open and unclaimed (citizen report through the
  form, e-mail not verified), B in progress by demo, C in progress by docs-demo,
  D removed (done). The nest list does not show descriptions; flows find the rows
  by their reverse-geocoded place (Walzbachtal, 76356 Berghausen, 75045
  Jöhlingen, 76327 Berghausen).
- Capture settings: 1440x900, light theme, deviceScaleFactor 1, cookie banner
  suppressed, OTP reminder bar hidden for the shot (`hideMfaBanner`, default on).
- Sighting images are presigned MinIO URLs on the backend's
  `S3_EXTERNAL_ENDPOINT_URL`. On a dev machine that is often a stale LAN IP;
  `flows/support.ts` serves such `:9000` requests from the local MinIO.
- Not capturable locally: the map (`/live-map`), because the backend map proxy
  has no tile upstream (style request returns 502). The same applies to every
  embedded map (nest dialog, create wizard step 1, widget location step): crop
  shots above them.
- The local nginx frontend on :5173 does not proxy `/api`, so the one-line
  widget snippet (API address derived from the script URL) does not load
  locally. `flows/formular-einbinden.spec.ts` embeds the "Erweitert" snippet,
  which names the API address, into `fixtures/demo-verein.html` (fictional club
  site, served on localhost by `serveFixture()`).
- While a Radix select is open, the surrounding dialog is `aria-hidden`:
  `getByRole('dialog')` no longer matches. Clip with
  `page.locator('[role="dialog"]')` instead.

## Flow scripts

One spec per guide in `generators/cloud/flows/`, each looping over `de` and `en`
(`for (const lang of LANGS) test.describe(...)`; Playwright has no
`describe.each`). The header comment lists the guide and every screenshot point.

| Flow | User | Shots |
|---|---|---|
| `konto.spec.ts` | anonymous, neu-demo, docs-demo | `konto-registrieren`, `konto-anmelden`, `konto-nutzung-waehlen`, `konto-einstellungen`, `konto-sicherheit`, `konto-sprache` |
| `ueberblick.spec.ts` | docs-demo | `ueberblick-dashboard`, `ueberblick-benutzermenue` |
| `locktoepfe.spec.ts` | demo | `locktoepfe-liste`, `locktoepfe-hinzufuegen`, `locktoepfe-uebernehmen`, `locktoepfe-anpassen`, `locktoepfe-offline-betrieb`, `locktoepfe-statistik` |
| `sichtungen.spec.ts` | demo, docs-demo | `sichtungen-liste`, `sichtungen-bild` (EN only; DE is a real sighting screenshot, keep it), `sichtungen-einzelsichtungen` |
| `verein.spec.ts` | demo | `verein-mitglieder`, `verein-mitglied-hinzufuegen` |
| `nester.spec.ts` | docs-demo, demo | `nester-liste`, `nester-filter`, `nester-uebersicht`, `nester-neststatus`, `nester-bearbeitungsstatus`, `nester-abgeschlossen`, `nester-anlegen` |
| `meldeformulare.spec.ts` | demo | `meldeformulare-liste`, `-typ`, `-allgemein`, `-inhalt`, `-domains`, `-design`, `-status` |
| `formular-einbinden.spec.ts` | demo | `formular-einbinden-dialog`, `formular-einbinden-vorschau`, `formular-einbinden-webseite` |
| `workshop-locktoepfe.spec.ts` | werkstatt-demo, anonymous | `workshop-pool-menue`, `-minten`, `-flashen`, `-liste`, `-filter`, `workshop-uebernehmen`; de only: `workshop-etikett-dymo`, `workshop-etiketten-a4` (rendered from the exported label PDFs) |

Building blocks:

- `startSession(page, lang, user?)` (`flows/support.ts`): guard, `preparePage`,
  media route, login, `setUiLanguage` (also sets the profile language).
- `settle(page)`: network idle, no spinner/skeleton, no toast. Call after every
  navigation and before `shot()`.
- `shot(page, name, { lang, highlight?, clip?, clipMargin?, clipMaxHeight?, hideMfaBanner? })`
  (`lib/capture.ts`). Use `highlight` for the click target of a step. Use
  `...mainArea(page)` (main content, no sidebar) for pages captured as the club
  admin `demo`, whose sidebar shows a platform section that the guides do not
  document; use `clip: dialog` for dialogs. `shot()` fails on a visible error toast.
- `expectShots(lang, names, since)` at the end of each test.
- `shot(..., { hide: [locator] })` makes elements invisible for the shot only
  (e.g. the "API vunknown" line of the local stack: `aside p` with
  `/^API\sv/`, the space is a `&nbsp;`). It fails if a locator matches nothing.
- `pdfPageToWebp(pdf, name, opts)` (`lib/pdf.ts`) renders one page of a PDF
  downloaded through the UI (labels) with Ghostscript (`gs` must be installed;
  headless Chromium cannot render PDFs), optionally cropped in mm and framed.
- `serveFixture(file, values)`: serves `fixtures/<file>` on localhost with
  `{{KEY}}` placeholders filled in; `close()` it in a `finally`.
- Flows never change data: forms are filled but not sent, dialogs are cancelled.
- `page.request` shares cookies with the page: logging in through it logs the
  page in too. For API lookups in a flow that must stay logged out (the claim
  page auto-claims as soon as a session exists) use the separate `request`
  fixture, and block `**/api/v1/my/traps/claim` in such flows.
- No USB hardware and no firmware in the local stack: the flash dialog shows
  "Installation starten" disabled there, so `workshop-pool-flashen` is cropped
  above the dialog footer. Never start a flash from a flow.

## Re-recording

```bash
cd generators/cloud
npm ci                       # first time
python3 seed/demo_seed.py    # safe to repeat
npx playwright test          # tests/ (hermetic) + flows/ (live stack), ~2-4 min
npx playwright test flows/locktoepfe.spec.ts   # one guide
npm run typecheck
```

Then look at every changed image (personal data, error toasts, spinners, empty
states, half-loaded charts) before committing the `.webp` files. Update
`gilt_fuer` and `stand` on the pages you checked against the new UI.

## Start-page overview image

`docs/_assets/allgemein/<lang>/overview.webp` is composed from real material by
`npm run overview` (`overview/build.mjs`): the dashboard screenshot
(`cloud/<lang>/ueberblick-dashboard.webp`), the transparent Sense render
(`sense/de/montage/produktbild.webp`, from generators/cad) and the app detection
screen (`app/<lang>/sichtung-erkannt.webp`). Re-run it after re-recording the
dashboard or re-rendering the product; look at both languages before committing.

## Adding a new guide

1. Read the feature in hivora-cloud (`docker/hivora-frontend/src/App.tsx` for the
   route, `src/features/*` for the page) and take the exact labels from
   `src/i18n/locales/{de,en}.json`.
2. Create `flows/<slug>.spec.ts` with the header comment (guide path, user,
   screenshot points), a `TEXT` map for language-specific labels, and
   `expectShots` at the end. Prefer roles/labels/test ids as selectors.
3. Run the flow, look at each image, adjust clip/highlight.
4. Write `docs/cloud/<slug>.md` (frontmatter `produkt: cloud`,
   `gilt_fuer: "Hivora Cloud <frontend version>"`), add it to the toctree and the
   link list in `docs/cloud/index.md`, then translate (SKILL.md, Translation)
   using the EN labels from `en.json`.
5. Describe only what the flow or the frontend code confirms; list anything
   unclear as an open question.
