# 实验与证据

本目录保存实验结果与证据。正在使用的实验入口、配置和协议随 `src/recipe/<name>/` 维护。复现历史实验时，使用该次运行记录的源码和实际配置。[研究工作台](../RESEARCH.md) · [工具集与 Recipe](../src/toolkit/README.md#基础库与-recipe)

## 保存方式

实现前写清问题、工作假设、对照、测量、数据隔离和资源边界，记录可逆设计的修订。正式比较前固定协议与主要指标。遵守[固定 Executor 的主对照](../AGENTS.md#研究判断)，隔离 train / validation / test、seen / unseen 与检索库来源。优先探索 1.5B～13B 模型，核对硬件和实现。

按机制选择消融与过程指标，例如计划遵循、反馈质量、错误或随机检索、只增加上下文与 oracle 对照。持续学习还要检查前向与后向迁移、遗忘和负迁移。

运行后在 `<topic>/README.md` 记录结果、适用限制和实际设置，并链接对应的 recipe。记录实际使用的代码、模型与环境版本、prompt、采样参数、seed、硬件、预算和必要输出的位置。尚无代码提交时注明本地版本状态。原始大产物保存在适合的位置，记录获取方式与核验方法。

实验结果适合通过图表、对照或轨迹展示时，优先用可视化。把图或自包含 HTML 放在对应实验目录，由实验 README 链接。可视化注明比较口径和数据出处，便于回查原始记录。

## 判断与索引

- [ALFWorld 阶段实验报告](alfworld-stage-delegation/phase-report.md)汇总协议简化、各轮配对结果、MPO 归因、执行成本和数据复用。[11 月 27 日以来的组会更新材料](progress-since-2026-11-27.md)按证据时间整理项目进展和 PPT 页序。
- [判分规则与 MPO 六组对照](alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照)沿用同一批 134 道未见游戏。原来 23 道形容词题上，无规划与 MPO 成功数为 6、20。给两组相同规则后，仅规则与规则＋MPO 分别成功 20、21 题，全量分别成功 122、124 题。两组各有 134 个原生评分。[得分归因与执行成本](alfworld-stage-delegation/v05-mpo-gains.md) · [六组网站与轨迹](/reviews/alfworld-mpo/analysis.html#scoring-rules) · [配对数据](../data/alfworld/README.md)
- [v0.5 文本求助的训练集八条后缀](alfworld-stage-delegation/README.md#训练集八条后缀校准)并排比较同一初态换计划、同一自然求助点换答复的动作分岔、终局与实际 token。
- [ALFWorld 完整测试集配对对照](alfworld-stage-delegation/README.md#完整测试集配对对照)在官方 `valid_unseen` 比较固定 Executor 带 Planner 与无 Planner 的表现。[v0.4 定稿记录](alfworld-stage-delegation/README.md#v04-定稿协议)保留执行边界、开发题诊断和历史协议。
- [v0.5 三组全量轨迹分析](alfworld-stage-delegation/v05-three-arm-analysis.md)复核文本重规划、原生求助工具和无规划的 402 条终局轨迹，包括分任务类型结果、模型成本和 32 次下发修订。[运行与原始交互](alfworld-stage-delegation/README.md#三组横向对照)
- [DeepSeek Planner 同期对照](alfworld-stage-delegation/README.md#deepseek-planner-同期对照)换用 DeepSeek-V4.1-Flash 规划器，与同期无规划及历史 Qwen Planner 比较，保留定向网络恢复记录。
- [Planner 型号三组审阅](alfworld-stage-delegation/README.md#最新三组结果)使用重跑的 Qwen 文本、DeepSeek 文本和最新无规划。总表计入 API 恢复和 KEEP 格式复评的评分。[分析与轨迹入口](/reviews/alfworld-planners/analysis.html) · [三题第二卡点续跑](alfworld-stage-delegation/README.md#重复闭标签协议与三题续跑)
- ScienceWorld 七组覆盖 24 类、211 个测试 variation，1,477 条中 1,458 条获评。三组同题比较中，仅通用提示成功 96/206，加题型规则 119/206，加 MPO 122/206。训练与开发集归纳的每类 2–4 条冻结规则复现了 23/26 的净增。[分层统计与成本](sciworld-stage-delegation/family-rules-v1/results.md) · [65 道结果分歧及对应事件](sciworld-stage-delegation/family-rules-v1/residual-cases.md) · [七组核查页](/reviews/scienceworld/analysis.html#family-rules) · [六组规划原文分析](sciworld-stage-delegation/v05-mpo-plan-utility.md) · [原四组与早期验证](sciworld-stage-delegation/README.md) · [配对数据](../data/sciworld/README.md)
- [同任务的高层战略采样](strategy-sampling/README.md)比较独立采样和提示探索其他路线，并用固定 Executor 检查路线是否在 ALFWorld 中实际发生。
- [Planner-Centered v2](planner-centered-v2/README.md)记录独立的未训练框架测试协议、两轮单任务验收和已完成的 Qwen Planner／DeepSeek Executor 完整 test 矩阵：804 条中 465 条有分、339 条缺评。最终异常审查页与全部尝试成本已保留；协议缺评限制架构比较。
- [旧四框架对照评测](planner-centered/README.md)保留 ALFWorld 完整测试集结果、WebShop 和 ScienceWorld 的部分评分，以及接口验收与交互轨迹。

## 如何解释结果

若比较用到不同配对题集，分别列出样本数、各组结果、净差与缺评原因。区分总数相近和同一题上成功。报告多 seed 的方差或置信区间，保留成功与失败轨迹及稳定错误类型。注明缺失证据和仅本地可用的产物。记录 token、模型调用、执行交互、rollout、训练样本、GPU 与墙钟时间，计入评价器、离线准备和额外数据成本。

实验规模须足以检验对应主张。最佳单次运行、单一 benchmark 的偶然规则和小试无提升都不能支撑普遍结论。停止或扩大投入时考虑任务、机制完整性和训练充分性。扩大前指出要减少的未知，按[操作边界](../AGENTS.md#操作边界)确认预算和授权。

形成实验结果后，在本页添加链接和一句话问题说明。有对应 Issue 或 PR 时，在记录中链接。
