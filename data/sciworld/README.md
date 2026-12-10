# ScienceWorld baseline 对照数据

这里保留 MPO 发布的 ScienceWorld 任务、划分与规划的本地副本。七组对照均使用全部 211 个测试 variation，按原始字符串 `id` 配对。编号由任务类型编号与 variation 编号组成，例如 `0_21`。同一题面可以对应多个初态。

| 文件 | 内容 |
| --- | --- |
| [测试题面](sciworld_test_tasks.jsonl) | 每行含 `id`、`subtask_name` 和公开题面 `task`。 |
| [测试划分](test_indices.json) 与 [类型编号](taskname2id.json) | 将官方模拟器的任务名与 variation 对应到 MPO 的编号。 |
| [发布的 MPO 测试规划](metaplan/metaplan_test_mpo.jsonl) | 按 `id` 回查完整 `workflow` 原文。 |
| [本地配对规划](mpo_test_plans.jsonl) | 每行含原题、任务类型、`variation_idx`、逐字保留的 `plan` 和 `mpo_source`。可作 Toolkit 的 `plan_path`。 |
| [逐题逐组结果](comparison/baseline_results.jsonl) | 1,477 行，每个 variation 每组一行，含评分、停止原因、实际调用、已报告 token、环境步与计分轨迹路径。 |
| [核查页数据](comparison/data/index.json) | 七组配置、17 项两两配对比较及三组同题分解、211 题的轨迹索引、缺评事件、归档尝试，以及首轮观察和环境菜单的比对结果。 |

本地目录沿用上游布局，也保存 train、dev 及其他发布的规划文件。七组计分执行只使用 test，测试集与 train、dev 的「任务名、variation」组合无交集。全部 211 个组合均属于原生模拟器的 test 划分，重置后的题面与发布清单一致。此次覆盖范围是 MPO 选取的 24 类测试任务。[作者数据下载入口](https://github.com/WeiminXiong/MPO/blob/5529eca70ab352eb7e56533ca44cb60fbf34bef1/download_data.sh)

结果表中，`current-control` 为无规划，`mpo-initial` 为首轮 MPO 规划，`deepseek-text` 与 `qwen-text` 为在线文本规划。按 `id` 配对。原生分数等于 `100 × reward`，满分计成功，负分和部分分保留。`success` 和 `reward` 均为 `null` 表示缺评。`missing_cause` 记录缺评事件，含调用角色、是否收到回复，以及接口返回的停止原因和输出用量（如有）。`trace` 相对于 `comparison/`，指向实际计分的原始 JSON。用量包含归档尝试和同一请求的接口重试。`initial_match_to_control` 表示首轮可见观察与环境菜单是否逐字一致，缺少 Executor 首轮请求时记为 `null`。

新增两组共用同一段英文操作提示。`rules-only` 只收提示，`rules-mpo` 另收对应的 MPO 规划。`operation_hint_initial_match` 直接比较这两组同题的首轮观察与原生动作菜单。按此字段取值为 `true` 的题，可复核首轮可见输入一致时的增量。[同提示配对结果与提示原文](/reviews/scienceworld/analysis.html#scoring-rules)

`family-rules` 使用相同的通用提示，再按原生类型读取训练与开发示范归纳的 2–4 条冻结规则。三组同题比较、原独胜去向和每道结果分歧见[题型规则核查页](/reviews/scienceworld/analysis.html#family-rules)。[规则和训练证据](../../experiments/sciworld-stage-delegation/family-rules-v1/rule-sources.md) · [完整报告](../../experiments/sciworld-stage-delegation/family-rules-v1/results.md)

在仓库根目录，用 `planner-eval` 环境执行以下离线检查。ScienceWorld 的 Java 后端需要本机回环连接。

```bash
python src/recipe/stage-delegation/run.py --benchmark sciworld --data-dir data/sciworld \
  --mpo-plans data/sciworld/mpo_test_plans.jsonl --check-data
```

核查页与原始轨迹保存在本地工作区。分析页可按任务类型找出仅一组成功的题，再打开同题对话。缺评表链接到最后一次请求，补跑表可切换到归档尝试。[七组分析](/reviews/scienceworld/analysis.html) · [逐题轨迹](/reviews/scienceworld/trajectories.html) · [实验报告](../../experiments/sciworld-stage-delegation/README.md#相同操作提示下的-mpo-对照) · [复现与网页导出](../../src/recipe/stage-delegation/README.md#两组操作提示与六组核查页)
