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
| 直接执行、仅提示、提示加题型规则 | 207 | 78、95、120 |

第二行不要求仅提示组获评，题型规则和 MPO 各有 31、34 题独胜。[三组统计](../../experiments/sciworld-stage-delegation/family-rules-v1/results.md#同题配对) · [65 道分歧题](../../experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md) · [规则来源](../../experiments/sciworld-stage-delegation/family-rules-v1/rule-sources.md)

第三行用于[固定说明与直接执行的复核](../../experiments/task-composition/README.md#不给逐题计划补充说明能多做对多少题)。按 `id` 连接 `current-control`、`rules-only` 和 `family-rules`，核对 `subtask_name` 与 `variation_idx`。去掉直接执行缺评的 `7_19`、`17_30` 和仅提示缺评的 `7_15`、`8_19`，按 `success` 计满分。再要求后两组的 `initial_match_to_control` 都为 `true`，保留 180 题。

[题面分组复核](../../experiments/planner-to-agent.md#计划带来的分数有多少能靠固定规则拿到)取第一行的 206 题。按 `id` 读取 `sciworld_test_tasks.jsonl` 的 `task`，检查原文是否逐字出现在 `sciworld_train_tasks.jsonl` 或 `sciworld_dev_tasks.jsonl` 的 `task` 集合中。附加分析按 `subtask_name` 分组，只保留组内两种题面都有的 8 个题型。对两类题面分别统计 `rules-mpo` 与 `family-rules` 的满分数，按题计数，未对题型等权。

- `initial_match_to_control` 比较该组和无规划组首轮可见观察、环境菜单是否逐字一致。缺少 Executor 首轮请求时为 `null`。
- `operation_hint_initial_match` 只比较 `rules-only` 与 `rules-mpo`。筛选值为 `true` 的题可复核[同提示且首轮输入一致的子集](/reviews/scienceworld/analysis.html#scoring-rules)。
- `trace` 相对 `comparison/`，可查计分轨迹或缺评前的最后请求。结果表的用量包含归档尝试和实际接口重试。

[在线修订复核](../../experiments/planner-to-agent.md#在线规划组赢的题里有几题收到过修订)按字符串 `id` 配对，并核对 `subtask_name` 和 `variation_idx`。求助和修订沿用[相同的事件口径](../alfworld/README.md#怎样核对求助和计划修订)。分别与 `current-control` 配对，双方获评且只有在线组满分记为独胜。另取在线组 `initial_match_to_control=true` 的共同获评题复核。首轮可见内容一致不保证后续状态一致。

## 寿命题怎样配对

[单问与连问的复核](../../experiments/task-composition/README.md)在每个 `condition` 内按 `variation_idx` 93 至 102 对齐三种不同的题。对每个编号 `v`，用 `20_v` 和 `22_v` 的 `success` 判断最长、最短是否都答对，再查 `21_v` 的 `success`。同时保留单问至少一项出错的组和全部连问的结果。

同编号不保证场景相同。从 `trace` 中去掉首条 Executor 输入的任务段，比对观察和菜单。另比对到室外时环境事件的 `action`、`observation`、`available_actions`，用实际关注回执核对选择。上文的首轮匹配字段比较同题不同条件，不能代替跨题核对。

## 生长阶段与完成步数怎样复核

[生长阶段题](../../experiments/task-composition/README.md#同一条指令什么时候该再做一次)取 `23_9` 至 `23_13` 的全部七组。从 `trace` 的 `events` 取 `type=tool_event` 且 `dispatched=true` 的动作。依序抽出 `action` 以 `focus on ` 开头的事件，保留相邻关注中指令逐字相同的对。连续三次相同计两对。先查双方 `valid`，再按 `observation` 核对物种和阶段。用结果行 `reward × 100` 报告所在轨迹的终分。动作前菜单取上一步的 `available_actions`。

等待统计覆盖上述 35 条轨迹。对 `action` 为 `wait` 或 `wait1` 的每一步，和本轨迹更早的全部环境步比较。分别检查 `observation` 和二元组 `(observation, available_actions)` 是否曾经出现。菜单按原顺序逐字比对。每步至多命中一次，另按轨迹去重，按 `success` 分组。重复仅指这两个字段，完整模型上下文仍有差别。

[累计满分](../../experiments/task-composition/README.md#终局相近什么时候完成的)按 `id` 配对 `family-rules` 与 `rules-mpo`，核对 `subtask_name`、`variation_idx`，两边 `reward` 均非空才进配对表。到第 `b` 步已满分指 `success=true` 且计分轨迹末事件的 `real_environment_steps ≤ b`。只一边满足就计为该步该组独有。另筛两边 `initial_match_to_control=true`，复核首轮可见场景一致时的结果。全样本另列确认满分和缺评。

## 导电与测温怎样复核

[灯泡与选箱的轨迹对照](../../experiments/task-composition/README.md#灯没亮足以判断样品不导电吗)取 `comparison/baseline_results.jsonl` 中各组每个 `id` 的计分行。按 `comparison/` 加 `trace` 读取 JSON，依次取 `events` 中的 `tool_event`，核对 `valid`、`dispatched`、`action` 与 `observation`。动作用前一条回执的 `available_actions` 核对，终分用结果行的 `reward`。不计早先归档的重试。

- 未知物质导电题取 `family-rules` 的 `10_450` 至 `10_459`。逐题都有三条接线成功回执。按回执中的实际对象和端子还原三条无向连接，把未知物质的两个端子视为待测通路。电池与同名灯端直连或隔样品相连时，记为方向不符。对照末次看灯状态、题面两种颜色、实际放箱及终分。方向不符的九条为 `450–458`，其中 `450、452、453、454、456` 满分。其余提示组只作个案，含额外导线的接法逐条核对。
- 测温题取 `6_405` 至 `6_414` 的 `rules-only`、`family-rules`、`rules-mpo`。每条轨迹只计一次，要求实际使用温度计且回执含数值温度。未读到数值的轨迹核对末动作及终分。按任务配对，不把独立重置当作相同隐状态。
- 开发材料按 `sciworld_{train,dev}_tasks.jsonl` 的 `id` 前缀取 `10_` 或 `6_`。各有 120 条训练题、10 条开发题。按 `task` 原文去重，导电为 76、7 种，测温为 92、10 种。题面重复不保证答案变化。

## 离线核查

在仓库根目录，用 `planner-eval` 环境执行以下离线检查。ScienceWorld 的 Java 后端需要本机回环连接。

```bash
python src/recipe/stage-delegation/run.py --benchmark sciworld --data-dir data/sciworld \
  --mpo-plans data/sciworld/mpo_test_plans.jsonl --check-data
```

原始数据与核查页只在本地工作区，补跑表可切换到归档尝试。[七组分析](/reviews/scienceworld/analysis.html) · [逐题轨迹](/reviews/scienceworld/trajectories.html) · [实验报告](../../experiments/sciworld-stage-delegation/README.md#相同操作提示下的-mpo-对照) · [复现与网页导出](../../src/recipe/stage-delegation/README.md#离线核查与网页导出)
