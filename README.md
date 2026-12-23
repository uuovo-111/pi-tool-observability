# Pi 工具参数校验失败的可观测性分析与修复

基于真实 **Pi v1.6.0 / faac585884ae2c013a6b1400f3e9e77f10b34bac** 的单人课程项目。固定模型输出，运行真实 agent loop、参数校验、工具执行、最终事件及消息回传，不调用付费模型。

## 快速复现

Node.js >=22.19，建议 Node 26；无需 API key。

```sh
npm ci --ignore-scripts
npm run check
npm test
npm run experiment
node scripts/verify-evidence.ts
```

- `npm test`：11项回归检查。
- `npm run experiment`：8组输入、修复前后各一次，共16份 JSON 轨迹；会覆盖本地 evidence 下对应轨迹和 summary。
- `node scripts/red-reproduction.ts`：**预期退出1**，单独展示旧观察器漏记；不是安装错误。
- `node scripts/verify-evidence.ts`：校验 summary 记录的16份轨迹哈希。

## 结果

| 输入 | 工具执行次数 | 旧观察器记录数 | 新观察器记录数 | 最终错误 |
|---|---:|---:|---:|---|
| 合法字符串 | 1 | 1 | 1 | 否 |
| 缺少必填字段 | 0 | 0 | 1 | 是 |
| 数字42（转换为字符串） | 1 | 1 | 1 | 否 |
| 空字符串 | 1 | 1 | 1 | 否 |
| 工具抛错 | 1 | 1 | 1 | 是 |
| 未知工具 | 0 | 0 | 1 | 是 |
| 策略阻止 | 0 | 0 | 1 | 是 |
| 对象类型错误 | 0 | 0 | 1 | 是 |

这是**应用层观察器修复**，不是宣称 Pi 上游存在未处理的校验故障。旧实现只监听 `afterToolCall`；新实现消费 `tool_execution_end`，按调用ID记录最终状态。观察器每次运行新建；未实现跨会话存储或嵌套调用全面观测。

## 文件导航

- [中文报告（8页PDF）](docs/report.pdf) / [可编辑报告](docs/report.md)
- [执行夹具](src/harness.ts)、[新旧观察器](src/observer.ts)、[回归测试](test/observer.test.ts)
- [输入矩阵](fixtures/cases.json)、[汇总及轨迹哈希](evidence/summary.json)
- [真实命令与退出码](evidence/validation.json)、[上游40项测试记录](evidence/upstream-agent-loop.log)
- [调用路径与源码定位](docs/source-map.md)、[架构对读](docs/comparison.md)
- [个人复核与演示清单](docs/personal-review.md)

上游测试复现：`node scripts/upstream-tests.mjs`（另需 Git；首次下载固定版本源码）。与课程实验独立，不依赖整个 monorepo 构建。这里使用 npm 发布包依赖运行上游原始测试文件；上游完整仓库 lint/typecheck 和全量测试不属于本项目已验证范围。

## 课程对应与使用说明

对应 L6 第178–194页，重点第187–188页 Pi 任务。报告、代码与实验由 Codex 辅助完成，真实命令已在本机执行。**尚未声称你本人完成代码演示或掌握这些结论**；提交前按个人复核清单重跑并记录自己的判断。单人提交是否被认可，以及应用层补丁是否满足老师的评分范围，需要由老师确认。没有编造个人自评分或课堂材料中未提供的历史源码查证结果。

课程 PPT 未上传。上游为 MIT 项目，本仓库记录其来源；项目代码采用 MIT，见 LICENSE。
