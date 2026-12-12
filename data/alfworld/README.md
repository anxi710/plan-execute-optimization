# ALFWorld baseline 对照数据

用 `id` 和 `gamefile` 一起配对 134 个 `valid_unseen` 游戏。MPO 原始编号只用于回查规划，题面文字可能重复。整目录可一并搬移，Git 只保留说明。

## 文件与配对

| 文件 | 用途 |
| --- | --- |
| [gamefiles.jsonl](gamefiles.jsonl) | 项目题号 `id`、公开题面 `task` 和相对于本目录的游戏路径 `gamefile`。 |
| [mpo_test_plans.jsonl](mpo_test_plans.jsonl) | 每题一行，含上述三项、原文 `plan` 和匹配依据 `mpo_source`。可用标准库逐行读取，也可作为 Toolkit 的 `plan_path`。 |
| [baseline_results.jsonl](comparison/baseline_results.jsonl) | 134 个游戏、6 组，共 804 行。含终局、原生奖励、停止原因、实际模型请求、环境步和接口报告的 token。 |
| [六组比较索引](comparison/data/index.json) | 按任务和条件列出配对统计、配置、缺评、归档尝试和轨迹路径。`scoring_rule_comparison` 保存规则原文、预先指定的 23 个题号和分组配对统计。逐题结果的 `trace` 相对于 `comparison/`。 |
| [MPO 发布的规划](sources/mpo/metaplan_test_mpo.jsonl) | 上游原始 134 行。用 `mpo_source.source_id` 回查。原始题面见[同版测试清单](sources/mpo/alfworld_test_tasks.jsonl)。 |
| [游戏来源](data-source.json) | 游戏来自官方发布包。本地 `base_config.yaml`、`logic/`、`json_2.1.1/valid_unseen/` 与原三组评测一致。 |

对齐时核对同路径游戏的 PDDL 初态和任务目标，再用房间描述与 MPO 版本的公开目标匹配发布规划。77 种不同的 MPO 题面覆盖全部 134 个游戏。对重复题面，沿用上游加载器的最后一条匹配规则，`matching_ids` 保留所有候选。两个题面的候选规划原文有差异。第 50 题在两份游戏的文字描述不同，代表同一个灯下查看闹钟的任务。[措辞差异](historical-task-text-differences.json) · [MPO 原加载器](https://github.com/WeiminXiong/MPO/blob/5529eca70ab352eb7e56533ca44cb60fbf34bef1/tasks/alfworld.py)

## 六组设置与评分

| `condition` | Executor 收到的额外信息 |
| --- | --- |
| `current-control` | 无外部规划。 |
| `mpo-initial` | 首条消息附同题 MPO 规划。 |
| `deepseek-text`、`qwen-text` | 对应在线 Planner 给出初始规划，执行中可用文本求助。 |
| `rules-only`、`rules-mpo` | 同一位置给出相同判分说明，涉及清洗和冷却操作。仅后者再附同题 MPO 规划。 |

804 行中 793 行有原生评分。11 行缺评都在 `qwen-text`，`success` 和 `reward` 均为 `null`。两组判分对照各 134 行全部获评，分别成功 122、124 题。[规则原文与配对范围](../../experiments/alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照)

## 怎样复算成本

以下两行都只选两组共同成功的 117 题。表中每格先列 `rules-only`，再列 `rules-mpo`。

| 统计范围 | 环境步 | 已报告的 Executor token |
| --- | ---: | ---: |
| 逐题打开 `trace`，只计最终获评过程 | 1,311 / 1,181 | 2,911,219 / 2,453,245 |
| 汇总结果表的 `environment_steps` 和 `reported_tokens`，含归档尝试和实际续跑 | 1,635 / 1,332 | 3,559,226 / 2,676,835 |

[得分与成本分析](../../experiments/alfworld-stage-delegation/v05-mpo-gains.md)中的节省 15.7% 使用第一行。第二行中，已回答的重放前缀只计一次。索引的 `recovery` 可追溯中断请求，轨迹的 `api_resume` 标明续跑点和传输重发。`calls_without_usage` 统计缺少 token 回执的请求。两行都没有 MPO 离线训练和原规划生成的成本。

## 离线核查

在仓库根目录激活 `planner-eval` 环境，核对游戏和规划。运行模型只用公开题面与动作候选，评分与轨迹留作事后比较。

```bash
python src/recipe/stage-delegation/run.py --check-data \
  --data-dir data/alfworld --gamefiles data/alfworld/gamefiles.jsonl \
  --mpo-plans data/alfworld/mpo_test_plans.jsonl
```

[运行与导出命令](../../src/recipe/stage-delegation/README.md#mpo-首条消息对照) · [本地六组分析](/reviews/alfworld-mpo/analysis.html#scoring-rules)
