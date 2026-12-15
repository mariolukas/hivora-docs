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
