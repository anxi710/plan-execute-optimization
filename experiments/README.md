# 实验与证据

实验页保存当次协议、结果与证据。复现时用当次源码和实际配置，现行命令见 [Toolkit 与 Recipe](../src/toolkit/README.md#基础库与-recipe)。[研究决定与授权](../RESEARCH.md#decisions)

## 对照与轨迹

### ScienceWorld

- [题型规则与 MPO](sciworld-stage-delegation/family-rules-v1/results.md) [七组分析](/reviews/scienceworld/analysis.html#family-rules) [逐题轨迹](/reviews/scienceworld/trajectories.html?arms=rules-only,family-rules,rules-mpo)

### ALFWorld

- [判分规则与 MPO](alfworld-stage-delegation/phase-report.md) [六组分析](/reviews/alfworld-mpo/analysis.html#scoring-rules) [逐题轨迹](/reviews/alfworld-mpo/trajectories.html?arms=rules-only,rules-mpo)
- [Planner 型号](alfworld-stage-delegation/README.md#最新三组结果) [三组分析](/reviews/alfworld-planners/analysis.html) [逐题轨迹](/reviews/alfworld-planners/trajectories.html)
- [求助渠道](alfworld-stage-delegation/v05-three-arm-analysis.md) [三组分析](/reviews/alfworld-channels/analysis.html) [逐题轨迹](/reviews/alfworld-channels/trajectories.html)

每行第一个链接是仓库内的报告。分析页和逐题轨迹依赖[本地导出与网站服务](../src/recipe/stage-delegation/README.md#离线核查与网页导出)，Git 中不含完整运行数据。

## 判断与索引

| 要核对的问题 | 证据 |
| --- | --- |
| 为什么从只优化规划器转向直接训练基模？ | [组会稿、逐题复核与外部训练对照](planner-to-agent.md) |
| 导电题满分意味着测量有效吗？ | [导电与测温的对照](task-composition/README.md#灯没亮足以判断样品不导电吗) |
| 看见相同的结果就能判断任务完成吗？ | [同一动作的判分对照](task-composition/README.md#眼前一切相同这一步就能完成任务吗) · [第 109、54 题的改判与补救](task-composition/README.md#模型说任务完成后还会发现遗漏吗) |
| 不给逐题计划，补充说明能多做对多少题？ | [两套环境的配对与提示内容](task-composition/README.md#不给逐题计划补充说明能多做对多少题) |
| 两项工作分别做对，合起来会怎样失败？ | [单问、连问与同题动作对照](task-composition/README.md) |
| 重复动作意味着没有进展吗？ | [动作回执](task-composition/README.md#同一条指令什么时候该再做一次) |
| 最终成绩接近时，完成时间也接近吗？ | [按步统计](task-composition/README.md#终局相近什么时候完成的) |
| ScienceWorld 固定执行器后，通用提示、题型规则和逐题规划各能解决多少题？ | [七组实验](sciworld-stage-delegation/README.md) · [分歧题](sciworld-stage-delegation/family-rules-v1/residual-cases.md) · [配对分母](../data/sciworld/README.md#如何选择分母) |
| ALFWorld 给同一执行器补齐判分规则后，逐题规划还能带来多少收益？ | [得分与成本](alfworld-stage-delegation/v05-mpo-gains.md) · [六组数据](../data/alfworld/README.md) |
| 在线 Planner、求助渠道和型号各改变了什么？ | [v0.4](alfworld-stage-delegation/README.md#完整测试集配对对照) · [求助渠道](alfworld-stage-delegation/v05-three-arm-analysis.md) · [型号与续跑](alfworld-stage-delegation/README.md#最新三组结果) |
| 相同状态下换计划或答复，如何追踪行动差异？ | [后缀与轨迹](alfworld-stage-delegation/v05-train-suffix-calibration.md) |
| 11 月 27 日组会后做了哪些实验？ | [进展与时间线](progress-since-2026-11-27.md) |

### 早期诊断与已停用的协议

| 要核对的问题 | 证据 |
| --- | --- |
| 同题能采到哪些路线？固定 Executor 实际采用了哪条？ | [战略采样](strategy-sampling/README.md) · [成功计划与实际动作](strategy-sampling/README.md#哪些成功计划值得模仿) |
| Planner-Centered v2 的六种配置为何缺评？ | [独立批次的测试结果与异常审查](planner-centered-v2/README.md#完整测试结果与最终异常审查) |
| 早期四种框架在 ALFWorld、WebShop 和 ScienceWorld 上如何评测？ | [协议与运行记录](planner-centered/README.md) |

## 保存方式

本地探索可随证据调整设计。在原笔记或结果旁记下样例、关键设置、观察和局限，链接原始证据。已有运行清单和配置可直接引用。

### 正式比较

在 `<topic>/README.md` 固定问题、假设、协议、对照、主要指标与[资源边界](../RESEARCH.md#submission-constraints)。标明后续修订与依据。涉及训练时说明更新和部署使用的参数与信息。核对模型规模与硬件，隔离训练、开发、测试与检索来源。检验迁移时按工作流、工具模板和近重复样本分族隔离。

按机制选择消融与过程指标。研究依赖识别时，核对条件何时可知、最晚何时准备、实际工具动作、后续使用与补救。区分正确改选、合理保持、平局与证据不足。研究持续学习时，检查前向与后向迁移、遗忘和负迁移。

运行后补充结果与限制，链接 Recipe、运行清单和已有 Issue 或 PR。补齐复现所需的代码版本或相关改动、模型与环境、提示词、采样参数、seed、硬件与预算。给出原始产物的位置、获取与核验方法，标明本地材料与证据缺口。图表和轨迹注明口径与来源。

本页索引只列问题与证据链接。配对键、字段和复算方法见 `data/<benchmark>/README.md`。

## 如何解释结果

比较基模后训练时，统一初始模型、测试提示、工具权限、采样与预算规则。对照训练前版本衡量总收益，对照同预算普通整轨迹 RL 衡量方法增量。加回外部计划、给定候选或只训练 Planner 的系统分别报告。复核旧实验沿用当次协议。[提案草稿](../DRAFT.md) · [正式提案](../PROPOSAL.md)

按环境原生规则判定成败。整题交付率以全部纳入任务为分母，列出确认成功数。ALFWorld 原生零分记失败，未获评分的协议中止与外部故障分列，保留 `null`。只比较有分任务时，注明筛选条件和评分覆盖率。[六配置的缺评反例](planner-centered-v2/README.md#完整测试结果与最终异常审查)

每个配对题集分别报告样本数、各组成绩、净差、同题胜负和缺评原因。使用多个随机种子时报告方差或置信区间。保留成功与失败轨迹，说明稳定错误类型。

正式比较按实际用量报告 token、模型调用、环境交互、rollout、训练样本、GPU 和墙钟时间。训练计入额外分支、恢复、教师与验证，推理计入自主规划和全部尝试。另计评价器、离线准备和额外数据。比较效率时核对提前中止造成的用量差。

结论限于样本规模、任务覆盖、机制完整性和训练充分性支持的范围。达到验收条件的负结果可收尾。扩大投入前说明要解决的未知，按[授权边界](../AGENTS.md#授权边界)确认预算和授权。
