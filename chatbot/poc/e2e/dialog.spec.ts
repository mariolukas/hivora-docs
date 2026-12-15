import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { PAGE } from "./target";

// The committed dialoge.de.json is built from the public excerpt (no dialog is public yet), and
// dialoge.entwurf.json is a local opt-in. Serve the shared test fixture instead of both.
const fixture = readFileSync(new URL("../../tests/fixtures/dialog-beispiel.json", import.meta.url), "utf8");

test("dialog with quick replies, free-text fallback and a complete path", async ({ page }) => {
  await page.route("**/artefakte/dialoge.de.json", (r) => r.fulfill({ contentType: "application/json", body: `[${fixture}]` }));
  await page.route("**/artefakte/dialoge.entwurf.json", (r) => r.fulfill({ status: 404, body: "" }));

  await page.goto(PAGE);
  await page.getByRole("button", { name: "Dialog ausprobieren" }).click();
  const verlauf = page.locator("#dialog-verlauf");
  const optionen = page.locator("#dialog-optionen");
  await expect(page.locator("#dialog-titel")).toHaveText("Dialog: Locktopf wird offline angezeigt");
  await expect(page.locator("#dialog-entwurf")).toBeHidden();
  await expect(verlauf.locator("[data-frage]").last()).toContainText("Ist bei deinem Locktopf gerade Nacht");

  await optionen.getByRole("button", { name: "Nein" }).click();
  await expect(verlauf.locator("[data-frage]").last()).toContainText("Wie wird dein Locktopf mit Strom versorgt?");

  // Free text without an option match goes to the hybrid recognizer; the step stays.
  const feld = page.getByLabel("Deine Antwort");
  await feld.fill("was kostet die app");
  await feld.press("Enter");
  await expect(verlauf.locator('[data-eintrag="faq/kostet-die-app-etwas"]')).toBeVisible({ timeout: 60_000 });
  await expect(verlauf.locator("[data-frage]").last()).toContainText("Strom versorgt");

  await feld.fill("xyzzy qwrt");
  await feld.press("Enter");
  await expect(verlauf.locator("[data-unbekannt]")).toBeVisible();

  await optionen.getByRole("button", { name: "Powerbank" }).click();
  await expect(verlauf.locator('[data-eintrag="faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun"]')).toBeVisible();
  await expect(verlauf.locator("[data-frage]").last()).toContainText("Hat sich am WLAN etwas geändert");

  await feld.fill("nee");
  await feld.press("Enter");
  await expect(verlauf.locator('[data-eintrag="problem/locktopf-ist-im-wlan-aber-auf-hivora-eu-kommt-nichts-an"]')).toBeVisible();
  await expect(verlauf.locator("[data-ende]")).toBeVisible();
});

test("draft dialogs are labelled Entwurf", async ({ page }) => {
  await page.route("**/artefakte/dialoge.de.json", (r) => r.fulfill({ contentType: "application/json", body: "[]" }));
  await page.route("**/artefakte/dialoge.entwurf.json", (r) => r.fulfill({ contentType: "application/json", body: `[${fixture}]` }));
  await page.goto(PAGE);
  await page.getByRole("button", { name: "Dialog ausprobieren" }).click();
  await expect(page.locator("#dialog-entwurf")).toBeVisible();
  await expect(page.locator("#dialog-entwurf")).toHaveText("Entwurf");
});

test("no dialog: the page says so", async ({ page }) => {
  await page.route("**/artefakte/dialoge.entwurf.json", (r) => r.fulfill({ status: 404, body: "" }));
  await page.goto(PAGE);
  await page.getByRole("button", { name: "Dialog ausprobieren" }).click();
  await expect(page.locator("#dialog-status")).toContainText("noch kein Dialog freigegeben");
  await expect(page.locator("#dialog")).toBeHidden();
});
