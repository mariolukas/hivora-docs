// Bundle the docs chat widget into <out> (default docs/_static_chatbot/chatbot, served as
// _static/chatbot/ by a HIVORA_CHATBOT=1 build; committed, RTD has no Node):
// loader.js (on every page of a HIVORA_CHATBOT=1 build), widget.js + widget.css (first click),
// worker-hybrid.js (poc/src/worker.ts built for the hybrid recognizer, reused unchanged), and
// THIRD-PARTY-NOTICES.txt for the bundled packages and the base model.
// Usage: node widget/build.mjs [<out>]
import { build } from "esbuild";
import { fileURLToPath } from "node:url";
import { dirname, join, resolve } from "node:path";
import { bundledPackages, writeNotices } from "../tools/notices.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const out = resolve(process.argv[2] ?? join(here, "../../docs/_static_chatbot/chatbot"));
// Licence comments of bundled code go to <bundle>.LEGAL.txt next to it (none at the moment).
const common = { bundle: true, format: "iife", target: "es2022", minify: true, legalComments: "linked", metafile: true, logLevel: "warning" };

const results = [];
results.push(await build({ ...common, entryPoints: [join(here, "src/loader.ts")], outfile: join(out, "loader.js") }));
results.push(await build({ ...common, entryPoints: [join(here, "src/widget.ts")], outfile: join(out, "widget.js") }));
results.push(await build({ ...common, entryPoints: [join(here, "src/widget.css")], outfile: join(out, "widget.css") }));
results.push(await build({
  ...common,
  entryPoints: [join(here, "../poc/src/worker.ts")],
  outfile: join(out, "worker-hybrid.js"),
  define: { __VARIANTE__: JSON.stringify("hybrid") },
}));
writeNotices(out, bundledPackages(results));
