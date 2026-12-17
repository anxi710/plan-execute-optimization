# 研究决定与审核沿革

[当前决定与授权](../RESEARCH.md#decisions) · [更早的研究记录](pre-v04/RESEARCH.md#decisions)

以下保留各版本当时的授权范围、审核状态和后续去向。

## 提案修订与实验决定

| 事项 | 决定与适用范围 |
| --- | --- |
| 冗余操作与负迁移 | 2026-12-17，研究者要求先查[候选方向](../DISCUSSION.md#怎样判断训练让模型养成了多做的习惯)的相关工作。[专题核查](../papers/redundant-actions-review.md)为本轮工作区版本，待审。训练配比已有先例，尚未确定冗余写入的后果能否解释跨工具退步。 |
| 局部修复对照 | 2026-12-17，研究者要求批判性修订[草稿](../DRAFT.md)，[两轮评议](../DISCUSSION.md#独立审核提出的问题)仅供参考。[主比较](../DRAFT.md#local-repair)、[开关对照](../DRAFT.md#switch)和[训练候选](../DRAFT.md#training-controls)待审。 |
| 文献与现成题 | 2026-12-17，研究者要求[逐篇复核](../papers/agent-dependency-review.md)，结合[原题与轨迹](../papers/benchmark-dependency-audit.md)、[本地证据](../experiments/task-composition/README.md#灯没亮足以判断样品不导电吗)和[讨论](../DISCUSSION.md#修好一项以后为什么还没做完)改稿。单智能体彩信排障与首轮核验均为建议。 |
| 故障搭配稿 | 2026-12-17，按研究者要求结合 [GPT](RESEARCH_PROPOSAL_REVIEW_GPT.md)、[Gemini](RESEARCH_PROPOSAL_REVIEW_GEMINI.md) 和[本地复核](../DISCUSSION.md#故障搭配能否替代权限回执)修订[当时的草稿](MMS_PAIRING_DRAFT.md)。仅授权改稿，归档时待审。 |
| 训练对象 | 2026-12-16，研究者确认直接对自主规划和调用工具的同一基模做后训练，主测试撤去外部计划。[原先只优化 Planner 的设置](https://github.com/anxi710/plan-execute-optimization/blob/58065b81f86126113a7b4ea33db44c417c1af1fb/AGENTS.md#L31)保留为系统对照。当时仅授权整理文档，[转向依据](../experiments/planner-to-agent.md)与[训练候选](DEPENDENCY_SPAN_DRAFT.md#怎样把步骤依赖变成训练信号)待审。 |
| 题目与切入点 | 2026-12-16，研究者认可[题目](DEPENDENCY_SPAN_DRAFT.md)，指出必需步数、依赖跨度和执行时间相互影响，从[步骤依赖跨度](DEPENDENCY_SPAN_DRAFT.md#先做什么和相隔多远)切入。[工单算例与训练信号](../DISCUSSION.md#模型怎样学会识别步骤依赖)待审。 |
| 早期草稿修订 | 2026-12-16，按研究者要求结合文献和直接训练基模的方向修订。[改选与保持](DEPENDENCY_SPAN_DRAFT.md#什么时候非换不可)、[训练题和选点](DEPENDENCY_SPAN_DRAFT.md#让数据和算法各自接受检验)、[效率比较](DEPENDENCY_SPAN_DRAFT.md#两条路最后都成功时怎样比较)、[评议](../DISCUSSION.md#提案还缺哪项关键比较)与[复算](../DISCUSSION.md#正确动作变了规划器也得换指导吗)当时均待审。 |
| ScienceWorld 题型规则对照 | 2026-12-10，研究者要求只用训练和开发示范归纳规则，授权新增 211 条执行并复用旧两组。七组测试已结束。[冻结协议](../experiments/sciworld-stage-delegation/family-rules-v1/protocol.md) · [七组结果](/reviews/scienceworld/analysis.html#family-rules) |
| ALFWorld 阶段收尾 | 2026-12-09，研究者决定停止追加本轮 ALFWorld 评测与训练投入。现有六组、历史结果及训练集后缀校准保留用于汇报和复用。[阶段实验报告](../experiments/alfworld-stage-delegation/phase-report.md) |
| v0.5 后训练接口 | 2026-12-09，研究者确认固定文本 `Action: replan`，授权在训练集做八条后缀校准。该轮已结束，范围止于执行校准。[协议与结果](../experiments/alfworld-stage-delegation/README.md#训练集八条后缀校准) |
| 串行阶段委派 v0.4 定稿 | 2026-12-09，研究者确认冻结 `3dcdd5c`，结束小规模推演。初始整题计划、按需求助、保留或修订均在同一 Executor 会话中完成。[协议与后续评测](../experiments/alfworld-stage-delegation/README.md#v04-定稿协议) |
| 串行阶段委派 v0.3 草案与原型 | 2026-12-07，按指示先提交至 `593ad0b`。两道 ALFWorld 开发题推演后缩短 v0.2，v0.3 分离环境状态，另做[导电题推演](../experiments/sciworld-stage-delegation/README.md)。研究者授权接入真实 Planner 核对提示，原型为 `f3647ae`。[草案](../experiments/alfworld-stage-delegation/README.md#v03-历史草案) · [实机轨迹](../experiments/alfworld-stage-delegation/README.md#实机运行) |

### 提案正文审核

提案与阶段委派协议独立编号。下表只记录提案审核。

| 事项 | 状态与依据 |
|---|---|
| v0.7 方向调整 | 2026-12-05，研究者确认按阶段委派方向重写[提案](../PROPOSAL.md)，仅本次重写免于再次审核。正文见 `6656b93`。具体实验、训练和预算另定。 |
| 新实验与 v0.6 | 研究者授权独立开展 `planner-centered-v2` 未训练框架测试，并同步提案、实现和记录。[v0.6](PROPOSAL-v0.6.md) 的审核基线为 `6f531c6`，由 v0.7 接替时仍待审核。 |
| v0.5 内容审核 | 2026-11-18，研究者在 Codex 对话中批准 2026-11-18 修订的 [v0.5 正文](https://github.com/anxi710/plan-execute-optimization/blob/a353451f35c9258528a1cd5eef044cac0ce90b24/PROPOSAL.md)，范围包括四种框架的正文、总览图与四张详图。审核对应未提交的工作区版本。 |
| v0.4 内容审核 | 2026-11-17，研究者在 Codex 对话中同意将 v0.4 列为通过审核。审核对应 2026-11-11 的正文修订，见 `0076b55:PROPOSAL.md`。 |

2026-11-12，研究者将研究重点转到提案 v0.4，原题卡归档。11 月 26 日要求先[盘点待审项](#11-月审核清单的去向)，再推演新架构。当天明确的[高层策略方向](../DISCUSSION.md#planner-centered-的研究主线与协议边界)允许 Executor 在阶段内自主行动、遇阻求助。该讨论未替换当时的 v0.6，也未批准具体协议、模型、实验或预算。

## 11 月 27 日组会反馈

研究者指定的[终版报告](../plan_execute_progress/261127-近期工作进展.pptx)仅在本地工作区。以下区分报告内容和研究者转述的反馈。

- 第 12 页将「先查哪件家具」归为 Executor 的局部搜索。同初态换路线可以诊断指导是否被采用。要研究高层规划，还要看选择能否改变后续阶段、依赖或返工。[组会反馈与讨论](https://chatgpt.com/s/cx_6b1128f1b980819196908b4b148a53c8) · [采样诊断](../experiments/strategy-sampling/README.md#结果)
- 据研究者转述，导师要求在草稿阶段明确优化目标。目标是改善整任务成功率和执行效率。串行实验分开记录环境步、规划调用和双方 token，真实 Harness 还看端到端等待时间。权衡、奖励与信用分配待定。[提案中的计量口径](../PROPOSAL.md#成功与成本的可比口径)
- 第 10 页的并列图曾引起对规划粒度的误解。Planner 作出高层决定，执行过程与终局提供评价证据，训练时在输出 token 上计算损失。第 17 页的成功筛选式 SFT 是待验证示例，可能连同 Executor 救回的错误委派一起模仿。第 18 页允许在授权内构建闭环，不要求零样本 PC 先胜过直接执行。

[11 月 26 日封版与核查](../plan_execute_progress/analysis/seal_revision_report.md)记录前一版 PPTX、PDF 与讲稿的审核，保留 run02 的交付负结果、原生零分与缺评的区别。报告内的旧 `exports/` 文件在本地已缺失。[上一轮原始复核](../plan_execute_progress/analysis/final_revision_report.md)覆盖采样、评分、全部尝试成本及围栏事件。[初次补图证据](../plan_execute_progress/analysis/local_verification.md)保留。

## 已结束的实验

### 阶段委派的验证范围

[提案](../PROPOSAL.md#阶段委派与反馈协议)设想每个阶段使用新上下文。[v0.4](../experiments/alfworld-stage-delegation/README.md#完整测试结果) 和 [v0.5](../experiments/alfworld-stage-delegation/README.md#求助渠道复验结果) 均在同一会话运行，跨会话交接待验证。v0.4 终局轨迹已复核，待研究者审核。研究者另行批准的无规划复跑和[三组复核](../experiments/alfworld-stage-delegation/v05-three-arm-analysis.md)已结束。[后缀校准](../experiments/alfworld-stage-delegation/v05-train-suffix-calibration.md)只验证了接口。

### 已停用的逐步监测与六配置实验

- 2026-11-19，研究者授权用同济 API 验收[四框架](../experiments/planner-centered/README.md)，HTML 与源码待审。[原生工具协议](../experiments/planner-centered/README.md#六配置原生工具协议)与后来的两阶段实验单独计分。
- [v2 开发题验收](../experiments/planner-centered-v2/README.md#本轮单任务实机验收)按授权在本地合并后运行一题，每组最多 20 步，原轨迹待审。[run02](../experiments/planner-centered-v2/README.md#完整测试结果与最终异常审查)获准独立重启并完成[配额恢复](../experiments/planner-centered-v2/README.md#run02-quota-中断与恢复)，缺评分布限制架构比较。
- [`test/1` 三轮验收](../experiments/planner-centered-v2/README.md#单题-test1-的三轮复验)中，研究者接受单个 JSON 对象的完整外层围栏，授权先提交既有改动再修订解析并复验（`937ff44`）。旧缺评与得分保留。

### 11 月审核清单的去向

[原清单与逐项依据](https://github.com/anxi710/plan-execute-optimization/blob/2be27624f05e6c658f2a0a80fa0167d46ab7b095/DISCUSSION.md#全面审核清单)覆盖当时 `59faddd` 加工作区修改、提案 v0.6、run02 和 `test/1` 三次验收。六配置已停用。技术检查不改变人工审核状态，旧缺口不自动触发补跑。

| 编号 | 状态与核查位置 |
| --- | --- |
| A1、A2、A4 | 待人工验收。[03 的 93 次请求](../experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验)可核对角色文案、工具交接、用量、停止行为及 PC-S 事件 18 的围栏接受。PC-F 本次没有围栏输出。[当时配置](https://github.com/anxi710/plan-execute-optimization/blob/593ad0b/src/recipe/planner-centered/config.yaml) |
| A3、A4 | 03 未触发 PE-D 在线求助或 PC 弃用目标。旧 PE-D-S 的求助不能代替 PE-D-F 验收。若复用才另定覆盖范围。 |
| A8 | 待人工复核 [run02 的评分覆盖和恢复成本](../experiments/planner-centered-v2/README.md#完整测试结果与最终异常审查)。[03 围栏复验](../experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验)与 [02 目录复验](../experiments/planner-centered-v2/README.md#六配置独立目录更新后的复验)均为单任务验收，不能代替全量比较。 |
| A9 | [《Planner Matters!》来源修正](../DISCUSSION.md#pc-的职责与执行式验证)待人工复核。已读 Web 路径的 Actor 逐步行动，完整 RL 实现暂未核实。 |
| A5、A6、D7 | 已处理。新实验独立计分，[环境修复](../experiments/planner-centered-v2/README.md#环境与依赖)、完整运行和配额恢复已结束，旧成绩保留。 |
| A7、A10、D16 | v0.6 待审时由 v0.7 接替。[计划 v1.2](NEXT_PHASE_PLAN-v1.2.md)以待审状态归档，M0–M4、H01、`K=4`、SFT 起点和三配置矩阵都没有转为执行安排。 |

[设计与研究问题的去向](../DISCUSSION.md#全面审核清单)保留 D、R 编号。[旧接口的 Q1–Q4 与 P1–P14](../experiments/planner-centered/README.md#协议变更与撤回项)按当时的协议版本解释。

## 历史提案

- [故障搭配稿](MMS_PAIRING_DRAFT.md)是[两轮评审](../DISCUSSION.md#独立审核提出的问题)所读版本。固定搭配由取题引入，读对权限也未必提高交付。
- [步骤依赖跨度稿](DEPENDENCY_SPAN_DRAFT.md)中的报表、工单改选条件缺少本地轨迹支持。
- [事后重试稿](HINDSIGHT_RETRY_DRAFT.md)保留推导与训练规模估算。降低梯度估计误差未必改善决策。以上三稿归档时均待审。
- [长时程任务选题前的讨论稿](LONG_HORIZON_DISCUSSION.md)保留信息获取、执行反馈、试错、规划与训练机会的候选机制。
- [提案 v0.6](PROPOSAL-v0.6.md)保留六配置比较和逐动作 PC。v0.7 转向阶段内自主执行，旧稿审核结束，未追认为通过。
- [实验计划 v1.2](NEXT_PHASE_PLAN-v1.2.md)以待审状态归档，原里程碑与训练设想没有获批执行。
- [阶段委派方向讨论稿](SERIAL_PLANNER_DRAFT.md)记录从组会反馈到以 ALFWorld 推演串行委派的经过。
- [更早的研究方案与证据](pre-v04/RESEARCH.md)保留 D03、D05 等题卡及当时的优先级、未决项和历史决定。

### 研究者提供的早期训练背景

据研究者说明，早期工作关注规划幻觉、错误累积、奖励塑形与信用分配。Planner 一次生成整题计划，固定 Executor 执行。曾探索 SFT → GRPO，奖励含 `r_exec` 和 `r_fmt`。研究者确认 `r_exec` 只取任务完成结果，不含 ECGR 或有无计划的比较。[历史 D03](pre-v04/RESEARCH.md#d03)保留当时的讨论。

早期使用 VeRL、verl-agent 和 vLLM，涉及 ALFWorld、ScienceWorld 和 WebShop。这套训练代码和结果尚未迁入本仓库核验。既有实现不限定新提案的方法，也不作为新贡献。
