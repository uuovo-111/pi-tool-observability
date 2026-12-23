import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
const root = new URL('../', import.meta.url);
const rows: {trace:string;sha256:string}[] = JSON.parse(readFileSync(new URL('evidence/summary.json',root),'utf8'));
for (const row of rows) assert.equal(createHash('sha256').update(readFileSync(new URL(row.trace,root))).digest('hex'),row.sha256,row.trace);
console.log(`Verified ${rows.length} trace hashes`);
