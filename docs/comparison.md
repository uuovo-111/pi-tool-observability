# 同一问题的架构对读：哪个证据足以说明调用失败？

## Pi（主系统：实际运行）

固定 faac585。`prepareToolCall` 返回 immediate 或 prepared；统一的最终事件携带调用ID与错误标志。本项目只改变应用层统计入口，保留执行和校验。8组真实输入验证运行内的观测完整性；没有证明跨进程恢复或任意扩展的嵌套工具完整性。

## OpenClaw（静态：课程标签 v2026.11.7）

已读取 [src/cron/service.ts](https://github.com/openclaw/openclaw/blob/v2026.11.7/src/cron/service.ts)：`CronService` 拥有调度状态；`run` 委托 `runOps.run`，`waitForManualRun(runId,...)` 按运行ID等待结果，`getJob` 读取任务快照。`enqueueRun` 还检查内部 runnable 状态不能泄漏到公共接口。它提示我们区分排队、运行、完成以及持久状态，不能把“已入队”当“已执行成功”。

本次没有启动网关、SQLite、调度器或供应商；没有实跑重试规则。初次完整克隆连接失败，改读固定标签的官方原始文件。这里仅对服务门面能支持的判断负责，不将课程中重试实验写成自己运行过的结果。

## DeepSeek Harness（静态：课程标签 dsh-v0.2.3-alpha.2）

已读 [agent-loop/src/index.ts](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.3-alpha.2/packages/core/agent-loop/src/index.ts) 中 `AgentLoop.static inject` 与初始化的 `ctx.effect`：依赖由插件注入，注册和清理由生命周期管理。另读 [tests/resume.spec.ts](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.3-alpha.2/packages/core/agent-loop/tests/resume.spec.ts) 的恢复用例，尤其“resume closes an interrupted tool call durably”：测试预期恢复后的合成 tool/result 引用已记录 tool/call，并以 TOOL_OUTCOME_UNKNOWN 表达缺少结果。

静态代码说明“有启动证据但无结果”应与“没有开始”区分。Pi 本项目记录的是本次循环已经产生的最终结果；DSH 的恢复材料处理进程中断后的不确定结果。这是两个不同问题，不能用本项目的Map宣称解决恢复。上述用例未在本机执行。

## Claude Code：课程分析材料与公开接口的证据边界

课程 L6 第189–190页要求对读历史分析材料，提供 QueryEngine.ts→query.ts、工具调度和上下文组织的课堂定位。用户提供的PPT没有附完整历史分析正文，本项目未读取或运行该历史源码。因此本报告仅记录课堂提出的比较切口，不伪造历史文件或行号。

补充阅读 [Anthropic Agent SDK hooks 官方文档](https://code.claude.com/docs/en/agent-sdk/hooks)：接口区分 PreToolUse、PostToolUse 与 PostToolUseFailure。由此可作的有限推断是：选择监控入口前，应先核对成功、失败与前置拒绝的事件契约，不能仅凭“执行后”这个名字推断全面覆盖。本次没有用SDK验证前置参数校验失败究竟对应哪类hook。

如老师要求完整历史分析对读，提交者仍需取得课堂指定分析材料，补充一段有明确章节出处的比较；公开文档不能冒充历史实现。

## 共同取舍

Pi 的事件入口适合本次运行内统计；OpenClaw 的门面强调运行ID和状态边界；DSH 的恢复测试强调持久证据和未知结果。三者没有统一的“成功事件”等价物。选择观测位置时，先问需要回答的是：被请求、实际运行、已完成、已落盘，还是已交付？本项目仅用工具执行计数回答是否实际运行，以最终事件回答调用最终结果。
