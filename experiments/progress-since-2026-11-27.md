# 11 月 27 日组会后的研究进展

记录 2026 年 11 月 27 日至 12 月 9 日的进展，另补 12 月 10 日的 ScienceWorld 结果。日期均为北京时间。[上次汇报（本地 PPT）](../plan_execute_progress/261127-近期工作进展.pptx)的证据截至 11 月 26 日，第 1–22 页主讲，第 23–39 页为隐藏备份。[后续选题与授权](../RESEARCH.md#decisions)

## 本轮进展

### 组会口述摘要

上次组会把「先查哪件家具」归为执行层的局部搜索。我们把问题转向会影响后续工作的决定，比如什么时候交接、要留下什么证据、发现前提失效后回到哪里修订。全量实验先测了单会话里的初始规划与按需求助。

在 ALFWorld 上，文本求助减少了开局占位，在线 Planner 的成功率提升仍不明确。给两组相同的判分说明后，MPO 原先多做对的 14 题，仅规则组也全部做对了。全量净差缩到 2 题。在 ScienceWorld 上，按题型给规则补回了 26 题净增中的 23 题，但两组做对的题差别很大。两项评测均已结束。训练 Planner 能否减少返工，还需要单独验证。

## 更新 PPT 的页架与要点

页码对应 11 月 27 日的 PPT。历史背景可合并第 12–15 页。各项结果的分母和对照条件保留在同一页。

| 建议页名 | 屏幕内容 | 讲述时注明 |
| --- | --- | --- |
| 从每步监测到阶段委派 | 上游产物就绪 → 固定 Executor 自主推进 → 遇阻后澄清或改派。 | 第 7–9、16、20 页。区分已测的单会话修订与 [v0.7 拟检验的跨阶段交接](../PROPOSAL.md#阶段委派与反馈协议)。 |
| 文本求助减少开局占位 | 首轮求助 0/125 对 57/125。文本组已报告 token 少 40.4%。共同获评 119 题的成功率差为 +3.36 个百分点，95% 区间 [−5.04, +11.76]。 | 第 13–15 页。两组共用严格 `KEEP` 规则，同时改变了菜单、工具注册和提示。[渠道分析](alfworld-stage-delegation/v05-three-arm-analysis.md) |
| 判分知识解释了哪 14 题 | [23 道重点题的对照图](../assets/alfworld-mpo-scoring-rules.png)展示原无规划与 MPO 成功 6、20 题，同规则后成功 20、21 题。 | 第 12–15 页。用 [#54 解释判分，#36 解释对象选择](alfworld-stage-delegation/v05-mpo-gains.md)。 |
| 固定规则后，额外规划还有多少收益 | 仅规则和规则加 MPO 分别成功 122/134、124/134，独胜 5、7 题。净差 +1.49 个百分点，95% 区间 [−3.73, +6.72]。 | 两组均成功的 117 题中，计分轨迹合计为 1,311 和 1,181 步，Executor token 少 15.7%。[全部尝试另计](../data/alfworld/README.md#怎样复算成本)。 |
| 同状态换答复 | 两道训练题的[八条后缀](alfworld-stage-delegation/v05-train-suffix-calibration.md)均成功。自然求助后，两次收到完整修订都先腾手。 | 第 10–11、17–18 页。只做接口校准，未训练。共 103 次生成，265,570 个已报告 token。 |
| ScienceWorld 的净增接近，成功题不同 | 206 题中，仅通用提示、加题型规则、加 MPO 满分 96、119、122 题。旧 37 道 MPO 独胜题，规则组做对 18 题。 | 第 15、18、22 页。单独配对后两组，208 题中各独胜 31、34 题。[逐题分歧](sciworld-stage-delegation/family-rules-v1/residual-cases.md) |

附录区分[整题成功、缺评和同题配对](README.md#如何解释结果)。原生零分有评分，缺评保留未知。每题每组只计一次终局。计分轨迹可用于描述执行效率，归档和实际重试纳入总成本。MPO 训练和原规划生成成本未知。

## 时间线

| 日期 | 决定与证据 |
| --- | --- |
| 11 月 27 日 | [组会反馈](../RESEARCH.md#11-月-27-日组会反馈)来自研究者转述。旧六配置每条最多 20 步，804 条有 465 条获评、339 条缺评。[旧矩阵](planner-centered-v2/README.md#完整测试结果与最终异常审查)与 12 月每条最多 30 步的 804 条 ALFWorld 对照独立计分。 |
| 截至 12 月 3 日 | [OpenSWE 与仓库任务调研](../DISCUSSION.md#多环境串行验证与泛化条件)梳理产物依赖、返工与留出评价，未做本项目受控比较。 |
| 12 月 5 日确认，7 日提交 | [提案 v0.7](../PROPOSAL.md)正文见 `6656b93`。研究者确认串行阶段委派方向。具体奖励、信用分配和训练仍待确定。 |
| 12 月 7 日 | v0.3 原型 `f3647ae` 在[开发题](alfworld-stage-delegation/README.md#首轮实机诊断)跑通两次交接。[导电性脚本回放](sciworld-stage-delegation/README.md#v03-导电性推演)共用前 11 步，直接分类得 −100，补接后再测得 +100。 |
| 12 月 8–9 日 | [单会话定稿](alfworld-stage-delegation/README.md#v04-定稿协议)见 `3dcdd5c`。[导电题实机](sciworld-stage-delegation/README.md#v04-实机验收)未求助，第 12 步失败。 |
| 12 月 9 日 | [v0.4 共同获评 121 题](alfworld-stage-delegation/README.md#完整测试结果)，带规划成功 94 题，无规划 96 题。v0.5 另测[求助渠道](alfworld-stage-delegation/README.md#求助渠道复验结果)、[型号与续跑](alfworld-stage-delegation/README.md#最新三组结果)、[规则和规划](alfworld-stage-delegation/phase-report.md)。研究者决定结束本轮 ALFWorld 投入。 |
| 12 月 9–10 日 | ScienceWorld [原四组](sciworld-stage-delegation/README.md#v05-四组测试集对照)844 条中 830 条获评。加操作提示与题型规则后，[七组](sciworld-stage-delegation/family-rules-v1/results.md#同题配对)共 1,477 条，1,458 条获评。仅新增题型规则来自训练与开发示范，共用提示参考过旧测试轨迹。[冻结协议](sciworld-stage-delegation/family-rules-v1/protocol.md) |

<details>
<summary>12 月 9 日 23:22 的汇报快照</summary>

当时 DeepSeek Planner 已有 210/211 条终局、189 条获评，同期无规划已有 211/211 条终局、183 条获评。Qwen 和 MPO 尚无终局。后续[运行清单](sciworld-stage-delegation/runs/four-arm-v05-20261209/deepseek-control/manifest.json)随补跑更新，最终成绩见[四组报告](sciworld-stage-delegation/README.md#v05-四组测试集对照)。

</details>
