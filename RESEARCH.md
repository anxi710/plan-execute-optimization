# 研究工作台

更新：2026-12-12 · 阶段：提案 v0.7，下一轮选题讨论中 · [研究网站](http://localhost:5173/)

## 当前判断

ScienceWorld 和 ALFWorld 的对照显示，给执行者补充规则就能复现 MPO 规划的大部分得分增益。下一轮优先研究长时程任务本身的困难，减少对某一代基模弱点的依赖。当前正文仍为[提案 v0.7](PROPOSAL.md)。

## 最大未知

同一状态下，换一份规划能减少多少返工？只训练 Planner 时，用这些执行差异作反馈，能否比只看整题成败更有效地提高未见任务的成功率？两种方法要用相同的采样预算。

## 下一步

从[候选环境](DISCUSSION.md#哪些环境能测到长程决策的后果)里找一个具体决定。若上游事实当时可查，比较先查和直接推进各会让哪些工作重做。若事实后来才变，另看怎样修订、能保留哪些成果。新问题和环境尚未选定。

<details id="current-proposal" open>
<summary>当前提案与阅读材料</summary>

[提案 v0.7 · 长程任务中的阶段委派与规划修订](PROPOSAL.md)以提高整题成功率和执行效率为目标。主对照固定 Executor，只优化 Planner。阶段划分、交接和反馈修订能否带来收益仍待验证。

[Full-plan 优化调研](papers/fullplan-optimization-review.md)梳理整题规划如何形成和学习。[Planner-Centered 架构调研](papers/planner-centered-review.md)比较在线反馈、状态表示与可优化的决策。

[已确认的决定与审核](RESEARCH.md#decisions) · [仍在讨论](RESEARCH.md#unknown-context) · [已结束的实验](RESEARCH.md#experiment-context) · [已归档的方案](RESEARCH.md#proposal-history)

</details>

<details id="judgment-context">
<summary>已有证据能解释多少规划收益</summary>

两项规则对照都固定 DeepSeek-V4.1-Flash Executor。MPO 组在首条消息中收到逐题规划，执行中没有在线 Planner。直接执行组掌握哪些知识会影响得分差，现有结果无法分离规划训练的贡献。

### ScienceWorld · 固定题型规则能补回大部分净增

在三组共同获评的 206 题上，仅通用提示、加题型规则、加 MPO 分别有 96、119、122 题满分。相对仅提示，两种增量为 23 和 26 题。MPO 比题型规则净多 3 题，满分率差为 +1.46 个百分点，95% 配对区间为 [−5.83, +8.74]。[同题配对与缺评](experiments/sciworld-stage-delegation/family-rules-v1/results.md#同题配对)

净差接近，做对的题却有差别。原先 MPO 相对仅提示独胜的 37 题中，规则组只做对 18 题，另做对了原两组都失败的 25 题。单独比较 MPO 和规则组时，共同获评的 208 题中各有 34、31 题独胜。[65 道分歧题](experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md)

规则组 211 题全部获评。它按已知的 24 个题型查表，每类 2–4 条规则，仅从训练和开发示范归纳，测试前冻结。三组共用的通用提示曾参考旧测试轨迹。每组每题只计一次执行，不能据此判断两种方法等效或能迁移到新题型。[协议与信息来源](experiments/sciworld-stage-delegation/family-rules-v1/protocol.md)

### ALFWorld · 判分知识能解释原来最集中的差距

在 23 道要求放置干净或冷却物品的题中，直接执行和加 MPO 原先分别成功 6、20 题。给两组相同的判分说明后，成功数变为 20、21。仅规则组做对了原先 MPO 独胜的全部 14 题。新对照中只有第 36 题胜负不同，两组选了不同物品。[判分规则与逐题归因](experiments/alfworld-stage-delegation/v05-mpo-gains.md)

在全部 134 题上，仅规则和规则加 MPO 分别成功 122、124 题，均无缺评。净增 2 题，成功率差为 +1.49 个百分点，95% 配对区间为 [−3.73, +6.72]。两组都成功的 117 题中，加 MPO 后计分轨迹合计少走 130 步，Executor 报告的 token 少 15.7%。生成规划和训练的成本未知，节省幅度能否复现也未验证。[阶段报告](experiments/alfworld-stage-delegation/phase-report.md)

</details>

<details id="unknown-context">
<summary>仍在讨论的问题与判断依据</summary>

| 未决问题 | 还缺什么证据 |
| --- | --- |
| [长时程任务难在哪里](DISCUSSION.md#哪些环境能测到长程决策的后果) | 在工具调用或网页操作中说明 Planner 和 Executor 各自能决定什么。任务步骤多，未必有跨阶段依赖或昂贵的返工。 |
| [独立 Planner 的增量](DISCUSSION.md#强模型是否需要独立-planner) | 补齐规则后，对比同一基座训练前后的规划，固定首条消息的注入方式。在线求助改变了权限，还要计入实际调用成本。 |
| [哪次决定值得奖励](DISCUSSION.md#执行反馈如何改变规划的训练信号) | 求助前要比较自行恢复和请求帮助。求助后换回复只估计这次答复的效用。还需与[同预算整轨迹 RL](DISCUSSION.md#单会话协议下的-planner-后训练)比较未见任务表现。 |
| [如何评价候选规划](DISCUSSION.md#规划多样性与执行评价) | 区分路线、写法和执行采样，检查哪些低成本证据能预测整题结果。独立采样漏掉可行路线的频率仍待估计。 |
| [跨会话交接](DISCUSSION.md#多环境串行验证与泛化条件) | 检查何时分段、传递哪些证据、失败后从哪里恢复。单会话结果无法说明其他环境或真实 Harness 中的返工变化。 |
| [单模型双角色](DISCUSSION.md#同一模型分阶段学习规划与执行) | 若共享参数更新也改变了 Executor，须单列对照。角色切换、[记忆与信用分配](DISCUSSION.md#多轮策略上下文重建与初始动态规划)、[哪些输出参与训练](DISCUSSION.md#模型内置推理与显式思考)均待定。 |

研究以 RL 后训练为最终目标，项目尚无后训练结果。规划覆盖的任务范围与形成规划的调用次数分开定义。规划表示、更新算法和训练接口尚未选定。[讨论索引](DISCUSSION.md#仍在讨论)

</details>

<details id="next-context">
<summary>接下来要讨论和汇报的内容</summary>

- 选题先写清决策时可见的信息、能采取的行动，以及晚发现错误会影响哪些工作。把提前查证和事后修订分别讨论。[任务结构与候选环境](DISCUSSION.md#哪些环境能测到长程决策的后果)
- 复盘 ScienceWorld 时，区分哪些题按类型给定固定程序就够了，哪些题需要当前场景的信息来定位和辨认目标。[逐题轨迹](experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md)只用于诊断，单次胜负不足以归因于某句话。
- 组会汇报可用[11 月 27 日至 12 月 10 日的进展和建议页序](experiments/progress-since-2026-11-27.md)。区分 ALFWorld 的[计分轨迹和全部尝试成本](data/alfworld/README.md#怎样复算成本)，以及 ScienceWorld [三组与两组配对的分母](data/sciworld/README.md#如何选择分母)。

[现有授权](RESEARCH.md#decisions)不覆盖新实验或训练。[11 月审核清单](RESEARCH.md#11-月审核清单的去向)保留当时的状态，未列为本轮任务。

</details>

<details id="decisions">
<summary>研究决定、授权与提案审核</summary>

### 研究方向与已结束的实验

| 事项 | 决定与适用范围 |
| --- | --- |
| 新提案选题 | 研究者认可优先研究任务结构带来的困难。长时程任务的[具体问题和环境](DISCUSSION.md#哪些环境能测到长程决策的后果)仍在讨论。 |
| 科研助手 | 2026-12-12，研究者决定使用 GPT-6.3 Astra，授权调整项目组织与本地 auto-research。[工作流来源](RESEARCH.md#research-process) |
| ScienceWorld 题型规则对照 | 2026-12-10，研究者要求只用训练和开发示范归纳规则，授权新增 211 条执行并复用旧两组。七组测试已结束。[冻结协议](experiments/sciworld-stage-delegation/family-rules-v1/protocol.md) · [七组结果](/reviews/scienceworld/analysis.html#family-rules) |
| ALFWorld 阶段收尾 | 2026-12-09，研究者决定停止追加本轮 ALFWorld 评测与训练投入。现有六组、历史结果及训练集后缀校准保留用于汇报和复用。[阶段实验报告](experiments/alfworld-stage-delegation/phase-report.md) |
| v0.5 后训练接口 | 2026-12-09，研究者确认固定文本 `Action: replan`，授权在训练集做八条后缀校准。该轮已结束，范围止于执行校准。[协议与结果](experiments/alfworld-stage-delegation/README.md#训练集八条后缀校准) |
| 串行阶段委派 v0.4 定稿 | 2026-12-09，研究者确认冻结 `3dcdd5c`，结束小规模推演。初始整题计划、按需求助、保留或修订均在同一 Executor 会话中完成。[协议与后续评测](experiments/alfworld-stage-delegation/README.md#v04-定稿协议) |
| 串行阶段委派 v0.3 草案与原型 | 2026-12-07，按指示先提交至 `593ad0b`。两道 ALFWorld 开发题推演后缩短 v0.2，v0.3 分离环境状态，另做[导电题推演](experiments/sciworld-stage-delegation/README.md)。研究者授权接入真实 Planner 核对提示，原型为 `f3647ae`。[草案](experiments/alfworld-stage-delegation/README.md#v03-历史草案) · [实机轨迹](experiments/alfworld-stage-delegation/README.md#实机运行) |

### 提案正文审核

提案与阶段委派协议独立编号。下表只记录提案审核。

| 事项 | 状态与依据 |
|---|---|
| v0.7 方向调整 | 2026-12-05，研究者确认按阶段委派方向重写[提案](PROPOSAL.md)，仅本次重写免于再次审核。正文见 `6656b93`。具体实验、训练和预算另定。 |
| 新实验与 v0.6 | 研究者授权独立开展 `planner-centered-v2` 未训练框架测试，并同步提案、实现和记录。[v0.6](archive/PROPOSAL-v0.6.md) 的审核基线为 `6f531c6`，由 v0.7 接替时仍待审核。 |
| v0.5 内容审核 | 2026-11-18，研究者在 Codex 对话中批准 2026-11-18 修订的 [v0.5 正文](https://github.com/anxi710/plan-execute-optimization/blob/a353451f35c9258528a1cd5eef044cac0ce90b24/PROPOSAL.md)，范围包括四种框架的正文、总览图与四张详图。审核对应未提交的工作区版本。 |
| v0.4 内容审核 | 2026-11-17，研究者在 Codex 对话中同意将 v0.4 列为通过审核。审核对应 2026-11-11 的正文修订，见 `0076b55:PROPOSAL.md`。 |

2026-11-12，研究者将研究重点转到提案 v0.4，原题卡归档。11 月 26 日要求先[盘点待审项](RESEARCH.md#11-月审核清单的去向)，再推演新架构。当天明确的[高层策略方向](DISCUSSION.md#planner-centered-的研究主线与协议边界)允许 Executor 在阶段内自主行动、遇阻求助。该讨论未替换当时的 v0.6，也未批准具体协议、模型、实验或预算。

[历史实验决定与待审项](RESEARCH.md#experiment-context) · [提案归档](RESEARCH.md#proposal-history) · [更早的决定](archive/pre-v04/RESEARCH.md#decisions) · [README](README.md) · [AGENTS](AGENTS.md)

</details>

<details id="evidence">
<summary>证据状态</summary>

### 结果与原始记录

- ScienceWorld 的[原四组结果](experiments/sciworld-stage-delegation/README.md#v05-四组测试集对照)、[题型规则对照](experiments/sciworld-stage-delegation/family-rules-v1/results.md)和[七组核查页](/reviews/scienceworld/analysis.html#family-rules)可按题核对满分、缺评与动作。
- ALFWorld 的[六组轨迹](/reviews/alfworld-mpo/analysis.html#scoring-rules)、[本地配对数据](data/alfworld/README.md)和[同状态后缀](experiments/alfworld-stage-delegation/v05-train-suffix-calibration.md)分别支持得分复核、基线复用和接口校准。
- [同任务的高层战略采样](experiments/strategy-sampling/README.md)保留研究者授权的首轮 DeepSeek 诊断。任务 2 的独立采样漏掉了先查电视柜的路线。固定 Executor 按这一路线和先查茶几的路线各执行三次，均四步成功。[采样代码与协议](src/recipe/strategy-sampling/README.md)
- [论文索引](papers/README.md)和[早期来源](archive/pre-v04/RESEARCH.md#direction-sources)列出原文与实现的核查范围。

### 11 月 27 日组会反馈

研究者指定的[终版报告](plan_execute_progress/261127-近期工作进展.pptx)仅在本地工作区。以下区分报告内容和研究者转述的反馈。

- 第 12 页将「先查哪件家具」归为 Executor 的局部搜索。同初态换路线可以诊断指导是否被采用。要研究高层规划，还要看选择能否改变后续阶段、依赖或返工。[组会反馈与讨论](https://chatgpt.com/s/cx_6b1128f1b980819196908b4b148a53c8) · [采样诊断](experiments/strategy-sampling/README.md#结果)
- 据研究者转述，导师要求在草稿阶段明确优化目标。目标是改善整任务成功率和执行效率。串行实验分开记录环境步、规划调用和双方 token，真实 Harness 还看端到端等待时间。权衡、奖励与信用分配待定。[提案中的计量口径](PROPOSAL.md#成功与成本的可比口径)
- 第 10 页的并列图曾引起对规划粒度的误解。Planner 作出高层决定，执行过程与终局提供评价证据，训练时在输出 token 上计算损失。第 17 页的成功筛选式 SFT 是待验证示例，可能连同 Executor 救回的错误委派一起模仿。第 18 页允许在授权内构建闭环，不要求零样本 PC 先胜过直接执行。

[11 月 26 日封版与核查](plan_execute_progress/analysis/seal_revision_report.md)记录前一版 PPTX、PDF 与讲稿的审核，保留 run02 的交付负结果、原生零分与缺评的区别。报告内的旧 `exports/` 文件在本地已缺失。[上一轮原始复核](plan_execute_progress/analysis/final_revision_report.md)覆盖采样、评分、全部尝试成本及围栏事件。[初次补图证据](plan_execute_progress/analysis/local_verification.md)保留。

</details>

<details id="experiment-context">
<summary>已结束的实验与历史待审项</summary>

### 阶段委派的验证范围

提案设想由 Planner 按阶段派发目标，Executor 在新上下文自主执行，完成后回报，受阻时求助。已定稿的 v0.4 和文本求助 v0.5 都沿用同一会话。以下评测没有验证跨会话交接。

| 记录 | 已观察到的结果与限制 |
| --- | --- |
| [开发题验收](experiments/alfworld-stage-delegation/README.md#求助边界与-keep-四题复验) | 观察到自然求助、修订后续跑和 `KEEP`。斜面题的格式修复只做了离线验证。早期[导电题](experiments/sciworld-stage-delegation/README.md#v04-实机验收)未触发求助，原生失败。 |
| [ALFWorld v0.4 配对评测](experiments/alfworld-stage-delegation/README.md#完整测试结果) | 268 条终局轨迹已复核，待研究者审核。121 题共同获评，带 Planner 成功 94 题，直接执行成功 96 题。10 道 Planner 独胜题均无生效的修订。13 条缺评中有 3 条拒收了 `KEEP`。 |
| [v0.5 求助渠道](experiments/alfworld-stage-delegation/README.md#求助渠道复验结果) | 在两组都进入执行的 125 题中，文本组首轮求助 0 题，工具组 57 题。渠道、菜单与提示一起变化。文本组仍有求助循环。研究者另行批准的 134 题无规划复跑和[三组轨迹复核](experiments/alfworld-stage-delegation/v05-three-arm-analysis.md)已结束。 |
| [在线 Planner 与直接执行](experiments/alfworld-stage-delegation/README.md#最新三组结果) | 各自配对后，DeepSeek 组为 107 对 108（134 题），Qwen 组为 101 对 100（123 题）。两组成功率差的区间均跨零。Qwen 仍有 11 条缺评。[格式复评](experiments/alfworld-stage-delegation/README.md#keep-格式补充复评)另记。 |
| [训练集后缀校准](experiments/alfworld-stage-delegation/v05-train-suffix-calibration.md) | 两个决策点各比较两份回复，每份执行两次，八条都成功。双书题由 Executor 纠正修订中的持物错误。校准只验证了接口，未更新参数。 |

### 已停用的逐步监测与六配置实验

| 记录 | 决定与审核状态 |
| --- | --- |
| [四框架与早期六配置](experiments/planner-centered/README.md) | 2026-11-19 研究者授权用同济 API 验收四框架，HTML 与源码待审核。ALFWorld 四模型四框架 2,144 个组合保存了原生评分。[原生工具验收](experiments/planner-centered/README.md#六配置原生工具协议)与后来的两阶段验收分开留存。 |
| [v2 开发题两轮验收](experiments/planner-centered-v2/README.md#本轮单任务实机验收) | 按授权合入本地 `main` 后跑一题，每组最多 20 步。首轮五组成功，PC-F 缺修订理由而缺评。明确 `revision_reason` 并重排提示后，复验六组成功，未覆盖 PE-D 在线求助或修订理由分支。原轨迹待审核。 |
| [v2 完整测试 run02](experiments/planner-centered-v2/README.md#完整测试结果与最终异常审查) | 按授权独立重启，完成[配额修复与恢复](experiments/planner-centered-v2/README.md#run02-quota-中断与恢复)。804 条中 465 条获评，333 条协议终止、6 条外部故障。缺评分布不均，限制架构比较。[首轮 75 条核查](experiments/planner-centered-v2/README.md#首轮-75-条协议缺评核查)只覆盖部分协议终止。 |
| [`test/1` 三轮验收](experiments/planner-centered-v2/README.md#单题-test1-的三轮复验) | 研究者接受单个 JSON 对象的完整外层围栏，授权提交既有改动后修订解析并复验。解析修订见 `937ff44`。03 六组均成功，旧缺评与得分未改，待审范围见下表。 |

### 11 月审核清单的去向

[原清单与逐项依据](https://github.com/anxi710/plan-execute-optimization/blob/2be27624f05e6c658f2a0a80fa0167d46ab7b095/DISCUSSION.md#全面审核清单)覆盖当时 `59faddd` 加工作区修改、提案 v0.6、run02 和 `test/1` 三次验收。六配置已停用。技术检查不改变人工审核状态，旧缺口不自动触发补跑。

| 编号 | 状态与核查位置 |
| --- | --- |
| A1、A2、A4 | 待人工验收。[03 的 93 次请求](experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验)可核对角色文案、工具交接、用量、停止行为及 PC-S 事件 18 的围栏接受。PC-F 本次没有围栏输出。[当时配置](https://github.com/anxi710/plan-execute-optimization/blob/593ad0b/src/recipe/planner-centered/config.yaml) |
| A3、A4 | 03 未触发 PE-D 在线求助或 PC 弃用目标。旧 PE-D-S 的求助不能代替 PE-D-F 验收。若复用才另定覆盖范围。 |
| A8 | 待人工复核 [run02 的评分覆盖和恢复成本](experiments/planner-centered-v2/README.md#完整测试结果与最终异常审查)。[03 围栏复验](experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验)与 [02 目录复验](experiments/planner-centered-v2/README.md#六配置独立目录更新后的复验)均为单任务验收，不能代替全量比较。 |
| A9 | [《Planner Matters!》来源修正](DISCUSSION.md#pc-的职责与执行式验证)待人工复核。已读 Web 路径的 Actor 逐步行动，完整 RL 实现暂未核实。 |
| A5、A6、D7 | 已处理。新实验独立计分，[环境修复](experiments/planner-centered-v2/README.md#环境与依赖)、完整运行和配额恢复已结束，旧成绩保留。 |
| A7、A10、D16 | v0.6 待审时由 v0.7 接替。[计划 v1.2](archive/NEXT_PHASE_PLAN-v1.2.md)以待审状态归档，M0–M4、H01、`K=4`、SFT 起点和三配置矩阵都没有转为执行安排。 |

[设计与研究问题的去向](DISCUSSION.md#全面审核清单)保留 D、R 编号。[旧接口的 Q1–Q4 与 P1–P14](experiments/planner-centered/README.md#协议变更与撤回项)按当时的协议版本解释。

</details>

<details id="implementation-context">
<summary>现用入口与历史复现边界</summary>

- [完整评测](src/recipe/stage-delegation/README.md)与[单任务验收](src/recipe/planner-centered/README.md#串行阶段委派入口)共用 [Toolkit 执行与采样组件](src/toolkit/README.md#执行与采样的组合)。协议 v0.4 定稿于 `3dcdd5c`，完整配对评测使用 `0428698` 加工作区改动。复现各轮时读取运行目录的实际源码和配置。
- 持久环境 `planner-eval` 按[依赖与环境设置](src/toolkit/README.md#alfworld-与-scienceworld)重建。研究者决定保留 ALFWorld 已填参数、按状态筛选的[动作菜单](src/toolkit/README.md#统一提示词)，仅提供给 Executor。降低格式错误和补充状态信息的作用尚未分离。
- [输入窗口](src/toolkit/README.md#输入上下文窗口)默认 `max_input_tokens: null`，不自动压缩。[推理设置](src/toolkit/README.md#模型推理设置与输出)区分服务端推理、显式思考和框架状态。
- 研究者要求删除旧兼容逻辑并保留历史数据。六配置实验名为 `planner-centered-v2`，协议为 `two-phase-v3`，单独计分。复现使用[当轮源码、提示与依赖](experiments/planner-centered-v2/README.md#输入规划表示与上下文)，当前入口不续跑旧实验。[已撤回的协议设计](experiments/planner-centered/README.md#协议变更与撤回项)

</details>

<details id="proposal-history">
<summary>已被替代或归档的研究方案</summary>

- [提案 v0.6](archive/PROPOSAL-v0.6.md)保留六配置比较和逐动作 PC。v0.7 转向阶段内自主执行，旧稿审核结束，未追认为通过。
- [实验计划 v1.2](archive/NEXT_PHASE_PLAN-v1.2.md)以待审状态归档，原里程碑与训练设想没有获批执行。
- [阶段委派方向讨论稿](archive/SERIAL_PLANNER_DRAFT.md)记录从组会反馈到以 ALFWorld 推演串行委派的经过。
- [更早的研究方案与证据](archive/pre-v04/RESEARCH.md)保留 D03、D05 等题卡及当时的优先级、未决项和历史决定。

### 研究者提供的早期训练背景

据研究者说明，早期工作关注规划幻觉、错误累积、奖励塑形与信用分配。Planner 一次生成整题计划，固定 Executor 执行。曾探索 SFT → GRPO，奖励含 `r_exec` 和 `r_fmt`。研究者确认 `r_exec` 只取任务完成结果，不含 ECGR 或有无计划的比较。[历史 D03](archive/pre-v04/RESEARCH.md#d03)保留当时的讨论。

早期使用 VeRL、verl-agent 和 vLLM，涉及 ALFWorld、ScienceWorld 和 WebShop。这套训练代码和结果尚未迁入本仓库核验。既有实现不限定新提案的方法，也不作为新贡献。

</details>

<details id="submission-constraints">
<summary>投稿目标与资源边界</summary>

投稿目标为 ICML 2027。预期贡献在 Planner 的训练方法、训练信号或学习效率。正式截止日期尚未在本项目核实，旧工期仅供参考。

研究者说明本阶段最多可使用 8 张 A100，模型优先探索 1.5B–13B。单卡显存、可用卡时和基线训练耗时待核对，尚未批准训练预算。L40 PCIe / 48GB 属于[早期规划背景](archive/pre-v04/RESEARCH.md#submission-constraints)。

</details>

<details id="research-process">
<summary>工作流来源与人工审核</summary>

研究助手使用 GPT-6.3 Astra。它与实验中的 Planner 和 Executor 分开。推理模式是[使用建议](README.md#让-astra-接续研究)，不改变实验协议、模型或预算。

按[研究判断](AGENTS.md#研究判断)在授权内构建原型，评价后修正。依赖中间产出的工作须有对应版本的人工审核或明确的有界豁免。[操作边界](AGENTS.md#操作边界)

工作流来源为 `../auto-research/skills/research-workflow/SKILL.md`，本次核对版本为 `0.1.17-media.1`（auto-research 的 `a5a9aa3` 加本地工作区修改，见同仓库 `changes/W031.md`）。人工审核沿用同包 `references/human-review.md`。可选预审 W025 仍是独立试用。

此前依次使用 `0.1.11-synthesis.3`、`0.1.12-pre-review.1`、`0.1.13-routing.1`（`95de711`）、`0.1.15-review.1` 和 `0.1.16-design.1`（`a5a9aa3` 加本地修改，见 `changes/W029.md` 和 `changes/W030.md`）。[旧采用记录](archive/pre-v04/RESEARCH.md#decisions)

同仓库 `changes/W026.md` 比较了两版技能入口，各由独立会话处理三项合成任务，另一会话盲审。两版都保留人工审核、识别反例并将失联作业记为未知。新版有一处净差需读者补算，项目因此要求[分别报告分母与净差](experiments/README.md#如何解释结果)。该对照未比较推理档位或测量真实科研收益。

</details>
