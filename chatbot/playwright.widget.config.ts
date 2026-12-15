import { defineConfig, devices } from "@playwright/test";

// e2e of the docs chat widget against a built docs folder (Chromium only). Build it first:
//   HIVORA_CHATBOT=1 ../.venv/bin/sphinx-build -W -a -b html ../docs ../docs/_build/html
// WIDGET_HTML points at another build output.
const PORT = 8794;
const HTML = process.env.WIDGET_HTML ?? "../docs/_build/html";

export default defineConfig({
  testDir: "widget/e2e",
  timeout: 120_000,
  workers: 1,
  reporter: "list",
  use: { baseURL: `http://127.0.0.1:${PORT}` },
  webServer: {
    command: `python3 -m http.server ${PORT} --bind 127.0.0.1 --directory ${HTML}`,
    url: `http://127.0.0.1:${PORT}/index.html`,
    reuseExistingServer: false,
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
