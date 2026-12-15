import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";

const PAGE = "/sense/montage.html";
type Eintrag = { id: string; text: string };
const wissen = new Map<string, Eintrag>(
  (JSON.parse(readFileSync(new URL("../../poc/public/artefakte/knowledge.de.json", import.meta.url), "utf8")) as Eintrag[])
    .map((e) => [e.id, e]),
);
const fixture = readFileSync(new URL("../../tests/fixtures/dialog-beispiel.json", import.meta.url), "utf8");

/** Every URL the page or its workers request. */
function protokoll(page: Page): string[] {
  const urls: string[] = [];
  page.context().on("request", (r) => urls.push(r.url()));
  return urls;
}

async function oeffne(page: Page) {
  await page.getByRole("button", { name: "Chat öffnen" }).click();
  const panel = page.getByRole("dialog", { name: "Hivora-Assistent", exact: true });
  await expect(panel).toBeVisible();
  await expect(panel.locator("[data-beta]")).toHaveText("Beta");
  await expect(panel.locator("[data-hinweis]")).toHaveText("Beta – Antworten können falsch sein. Im Zweifel gilt die Dokumentation.");
  await expect(panel.locator(".hv-chip").first()).toBeVisible({ timeout: 60_000 }); // loaded
  return panel;
}

async function frage(page: Page, text: string) {
  const feld = page.getByLabel("Deine Frage");
  await feld.fill(text);
  await feld.press("Enter");
}

test("button first, widget on click, tiers, no foreign requests", async ({ page, baseURL }) => {
  const urls = protokoll(page);
  await page.goto(PAGE);
  const knopf = page.getByRole("button", { name: "Chat öffnen" });
  await expect(knopf).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(urls.filter((u) => /widget\.(js|css)|worker-hybrid|artefakte\//.test(u))).toEqual([]);
  await expect(page.locator("#hv-chat-panel")).toHaveCount(0);
  const vorKlick = urls.length;

  const panel = await oeffne(page);
  await expect(page.getByLabel("Deine Frage")).toBeFocused();

  await frage(page, "powerbank geht aus");
  // Pseudo-thinking: indicator first (sending blocked, input usable), then the answer replaces it.
  const denkt = panel.locator("[data-denkt]");
  await expect(denkt).toBeVisible();
  await expect(denkt).toContainText("Ich schaue nach");
  await expect(panel.getByRole("button", { name: "Senden" })).toBeDisabled();
  await expect(page.getByLabel("Deine Frage")).toBeEnabled();
  const antwort = panel.locator("[data-eintrag]").last();
  await expect(antwort).toBeVisible({ timeout: 60_000 });
  await expect(denkt).toHaveCount(0);
  await expect(panel.getByRole("button", { name: "Senden" })).toBeEnabled();
  const id = (await antwort.getAttribute("data-eintrag"))!;
  expect(id).toContain("powerbank");
  const ersterSatz = wissen.get(id)!.text.replace(/\*\*[^*]+\*\*\s*/g, "").split(/[.\n]/)[0].trim();
  await expect(antwort.locator(".hv-text")).toContainText(ersterSatz);
  await expect(antwort.locator("a.hv-quelle")).toHaveAttribute("href", /^\.\.\/(search\.html\?q=|[a-z].*\.html)/);

  await frage(page, "Wie wird das Wetter morgen?");
  const weissNicht = panel.locator("[data-unbekannt]");
  await expect(weissNicht).toContainText("Das weiß ich leider nicht");
  await expect(weissNicht.locator("a")).toHaveAttribute("href", "../search.html?q=Wie%20wird%20das%20Wetter%20morgen%3F");

  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(page.getByRole("button", { name: "Chat öffnen" })).toBeFocused();

  // The widget fetches same-origin files only. The page itself (before the click) loads Inter from
  // Google Fonts through Shibuya's webfonts partial; that predates the widget and is tolerated here.
  const origin = new URL(baseURL!).origin;
  const fremd = (u: string) => !u.startsWith(origin) && !u.startsWith("data:") && !u.startsWith("blob:");
  expect(urls.slice(vorKlick).filter(fremd)).toEqual([]);
  expect(urls.slice(0, vorKlick).filter(fremd).filter((u) => !/^https:\/\/fonts\.(googleapis|gstatic)\.com\//.test(u))).toEqual([]);
});

test("guided dialog chip appears only with a dialog and runs on dialog.ts", async ({ page }) => {
  await page.route("**/artefakte/dialoge.de.json", (r) => r.fulfill({ contentType: "application/json", body: `[${fixture}]` }));
  await page.route("**/artefakte/dialoge.entwurf.json", (r) => r.fulfill({ status: 404, body: "" }));
  await page.goto(PAGE);
  const panel = await oeffne(page);
  await panel.getByRole("button", { name: "Locktopf ist offline – geführte Fehlersuche" }).click();
  await expect(panel.locator("[data-frage]").last()).toContainText("Ist bei deinem Locktopf gerade Nacht");
  await expect(panel.locator("[data-entwurf]")).toHaveCount(0);
  await panel.getByRole("button", { name: "Nein" }).click();
  await expect(panel.locator("[data-frage]").last()).toContainText("Strom versorgt");
  await panel.getByRole("button", { name: "Powerbank" }).click();
  await expect(panel.locator('[data-eintrag="faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun"]')).toBeVisible();
});

test("no dialog: no guided-troubleshooting chip", async ({ page }) => {
  await page.route("**/artefakte/dialoge.de.json", (r) => r.fulfill({ contentType: "application/json", body: "[]" }));
  await page.route("**/artefakte/dialoge.entwurf.json", (r) => r.fulfill({ status: 404, body: "" }));
  await page.goto(PAGE);
  const panel = await oeffne(page);
  await expect(panel.getByRole("button", { name: /geführte Fehlersuche/ })).toHaveCount(0);
});

test("draft dialogs are labelled Entwurf", async ({ page }) => {
  await page.route("**/artefakte/dialoge.de.json", (r) => r.fulfill({ contentType: "application/json", body: "[]" }));
  await page.route("**/artefakte/dialoge.entwurf.json", (r) => r.fulfill({ contentType: "application/json", body: `[${fixture}]` }));
  await page.goto(PAGE);
  const panel = await oeffne(page);
  await panel.getByRole("button", { name: /geführte Fehlersuche/ }).click();
  await expect(panel.locator("[data-entwurf]")).toHaveText("Entwurf");
});

test("narrow screens get a full-width sheet", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 800 });
  await page.goto(PAGE);
  const panel = await oeffne(page);
  const box = (await panel.boundingBox())!;
  expect(box.width).toBe(390);
  expect(box.x).toBe(0);
});

test("reduced motion: static dots", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(PAGE);
  const panel = await oeffne(page);
  await frage(page, "Wie wird das Wetter morgen?");
  const punkt = panel.locator("[data-denkt] .hv-punkte span").first();
  await expect(punkt).toBeVisible();
  expect(await punkt.evaluate((e) => getComputedStyle(e).animationName)).toBe("none");
  await expect(panel.locator("[data-unbekannt]")).toBeVisible();
  await expect(panel.locator("[data-denkt]")).toHaveCount(0);
});

