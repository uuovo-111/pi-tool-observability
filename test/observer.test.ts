import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { runFixture, type Fixture } from '../src/harness.ts';
import { FinalEventObserver } from '../src/observer.ts';
const fixtures: Fixture[] = JSON.parse(readFileSync(new URL('../fixtures/cases.json', import.meta.url), 'utf8'));
for (const fixture of fixtures) {
  test(`${fixture.name}: real loop + fixed observer`, async () => {
    const result = await runFixture(fixture, 'fixed');
    assert.equal(result.executions, fixture.expectedExecutions);
    assert.deepEqual(result.outcomes, [{ toolCallId: 'call-1', toolName: fixture.toolName ?? 'echo', isError: fixture.expectedError }]);
    assert.equal(result.modelCalls, 2);
    const ends = result.events.filter(e => e.type === 'tool_execution_end');
    assert.equal(ends.length, 1);
    const messages = result.messages.filter(m => m.role === 'toolResult');
    assert.equal(messages.length, 1);
    assert.equal(messages[0].role === 'toolResult' && messages[0].isError, fixture.expectedError);
    assert.ok(result.modelInputs[1].some(m => m.role === 'toolResult' && m.toolCallId === 'call-1'));
  });
}
test('missing field: legacy misses failure while final event retains it', async () => {
  const fixture = fixtures.find(f => f.name === 'missing-field')!;
  const before = await runFixture(fixture, 'legacy');
  const after = await runFixture(fixture, 'fixed');
  assert.equal(before.afterHookCalls, 0);
  assert.deepEqual(before.outcomes, []);
  assert.equal(after.outcomes[0].isError, true);
  assert.equal(before.executions, after.executions);
  assert.deepEqual(before.events.map(e => e.type), after.events.map(e => e.type));
});
test('observer ignores non-final events and replay does not double count', async () => {
  const result = await runFixture(fixtures[0], 'fixed');
  const observer = new FinalEventObserver();
  for (let replay = 0; replay < 2; replay++) for (const event of result.events) observer.onEvent(event);
  assert.equal(observer.outcomes.size, 1);
});
test('number coercion reaches the real tool as a string', async () => {
  const result = await runFixture(fixtures.find(f => f.name === 'number-coercion')!, 'fixed');
  const message = result.messages.find(m => m.role === 'toolResult');
  assert.ok(message && message.role === 'toolResult');
  assert.deepEqual(message.content, [{ type: 'text', text: '42' }]);
});
