# 研究工作台

更新：2026-12-17 · 阶段：基模后训练方向已确认，准备核验原环境 · [研究网站](http://localhost:5173/)

## 当前判断

下一阶段[直接对基模做后训练](DRAFT.md#training-target)。[同题两次排障](papers/benchmark-dependency-audit.md#公开轨迹里这件事发生过吗)中，用户给出相同的权限列表，成功那次还点明缺短信权限。现有记录无法区分额外提示和模型自主判断的作用。项目尚无后训练或迁移结果。

## 最大未知

在[最多训练 7B 级模型](#submission-constraints)的条件下，模型能否自己查明缺项？[及时修复](DRAFT.md#local-repair)能多完成几题？如果固定流程也能做到，在哪些情况下仍需依据[先前的回执](DRAFT.md#switch)决定是否行动？

## 下一步

可先在本地原环境核对四道权限题和一道接入点题，复用其中一道权限题检验重复切换的后果，再按结果判断是否测基模。[首轮对照](DRAFT.md#pilot) · [验证范围](#decisions)

<details id="current-proposal" open>
<summary>提案与调研</summary>

[提案草稿](DRAFT.md) · [正式提案](PROPOSAL.md) · [研究决定与授权](#decisions)

[转向依据与组会稿](experiments/planner-to-agent.md) · [专题调研](papers/README.md#专题调研) · [实验索引](experiments/README.md)

</details>

<details id="judgment-context">
<summary>为什么把训练信号给行动模型</summary>

[计划与实际动作](experiments/planner-to-agent.md#计划写对了执行时还会做错吗)有时相反。执行器会偏离正确计划，也会救回错误计划。动作菜单也可能解释这些行为。要检验撤去外部计划后模型学到了什么，需要更新实际行动的模型。[不同训练分工的对照](experiments/planner-to-agent.md#直接训练行动模型一定比只训练规划器好吗)尚无一致的优劣排序。

[ScienceWorld 题型规则](experiments/sciworld-stage-delegation/family-rules-v1/results.md#同题配对)能补回大部分净增，但[做对的题不同](experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md)。[ALFWorld 判分知识](experiments/alfworld-stage-delegation/v05-mpo-gains.md)能解释原先最集中的差距。两项对照均固定执行器，无法单独估计规划训练的贡献。

</details>

<details id="unknown-context">
<summary>哪些解释还需要区分</summary>

[讨论与反例](DISCUSSION.md#仍在讨论)按问题汇总竞争解释。当前先区分[小模型能否独立排障](DISCUSSION.md#小模型能否独立完成彩信排障)和[模型能否凭常见搭配猜中答案](DISCUSSION.md#故障搭配能否替代权限回执)。

</details>

<details id="next-context">
<summary>后续安排</summary>

复核[12 月 18 日组会稿](experiments/planner-to-agent.md)时，ScienceWorld 区分[两组与三组的配对分母](data/sciworld/README.md#如何选择分母)，ALFWorld 区分[计分轨迹与全部尝试的成本](data/alfworld/README.md#怎样复算成本)。[前次汇报材料](experiments/progress-since-2026-11-27.md)

[原环境核验](papers/benchmark-dependency-audit.md#不调用模型时先核对什么)后，按[自主排障的结果](DRAFT.md#pilot)判断是否值得扩大比较。模型版本、可训练参数、算法、环境与预算待定。

</details>

<details id="decisions">
<summary>研究决定与授权</summary>

| 事项 | 当前决定与范围 |
| --- | --- |
| 研究问题 | 2026 年 12 月 14 日至 16 日，研究者确定从[步骤依赖跨度](archive/RESEARCH_HISTORY.md#提案修订与实验决定)切入，研究长程任务中可迁移的决策能力，持续修订 [DRAFT.md](DRAFT.md)。若无进展，再考虑限定为工具调用或编程智能体。 |
| 训练对象 | 12 月 16 日，研究者确认直接对自主规划和调用工具的同一基模做后训练。主测试撤去外部计划，只训练 Planner 的系统单列对照。[比较口径](experiments/README.md#如何解释结果) |
| 自主探索 | 12 月 17 日，研究者将[持续授权](AGENTS.md#授权边界)扩展到必要实现、本地环境、[五道题的无模型核验](DRAFT.md#pilot)和已有本地模型的低成本小规模推理。可在现有模型范围和预算内直接试跑，自定解码、调用上限与超时等设置。 |
| 待决定 | [草稿](DRAFT.md)的正式采纳、训练和付费调用由研究者决定。[资源上限](#submission-constraints) |

[历次修订与实验决定](archive/RESEARCH_HISTORY.md) · [提案正文审核](archive/RESEARCH_HISTORY.md#提案正文审核) · [研究协作决定](#research-process)

</details>

<details id="submission-constraints">
<summary>投稿目标与资源边界</summary>

投稿目标为 ICML 2027。2026-12-14 核对[会议征稿页](https://icml.cc/Conferences/2027/CallForPapers)，摘要和全文截止分别为 2027 年 1 月 14 日与 1 月 22 日，均按 AoE。此前预期贡献在 Planner 的训练方法、训练信号或学习效率。新稿讨论长程任务优化，是否投稿取决于证据、资源与研究者决定。

2026-12-17，研究者在对话中明确本阶段训练上限为 7B 级模型、最多 8 张 A100，取代此前优先探索 1.5B–13B 的范围。单卡显存暂不确定，按要求分别[估算 40 GB 和 80 GB 两种配置](DISCUSSION.md#八张-a100-能承担什么规模)。可用卡时、实测吞吐和峰值显存未知。资源上限不代表已批准实验或训练预算。L40 PCIe / 48GB 属于[早期规划背景](archive/pre-v04/RESEARCH.md#submission-constraints)。

</details>

<details id="research-process">
<summary>研究协作决定</summary>

2026-12-12，研究者选用 GPT-6.3 Astra，授权调整项目组织和本地 auto-research。12 月 17 日改为按需选用技能，核对后直接使用中间成果和委派结果。[此前的技能约定](archive/pre-v04/RESEARCH.md#decisions)

</details>

<details id="evidence">
<summary>证据状态</summary>

### 结果与原始记录

- [实验与轨迹](experiments/README.md#对照与轨迹) · [ScienceWorld 配对](data/sciworld/README.md) · [ALFWorld 配对](data/alfworld/README.md) · [首轮战略采样](experiments/strategy-sampling/README.md)
- [论文索引](papers/README.md) · [早期来源](archive/pre-v04/RESEARCH.md#direction-sources)

### 11 月 27 日组会反馈

[组会反馈与原始报告](archive/RESEARCH_HISTORY.md#11-月-27-日组会反馈)涉及规划粒度、整题成功率与效率的取舍。

</details>

<details id="experiment-context">
<summary>已结束的实验</summary>

### 阶段委派的验证范围

[已运行的对照](archive/RESEARCH_HISTORY.md#阶段委派的验证范围)限于同一会话，跨会话交接尚未验证。ALFWorld 本轮评测与训练投入已停止，ScienceWorld 七组测试已结束。

### 已停用的逐步监测与六配置实验

[复现与缺评记录](archive/RESEARCH_HISTORY.md#已停用的逐步监测与六配置实验)保留旧协议、配额恢复和评分范围。

### 11 月审核清单的去向

[逐项状态和证据](archive/RESEARCH_HISTORY.md#11-月审核清单的去向) · [设计与研究问题](DISCUSSION.md#全面审核清单)

</details>

<details id="implementation-context">
<summary>现用入口与历史复现边界</summary>

[完整评测](src/recipe/stage-delegation/README.md)与[单任务验收](src/recipe/planner-centered/README.md#串行阶段委派入口)共用 [Toolkit](src/toolkit/README.md#执行与采样的组合)。v0.4 定稿于 `3dcdd5c`，配对评测使用 `0428698` 加工作区改动。研究者保留仅供 Executor 使用的 [ALFWorld 动作菜单](src/toolkit/README.md#统一提示词)，格式与状态信息的影响仍待分离。

研究者要求移除旧兼容逻辑、保留历史数据。复现 `planner-centered-v2` 的 `two-phase-v3` 协议用[当轮源码、提示与依赖](experiments/planner-centered-v2/README.md#输入规划表示与上下文)。[协议变更与撤回项](experiments/planner-centered/README.md#协议变更与撤回项)

</details>

<details id="proposal-history">
<summary>历史提案与训练背景</summary>

[历版方案与转向原因](archive/RESEARCH_HISTORY.md#历史提案) · [早期训练代码和结果](archive/RESEARCH_HISTORY.md#研究者提供的早期训练背景)尚未迁入本仓库核验。

</details>