/** A worker that loads fine and answers every recognition with an error reply. */
const FEHLER_WORKER = `self.onmessage = (ev) => {
  const m = ev.data;
  if (m.typ === "laden") postMessage({ typ: "geladen", bytes: 0 });
  else if (m.typ === "erkenne") postMessage({ typ: "fehler", id: m.id, meldung: "kaputt" });
};`;

test("a worker error shows a short error bubble and releases sending", async ({ page }) => {
  await page.context().route("**/worker-hybrid.js", (r) => r.fulfill({ contentType: "text/javascript", body: FEHLER_WORKER }));
  await page.goto(PAGE);
  const panel = await oeffne(page);
  await frage(page, "powerbank geht aus");
  const fehler = panel.locator("[data-fehler]");
  await expect(fehler).toHaveText("Da ist etwas schiefgegangen. Versuch es bitte noch einmal.", { timeout: 15_000 });
  await expect(panel.locator("[data-denkt]")).toHaveCount(0);
  await expect(panel.getByRole("button", { name: "Senden" })).toBeEnabled();
  await frage(page, "noch einmal");
  await expect(fehler).toHaveCount(2, { timeout: 15_000 });
});

test("a failed start is retried when the panel is opened again", async ({ page }) => {
  let versuche = 0;
  await page.route("**/artefakte/stufen.json", (r) => (++versuche === 1 ? r.fulfill({ status: 503, body: "" }) : r.fallback()));
  await page.goto(PAGE);
  await page.getByRole("button", { name: "Chat öffnen" }).click();
  const panel = page.getByRole("dialog", { name: "Hivora-Assistent", exact: true });
  await expect(panel.locator("[data-fehler]")).toContainText("Ich konnte mein Wissen gerade nicht laden");
  await panel.getByRole("button", { name: "Chat schließen" }).click();
  await page.getByRole("button", { name: "Chat öffnen" }).click();
  await expect(panel.locator(".hv-chip").first()).toBeVisible({ timeout: 60_000 });
  expect(versuche).toBe(2);
  await frage(page, "powerbank geht aus");
  await expect(panel.locator("[data-eintrag]").last()).toBeVisible({ timeout: 60_000 });
});

test("live build (no HIVORA_CHATBOT_ENTWURF): no draft dialog and no Entwurf label", async ({ page, request }) => {
  const entwurf = await request.get("/_static/chatbot/artefakte/dialoge.entwurf.json");
  test.skip(entwurf.ok(), "this build includes local draft dialogs (HIVORA_CHATBOT_ENTWURF=1)");
  await page.goto(PAGE);
  const panel = await oeffne(page);
  await expect(panel).not.toContainText("Entwurf");
  await expect(panel.locator("[data-entwurf]")).toHaveCount(0);
});
