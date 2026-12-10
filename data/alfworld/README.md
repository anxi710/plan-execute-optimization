# ALFWorld baseline 对照数据

此目录保存本项目实际评测的 134 个 `valid_unseen` 游戏。后续 baseline 按 `id` 和 `gamefile` 配对。各文件都是本地副本，可以一起搬到其他工作目录。MPO 发布文件中的数字编号只用于查找原文。

| 文件 | 用途 |
| --- | --- |
| [gamefiles.jsonl](gamefiles.jsonl) | 项目题号 `id`、公开题面 `task` 和相对于本目录的游戏路径 `gamefile`。 |
| [mpo_test_plans.jsonl](mpo_test_plans.jsonl) | 每题一行，含上述三项、原文 `plan` 和匹配依据 `mpo_source`。可用标准库逐行读取，也可作为 Toolkit 的 `plan_path`。 |
| [baseline_results.jsonl](comparison/baseline_results.jsonl) | 134 个游戏、6 组，共 804 行。含终局、原生奖励、停止原因、实际模型请求、环境步和接口报告的 token。 |
| [六组比较索引](comparison/data/index.json) | 按任务和条件列出配对统计、配置、缺评、归档尝试和轨迹路径。`scoring_rule_comparison` 保存规则原文、预先指定的 23 个题号和分组配对统计。逐题结果的 `trace` 相对于 `comparison/`。 |
| [MPO 发布的规划](sources/mpo/metaplan_test_mpo.jsonl) | 上游原始 134 行。用 `mpo_source.source_id` 回查。原始题面见[同版测试清单](sources/mpo/alfworld_test_tasks.jsonl)。 |
| [游戏来源](data-source.json) | 游戏来自官方发布包。本地 `base_config.yaml`、`logic/`、`json_2.1.1/valid_unseen/` 与原三组评测一致。 |

对齐时核对同路径游戏的 PDDL 初态和任务目标，再用房间描述与 MPO 版本的公开目标匹配发布规划。77 种不同的 MPO 题面覆盖全部 134 个游戏。对重复题面，沿用上游加载器的最后一条匹配规则，`matching_ids` 保留所有候选。两个题面的候选规划原文有差异。第 50 题在两份游戏的文字描述不同，代表同一个灯下查看闹钟的任务。[措辞差异](historical-task-text-differences.json) · [MPO 原加载器](https://github.com/WeiminXiong/MPO/blob/5529eca70ab352eb7e56533ca44cb60fbf34bef1/tasks/alfworld.py)

在结果表中，`current-control` 是原无规划组，`mpo-initial` 是 MPO 首条消息组，`deepseek-text` 和 `qwen-text` 是两种在线文本规划组。`rules-only` 和 `rules-mpo` 均在相同位置收到同一份通用判分说明，后者另收到同题 MPO 规划。按相同的 `id` 和 `gamefile` 连接各组，`success` 和 `reward` 为 `null` 时表示缺评。

成本含该组在该题的归档尝试和实际续跑，重放前缀只计一次。两组判分规则对照均有 134 个原生评分。索引中的 `recovery` 记录中断请求和原始轨迹位置，计分轨迹的 `api_resume` 记录续跑点及期间的传输重发。`calls_without_usage` 是缺少 token 回执的请求数。MPO 的离线训练和原始规划生成成本未知。用公开题面与动作候选运行模型，分数和计分轨迹供事后比较。

从仓库根目录用 `planner-eval` 环境执行以下离线检查。该命令直接读取本目录内的文件。

```bash
python src/recipe/stage-delegation/run.py --check-data \
  --data-dir data/alfworld --gamefiles data/alfworld/gamefiles.jsonl \
  --mpo-plans data/alfworld/mpo_test_plans.jsonl
```

本地数据和完整轨迹不随 Git 分发。[判分规则对照与适用范围](../../experiments/alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照) · [运行与导出命令](../../src/recipe/stage-delegation/README.md#mpo-首条消息对照)
