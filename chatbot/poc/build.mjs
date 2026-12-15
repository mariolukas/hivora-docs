// Bundle the PoC page and one worker per variant into public/*.js (committed: RTD has no Node),
// plus public/THIRD-PARTY-NOTICES.txt for the bundled packages and the base model.
// Usage: node poc/build.mjs
import { build } from "esbuild";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { bundledPackages, writeNotices } from "../tools/notices.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const out = join(here, "public");
// Licence comments of bundled code go to <bundle>.LEGAL.txt next to it (none at the moment).
const common = { bundle: true, format: "iife", target: "es2022", minify: true, legalComments: "linked", metafile: true, logLevel: "info" };

const results = [await build({ ...common, entryPoints: [join(here, "src/main.ts")], outfile: join(out, "main.js") })];
for (const name of ["minisearch", "neo", "embedding", "hybrid"]) {
  results.push(await build({
    ...common,
    entryPoints: [join(here, "src/worker.ts")],
    outfile: join(out, `worker-${name}.js`),
    define: { __VARIANTE__: JSON.stringify(name) },
  }));
}
writeNotices(out, bundledPackages(results));
