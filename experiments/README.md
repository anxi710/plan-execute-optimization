# 实验与证据

这里保存各次实验的协议、结果与证据。运行命令和配置随 `src/recipe/<name>/` 维护。复现旧实验要用当次源码与实际配置。[研究工作台](../RESEARCH.md) · [工具集与 Recipe](../src/toolkit/README.md#基础库与-recipe)

## 对照与轨迹

### ScienceWorld

- [题型规则与 MPO](sciworld-stage-delegation/family-rules-v1/results.md) [七组分析](/reviews/scienceworld/analysis.html#family-rules) [逐题轨迹](/reviews/scienceworld/trajectories.html?arms=rules-only,family-rules,rules-mpo)

### ALFWorld

- [判分规则与 MPO](alfworld-stage-delegation/phase-report.md) [六组分析](/reviews/alfworld-mpo/analysis.html#scoring-rules) [逐题轨迹](/reviews/alfworld-mpo/trajectories.html?arms=rules-only,rules-mpo)
- [Planner 型号](alfworld-stage-delegation/README.md#最新三组结果) [三组分析](/reviews/alfworld-planners/analysis.html) [逐题轨迹](/reviews/alfworld-planners/trajectories.html)
- [求助渠道](alfworld-stage-delegation/v05-three-arm-analysis.md) [三组分析](/reviews/alfworld-channels/analysis.html) [逐题轨迹](/reviews/alfworld-channels/trajectories.html)

每行第一个链接是仓库内的报告。分析页和逐题轨迹依赖[本地导出与网站服务](../src/recipe/stage-delegation/README.md#离线核查与网页导出)，Git 中不含完整运行数据。

## 判断与索引

两项规则对照均已结束。固定 Executor，在首条消息中加入同题 MPO 规划，测到的是这份规划带来的增量。两项对照都没有在项目内训练 Planner。[研究决定与授权](../RESEARCH.md#decisions) · [11 月 27 日组会后的进展](progress-since-2026-11-27.md)

| 要核对的问题 | 结果与限制 | 证据 |
| --- | --- | --- |
| ScienceWorld 的通用提示、题型规则和逐题规划各能解决多少题？ | 三组共同获评 206 题，依次有 96、119、122 题满分。单独比较后两组时有 208 题获评，65 题胜负不同。 | [七组实验](sciworld-stage-delegation/README.md) · [分歧题](sciworld-stage-delegation/family-rules-v1/residual-cases.md) · [数据](../data/sciworld/README.md) |
| ALFWorld 的差距有多少来自判分知识？ | 补齐规则后，原先 23 道重点题中 MPO 独胜的 14 题，仅规则组全部做对。全量 134 题中，仅规则成功 122 题，另加 MPO 成功 124 题。 | [得分与成本](alfworld-stage-delegation/v05-mpo-gains.md) · [六组数据](../data/alfworld/README.md) |
| 在线 Planner、求助渠道和型号各改变了什么？ | v0.4 与 v0.5 分轮比较。文本渠道减少了开局占位求助。型号对照的配对区间均跨零。 | [v0.4](alfworld-stage-delegation/README.md#完整测试集配对对照) · [求助渠道](alfworld-stage-delegation/v05-three-arm-analysis.md) · [型号与续跑](alfworld-stage-delegation/README.md#最新三组结果) |
| 相同状态下换计划或答复，如何追踪行动差异？ | 两道训练题共八条后缀均成功，能核对动作分岔与用量。样本只用于校准。 | [后缀与轨迹](alfworld-stage-delegation/v05-train-suffix-calibration.md) |

### 早期诊断与已停用的协议

- [战略采样](strategy-sampling/README.md)检验同题能否采到不同路线，以及固定 Executor 是否采用。路线不同仍可能同样成功。
- [Planner-Centered v2](planner-centered-v2/README.md#完整测试结果与最终异常审查)的六配置矩阵有 804 条，465 条获评、339 条缺评。它与上面的 ALFWorld 六组数据是两批独立实验。
- [早期四框架对照](planner-centered/README.md)保留 ALFWorld 全集、WebShop 与 ScienceWorld 部分评分，以及交互协议和异常记录。

## 保存方式

实现前写清问题、工作假设、对照、测量、数据隔离和资源边界，记录可逆设计的修订。正式比较前固定协议与主要指标。遵守[固定 Executor 的主对照](../AGENTS.md#研究判断)，隔离 train / validation / test、seen / unseen 与检索库来源。优先探索 1.5B～13B 模型，核对硬件和实现。

按机制选择消融与过程指标，例如计划遵循、反馈质量、错误或随机检索、只增加上下文与 oracle 对照。持续学习还要检查前向与后向迁移、遗忘和负迁移。

运行后在 `<topic>/README.md` 记录结果、适用限制和实际设置，并链接对应的 recipe。记录实际使用的代码、模型与环境版本、prompt、采样参数、seed、硬件、预算和必要输出的位置。尚无代码提交时注明本地版本状态。原始大产物保存在适合的位置，记录获取方式与核验方法。

实验结果适合通过图表、对照或轨迹展示时，优先用可视化。把图或自包含 HTML 放在对应实验目录，由实验 README 链接。可视化注明比较口径和数据出处，便于回查原始记录。

## 如何解释结果

报告整题交付时，以全部纳入任务为分母列出确认成功数。按各环境自己的规则判定成败。以 ALFWorld 为例，原生零分记失败，未取得评分的协议中止和外部故障分列，保留 `null`。只看有分任务时，注明筛选条件和评分覆盖率。提前中止也会减少开销，不能凭低用量判断更高效。[六配置的缺评反例](planner-centered-v2/README.md#完整测试结果与最终异常审查) · [当前提案的计量口径](../PROPOSAL.md#成功与成本的可比口径)

若比较用到不同配对题集，分别列出样本数、各组结果、净差与缺评原因。区分总数相近和同一题上成功。报告多 seed 的方差或置信区间，保留成功与失败轨迹及稳定错误类型。注明缺失证据和仅本地可用的产物。记录 token、模型调用、执行交互、rollout、训练样本、GPU 与墙钟时间，计入评价器、离线准备和额外数据成本。

实验规模须足以检验对应主张。最佳单次运行、单一 benchmark 的偶然规则和小试无提升都不能支撑普遍结论。

阶段收尾时核对结论的适用范围和未决问题。达到本轮验收条件的负结果也可结束阶段。停止或扩大投入时考虑任务、机制完整性和训练充分性。扩大前指出要减少的未知，按[操作边界](../AGENTS.md#操作边界)确认预算和授权。

形成实验结果后，在本页添加链接和一句话问题说明。有对应 Issue 或 PR 时，在记录中链接。
