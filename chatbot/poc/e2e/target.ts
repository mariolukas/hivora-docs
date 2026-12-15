// Where the PoC page is served. Default: the local server from playwright.config.ts.
// POC_URL points at a built copy (e.g. http://127.0.0.1:8000/_static/chatbot-poc/).
// POC_RESULTS_DIR redirects the measurement JSON (default poc/ergebnisse, committed).
const raw = process.env.POC_URL;
export const PAGE = raw ? new URL("index.html", raw.endsWith("/") ? raw : `${raw}/`).href : "/index.html";
export const ORIGIN: string | undefined = raw ? new URL(PAGE).origin : undefined;
export const RESULTS_DIR = process.env.POC_RESULTS_DIR ?? "poc/ergebnisse";
