# ScienceWorld baseline 对照数据

这里保留 MPO 发布的 ScienceWorld 任务、划分与规划的本地副本。七组对照均使用全部 211 个测试 variation，按原始字符串 `id` 配对。编号由任务类型编号与 variation 编号组成，例如 `0_21`。同一题面可以对应多个初态。

## 文件与配对

| 文件 | 内容 |
| --- | --- |
| [测试题面](sciworld_test_tasks.jsonl) | 每行含 `id`、`subtask_name` 和公开题面 `task`。 |
| [测试划分](test_indices.json) 与 [类型编号](taskname2id.json) | 将官方模拟器的任务名与 variation 对应到 MPO 的编号。 |
| [发布的 MPO 测试规划](metaplan/metaplan_test_mpo.jsonl) | 按 `id` 回查完整 `workflow` 原文。 |
| [本地配对规划](mpo_test_plans.jsonl) | 每行含原题、任务类型、`variation_idx`、逐字保留的 `plan` 和 `mpo_source`。可作 Toolkit 的 `plan_path`。 |
| [逐题逐组结果](comparison/baseline_results.jsonl) | 1,477 行，每个 variation 每组一行，含评分、停止原因、实际调用、已报告 token、环境步与计分轨迹路径。 |
| [核查页数据](comparison/data/index.json) | 七组配置、17 项两两配对比较及三组同题分解、211 题的轨迹索引、缺评事件、归档尝试，以及首轮观察和环境菜单的比对结果。 |

本地目录沿用上游布局，也保存 train、dev 及其他发布的规划文件。七组计分执行只使用 test，测试集与 train、dev 的「任务名、variation」组合无交集。全部 211 个组合均属于原生模拟器的 test 划分，重置后的题面与发布清单一致。此次覆盖范围是 MPO 选取的 24 类测试任务。[作者数据下载入口](https://github.com/WeiminXiong/MPO/blob/5529eca70ab352eb7e56533ca44cb60fbf34bef1/download_data.sh)

## 七组设置与评分

| `condition` | Executor 收到的额外信息 |
| --- | --- |
| `current-control`、`mpo-initial` | 前者无外部规划，后者首轮收到同题 MPO 规划。 |
| `deepseek-text`、`qwen-text` | 对应在线 Planner 给出初始规划，执行中可用文本求助。 |
| `rules-only`、`rules-mpo` | 共用一段英文操作提示，仅后者另收同题 MPO 规划。 |
| `family-rules` | 在相同操作提示上，按原生题型查表，加入从训练与开发示范归纳的 2–4 条冻结规则。 |

原生分数等于 `100 × reward`，满分计成功，保留负分和部分分。1,477 行中有 1,458 行获评。缺评时 `success` 与 `reward` 均为 `null`。`missing_cause` 记录调用角色、是否收到回复、接口停止原因和输出用量（如有）。

## 如何选择分母

| 比较范围 | 共同获评 | 各组满分数 |
| --- | ---: | --- |
| 仅提示、提示加题型规则、提示加 MPO | 206 | 96、119、122 |
| 只比较题型规则与 MPO，仍共用提示 | 208 | 120、123 |

第二行不要求仅提示组获评，题型规则和 MPO 各有 31、34 题独胜。[三组统计](../../experiments/sciworld-stage-delegation/family-rules-v1/results.md#同题配对) · [65 道分歧题](../../experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md) · [规则来源](../../experiments/sciworld-stage-delegation/family-rules-v1/rule-sources.md)

- `initial_match_to_control` 比较该组和无规划组首轮可见观察、环境菜单是否逐字一致。缺少 Executor 首轮请求时为 `null`。
- `operation_hint_initial_match` 只比较 `rules-only` 与 `rules-mpo`。筛选值为 `true` 的题可复核[同提示且首轮输入一致的子集](/reviews/scienceworld/analysis.html#scoring-rules)。
- `trace` 相对 `comparison/`，可查计分轨迹或缺评前的最后请求。结果表的用量包含归档尝试和实际接口重试。

## 离线核查

在仓库根目录，用 `planner-eval` 环境执行以下离线检查。ScienceWorld 的 Java 后端需要本机回环连接。

```bash
python src/recipe/stage-delegation/run.py --benchmark sciworld --data-dir data/sciworld \
  --mpo-plans data/sciworld/mpo_test_plans.jsonl --check-data
```

原始数据与核查页只在本地工作区，补跑表可切换到归档尝试。[七组分析](/reviews/scienceworld/analysis.html) · [逐题轨迹](/reviews/scienceworld/trajectories.html) · [实验报告](../../experiments/sciworld-stage-delegation/README.md#相同操作提示下的-mpo-对照) · [复现与网页导出](../../src/recipe/stage-delegation/README.md#离线核查与网页导出)
