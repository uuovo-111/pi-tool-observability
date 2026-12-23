import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { runFixture, type Fixture } from '../src/harness.ts';
const root = new URL('../', import.meta.url);
const fixtures: Fixture[] = JSON.parse(readFileSync(new URL('fixtures/cases.json', root), 'utf8'));
mkdirSync(new URL('evidence', root), { recursive: true });
const summary = [];
for (const fixture of fixtures) for (const mode of ['legacy', 'fixed'] as const) {
  const run = await runFixture(fixture, mode);
  assert.equal(run.executions, fixture.expectedExecutions);
  if (mode === 'fixed') {
    assert.equal(run.outcomes.length, 1);
    assert.equal(run.outcomes[0].isError, fixture.expectedError);
  }
  const filename = `evidence/${fixture.name}-${mode}.json`;
  const bytes = JSON.stringify(run, null, 2) + '\n';
  writeFileSync(new URL(filename, root), bytes);
  summary.push({ fixture: fixture.name, mode, executions: run.executions, afterHookCalls: run.afterHookCalls,
    observed: run.outcomes.length, errors: run.outcomes.filter(o => o.isError).length,
    trace: filename, sha256: createHash('sha256').update(bytes).digest('hex') });
}
writeFileSync(new URL('evidence/summary.json', root), JSON.stringify(summary, null, 2) + '\n');
console.table(summary.map(({ trace, sha256, ...row }) => row));
