import assert from 'node:assert/strict';
import { runFixture } from '../src/harness.ts';
const run = await runFixture({name:'missing-field',args:{},expectedExecutions:0,expectedError:true}, 'legacy');
// Intentionally red: a rejected call should still appear in monitoring.
assert.equal(run.outcomes.length, 1, 'legacy observer loses the rejected call');
