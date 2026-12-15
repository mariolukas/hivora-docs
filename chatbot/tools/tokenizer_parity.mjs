// Check that @huggingface/tokenizers (as used in the browser) gives the same ids as the
// Python `tokenizers` library for the exported emb/tokenizer.json.
// Usage: node tools/tokenizer_parity.mjs <emb/tokenizer.json> <sentence> -> prints ids as JSON
import { readFileSync } from 'node:fs';
import { Tokenizer } from '@huggingface/tokenizers';

const [file, ...rest] = process.argv.slice(2);
const json = JSON.parse(readFileSync(file, 'utf8'));
const tok = new Tokenizer(json, {});
console.log(JSON.stringify(tok.encode(rest.join(' '), { add_special_tokens: false }).ids));
