# 固定版本的执行路径

基线：[earendil-works/pi，faac585884ae2c013a6b1400f3e9e77f10b34bac](https://github.com/earendil-works/pi/tree/faac585884ae2c013a6b1400f3e9e77f10b34bac)。安装 npm pi-agent-core/pi-ai/pi-schema 1.6.0；package-lock.json 锁定依赖及完整性信息。

| 位置 | 符号 | 本实验核对的事实 |
|---|---|---|
| packages/agent/src/agent-loop.ts:47 | agentLoop | 启动真实事件流 |
| 同文件:543 | executeToolCallsSequential | 先发 start，再准备参数；立即失败与执行后结果最终汇合 |
| 同文件:708 | prepareToolCall | 查找工具、准备参数、校验，再运行 before hook；拒绝返回 immediate |
| packages/ai/src/utils/validation.ts:54 | validateToolArguments | 克隆原参数，使用带 coerce 的校验器；失败抛错误 |
| packages/agent/src/agent-loop.ts:922 | emitToolExecutionEnd | 按调用ID发出最终结果与 isError |
| 同文件:934 | createToolResultMessage | 把结果转成模型可读的 toolResult |
| packages/coding-agent/src/core/agent-session.ts:749 | _afterToolCall | 将执行后 hook 桥接到扩展 tool_result；静态阅读，未执行 CLI |
| packages/agent/test/agent-loop.test.ts | 原有测试 | 40项在本机运行通过，详见 evidence/upstream-agent-loop.log |

```mermaid
flowchart TD
  A[固定模型输出 toolCall] --> B[真实 agentLoop]
  B --> C[prepareToolCall / validateToolArguments]
  C -->|拒绝| D[immediate 错误结果]
  C -->|接受| E[tool.execute]
  E --> F[afterToolCall: 旧观察器]
  D --> G[tool_execution_end: 新观察器]
  F --> G
  G --> H[toolResult 消息与下一轮模型输入]
```

`tool_execution_start` 是生命周期事件，发生在校验之前，不能据此断定工具已运行。真实副作用用夹具中的 execute 计数独立核对。测试不建立完整编码CLI、磁盘会话恢复或真实网络供应商行为的结论。
