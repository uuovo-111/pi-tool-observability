import type { AgentEvent, AfterToolCallContext } from '@earendil-works/pi-agent-core';

export type Outcome = { toolCallId: string; toolName: string; isError: boolean };

/** Historical application observer: misses calls rejected before execution. */
export class LegacyObserver {
  readonly outcomes = new Map<string, Outcome>();
  afterToolCall = async (context: AfterToolCallContext): Promise<undefined> => {
    this.outcomes.set(context.toolCall.id, {
      toolCallId: context.toolCall.id, toolName: context.toolCall.name, isError: context.isError,
    });
    return undefined;
  };
}

/** One observer per agent run: final events cover validation and execution failures. */
export class FinalEventObserver {
  readonly outcomes = new Map<string, Outcome>();
  onEvent(event: AgentEvent): void {
    if (event.type !== 'tool_execution_end') return;
    this.outcomes.set(event.toolCallId, {
      toolCallId: event.toolCallId, toolName: event.toolName, isError: event.isError,
    });
  }
}
