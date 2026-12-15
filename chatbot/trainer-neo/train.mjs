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
//  - zeroes perceptron weights with |w| < WEIGHT_FLOOR and rounds all floats to 1 decimal.
// Top-1 accuracy on data/test/fragen.de.jsonl is unchanged within +-1 point (see README).
export const WEIGHT_FLOOR = 0.75;
export const DECIMALS = 1;

export function compact(exported) {
  const json = JSON.parse(exported);
  json.nluManager.extraSentences = [];
  for (const dm of Object.values(json.nluManager.domainManagers)) {
    dm.sentences = [];
    dm.stemDict = {};
    for (const domain of Object.values(dm.domains)) {
      domain.featuresToIntent = {};
      for (const p of domain.neuralNetwork.perceptrons) {
        for (let i = 0; i < p.length; i += 1) if (Math.abs(p[i]) < WEIGHT_FLOOR) p[i] = 0;
      }
    }
  }
  const f = 10 ** DECIMALS;
  return JSON.stringify(json, (_k, v) =>
    typeof v === 'number' && !Number.isInteger(v) ? Math.round(v * f) / f : v);
}

/** Train on rows `{text, id}` and return the compacted model export (a JSON string). */
export async function trainModel(rows) {
  const nlp = await newNlp();
  nlp.addLanguage('de');
  for (const { text, id } of rows) nlp.addDocument('de', text, id);
  await nlp.train();
  return compact(nlp.export(true));
}

/** Load an exported model into a fresh container. */
export async function loadModel(exported) {
  const nlp = await newNlp();
  nlp.import(exported);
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
  const exported = await trainModel(rows);
  mkdirSync(dirname(output), { recursive: true });
  writeFileSync(output, exported);
  console.log(`trained ${rows.length} rows, ${(exported.length / 1024).toFixed(0)} KB, ${((Date.now() - t0) / 1000).toFixed(1)} s -> ${output}`);
}
