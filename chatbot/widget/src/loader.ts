// Loader of the docs chat widget (design 9.3), on every page of the preview build: only a
// floating button. The first click loads widget.css/widget.js, which then load the worker and
// the artifacts. Everything is fetched from the folder this script was served from.
type Api = { umschalten(): void };
declare global { interface Window { __hivoraChat?: Api } }

const ROBOTER =
  '<svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false" fill="none" ' +
  'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
  '<path d="M12 3v3"/><circle cx="12" cy="2.6" r="1" fill="currentColor"/>' +
  '<rect x="4" y="6" width="16" height="12" rx="3.5"/>' +
  '<circle cx="9" cy="11.5" r="1.4" fill="currentColor"/><circle cx="15" cy="11.5" r="1.4" fill="currentColor"/>' +
  '<path d="M9.5 15h5"/><path d="M2 11v3M22 11v3"/></svg>';

const STIL =
  ".hv-chat-knopf{position:fixed;right:20px;bottom:20px;z-index:1000;width:56px;height:56px;border-radius:50%;" +
  "border:0;display:grid;place-items:center;cursor:pointer;background:var(--accent-9,#f5930a);" +
  "color:var(--accent-contrast,#fff);box-shadow:0 4px 14px rgba(0,0,0,.25)}" +
  ".hv-chat-knopf:hover{background:var(--accent-10,#dc8409)}" +
  ".hv-chat-knopf:focus-visible{outline:3px solid var(--sy-c-link,#b45309);outline-offset:3px}" +
  "@media print{.hv-chat-knopf{display:none}}";

const basis = new URL(".", (document.currentScript as HTMLScriptElement).src).href;
let laden: Promise<void> | null = null;

function skript(src: string): Promise<void> {
  return new Promise((ok, fehler) => {
    const s = Object.assign(document.createElement("script"), { src, async: true });
    s.onload = () => ok();
    s.onerror = () => fehler(new Error(src));
    document.head.appendChild(s);
  });
}

function widgetLaden(knopf: HTMLButtonElement): Promise<void> {
  if (!laden) {
    const css = Object.assign(document.createElement("link"), { rel: "stylesheet", href: `${basis}widget.css` });
    document.head.appendChild(css);
    knopf.setAttribute("aria-busy", "true");
    laden = skript(`${basis}widget.js`).finally(() => knopf.removeAttribute("aria-busy"));
    laden.catch(() => { laden = null; });
  }
  return laden;
}

function start(): void {
  const stil = document.createElement("style");
  stil.textContent = STIL;
  document.head.appendChild(stil);
  const knopf = document.createElement("button");
  knopf.type = "button";
  knopf.className = "hv-chat-knopf";
  knopf.id = "hv-chat-knopf";
  knopf.setAttribute("aria-label", "Chat öffnen");
  knopf.setAttribute("aria-expanded", "false");
  knopf.dataset.basis = basis;
  knopf.innerHTML = ROBOTER;
  knopf.addEventListener("click", () => {
    void widgetLaden(knopf).then(() => window.__hivoraChat?.umschalten());
  });
  document.body.appendChild(knopf);
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
else start();

export {};
