// Bundle the PoC page and one worker per variant into public/*.js (committed: RTD has no Node).
// Usage: node poc/build.mjs
import { build } from "esbuild";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const common = { bundle: true, format: "iife", target: "es2022", minify: true, legalComments: "none", logLevel: "info" };

await build({ ...common, entryPoints: [join(here, "src/main.ts")], outfile: join(here, "public/main.js") });
for (const name of ["minisearch", "neo", "embedding", "hybrid"]) {
  await build({
    ...common,
    entryPoints: [join(here, "src/worker.ts")],
    outfile: join(here, `public/worker-${name}.js`),
    define: { __VARIANTE__: JSON.stringify(name) },
  });
}
