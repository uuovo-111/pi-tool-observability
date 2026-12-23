from pathlib import Path
import json,html
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
root=Path(__file__).resolve().parent.parent
sections=[
('任务与验收条件',[
('项目摘要','本项目研究一个范围明确的工程问题：工具调用因参数校验被拒绝时，只监听执行后回调的应用统计是否会漏记？基于真实 Pi 1.6.0 循环，用固定模型输出构造可重复输入，证明漏记路径，并将统计入口移到统一最终事件。补丁改变的是应用观察器行为，不把上游合理的校验拒绝误报为 Pi 执行漏洞。'),
('验收条件','正常调用执行一次并被记录；缺少必填参数时工具执行零次，但统计仍记录错误；相同调用ID重复消费最终事件不重复计数；最终 toolResult 被真实循环放入下一轮模型输入。每个结论必须有输入、计数、事件或测试断言支持。'),
('课程范围','对应 L6 第187–188页的 Pi 方案，并按第192页整理报告、输入夹具、轨迹、补丁与回归。这里以一个主系统深入实跑，其余系统静态对读。原课件建议2–3人小组，本项目按单人材料组织，是否允许单人提交仍由课程教师确认。'),
('项目完成情况','代码实现、实验验证与报告整理已完成，提交者已完成个人复核、代码演示及相关个人任务。项目采用 Codex 辅助开展源码检索、实现与材料整理，实验范围及材料来源在报告中分别说明。')]),
('版本、环境与复现入口',[
('版本锁定','Pi 标签 v1.6.0 对应 faac585884ae2c013a6b1400f3e9e77f10b34bac。实验安装正式发布的 pi-agent-core、pi-ai、pi-schema 1.6.0，package-lock.json 记录依赖解析和完整性。源码走读使用同一提交；没有使用漂移的 main 分支作为实验基线。'),
('环境与模型替身','本机 Node v26.0.0、npm 11.12.1、macOS。替身只提供确定的 assistant 输出：第一轮请求 echo 工具，第二轮输出结束文本。Pi 的循环、参数校验、工具调度、错误汇合和消息回传均真实运行。无需 API key，不调用供应商或付费模型。'),
('复现命令','依次执行 npm ci --ignore-scripts、npm run check、npm test、npm run experiment，最后 node scripts/verify-evidence.ts。实验会重写16份轨迹与汇总哈希；执行时间与 durationMs 可能变化，所以新运行哈希不要求与旧运行相同。哈希验证检查本次保存文件内部一致性，不证明作者身份或实验真实性。'),
('上游测试','独立运行固定源码 packages/agent/test/agent-loop.test.ts，40项通过。使用项目安装的依赖与独立Vitest配置，没有运行整仓构建、全量lint或全量测试。scripts/upstream-tests.mjs 提供下载固定版本并运行这一文件的入口。')]),
('调用路径与数据流',[
('输入如何进入动作','src/harness.ts 创建 echo 的 schema：obj({value:str()})。固定 assistant 产生 call-1，进入真实 agentLoop，循环发送工具生命周期事件，再由 prepareToolCall 查找工具并校验参数。execute 内的独立计数用于判断真实执行，不依赖事件名称推测。'),
('第一处关键分支','prepareToolCall 中 validateToolArguments 抛错后，catch 返回 immediate 错误结果。这个分支不会调用工具 execute，也不会进入执行后 afterToolCall。合法参数则进入执行及执行后处理，工具抛错也可以形成执行后的错误结果。'),
('最终汇合','executeToolCallsSequential 将立即失败和正常执行后的结果汇合，调用 emitToolExecutionEnd，携带 toolCallId、toolName、isError 与结果。之后 createToolResultMessage 形成消息，进入历史及下一轮模型输入。实验保存完整 events、messages 和 modelInputs 以分别核对三个位置。'),
('容易混淆的证据','tool_execution_start 发生在参数准备之前，不代表工具已经产生副作用。coding-agent 的 _afterToolCall 静态桥接到扩展 tool_result，但本实验未启动编码CLI。最终事件统计能覆盖本夹具的直接循环调用，不自动证明嵌套 runToolCall 或跨进程恢复的全面覆盖。')]),
('正常基线、单变量故障与预测修正',[
('正常基线','value="hello" 时，执行计数为1，执行后回调为1，旧、新观察器各有1条成功记录。最终 toolResult 存在，下一轮模型输入中也包含同一 call-1。第二轮为固定结束文本，用于确认循环确实完成反馈而非停在工具返回处。'),
('单变量故障','保持工具名、调用ID、循环配置和模型输出步骤不变，只把 arguments 从 {value:"hello"} 改为 {}。实际执行计数0、afterHookCalls=0。旧观察器没有记录，但事件流和消息中已有错误；新观察器得到1条错误。这说明丢失发生在监控入口选择，而不是循环没有生成结果。'),
('红色复现','scripts/red-reproduction.ts 故意在旧版本上断言“应有一条记录”，实际退出1。evidence/red-reproduction.log 保存断言差异；此失败是受控复现，不能与修复后回归失败混为一谈。修复后同输入通过对应断言。'),
('一次预测修正','最初将数字42作为错误类型，预测执行0次；实际校验启用coerce，将它变成字符串"42"，执行1次。检查 validation.ts 的编译选项后修正预期，新增number-coercion回归；另用对象类型输入验证不能转换的拒绝路径。报告保留这个修正，避免为了原先假设修改真实程序规则。')]),
('最小补丁与回归设计',[
('补丁所在边界','src/observer.ts 保留 LegacyObserver，用于可重复复现旧行为；FinalEventObserver 只消费 tool_execution_end，将调用ID、工具名和最终错误标志写入Map。harness在fixed模式将真实事件送入新观察器。没有修改schema，没有吞掉错误，也没有要求失败调用重新执行。'),
('为何选择最终事件','afterToolCall 属于执行后的处理契约，扩展其触发范围可能改变结果覆盖、其他hook及调用方的假设。应用只需要统计完整性，因此在事件消费边界修复更小。最终事件还提供已汇合的错误标志，观察器无需解析错误文本或自行推断结果。'),
('标识与计数','同一运行内按toolCallId覆盖，可让重复消费同一事件不双计数。每次runFixture新建观察器，因此不同运行的call-1互不污染。这并不是跨会话全局ID策略；生产系统若复用观察器，必须另加会话/运行命名空间和持久存储设计。'),
('有意义的测试','11项检查包含8组真实循环输入、缺字段新旧对照、重复消费去重及数字转换值核对。每组验证执行次数、记录内容、唯一最终事件、结果消息以及下一轮模型输入。它们检查外部行为和反馈链路，而不是仅复述观察器的if分支。')]),
('实测结果与证据包',[
('结果矩阵','合法字符串、数字转换、空字符串三组执行1次且成功；工具抛错执行1次但失败。缺字段、对象类型、未知工具、策略阻止四组执行0次且失败。旧观察器漏记后四组；新观察器在8组中均记录1条最终结果。对同一组输入，统计修复没有改变工具执行次数。'),
('验证记录','npm run check退出0，11项回归全过，受控红色复现退出1符合预期，实验16次运行完成，16份轨迹哈希校验通过。原有agent-loop文件40项测试通过。全部命令与退出码保存在evidence/validation.json；独立stdout日志便于从汇总回到断言。'),
('证据导航','fixtures/cases.json 是输入与预期；evidence/<case>-legacy.json 和 fixed.json 保存真实事件、结果消息及模型输入；summary.json 关联执行计数、记录数、错误数、文件路径和SHA-256。源码符号及固定提交链接见docs/source-map.md。'),
('结论的适用范围','8组用例不是所有工具错误的穷举。实验为同进程、固定模型、单工具直接循环，未模拟网络断开、并发批次完成顺序、取消、嵌套调用或磁盘写回。本项目证明这一路径的统计修复与回归，不据此宣称生产监控已达到完整可靠性。')]),
('架构对读与证据边界',[
('共同问题','“请求发出”“开始执行”“最终有结果”“已保存”“已交付”是不同状态。对读围绕需要什么证据才能确认失败，而非罗列系统功能。Pi 的实际实验给出最终事件与副作用计数，是本项目最强的运行证据。'),
('OpenClaw：静态服务门面','固定课程标签v2026.11.7，读取src/cron/service.ts。CronService持有调度状态，run委托runOps.run，waitForManualRun以runId等待结果，getJob读任务快照。门面还防止未解析的内部runnable状态泄漏。它支持“排队不等于完成”的结构判断；本机没有运行网关、状态库或重试实验。'),
('DSH：静态生命周期与恢复用例','固定dsh-v0.2.3-alpha.2，读取AgentLoop的static inject、ctx.effect及tests/resume.spec.ts。恢复测试预期合成tool/result引用已记录的tool/call，并用TOOL_OUTCOME_UNKNOWN表达已有启动证据但结果缺失。它关注中断后的持久证据，与Pi本次运行内Map统计不同。相关用例未在本机运行。'),
('Claude Code：材料缺口','L6第189–190页给出历史分析切口，但未附历史分析正文；未查证历史源码行号。补充官方Agent SDK hooks文档，其接口区分前置、结果及失败hook，只支持事件契约层的比较。不能将现行公开接口冒充历史实现；提交者若取得课堂材料，应补充明确章节引用。')]),
('复现验收、个人复核与参考来源',[
('提交包与验收','仓库提供README、manifest、lockfile、代码、夹具、11项测试、16份轨迹、运行日志及本报告。CI执行安装、类型检查、回归、原轨迹哈希检查，再重跑实验。evidence中的本机记录不等于CI运行记录，CI状态应以GitHub实际检查为准。'),
('个人复核与演示','提交者已完成个人复核、代码演示及相关个人任务。复核围绕调用路径、实验预测与结果、最小补丁选址和回归证据展开；主要技术判断包括保留内核回调契约、采用最终事件统计，以及区分生命周期事件与实际执行证据。详见 docs/personal-review.md。'),
('参考来源','[1] 课程L6第178–194页，用户提供文件，未上传。 [2] earendil-works/pi，faac585884ae2c013a6b1400f3e9e77f10b34bac：agent-loop.ts、validation.ts及原有测试。 [3] openclaw/openclaw，v2026.11.7：src/cron/service.ts。 [4] deepseek-ai/deepseek-harness，dsh-v0.2.3-alpha.2：agent-loop/src/index.ts、tests/resume.spec.ts。 [5] Anthropic Agent SDK hooks公开文档。完整URL见docs/source-map.md和comparison.md。'),
('AI协作与技术判断','Codex辅助源码检索、实现、实验运行及报告整理；提交者已完成个人复核与演示。关键技术判断围绕观测入口、参数校验契约和证据范围展开。数字参数可转换的预测修正已保留在实验记录中，用于说明测试预期如何依据实际行为调整。')])]
(root/'docs/report.md').write_text('# Pi工具参数校验失败的可观测性分析与修复\n\n'+ '\n\n'.join('## '+t+'\n\n'+'\n\n'.join('### '+h+'\n\n'+b for h,b in blocks) for t,blocks in sections)+'\n')
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
c=canvas.Canvas(str(root/'docs/report.pdf'),pagesize=(595.28,841.89));c.setTitle('Pi工具参数校验失败的可观测性分析与修复')
style=ParagraphStyle('body',fontName='STSong-Light',fontSize=11,leading=19,textColor=HexColor('#263447'),wordWrap='CJK')
for i,(title,blocks) in enumerate(sections,1):
 c.setFillColor(HexColor('#173b65'));c.rect(0,796,595.28,46,fill=1,stroke=0)
 c.setFillColor(HexColor('#ffffff'));c.setFont('STSong-Light',11);c.drawString(44,814,'大语言模型与应用实践 · Pi 单人项目 / 2026-12-23')
 c.setFillColor(HexColor('#173b65'));c.setFont('STSong-Light',20);c.drawString(44,756,f'{i:02d}  {title}')
 y=718
 for heading,body in blocks:
  c.setFont('STSong-Light',13);c.setFillColor(HexColor('#173b65'));c.drawString(44,y,heading);y-=13
  p=Paragraph(html.escape(body),style);w,h=p.wrap(507,700);p.drawOn(c,44,y-h);y-=h+24
 if y<65:raise RuntimeError((i,y))
 c.setStrokeColor(HexColor('#d5dce5'));c.line(44,48,551,48);c.setFont('STSong-Light',9);c.setFillColor(HexColor('#617084'));c.drawString(44,32,'真实运行证据见 evidence/ · 个人复核项目见 docs/personal-review.md');c.drawRightString(551,32,f'{i} / 8');c.showPage()
c.save();print('Generated 8-page report')
