# 研究工作台

更新：2026-12-12 · 阶段：ScienceWorld 七组测试完成，ALFWorld 阶段收尾，v0.5 文本求助已固定，提案 v0.7 · [研究网站](http://localhost:5173/)

## 当前判断

ScienceWorld 的 211 道题上，用训练和开发示范归纳、在测试前冻结的每类 2–4 条规则，复现了 MPO 相对通用提示的 23/26 题净增。三组共同获评的 206 题里，满分数是仅提示 96、加题型规则 119、加 MPO 122。MPO 比题型规则净多 3 题（+1.46 个百分点，95% 区间 −5.83 至 +8.74）。原 37 道 MPO 独胜只有 18 道也被题型规则做对。新规则还做对旧两组都失败的 25 道。整体成功率接近，逐题解法仍有差别。题型规则组的 211 条均获评。[三组结果与适用范围](experiments/sciworld-stage-delegation/family-rules-v1/results.md) · [两组共同获评 208 题中的 65 道分歧](experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md) · [七组核查页](/reviews/scienceworld/analysis.html#family-rules)

研究者决定结束本轮 ALFWorld 的追加投入。现有结果用于复盘、汇报和复用基线。结论适用于当前固定 Executor、环境接口和预算。后续研究方向仍以提案和独立实验的证据为准。[ALFWorld 阶段实验报告](experiments/alfworld-stage-delegation/phase-report.md) · [11 月 27 日以来的组会更新材料](experiments/progress-since-2026-11-27.md)

## 最大未知

在同一初态或求助点，仅换一次 Planner 回复，能否给出比整题成败更有用的训练信号？需要在相同采样预算下检验未见游戏的整题表现。跨会话阶段划分、交接能否减少返工，以及收益能否延伸到其他 benchmark 和真实 Harness，仍是后续问题。[单会话后训练讨论](DISCUSSION.md#单会话协议下的-planner-后训练) · [多环境研究问题](DISCUSSION.md#多环境串行验证与泛化条件)

## 下一步

后续研究要区分哪些新增信息帮助执行者在当前场景找到并辨认目标，以及哪些题只需按类型给出固定程序。已有证据限于这 24 个已见类型和每题一次执行。[训练与开发集规则对照](experiments/sciworld-stage-delegation/family-rules-v1/results.md)

用阶段实验报告和 11 月 27 日以来的进展摘要更新组会汇报。ALFWorld 的六组输入、终局、成本和轨迹按游戏编号留存。八条训练集后缀的同状态对照作为评测接口校准保留。[汇报更新材料](experiments/progress-since-2026-11-27.md) · [配对数据](data/alfworld/README.md) · [八条后缀逐步对照](experiments/alfworld-stage-delegation/v05-train-suffix-calibration.md)

<details id="current-proposal" open>
<summary>当前提案与阅读材料</summary>

- [当前研究提案 v0.7 · 长程任务中的阶段委派与规划修订](PROPOSAL.md)
- [Full-plan 优化文献调研](papers/fullplan-optimization-review.md)：一次规划的形成过程、学习近邻与证据筛选。
- [Planner-Centered 架构调研](papers/planner-centered-review.md)：在线闭环的架构先例、状态语义与未决优化对象。

</details>

<details id="research-process">
<summary>研究推进方式</summary>

研究助手使用 GPT-6.3 Astra。它与实验中的 Planner 和 Executor 分开。推理模式是[使用建议](README.md#让-astra-接续研究)，不改变实验协议、模型或预算。

工作流来源为仓库相对路径 `../auto-research/skills/research-workflow/SKILL.md`。本次采用 `0.1.13-routing.1`（auto-research 本地提交 `95de711`），此前依次使用 `0.1.11-synthesis.3` 和 `0.1.12-pre-review.1`。W026 的范围与合成对照见同仓库 `changes/W026.md`。可选预审 W025 仍是独立试用。人工审核沿用同包 `references/human-review.md`。[旧采用记录](archive/pre-v04/RESEARCH.md#decisions)

研究聚焦阶段划分、交接信息与根据执行反馈修订路线。主对照固定 Executor，在同一协议内检验 Planner 学习带来的增量。具体训练算法与信用分配仍待设计。

规划覆盖范围与形成过程的调用次数分别定义。高层规划不等于低层动作清单，也不因“脚本”类比固定为代码表示。[研究讨论](DISCUSSION.md)持续整理未确认的解释、假设和候选对照，与本工作台的已确认判断分开。

API 内置推理开关、显式思考文本和框架状态判断分开定义；文本是否参与参数更新须核对实际生成与训练 mask，不能由字段名或标签判断。[接口文档与 RAGEN 核查边界](DISCUSSION.md#模型内置推理与显式思考)

执行与证据要求沿用 [AGENTS.md](AGENTS.md#研究判断)。

</details>

<details id="decisions">
<summary>当前决定与历史入口</summary>

| 事项 | 状态与依据 |
|---|---|
| ALFWorld 阶段收尾 | 2026-12-09，研究者决定停止追加本轮 ALFWorld 评测与训练投入。现有六组、历史结果及训练集后缀校准保留用于汇报和复用。[阶段实验报告](experiments/alfworld-stage-delegation/phase-report.md) |
| v0.5 后训练接口 | 2026-12-09，研究者确认固定文本 `Action: replan`，授权在训练集做八条后缀校准。该轮已结束，范围止于执行校准。[协议与结果](experiments/alfworld-stage-delegation/README.md#训练集八条后缀校准) |
| 串行阶段委派 v0.4 定稿 | 2026-12-09，研究者确认将当前可运行协议定稿，并结束小规模推演。定稿实现与协议记录固定在 `3dcdd5c`。正式比较与训练另定。[定稿与证据](experiments/alfworld-stage-delegation/README.md#v04-定稿协议) |
| 串行阶段委派 v0.3 草案 | 2026-12-07，先按指示提交既有改动至 `593ad0b`，再用两道 ALFWorld 开发题推演。v0.2 按反馈缩短。v0.3 脱离具体任务，另存环境状态记录。按研究者指示，以该版本完成 [ScienceWorld 导电性推演](experiments/sciworld-stage-delegation/README.md)。[草案](experiments/alfworld-stage-delegation/README.md#v03-历史草案)保留当时的多阶段设想。 |
| v0.3 原型与实机验证 | 2026-12-07，研究者授权实现串行委派框架并接入真实 Planner，以便审核协议提示词。[实机轨迹与输入](experiments/alfworld-stage-delegation/README.md#实机运行)已在本地生成。持久 Conda 环境为 `planner-eval`，从 [Toolkit 配置](src/toolkit/README.md#alfworld-与-scienceworld) 可重建。当时原型见 `f3647ae`。 |
| v0.7 方向调整 | 2026-12-05，研究者确认以阶段委派方向重写当前提案，本次调整免于再次审核。[PROPOSAL.md](PROPOSAL.md) 正文随后随 `6656b93` 提交。v0.6 待审流程结束，具体实验、训练和预算另定。 |
| 11 月讨论顺序 | 2026-11-26，研究者要求先确定现有需要讨论与审核的问题，再开始新架构推演。先核对[统一清单](DISCUSSION.md#全面审核清单)，不在盘点中代选方案或启动运行。 |
| Planner-Centered 的架构意图 | 2026-11-26，研究者在当前对话中明确：学习高层策略，在现有 harness 外封装 Planner，Executor 在明确上下文内自主执行，认为规划无法继续时请求重规划。此为方向澄清；不批准具体协议、模型、实验或预算，也不自动覆盖提案 v0.6。[讨论](DISCUSSION.md#planner-centered-的研究主线与协议边界) |
| 项目关注方向 | 2026-11-12 研究者明确要求转向 PROPOSAL.md 中的新提案。 |
| v0.4 内容审核 | 2026-11-17，研究者在 Codex 对话中同意将 v0.4 列为通过审核。审核对应 2026-11-11 的正文修订，见 `0076b55:PROPOSAL.md`。 |
| v0.5 内容审核 | 2026-11-18，研究者在 Codex 对话中批准 2026-11-18 修订的 [v0.5 正文](https://github.com/anxi710/plan-execute-optimization/blob/a353451f35c9258528a1cd5eef044cac0ce90b24/PROPOSAL.md)，范围包括四种框架的正文、总览图与四张详图。审核对应未提交的工作区版本。 |
| 新实验与 v0.6 | 研究者明确要求启动独立的 planner-centered-v2，先测试未经专项训练的框架表现；已授权同步提案、实现与记录。v0.6 的原审核基线为 `6f531c6`，由 v0.7 接替时仍待审核。[归档正文](archive/PROPOSAL-v0.6.md) |
| 六配置兼容边界 | 研究者明确要求删除旧实验的兼容逻辑，保留历史数据。六配置当时的运行与导出以 `two-phase-v3` 为边界，复现时使用对应历史代码。 |
| 环境与上下文 | 采用 ALFWorld 0.4.2 和主 requirements 固定依赖；输入 token 窗口可配置，默认 null，不新增压缩。 |
| 旧研究方案 | 保存于 archive/pre-v04/RESEARCH.md，保留原题卡、证据和决定；不再作为当前计划。 |
| 首轮采样诊断 | 研究者授权使用 DeepSeek 开展首轮采样诊断。 |
| 提示重排与再采样 | 研究者明确授权先明确 revision_reason 的 JSON 字段要求，再将两角色历史前移、指导后置，并重采样同任务六配置。第二轮均 4 步成功，EO 单独恢复一次；原轨迹不改写，修改后的计划理由分支与 PE-D 在线求助仍未在第二轮触发。 |
| 本轮 v3 单任务验收 | 研究者授权先提交并合并本地 main，再运行一个真实 ALFWorld 任务。六配置各最多 20 步，五组原生成功，PC-F 因缺少修订原因缺评；完整原始轨迹保留，未补跑，待研究者审核。 |
| 四框架接口验收 | 2026-11-19 研究者授权使用同济 API。真实接口验收完成，[HTML 与源码](experiments/planner-centered/README.md)待研究者审核。 |

此前的分组、编号、归并与审核决定保存在[历史决定](archive/pre-v04/RESEARCH.md#decisions)。固定研究约束与操作规则仍见 [README](README.md) 和 [AGENTS](AGENTS.md)，不复制为另一套状态。

2026-12-12，研究者决定使用 GPT-6.3 Astra 辅助科研，授权调整项目组织与本地 auto-research。[现行来源与审核边界](#research-process) · [修订依据与验证限制](DISCUSSION.md#科研助手的工作方式)

</details>

<details id="judgment-context">
<summary>当前判断的依据与历史方案</summary>

ScienceWorld 原四组共 844 条，830 条获原生评分。在 MPO 与无规划共同获评的 207 题上，MPO 多做对 29 题，配对成功率提高 14.01 个百分点（95% 区间 [+7.25, +20.77]）。其中 23 题的净增来自物态变化、导电性、植物生长和温度测量。两种在线 Planner 相对无规划的区间均跨零。98 条接口缺评已补跑，最终 14 条缺评都有截断或缺少编号步骤的实际回复。每题每组只保留一次计分执行。[ScienceWorld 原四组报告](experiments/sciworld-stage-delegation/README.md#v05-四组测试集对照) · [同题原始动作与反例](experiments/sciworld-stage-delegation/README.md#规划文本怎样影响执行)

ALFWorld 原四组中，23 道只说放置干净或冷却物品的题，无规划组成功 6 题，MPO 组成功 20 题。给同一 Executor 相同的判分说明后，仅规则成功 20 题，再加 MPO 成功 21 题。原先只有 MPO 成功的 14 道题，仅给规则也全部成功。本轮唯一的独胜来自第 36 题的物品选择。配对差为 +4.35 个百分点，95% 区间为 [0, +13.04]。这支持判分知识解释原来的主要得分差。加 MPO 后，这 23 题的计分轨迹合计少用 52 步和 31.3% 的 token。全量 134 题中，两组分别成功 122 和 124 题，均无缺评。这套设置仅靠成功率很难区分外部规划的作用。两组都成功的 117 题中，加 MPO 的计分轨迹合计少走 130 步。[得分差异与判分规则](experiments/alfworld-stage-delegation/v05-mpo-gains.md) · [六组结果与成本](experiments/alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照) · [同题轨迹](/reviews/alfworld-mpo/analysis.html#scoring-rules) · [本地 baseline 数据](data/alfworld/README.md)

原有的 DeepSeek 和 Qwen 文本规划组分别确认成功 107 和 101 题。相对同一无规划组，配对差分别为 −0.75 和 +0.81 个百分点，区间均跨零。Qwen 仍有 11 条解析或截断缺评。在线规划组还改变了求助权限，MPO 的增益有多少来自训练仍待同接口的训练前后对照。[原三组结果](experiments/alfworld-stage-delegation/README.md#最新三组结果)

重规划现接受 `<plan>KEEP</plan>` 后恰好多一个 `</plan>`。五条原格式缺评均已通过补充续跑拿到原生零分，其中三条从第二次卡点继续。#40 用尽 60 次 Executor 请求时只走了 13 个环境步。[KEEP 补充复评](experiments/alfworld-stage-delegation/README.md#keep-格式补充复评)

此前的三组评测固定 DeepSeek 执行，两个规划组均使用 Qwen3.8-27B。无规划、文本动作、原生工具各跑 134 题，分别确认成功 103、99、92 题。配对成功率区间均跨零。工具组开局占位求助更多，文本动作组的 token 用量接近无规划组。[全量轨迹分析](experiments/alfworld-stage-delegation/v05-three-arm-analysis.md)

两个训练决策点的八条后缀均成功，候选间观察到的成功率差值均为零。书桌题收到修订的两条轨迹都立即执行了第一步腾手指令，后来由 Executor 纠正了计划中的持物错误。同状态换回复可以估计该回复对固定 Executor 的增量效用。每份候选只执行两次，成本差的稳定性仍未知。全轮共用 265,570 个已报告 token。[校准结果与逐步对照](experiments/alfworld-stage-delegation/README.md#训练集八条后缀校准) · [规划效用的归因边界](DISCUSSION.md#规划如何影响执行)

文本 replan 与无规划反转的 22 题中，唯一实际下发修订的是文本组失败的任务 51。文本组独自成功的 12 题中没有改写计划。已回查初始计划、`KEEP`、实际修订消息和后续环境反馈。[反转案例与逐步证据](experiments/alfworld-stage-delegation/README.md#文本-replan-与无规划的胜负反转复核)

其余 7 次下发修订中，两次促使 Executor 采用自己已提出的可行路线。另一次成功靠 Executor 随后自行发现持物限制。四次发生在两组都失败的题，所报告的卡点仍在。[七次修订的逐步证据](experiments/alfworld-stage-delegation/README.md#剩余已下发修订的复核)

全量复核显示，72 道两组初始计划逐字相同的题中，原生工具首轮求助 28 题，文本动作 0 题。两种渠道共下发 32 次替换计划。记录中既有正确动作已经可用而需要确认的例子，也有错误状态判断得以延续的例子。冷却是两种 Planner 条件共同的失效点，21 题确认成功为文本 10、原生 9、无规划 18。[全量报告与事件证据](experiments/alfworld-stage-delegation/v05-three-arm-analysis.md)

在两个型号都下发了初始计划的题上，DeepSeek 比历史 Qwen 更常写入主动冷却和逐件交付。冷却任务上，DeepSeek 文本组与同期直接执行组都完成了 16/21 题。计划内容的改进与相对直接执行的收益可以分开观察。[初始计划与在线修订](experiments/alfworld-stage-delegation/README.md#初始计划与在线修订)

从真实 Harness 的长程调度中抽出阶段委派。在多个交互 benchmark 上，固定单个 Executor 串行执行，只优化 Planner，检验阶段划分、信息交接和求助后的修订能否提高整题成功率、减少环境步数和规划调用。[当前提案](PROPOSAL.md)

研究者已冻结当前可运行的 `stage-delegation-v0.4`，并结束本轮小规模推演。现有协议覆盖初始整题规划、固定 Executor 执行，以及求助后的计划保留或修订。求助后沿用同一会话。原六配置已停用，既有代码与实验记录保留在 Git 历史和实验目录。[定稿协议](experiments/alfworld-stage-delegation/README.md#v04-定稿协议) · [六配置历史实验](experiments/planner-centered-v2/README.md)

完整 ALFWorld 测试中，双方均有评分的 121 题上，带 Planner 成功 94 题，无 Planner 成功 96 题。该轮未观察到明确的成功率提升。带 Planner 组另有 13 条缺评，接口报告的总 token 多 52.3%。结论限于该次 Qwen3.8-27B Planner 与固定 DeepSeek-V4.1-Flash Executor 的单轮对照。[完整结果与限制](experiments/alfworld-stage-delegation/README.md#完整测试结果)

v0.5 复验覆盖两种求助渠道各 134 题。在双方均进入 Executor 的 125 道同题上，文本 `replan` 组 0 题首轮求助，原生工具组 57 题。动作组已报告 token 少 40.4%，配对成功率差为 +3.36 个百分点，区间跨零。原生工具渠道及配套提示是开局占位求助的主要诱因，动作组仍有完成状态误判和后续求助循环。[求助渠道复验结果](experiments/alfworld-stage-delegation/README.md#求助渠道复验结果)

研究者明确了长期架构意图：学习驱动整任务的高层策略，在现有 harness 外增加 Planner 封装，每次派发一个阶段性目标，让固定 Executor 在新的上下文里自主执行。Executor 完成后返回结果，途中可主动求助。Planner 根据回执决定如何回应或调整路线，阶段内无需监控。当前 v0.4 固定为整题计划与同会话反馈。多阶段切换、正式实验和训练的设计仍待确定。[概念澄清与协议问题](DISCUSSION.md#planner-centered-的研究主线与协议边界)

`planner-centered-v2` 的 Qwen Planner／DeepSeek Executor 完整 ALFWorld test 六架构测试（804 条）已于 2026-11-23 15:01:26（北京时间）结束：465 条有有效原生评分，339 条缺评，其中 333 条协议终止、6 条外部故障。配额修复后的恢复按原预算完成，首轮有效评分与协议缺评未重采。最终异常审查页已生成，使用[独立静态入口](http://127.0.0.1:4176/failure-review.html)；大量且不均衡的协议缺评限制架构性能比较。[完整结果与口径](experiments/planner-centered-v2/README.md#完整测试结果与最终异常审查)。该矩阵使用未经专项训练的模型。

围栏解析容忍后的 `test/1`（清洗 bowl 后放入 cabinet）03 六配置验证已于 2026-11-25 19:02:32（北京时间）完成，六组均获原生奖励 1，无协议缺评或重采。共 67 个真实步、93 次请求和 113,233 token。PC-S 的 Planner 事件 18 实际输出围栏 JSON，已正常应用并继续执行，原文仍保留；PC-F 本轮没有围栏输出。模型仍为 Qwen Planner／DeepSeek Executor，每组最多 20 个真实步、并发 1；两种 PE-D 在线求助及弃用目标分支未触发。此前 02 的两条围栏缺评及所有旧轨迹保持原样，单次成功不证明架构性能或因果收益。[本轮完整轨迹页](http://127.0.0.1:4179/alfworld.html#/?tab=read&left=m1-t1-pc-s) · [设置与结果](experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验)

PE-D 的 `Thought` 与原生工具调用可以同时出现；已观察的异常是文字表示准备执行，实际却重复请求规划。本地调用链没有强制工具选择或把 Thought 改写成调用。按研究者要求，当前工作区已统一为单轮环境行动／规划求助二选一，并按六种配置、再按 benchmark 保存完整文案，Full/sub 在目录层面分开；不再叠加基础 Action 要求与后置求助例外。当前单任务复验用于检查实际组装，不能据此确认旧行为的原因或架构性能收益。[提示词组织](src/toolkit/README.md#统一提示词) · [接口与解释边界](DISCUSSION.md#当前协议拒绝与规划能力的区分)

研究者接受单个 JSON 对象的外层 Markdown 代码围栏，并授权先提交已有工作区、再修改解析并启动新单任务验证。此前改动分三批本地提交至 `59faddd`。解析修订见 `937ff44`，仅在解析副本中移除完整三反引号围栏，再执行原有字段、阶段和证据校验，原始响应保留。Toolkit 与 Recipe 离线检查共 123 项通过、5 项跳过，`test/1` 03 已按相同模型和六配置预算完成；训练奖励设计仍未确定，旧协议缺评不回改。[讨论与边界](DISCUSSION.md#当前协议拒绝与规划能力的区分) · [本轮设置](experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验)

11 月的[计划 v1.2](archive/NEXT_PHASE_PLAN-v1.2.md)保留当时的候选对照、训练设想及其依据。当前的研究问题、比较思路和证据范围以[研究提案](PROPOSAL.md)为准。

2026-11-12，研究者将 v0.4 列为当前关注提案，留待后续审核。原 D03、D05 及其他题卡随[历史研究方案](archive/pre-v04/RESEARCH.md)归档。旧方案的候选优先级与下一步指归档时的安排。原证据、未决项和历史决定随题卡保留。

</details>

<details id="unknown-context">
<summary>尚未确定的设计与证据</summary>

候选是否缺少有价值的战略差异、什么执行证据足以支持低成本评价，以及反馈能否改善 Planner 学习，仍是待验证的问题。

给两组同一份环境判分说明后，23 道题上的额外规划收益只有一道独胜。在更多采样和其他任务中能否重现这点差异与执行成本差，仍待验证。训练的贡献还需在同一基座与首条注入方式下比较训练前后的规划。本项目在线 Planner 在相当预算下能否改善整题结果仍待测量。[得分归因与待验证对照](DISCUSSION.md#强模型是否需要独立-planner)

学习建模还需先讨论：当前 Planner 每次重建输入，保留公开执行历史和选定规划状态，但不完整回送自身的决策历史。单轮请求不排除多轮策略优化，初始／动态规划也不自动要求多个 RL 目标；尚未确定记忆表示、完整轨迹的信用分配及训练接入方式，未实现 RL 训练适配。[代码依据、近邻与待验证风险](DISCUSSION.md#多轮策略上下文重建与初始动态规划)

当前 v0.4 已确定单会话交互边界。多阶段设计仍要回答交付什么证据、何时开启新会话，以及如何恢复受影响的阶段。先前单步 PC 与《Planner Matters!》的逐步 Actor 都通过每步回调控制执行。新协议与既有 PE-D 的重合程度须按实际职责判断。[原文、固定代码与比较](DISCUSSION.md#pc-的职责与执行式验证)

用于学习的规划表示、内部形成过程、评价方法和更新算法尚未选定。多轮形成、经验检索、元规划库、树搜索和条件转换图均不因方向切换成为必需组件。当前阶段委派与固定计划评估共用 [`toolkit.rollout` 的执行与采样组件](src/toolkit/README.md#执行与采样的组合)。既有六配置保存在 [Git 历史](src/toolkit/README.md#四种运行框架)。

首轮 ALFWorld 诊断确认了一个独立采样漏掉可行路线的案例。该路线由固定 Executor 三次执行成功，与独立采样代表路线的步数相同。发生频率、跨任务和模型的适用范围仍待验证。[采样诊断](experiments/strategy-sampling/README.md)

旧 `native-tools-v1` 的六配置经 Magpie 调用 `tongji/DeepSeek-V4.1-Flash`，分别从同一 ALFWorld `dev/2` 初态完成任务，原生奖励均为 1。两种 PC 均逐步监控并走过阶段切换，当时实机的 PE-D 只观察到初次规划；PE-D-S 的补验确认收紧提示后首份交付聚焦一个子目标。旧协议证据与当前两阶段验收分别保留。单任务运行用于验收接口与行为；框架成功率、成本优势及学习收益仍需独立评估。[实施方案](experiments/planner-centered/protocol-design.md) · [旧协议实机验收](experiments/planner-centered/README.md#六配置原生工具协议) · [18 项讨论](DISCUSSION.md#规划覆盖范围与控制权)

</details>

<details id="next-context">
<summary>审核与原型推进方式</summary>

[冻结协议](experiments/sciworld-stage-delegation/family-rules-v1/protocol.md)限定了比较口径。[逐题分歧](experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md)可用来检查规划文本与实际动作是否一致。这里每组每题只有一次执行，不能把胜负直接归因于某一句提示。

11 月的[清单](DISCUSSION.md#全面审核清单)保留已实现协议与旧轨迹的审核范围。研究者已确认本次方向调整可直接并入提案。模型、训练方法和执行预算仍待确定。

使用[本轮 test/1 03 完整轨迹页](http://127.0.0.1:4179/alfworld.html#/?tab=read&left=m1-t1-pc-s)审核围栏原文、PC-S 事件 18 的接受及后续执行。采样服务已正常退出，页面由 `planner-alfworld-prompts-review-4179.service` 独立静态服务提供。此前[02 完整轨迹页](http://127.0.0.1:4178/alfworld.html#/?tab=read&left=m1-t1-pe-d-s)及完整矩阵全部 1,417 次尝试保持原样。后续改动或实验待研究者指示。[本轮范围与结果](experiments/planner-centered-v2/README.md#完整-json-围栏容忍后的复验) · [剩余审核项](DISCUSSION.md#全面审核清单)

研究继续采用“工作假设—构建—评价—修正”。讨论足以指导一轮实现后，可以用原型和实验回答未决的经验问题，不要求先证明所有组件独立有效。

</details>

<details id="evidence">
<summary>证据状态</summary>

两份专题调研记录了论文与官方代码的核查范围及限制。已有文献与历史证据分别见[论文索引](papers/README.md)和[原来源索引](archive/pre-v04/RESEARCH.md#direction-sources)。

[同任务的高层战略采样](experiments/strategy-sampling/README.md)保留结果、标注和原始执行轨迹。可运行的代码与协议见[战略采样 Recipe](src/recipe/strategy-sampling/README.md)。

研究者指定的[组会终版报告](plan_execute_progress/261127-近期工作进展.pptx)为 11 月 27 日版，文件仅在本地工作区。第 12 页对 ALFWorld 预实验的粒度复盘及师兄的反馈见[研究讨论](DISCUSSION.md#planner-centered-的研究主线与协议边界)。[11 月 26 日封版与核查](plan_execute_progress/analysis/seal_revision_report.md)对应前一版的 PPTX、PDF 与讲稿，保留 run02 的端到端交付负结果、原生零分与缺评的区别，以及任务结果与成本的边界。[上一轮原始复核](plan_execute_progress/analysis/final_revision_report.md)已读取采样、最终评分、全部尝试成本及围栏事件的原始记录；[初次补图证据](plan_execute_progress/analysis/local_verification.md)保留。

</details>

<details id="submission-constraints">
<summary>投稿目标与已有资源背景</summary>

投稿目标仍为 ICML 2027，优化贡献应落在 Planner 的训练方法、训练信号或学习效率。正式截止日期尚未在本项目核实，旧方案的工期情景不自动成为新提案排期。

研究者说明本阶段最多可使用 8 张 A100；单卡显存、可用卡时及基线训练耗时待核对。模型优先探索 1.5B–13B。此前 L40 PCIe / 48GB 为历史规划参考；既有训练栈与实验背景不等于本仓库已复现结果。[原始记录与限制](archive/pre-v04/RESEARCH.md#submission-constraints)保留供接续使用。

</details>

<details id="experiment-context">
<summary>实验设置与历史证据</summary>

完整 ALFWorld `valid_unseen` 配对评测已复核 268 条终局轨迹。13 条缺评中，有 3 条是重规划明确给出 `KEEP` 后被拒收。10 条带 Planner 独自成功的轨迹没有生效的计划修订。缺评原文与正反案例已整理，待研究者审核。[完整评测结果与逐条证据](experiments/alfworld-stage-delegation/README.md#完整测试结果)

v0.5 求助渠道复验结束，两组均按严格 `<plan>KEEP</plan>` 规则完成 134 条。保留实际发出的求助、Planner 回复和执行轨迹，供研究者核查开局行为与任务完成判断的区别。[求助渠道复验协议与结果](experiments/alfworld-stage-delegation/README.md#v05-求助渠道复验)

已记录工具能正确接收却在开局发出占位求助的现象。研究者批准重跑无规划组的 134 题，再与 v0.5 的两种求助渠道逐题比较，交付分析页与对话气泡轨迹页。[三组横向对照](experiments/alfworld-stage-delegation/README.md#三组横向对照)

实跑已观察到自然求助、修订后续跑以及 10 次生效的 `KEEP`。仍出现未行动便求助、输出格式缺评和 ScienceWorld 开销集中在长输入等现象。斜面题的 `KEEP` 缺开标签修复只用留档回复离线核验。这些开发题观察用于界定协议证据，策略表现与学习收益仍待验证。[最新四题实跑](experiments/alfworld-stage-delegation/README.md#求助边界与-keep-四题复验) · [判断与限制](DISCUSSION.md#v04-定稿与推演收尾)

阶段委派各轮的任务、实际提示词、预算、结果与源码见 [ALFWorld 与 ScienceWorld 实机记录](experiments/alfworld-stage-delegation/README.md#实机运行)。早期导电题第 12 步原生失败且未触发求助，单次结果仍可从[原始验收记录](experiments/sciworld-stage-delegation/README.md#v04-实机验收)回查。

两轮单任务六配置验收均已完成：[首次](experiments/planner-centered-v2/README.md#本轮单任务实机验收)五组成功、PC-F 协议缺评，提示修订后的第二轮六组成功，原始轨迹待审核。两轮开发验收均未触发 PE-D 在线求助，该分支需结合完整测试进一步检查。该次完整矩阵按当时的任务、模型与预算运行。[固定设置与恢复边界](experiments/planner-centered-v2/README.md#完整测试集评测qwen-planner-与-deepseek-executor) · [剩余审核项](DISCUSSION.md#全面审核清单)

旧实验的 ALFWorld 四模型四框架 2,144 个组合已保存原生评分；其他环境的停止决定和既有成绩保留在[旧实验记录](experiments/planner-centered/README.md)，不作为当前待启动运行。

</details>

<details id="implementation-context">
<summary>原型入口、历史实现与环境检查</summary>

v0.4 定稿为 `3dcdd5c`。本轮完整配对评测使用 `0428698` 加工作区改动，运行目录保留实际源码与配置。各历史跑次按各自记录复现。[完整评测入口](src/recipe/stage-delegation/README.md) · [单任务入口](src/recipe/planner-centered/README.md#串行阶段委派入口)

研究者决定新建 [planner-centered-v2](experiments/planner-centered-v2/README.md)，不从旧实验导入成绩。旧实验的原始请求、评分、报告和源码证据保留；当前代码删除旧控制器、旧字段回退、旧轨迹读取、历史评分回填和跨运行融合。重现旧实验须检出其对应源码，不由当前入口续跑。

六配置实验使用 `two-phase-v3`，实验名称的 v2 与协议版本分别记录。非 EO 先直接生成初始规划；PE-D 由 Executor 原生调用 `request_plan` 按需求助；PC 固定执行一步、读取环境反馈、再由 Planner 监测。任务完成依据环境反馈。研究者接受 PE-D-S 在可直接完成任务时自主行动，工具说明保持原样，不加阶段门控。[运行实现](src/toolkit/README.md#四种运行框架)

六配置的 Planner 领域角色直接写入各配置的 benchmark 模块：ALFWorld 为 `household`、SciWorld 为 `scientific`、WebShop 为 `shopping`。框架按实际 `mode` 与 benchmark 加载唯一模块，不再通过中央模板插值。已完成 run02 使用当时的 benchmark 名称插值，其冻结源码与原始轨迹保留，不回改提示或成绩。[加载入口](https://github.com/anxi710/plan-execute-optimization/blob/593ad0b/src/toolkit/prompts/loader.py) · [目录与字段](src/toolkit/README.md#统一提示词)

六配置的 Planner 输入移除了初始规划和持续监测的英文阶段标题，保留各次请求所需的任务说明与格式要求。两阶段控制流不变，阶段标识仅写入轨迹日志；已完成实验仍以当时冻结提示为准。

PC 提示词按 full/sub 分别放在 `pc_f/` 与 `pc_s/`，每份 benchmark 模块各有 initial/monitor 文案，运行器每次选择一份，另附该模块的格式说明与 Schema。Monitor 已按维持、完成推进和弃用重规划整合：有证据表明当前目标无法推进时，Full 重规划剩余目标，Sub 给出新目标；被舍弃的旧目标定义原样记入轨迹，不能视为已完成。已保留研究者对 ALFWorld、PE 与 Executor 文案的手动删减，PC 四份初始／监测文案仅迁移；PC 文案继续待研究者审核。此前 `test/1` 未触发弃用分支。[Full 模板](https://github.com/anxi710/plan-execute-optimization/blob/593ad0b/src/toolkit/prompts/pc_f/alfworld.py) · [Sub 模板](https://github.com/anxi710/plan-execute-optimization/blob/593ad0b/src/toolkit/prompts/pc_s/alfworld.py)

六配置的后续版本取消了终局后的 Planner 自动复核。环境明确终止或真实步数预算耗尽后直接记录结果，中间奖励不单独触发停止。任务成败由环境反馈或提交验收确定。run02 与开发验收原有的收尾调用及成本保留。[六配置协议](experiments/planner-centered-v2/README.md#六配置的运行协议)

完整交互历史嵌入单次 prompt 正文。Toolkit 提供可配置输入 token 窗口，超限时丢弃最早的完整交互，保留当前任务、有效规划、当前观察和必要工具配对；完整日志不裁剪，没有自动压缩。研究者要求先不设数值，`max_input_tokens` 默认为 `null`。默认计数为明确标记的保守 UTF-8 估计，服务端用量单独记录，不将历次重复输入相加作为窗口占用。[上下文实现](src/toolkit/models/context.py)

Planner JSON 中的 `assessment` 表示当前可见状态或阶段判断，替换易误导的旧字段名，不是隐藏推理的总结，也不裁定任务成功。计划内部继续使用 JSON；标签表示仍待讨论。独立 Hard constraints、字符摘录和 Recent interactions 重复块已移除。观察从 1 连续编号，初始任务目标去重，PE-S 与 PE-D 提示分开，verified 阶段只回送必要已验证信息；尚未引入独立阶段语义 verifier。

实机审阅后，研究者授权明确 PC-F 的 `revision_reason` 同一 JSON 字段要求，并将两角色 prompt 的完整可见历史前移、本轮规则和当前计划状态后置。代码的计划变化判定范围暂不改变；历史是否导致 PE-D-S 减少求助尚无因果证据。已按授权以同任务、同模型和六配置各最多 20 个真实步完成第二轮采样，六组均成功，PE-D 求助未增加；01 原轨迹保留。提示实现现见提交 `0d8dac2`。02 实际运行源码仍以 `1972b47` 和当时保存的补丁为准。[修订与再采样记录](experiments/planner-centered-v2/README.md#本轮单任务实机验收)

研究者已授权一轮完整 ALFWorld test 六架构评测：134 游戏 × 6，共 804 条；确认 Planner 为 `Qwen3.8-27B`、Executor 为 `DeepSeek-V4.1-Flash`。沿用每条 20 个真实步、并发 4、共享 100 请求／分钟，使用独立配置、持久隔离源码副本与新运行目录；用户要求删除刚才的旧完整运行后从零重启，旧轮不混入新成绩；[本轮固定协议](experiments/planner-centered-v2/README.md#完整测试集评测qwen-planner-与-deepseek-executor)在启动前记录，训练未获授权。

完整测试 run02 的首轮配额异常是在复制 32,534,448 字节 `libdownward.so` 时出现 `OSError: [Errno 122] Disk quota exceeded`，对应 `/tmp` 的用户配额。无模型复现确认：原实现每条任务新开 TextWorld 后端，已删除的 native 库仍被进程持有，12 次加载累积 12 份；改为一个显式 `pool.reuse_slots()` 作用域，在 4 个独占 slot 上重载 12 轮共 48 次，库副本恒为 4。作用域结束会关闭后端，但不声称上游已卸载 native 库。修复不改模型、prompt、动作接口、评分或预算。[诊断产物与恢复边界](experiments/planner-centered-v2/README.md#run02-quota-中断与恢复)

首轮 75 条协议缺评已按原始输出逐条核查。已确认包括代码围栏、JSON Schema 外壳、第二次连续求助前的运行器上限、`keep` 与同值计划并存的拒绝，以及 `verified` 状态与阶段切换的结构校验；后者并非独立语义 verifier。本轮恢复保持既有输入和协议，最终协议缺评累计 333 条；首轮机制核查不等于逐条核实了全部最终样本，统计不能直接解释为高层规划能力失败。[首轮分布与边界](experiments/planner-centered-v2/README.md#首轮-75-条协议缺评核查) · [最终异常轨迹查看页](experiments/planner-centered-v2/runs/alfworld-test-qwen38-27b-deepseek-02/failure-review.html)

ALFWorld 的当前候选菜单已经填入实体参数并按环境状态筛选。研究者决定保留该 action prompt，Planner 不获取该动态目录。其降低接口错误与补充状态信息的作用尚未分离，作为设置条件记录，不在本轮修改。[动作接口边界](DISCUSSION.md#参数实例化状态筛选与-planner-评价)

本轮已将 `plan-test` 对齐主 requirements 的固定版本：ALFWorld 0.4.2、TextWorld 1.7.0、ScienceWorld 1.2.3、OpenAI SDK 3.20.0、PyYAML 6.0.1。ALFWorld 重载及真实动作检查通过；随后从 `main` 完成一次真实模型的六配置单任务验收。原 Hugging Face 版本冲突已通过将 hub 调整为 1.33.0 修复；TextWorld 官方 wheel 标签格式已修复，程序及数据未变。全环境 `pip check` 与相关包导入复查通过。[依赖与检查边界](experiments/planner-centered-v2/README.md#环境与依赖)

Recipe 已配置 Magpie 官方原生透传入口，模型名使用上游名称。该路径减少普通网关转换，隐私遮蔽配置仍可能改写正文。两轮有用量的响应均显式报告推理 token 为 0，EO 的一次故障请求用量未知，旧异常是否由网关包装造成仍未证实。[透传核查](DISCUSSION.md#模型内置推理与显式思考)

</details>

<details id="proposal-history">
<summary>历史方案与方向形成过程</summary>

- [提案 v0.6](archive/PROPOSAL-v0.6.md)保留六配置比较与逐动作 PC 协议。旧版审核在方向切换时结束，未追认为通过。
- [实验计划 v1.2](archive/NEXT_PHASE_PLAN-v1.2.md)保留 11 月的实验设想和当时的审核状态。
- [阶段委派方向讨论稿](archive/SERIAL_PLANNER_DRAFT.md)保留从组会反馈到以 ALFWorld 为例推演串行委派的第一人称记录。
- [更早的研究方案与证据](archive/pre-v04/RESEARCH.md)

</details>
