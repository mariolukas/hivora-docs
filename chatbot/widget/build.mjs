// Bundle the docs chat widget into <out> (default docs/_static/chatbot; committed, RTD has no Node):
// loader.js (on every page of a HIVORA_CHATBOT=1 build), widget.js + widget.css (first click),
// worker-hybrid.js (poc/src/worker.ts built for the hybrid recognizer, reused unchanged).
// Usage: node widget/build.mjs [<out>]
import { build } from "esbuild";
import { fileURLToPath } from "node:url";
import { dirname, join, resolve } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const out = resolve(process.argv[2] ?? join(here, "../../docs/_static/chatbot"));
const common = { bundle: true, format: "iife", target: "es2022", minify: true, legalComments: "none", logLevel: "warning" };

await build({ ...common, entryPoints: [join(here, "src/loader.ts")], outfile: join(out, "loader.js") });
await build({ ...common, entryPoints: [join(here, "src/widget.ts")], outfile: join(out, "widget.js") });
await build({ ...common, entryPoints: [join(here, "src/widget.css")], outfile: join(out, "widget.css") });
await build({
  ...common,
  entryPoints: [join(here, "../poc/src/worker.ts")],
  outfile: join(out, "worker-hybrid.js"),
  define: { __VARIANTE__: JSON.stringify("hybrid") },
});
