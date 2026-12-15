// Third-party notices for a shipped bundle directory (THIRD-PARTY-NOTICES.txt).
// The npm packages come from the esbuild metafiles of the bundles written into that directory, so
// the file names exactly what is bundled; their licence texts are read from node_modules. The
// embedding artifacts (emb/*, hybrid/*) are derived from the base model below, so its licence is
// always included.
import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const NODE_MODULES = join(dirname(fileURLToPath(import.meta.url)), "..", "node_modules");

// Licence as stated on the model card (front matter `license: mit`, section "Licensing") and in the
// LICENSE file of https://huggingface.co/deutsche-telekom/gbert-large-paraphrase-cosine, checked
// on 2026-12-15. Base model of that model: deepset/gbert-large (MIT).
const MODEL = `deutsche-telekom/gbert-large-paraphrase-cosine (MIT)
https://huggingface.co/deutsche-telekom/gbert-large-paraphrase-cosine
Used in derived form: emb/tokenizer.json is its tokenizer; emb/vocab-emb.i8.bin is a Model2Vec
distillation of the model (projected and quantized); emb/train-vecs.i8.bin and hybrid/* are
computed from it.

MIT License

Copyright (c) 2023 Philip May, Deutsche Telekom AG
Copyright (c) 2022 deepset GmbH

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
`;

/** Package names ("minisearch", "@scope/name") of all node_modules inputs of esbuild results. */
export function bundledPackages(results) {
  const names = new Set();
  for (const r of results) {
    for (const input of Object.keys(r.metafile.inputs)) {
      const m = input.match(/node_modules\/((?:@[^/]+\/)?[^/]+)\//);
      if (m) names.add(m[1]);
    }
  }
  return [...names].sort();
}

function licenceText(dir) {
  const file = readdirSync(dir).find((f) => /^licen[cs]e(\.(md|txt))?$/i.test(f));
  if (!file) throw new Error(`no licence file in ${dir}`);
  return readFileSync(join(dir, file), "utf-8").trim();
}

/** Write <out>/THIRD-PARTY-NOTICES.txt for the given npm packages plus the base model. */
export function writeNotices(out, packages) {
  const parts = [
    "Third-party notices for the files in this directory.",
    "The JavaScript bundles include the npm packages below; the embedding artifacts are derived",
    "from the base model at the end.",
  ];
  for (const name of packages) {
    const dir = join(NODE_MODULES, name);
    const pkg = JSON.parse(readFileSync(join(dir, "package.json"), "utf-8"));
    parts.push("", "=".repeat(78), `${pkg.name} ${pkg.version} (${pkg.license})`,
      pkg.homepage ?? `https://www.npmjs.com/package/${pkg.name}`, "", licenceText(dir));
  }
  parts.push("", "=".repeat(78), MODEL);
  writeFileSync(join(out, "THIRD-PARTY-NOTICES.txt"), parts.join("\n"));
}
