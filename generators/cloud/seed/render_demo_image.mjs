// Renders seed/assets/demo-capture.jpg: the placeholder "camera picture" the demo
// bait stations upload. Clearly labelled as a demo sample; no real photo.
// Usage: node seed/render_demo_image.mjs
import { chromium } from '@playwright/test'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const out = path.join(path.dirname(fileURLToPath(import.meta.url)), 'assets', 'demo-capture.jpg')
const html = `<!doctype html><html><body style="margin:0">
<div style="width:640px;height:480px;background:radial-gradient(circle at 40% 45%,#f6d58e,#b9822f 70%,#6b4518);
  display:flex;align-items:center;justify-content:center;font-family:Helvetica,Arial,sans-serif;position:relative">
  <svg width="300" height="220" viewBox="0 0 300 220">
    <ellipse cx="95" cy="110" rx="34" ry="30" fill="#2b1d0e"/>
    <ellipse cx="150" cy="110" rx="30" ry="24" fill="#3a2812"/>
    <ellipse cx="220" cy="110" rx="62" ry="34" fill="#e7a52c"/>
    <path d="M190 80 v60 M215 77 v66 M240 80 v60" stroke="#2b1d0e" stroke-width="9"/>
    <ellipse cx="150" cy="68" rx="70" ry="20" fill="rgba(255,255,255,.55)" transform="rotate(-18 150 68)"/>
    <ellipse cx="150" cy="152" rx="70" ry="20" fill="rgba(255,255,255,.45)" transform="rotate(18 150 152)"/>
  </svg>
  <div style="position:absolute;left:16px;bottom:14px;color:#fff;font-size:22px;font-weight:700;
    text-shadow:0 1px 3px rgba(0,0,0,.6)">Hivora Demo · sample image</div>
</div></body></html>`
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 640, height: 480 } })
await page.setContent(html)
await page.screenshot({ path: out, type: 'jpeg', quality: 80 })
await browser.close()
console.log(out)
