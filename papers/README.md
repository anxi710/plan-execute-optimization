# 论文与阅读笔记

[研究工作台](../RESEARCH.md) · [实验记录](../experiments/README.md#判断与索引) · [未决问题](../DISCUSSION.md#仍在讨论)

## 专题调研

这里精选与研究决策相关的专题。全部笔记可在[文献页](http://localhost:5173/literature)按题名或正文检索。

| 要查什么 | 核查范围与相关证据 |
| --- | --- |
| [训练时多做无害，换到新工具后会退步吗](redundant-actions-review.md) | 2026-12-17。核查 AOVO、EffectWorld、OpenAgent、AgentRobustBench 等工作与部分公开实现，区分训练配比、陌生工具上的误写和重试条件。 |
| [局部操作成功后，如何完成整题](agent-dependency-review.md) | 2026-12-17。复核指定清单 36 篇，补查任务组合、验证、纠错与后训练。[两种训练分工的原文对照](../experiments/planner-to-agent.md#训练行动模型后撤掉外部规划还有没有收益) |
| [哪些公开题能检验行动取决于什么](benchmark-dependency-audit.md) | 2026-12-17。τ²-Bench [原题](benchmark-dependency-audit.md#起步的七题)与 40 条公开运行、BFCL 配对和 SafeActBench 判分器。 |
| [完整规划如何生成和学习](fullplan-optimization-review.md) | 2026-11-11。区分规划内部的多次调用、执行中的重规划和参数学习。[路线采样诊断](../experiments/strategy-sampling/README.md) |
| [执行反馈如何改变整体规划](planner-centered-review.md) | 2026-11-11。核对在线规划维护的机制先例、状态语义与局限。[阶段委派与反馈](../PROPOSAL.md#阶段委派与反馈协议) |

各篇按核查日期解释。D03、D05 等早期问题见[归档来源与阅读记录](../archive/pre-v04/RESEARCH.md#direction-sources)。

### 研究者提供的调研材料

2026-12-12 的共享上下文调研和 41 条证据索引保存在本地 `investigation-report/`，未随 Git 分发。原报告的证据等级与方向排序仅代表原作者判断。项目采用的讨论范围见[执行反馈与训练信号](../DISCUSSION.md#执行反馈如何改变规划的训练信号)。引用具体结论前，按下节回查一手来源。

- `shared_context_planner_executor_rl_review_2026-12-12.md` 的 §1 说明证据分级，§5–9 讨论机制、缺口和候选对照。
- `planner_executor_evidence_matrix_2026-12-12.csv` 可按 ID 查版本、主要边界和来源。

## 保存方式

局部核查直接在相关论述旁标注一手来源、原文或代码位置和阅读深度。需要独立笔记时，按专题或单篇论文（`<paper>/README.md`）记录问题、完整标题、版本、核查日期与判断变化。若新证据或待做的实验改变当前判断或下一步，再更新[工作台](../RESEARCH.md)。

按问题补读论文原文、OpenReview、会议页、作者项目与官方代码。区分论文结论、本项目推断与未知项。只读摘要或二手材料时注明范围。未核实的结论写明缺口与下一项可查的证据。

围绕问题选择核查项。比较方法时注意机制、训练与推理条件、信息来源、数据划分、基线、指标与预算的差异。诊断论文重点看测量与替代解释，benchmark 重点看任务、划分和评测协议。

判断新颖性时查同名工作、异名同机制与相关邻域。主张存在研究空白时，记录检索词、覆盖范围与截止日期。

已有 Issue 或 PR 链接放在笔记中。原文按可合法获取的来源保存。
