import { mkdirSync, writeFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { ORIGIN, PAGE, RESULTS_DIR } from "./target";

const NAMES = ["minisearch", "neo", "embedding", "hybrid"];

test("PoC page measures the four recognizers", async ({ page, browserName }, info) => {
  const origin = ORIGIN ?? new URL(info.project.use.baseURL as string).origin;
  const foreign: string[] = [];
  page.on("request", (req) => {
    const url = req.url();
    if (url.startsWith("data:") || url.startsWith("blob:") || url.startsWith("about:")) return;
    if (new URL(url).origin !== origin) foreign.push(url);
  });

  // The 4x CPU throttle applies to the "chromium" project only.
  const throttled = info.project.name === "chromium";
  // Playwright's CDP session throttles the page (main thread) only: CDP rejects
  // Emulation.setCPUThrottlingRate on worker targets ("only supported for pages"), so the
  // recognizers in the workers run at full speed. See the PoC report.
  if (browserName === "chromium" && throttled) {
    const cdp = await page.context().newCDPSession(page);
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  }

  await page.goto(PAGE);
  await page.getByRole("button", { name: "Test starten" }).click();
  await page.waitForFunction(() => (window as any).__pocErgebnis, undefined, { timeout: 540_000 });
  const ergebnis = await page.evaluate(() => (window as any).__pocErgebnis);

  expect(Object.keys(ergebnis.varianten).sort()).toEqual([...NAMES].sort());
  for (const name of NAMES) {
    const v = ergebnis.varianten[name];
    expect(v.top1, name).toBeGreaterThanOrEqual(0);
    expect(v.top1, name).toBeLessThanOrEqual(1);
    expect(v.top3, name).toBeGreaterThanOrEqual(v.top1);
    expect(v.medianMs, name).toBeGreaterThanOrEqual(0);
    expect(v.schwelle, name).toBeGreaterThanOrEqual(0);
    expect(v.schwelle, name).toBeLessThanOrEqual(1);
  }
  expect(foreign, "requests to a foreign origin").toEqual([]);

  const out = {
    ...ergebnis,
    browser: info.project.name,
    cpuDrosselung: throttled ? 4 : 1,
    drosselungArbeiter: false,
    userAgent: await page.evaluate(() => navigator.userAgent),
  };
  mkdirSync(RESULTS_DIR, { recursive: true });
  writeFileSync(`${RESULTS_DIR}/${info.project.name}.json`, JSON.stringify(out, null, 1));
});
