// Compose the docs start-page overview image from real material:
//   - Hivora Cloud: dashboard screenshot from the capture flows (demo tenant)
//   - Hivora Sense: transparent product render from generators/cad (produktbild)
//   - HornetLog App: detection screen of the app
// One image per language: docs/_assets/allgemein/<lang>/overview.webp.
// Inputs are resolved like the docs resolve images: <lang> folder first, then de.
//
// Usage (from generators/cloud): npm run overview [-- de en]
import { chromium } from '@playwright/test';
import sharp from 'sharp';
import { existsSync, mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const assets = join(here, '..', '..', '..', 'docs', '_assets');
const WIDTH = 1600;
const HEIGHT = 1000;

const INPUTS = {
  cloud: ['cloud', 'ueberblick-dashboard.webp'],
  sense: ['sense', 'montage/produktbild.webp'],
  app: ['app', 'sichtung-erkannt.webp'],
};

function resolve(lang, [product, name]) {
  for (const l of [lang, 'de']) {
    const p = join(assets, product, l, name);
    if (existsSync(p)) return p;
  }
  throw new Error(`overview: input missing for ${lang}: ${product}/<lang>/${name}`);
}

// The render's shadow catcher leaves a faint alpha haze over the whole floor; its
// edge shows as a light box on the gradient. Below this alpha a pixel is cleared.
const ALPHA_FLOOR = 12;

async function dataUri(path, { clearHaze = false } = {}) {
  let img = sharp(readFileSync(path)).ensureAlpha();
  if (clearHaze) {
    const { data, info } = await img.raw().toBuffer({ resolveWithObject: true });
    for (let i = 3; i < data.length; i += 4) if (data[i] < ALPHA_FLOOR) data[i] = 0;
    img = sharp(data, { raw: info });
  }
  const png = await img.png().toBuffer();
  return `data:image/png;base64,${png.toString('base64')}`;
}

function page({ cloud, sense, app }) {
  return `<!doctype html><html><head><meta charset="utf-8"><style>
  html,body{margin:0;width:${WIDTH}px;height:${HEIGHT}px;overflow:hidden}
  body{background:radial-gradient(ellipse at 40% 45%,#fdfcf9 0%,#f6f5f1 60%,#efede6 100%);
       font-family:system-ui,sans-serif;position:relative}
  .browser{position:absolute;left:500px;top:48px;width:1060px;border-radius:14px;overflow:hidden;
           background:#fff;box-shadow:0 24px 60px rgba(43,42,39,.18),0 2px 6px rgba(43,42,39,.08)}
  .bar{height:34px;background:#ecebe6;display:flex;align-items:center;gap:8px;padding:0 14px}
  .bar i{width:12px;height:12px;border-radius:50%;background:#d6d3cb;display:block}
  .browser img{display:block;width:100%}
  .sense{position:absolute;left:10px;top:290px;width:660px;
         -webkit-mask-image:radial-gradient(ellipse 50% 50% at 50% 50%,#000 70%,transparent 100%);
                 mask-image:radial-gradient(ellipse 50% 50% at 50% 50%,#000 70%,transparent 100%)}
  .phone{position:absolute;left:1250px;top:300px;width:280px;padding:11px;border-radius:44px;
         background:#1d1d1f;box-shadow:0 28px 60px rgba(43,42,39,.28)}
  .phone img{display:block;width:100%;border-radius:34px}
  </style></head><body>
  <div class="browser"><div class="bar"><i></i><i></i><i></i></div><img src="${cloud}"></div>
  <img class="sense" src="${sense}">
  <div class="phone"><img src="${app}"></div>
  </body></html>`;
}

const langs = process.argv.slice(2).length ? process.argv.slice(2) : ['de', 'en'];
const browser = await chromium.launch();
try {
  for (const lang of langs) {
    const html = page({
      cloud: await dataUri(resolve(lang, INPUTS.cloud)),
      sense: await dataUri(resolve(lang, INPUTS.sense), { clearHaze: true }),
      app: await dataUri(resolve(lang, INPUTS.app)),
    });
    const tab = await browser.newPage({ viewport: { width: WIDTH, height: HEIGHT } });
    await tab.setContent(html, { waitUntil: 'load' });
    const shot = await tab.screenshot({ type: 'png' });
    await tab.close();
    const out = join(assets, 'allgemein', lang, 'overview.webp');
    mkdirSync(dirname(out), { recursive: true });
    await sharp(shot).webp({ quality: 88 }).toFile(out);
    console.log(`[overview] ${out}`);
  }
} finally {
  await browser.close();
}
