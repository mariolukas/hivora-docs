// Train an NLP.js Neo intent classifier from train.de.jsonl and export it as JSON.
// Usage: node trainer-neo/train.mjs <train.de.jsonl> <model.neo.de.json>
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { containerBootstrap } from '@nlpjs-neo/core';
import { Nlp } from '@nlpjs-neo/nlp';
import { LangDe } from '@nlpjs-neo/lang-de';

async function newNlp() {
  const container = await containerBootstrap();
  container.use(Nlp);
  container.use(LangDe);
  const nlp = container.get('nlp');
  nlp.settings.autoSave = false;
  nlp.settings.autoLoad = false;
  nlp.settings.modelFileName = undefined;
  nlp.settings.nluByDomain = undefined;
  return nlp;
}

// Size budget: the raw Neo export is ~2.4 MB for 3000 utterances, the shipped model must stay
// below 500 KB. Compaction keeps everything process() reads for classification:
//  - drops the stored training sentences (domain `sentences`, `extraSentences`), the exact-match
//    `stemDict` shortcut and `featuresToIntent` (only used for training/debugging),
//  - drops perceptron weights with |w| < floor, rounds all floats to 1 decimal and stores each
//    perceptron sparse as {n, i, v} (dense arrays cost ~2 bytes per zero; with 7000 rows the
//    dense zeros alone were over 500 KB). `expand` restores the dense arrays before nlp.import.
// Round 1 (3038 rows) fit with a floor of 0.75. With more rows the floor is raised in steps until
// the model fits (kompaktUnter, see README).
export const WEIGHT_FLOOR = 0.75;
export const DECIMALS = 1;
export const NEO_LIMIT = 490_000; // bytes; gate is < 500 KB, keep a margin
export const FLOORS = [0.75, 1, 1.25, 1.5, 1.75, 2, 2.5, 3];

export function compact(exported, floor = WEIGHT_FLOOR) {
  const json = JSON.parse(exported);
  json.nluManager.extraSentences = [];
  for (const dm of Object.values(json.nluManager.domainManagers)) {
    dm.sentences = [];
    dm.stemDict = {};
    for (const domain of Object.values(dm.domains)) {
      domain.featuresToIntent = {};
      domain.neuralNetwork.perceptrons = domain.neuralNetwork.perceptrons.map((p) => {
        const i = [];
        const v = [];
        p.forEach((w, k) => { if (Math.abs(w) >= floor) { i.push(k); v.push(w); } });
        return { n: p.length, i, v };
      });
    }
  }
  const f = 10 ** DECIMALS;
  return JSON.stringify(json, (_k, v) =>
    typeof v === 'number' && !Number.isInteger(v) ? Math.round(v * f) / f : v);
}

/** Dense perceptrons again (the shipped model stores them sparse, see compact). */
export function expand(compacted) {
  const json = JSON.parse(compacted);
  for (const dm of Object.values(json.nluManager.domainManagers)) {
    for (const domain of Object.values(dm.domains)) {
      domain.neuralNetwork.perceptrons = domain.neuralNetwork.perceptrons.map((p) => {
        if (Array.isArray(p)) return p;
        const d = new Array(p.n).fill(0);
        p.i.forEach((k, j) => { d[k] = p.v[j]; });
        return d;
      });
    }
  }
  return JSON.stringify(json);
}

/** Train on rows `{text, id}` and return the raw (uncompacted) export. */
export async function rawExport(rows) {
  const nlp = await newNlp();
  nlp.addLanguage('de');
  for (const { text, id } of rows) nlp.addDocument('de', text, id);
  await nlp.train();
  return nlp.export(true);
}

/** Compact with the smallest floor from `floors` whose result is below `limit` bytes. */
export function kompaktUnter(raw, limit = NEO_LIMIT, floors = FLOORS) {
  let model = '';
  for (const floor of floors) {
    model = compact(raw, floor);
    if (model.length < limit) return { model, floor };
  }
  return { model, floor: floors[floors.length - 1] };
}

/** Train on rows `{text, id}` and return the compacted model export (a JSON string). */
export async function trainModel(rows) {
  return kompaktUnter(await rawExport(rows)).model;
}

/** Load an exported model into a fresh container. */
export async function loadModel(exported) {
  const nlp = await newNlp();
  nlp.import(expand(exported));
  return nlp;
}

export function readJsonl(path) {
  return readFileSync(path, 'utf8')
    .split('\n')
    .filter((l) => l.trim())
    .map((l) => JSON.parse(l));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [input, output] = process.argv.slice(2);
  if (!input || !output) {
    console.error('usage: node train.mjs <train.de.jsonl> <model.neo.de.json>');
    process.exit(2);
  }
  const t0 = Date.now();
  const rows = readJsonl(input);
  const { model: exported, floor } = kompaktUnter(await rawExport(rows));
  console.log(`weight floor ${floor}`);
  mkdirSync(dirname(output), { recursive: true });
  writeFileSync(output, exported);
  console.log(`trained ${rows.length} rows, ${(exported.length / 1024).toFixed(0)} KB, ${((Date.now() - t0) / 1000).toFixed(1)} s -> ${output}`);
}
