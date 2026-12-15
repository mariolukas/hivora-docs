// Bundle the shared core into <out> (default core/dist, gitignored; later tasks copy it into the
// website artifacts):
//   kern.js            ESM, public entry (starteKern, stufe, denkzeit, normalize)
//   worker-hybrid.js   IIFE, the hybrid recognizer worker that kern.js starts
//   kern.d.ts (+ the declarations it imports)
//   THIRD-PARTY-NOTICES.txt for the bundled packages and the base model
// Usage: node core/build.mjs [<out>]
import { build } from "esbuild";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join, resolve } from "node:path";
import { bundledPackages, writeNotices } from "../tools/notices.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const out = resolve(process.argv[2] ?? join(here, "dist"));
// Licence comments of bundled code go to <bundle>.LEGAL.txt next to it (none at the moment).
const common = { bundle: true, target: "es2022", minify: true, legalComments: "linked", metafile: true, logLevel: "warning" };

const results = [
  await build({ ...common, format: "esm", entryPoints: [join(here, "src/kern.ts")], outfile: join(out, "kern.js") }),
  await build({ ...common, format: "iife", entryPoints: [join(here, "src/worker.ts")], outfile: join(out, "worker-hybrid.js") }),
];
writeNotices(out, bundledPackages(results));

const tsc = join(here, "../node_modules/.bin/tsc");
execFileSync(tsc, ["-p", join(here, "tsconfig.json"), "--outDir", out], { stdio: "inherit" });
