import { agentLoop, type AgentEvent, type AgentMessage, type AgentTool, type StreamFn } from '@earendil-works/pi-agent-core';
import { createAssistantMessageEventStream, type AssistantMessage, type Message, type Model, type JsonObject } from '@earendil-works/pi-ai';
import { obj, str } from '@earendil-works/pi-schema';
import { FinalEventObserver, LegacyObserver } from './observer.ts';

export type Fixture = { name: string; args: JsonObject; toolName?: string; throwInTool?: boolean; block?: boolean; expectedExecutions: number; expectedError: boolean };
const model: Model<'openai-responses'> = {
  id: 'fixture-model', name: 'fixture-model', api: 'openai-responses', provider: 'openai',
  baseUrl: 'https://example.invalid', reasoning: false, input: ['text'],
  cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0 }, contextWindow: 8192, maxTokens: 2048,
};
const timestamp = 0;
function assistant(content: AssistantMessage['content'], stopReason: AssistantMessage['stopReason']): AssistantMessage {
  return { role: 'assistant', content, api: model.api, provider: model.provider, model: model.id,
    usage: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, totalTokens: 0,
      cost: { input: 0, output: 0, cacheRead: 0, cacheWrite: 0, total: 0 } }, stopReason, timestamp };
}

/** Replaces only model output; Pi's loop, validation, execution and messages are real. */
export async function runFixture(fixture: Fixture, mode: 'legacy' | 'fixed') {
  const schema = obj({ value: str() });
  let executions = 0;
  let afterHookCalls = 0;
  let modelCalls = 0;
  const modelInputs: Message[][] = [];
  const legacy = new LegacyObserver();
  const fixed = new FinalEventObserver();
  const tool: AgentTool<typeof schema, { value: string }> = {
    name: 'echo', label: 'Echo', description: 'Return the input string', parameters: schema,
    async execute(_id, args) {
      executions++;
      if (fixture.throwInTool) throw new Error('fixture execution failure');
      return { content: [{ type: 'text', text: args.value }], details: { value: args.value } };
    },
  };
  const streamFn: StreamFn = (_model, context) => {
    modelInputs.push(structuredClone(context.messages));
    const stream = createAssistantMessageEventStream();
    const first = modelCalls++ === 0;
    if (modelCalls > 2) throw new Error('Fixture exceeded two model turns');
    queueMicrotask(() => {
      const message = first
        ? assistant([{ type: 'toolCall', id: 'call-1', name: fixture.toolName ?? 'echo', arguments: fixture.args }], 'toolUse')
        : assistant([{ type: 'text', text: 'fixture complete' }], 'stop');
      stream.push({ type: 'done', reason: message.stopReason === 'toolUse' ? 'toolUse' : 'stop', message });
    });
    return stream;
  };
  const stream = agentLoop([{ role: 'user', content: 'Run the fixed fixture', timestamp }],
    { messages: [], tools: [tool] }, {
      model,
      convertToLlm: (messages: AgentMessage[]) => messages.filter((m): m is Message =>
        m.role === 'user' || m.role === 'assistant' || m.role === 'toolResult'),
      beforeToolCall: async () => fixture.block ? { block: true, reason: 'fixture policy block' } : undefined,
      afterToolCall: async (context) => {
        afterHookCalls++;
        if (mode === 'legacy') return legacy.afterToolCall(context);
        return undefined;
      },
    }, undefined, streamFn);
  const events: AgentEvent[] = [];
  for await (const event of stream) {
    events.push(event);
    if (mode === 'fixed') fixed.onEvent(event);
  }
  const messages = await stream.result();
  return { fixture: fixture.name, mode, executions, afterHookCalls, modelCalls,
    outcomes: [...(mode === 'fixed' ? fixed : legacy).outcomes.values()], events, messages, modelInputs };
}
