import assert from 'node:assert/strict';
import { test } from 'node:test';
import { trainModel, loadModel } from './train.mjs';

test('mini model returns the matching intent as top hit after reload', async () => {
  const rows = [
    { text: 'meine powerbank geht aus', id: 'faq/powerbank' },
    { text: 'die powerbank schaltet sich ab', id: 'faq/powerbank' },
    { text: 'powerbank ist leer', id: 'faq/powerbank' },
    { text: 'wie installiere ich die app', id: 'faq/app' },
    { text: 'die app laesst sich nicht oeffnen', id: 'faq/app' },
    { text: 'app startet nicht', id: 'faq/app' },
  ];
  const exported = await trainModel(rows);
  const nlp = await loadModel(exported);
  const res = await nlp.process('de', 'powerbank geht aus');
  assert.equal(res.intent, 'faq/powerbank');
  assert.equal(res.classifications[0].intent, 'faq/powerbank');
  assert.ok(res.score > 0.5);
});

test('a higher weight floor never grows the model; kompaktUnter picks a floor that fits', async () => {
  const { rawExport, compact, kompaktUnter } = await import('./train.mjs');
  const rows = [];
  for (const [id, words] of [['faq/a', 'powerbank akku strom laden'], ['faq/b', 'app handy installieren oeffnen'], ['faq/c', 'wlan router passwort netz']]) {
    const w = words.split(' ');
    for (let i = 0; i < w.length; i += 1) for (let j = 0; j < w.length; j += 1) if (i !== j) rows.push({ text: `${w[i]} ${w[j]} bitte`, id });
  }
  const raw = await rawExport(rows);
  const small = compact(raw, 0.75).length;
  assert.ok(compact(raw, 3).length <= small);
  const { model, floor } = kompaktUnter(raw, small - 1, [0.75, 1, 2, 4, 8]);
  assert.ok(model.length < small - 1 || floor === 8);
  assert.ok(floor > 0.75);
});

test('compact stores perceptrons sparse and expand restores them dense', async () => {
  const { compact, expand } = await import('./train.mjs');
  const raw = JSON.stringify({ nluManager: { extraSentences: [1], domainManagers: { de: { sentences: [1], stemDict: { a: 1 },
    domains: { m: { featuresToIntent: { a: 1 }, neuralNetwork: { perceptrons: [[0.1, 2.04, 0, -3.3, 0.5]] } } } } } } });
  const c = JSON.parse(compact(raw, 0.75));
  assert.deepEqual(c.nluManager.domainManagers.de.domains.m.neuralNetwork.perceptrons, [{ n: 5, i: [1, 3], v: [2, -3.3] }]);
  const d = JSON.parse(expand(JSON.stringify(c)));
  assert.deepEqual(d.nluManager.domainManagers.de.domains.m.neuralNetwork.perceptrons, [[0, 2, 0, -3.3, 0]]);
});
