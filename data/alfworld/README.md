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

[固定说明与直接执行的复核](../../experiments/task-composition/README.md#不给逐题计划补充说明能多做对多少题)配对 `current-control` 与 `rules-only`，以 `success` 计分。用六组索引的 `scoring_rule_comparison.focus_task_ids` 取 23 题，其余 111 题另计。

## 怎样核对求助和计划修订

复核[在线规划组的独胜题](../../experiments/planner-to-agent.md#在线规划组赢的题里有几题收到过修订)时，把 `deepseek-text`、`qwen-text` 分别与 `current-control` 按本页配对键连接。仅在双方的 `success` 都非空时比较，前者为真、后者为假记规划组独胜。按 `trace` 读取最终轨迹，核对 `task_id`、`outcome.success` 和原始组名。三组在轨迹中依次为 `stage-delegation`、`replan-action`、`executor-only`。不合并归档尝试。

逐题检查 `events`。出现 `type=executor_report` 且 `report_kind=request_help` 计为求助。用 `src/recipe/stage-delegation/export_channel_review.py` 的 `_delivered_revisions` 核对修订。只计 `planner_decision` 中 `plan_update.kind=revision` 且 `plan_action` 不是 `keep`、随后一次模型请求确为执行器且有回复、末条输入含对应新指令的事件。开局计划和历史中重复出现的旧指令均不计。各项按至少发生一次的题数统计。送达不代表采纳，须另查其后的 `tool_event`。

## 怎样复算成本

以下两行都只选两组共同成功的 117 题。表中每格先列 `rules-only`，再列 `rules-mpo`。

| 统计范围 | 环境步 | 已报告的 Executor token |
| --- | ---: | ---: |
| 逐题打开 `trace`，只计最终获评过程 | 1,311 / 1,181 | 2,911,219 / 2,453,245 |
| 汇总结果表的 `environment_steps` 和 `reported_tokens`，含归档尝试和实际续跑 | 1,635 / 1,332 | 3,559,226 / 2,676,835 |

[得分与成本分析](../../experiments/alfworld-stage-delegation/v05-mpo-gains.md)中的节省 15.7% 使用第一行。第二行中，已回答的重放前缀只计一次。索引的 `recovery` 可追溯中断请求，轨迹的 `api_resume` 标明续跑点和传输重发。`calls_without_usage` 统计缺少 token 回执的请求。两行都没有 MPO 离线训练和原规划生成的成本。

## 双物品与灯下查看怎样复核

[单项与组合的案例](../../experiments/task-composition/README.md)按 `gamefile` 目录名前缀选取 `pick_two_obj_and_place-` 和 `look_at_obj_in_light-`，在 `rules-only` 与 `rules-mpo` 间按 `id`、`gamefile` 配对。用 `success` 计整题成败。动作前提和目标分别见各游戏文件内的 `pddl_domain`、`pddl_problem`。

从结果行的 `trace` 读取 `events`，只计 `type=tool_event` 且 `dispatched=true` 的步。双物品题从首条 `You pick up the` 回执后查到首条 `You move the` 回执前，若无放下回执则查到终局。统计 `action` 为 `take`、物品同类且编号不同的动作和涉及的题数。逐次核对上一环境步的 `available_actions`、本步 `valid` 和 `observation`。未拿起第一件的题仍计入整题分母。

[计划与实际顺序的复核](../../experiments/planner-to-agent.md#计划写对了执行时还会做错吗)在 `deepseek-text` 和 `current-control` 上用同一口径。按题号查[已有盲判](../../experiments/alfworld-stage-delegation/README.md#初始计划与在线修订)的 `initial-plan-assessment.json` 中 `two[id].deepseek`。P 表示先交付第一件，B 表示先拿齐。逐条核对 `planner-initial-review.json` 的 `deepseek-text.accepted`、首个 `dispatch` 的 `instruction` 和执行器首轮实际输入。对试拿后成功的规划组轨迹，再核对先放下第一件、后以同一条 `action` 取到第二件的回执。历史 Qwen 盲判与后来的复跑分开，未混用。

[累计成功](../../experiments/task-composition/README.md#终局相近什么时候完成的)沿用上述配对，覆盖全部 134 题。到第 `b` 步已成功指 `success=true` 且计分轨迹末事件的 `real_environment_steps ≤ b`。按同题两边是否满足统计各自的总数和独有数。此处的步数不含归档尝试，实际成本另算。

## 相同动作能否当场完成怎样复核

[相同动作的判分对照](../../experiments/task-composition/README.md#眼前一切相同这一步就能完成任务吗)使用六组 `reward` 非空的计分轨迹。沿用上面的环境步口径，从第二步起取本步 `valid=true` 的 9,421 个位置。按 `id`、`gamefile`、上一步 `observation`、上一步有序 `available_actions`、本步 `action`、本步 `observation` 分组。组内枚举所有不同 `condition` 的无序动作对，可复用同一事件。记录本步是否为 `success=true` 且 `reason=task_finish` 的最后一个环境步。对照中所有与完成方不同的事件之后都还有环境步。另查同轨迹内的重复，不计入跨组表。

附加条件分别比较步序号、最近两步的回执与菜单、按操作选择的最近记录、四类回执集合或此前所有环境步的回执与菜单序列。四类操作由去掉 `Observation: ` 前缀后以 `You clean`、`You heat`、`You cool` 或 `You turn on` 开头的回执识别。

按操作选最近记录时，从本步之前的历史略去以 `Nothing happens` 开头的回执及其菜单。取最后一条回执及菜单，若倒数第二条属于四类操作，还要按序保留这条及其菜单。回执集合则取本步前所有四类操作的整条回执，去重后忽略顺序，不含菜单。动作对的筛选不读取终局和本步之后的记录。是否当场完成仅用于事后比较。

第 43、60 题从 `game.tw-pddl` 的 `walkthrough` 取示范拿起的锅，核对 `pddl_problem` 的初始 `inReceptacle` 关系和目标。再读 `pddl_domain` 的 `PickupObject`、`CoolObject`、`CleanObject` 效果。题目文件和示范只用于事后核查。

## 放置后是否补洗怎样复核

[放置后改判的案例](../../experiments/task-composition/README.md#模型说任务完成后还会发现遗漏吗)另用[求助渠道对照](../../experiments/alfworld-stage-delegation/v05-three-arm-analysis.md)的无规划组。第一批取 `experiments/alfworld-stage-delegation/runs/executor-only-v05-20261209/trials/executor-only/<id>.json`，后两组取本页六组索引中的 `current-control`、`rules-only`。按题号和 `gamefile` 核对同一游戏，只看最终轨迹。用 `outcome.success` 计整题，第一批第 36 题缺评，不纳入动作统计。

取目录名以 `pick_clean_then_place_in_recep-` 开头的 31 题。按 `pddl_problem` 的目标读取物品和容器类型，核对初态均无 `isClean`。按顺序读已派发的 `tool_event`。首次收到 `You move the … to the …` 且两类都匹配、此前未收到同一物品名和编号的 `You clean the …` 时，记作“先放”。另查下一次派发的 `action` 是否为 `done`，以及后续有无同一物品的清洗成功回执。用 `model_event_id` 回查对应请求的 `messages` 和回复的 `response.text`，区分动作菜单、完成声明和环境回执。第 109 题与第 126 题不计入清洗题。

## 怎样核对战略采样的代表计划

[首轮战略采样](../../experiments/strategy-sampling/README.md#哪些成功计划值得模仿)另用 `valid_seen`。以下路径相对 [v04-strategy-sampling-run01](../../experiments/strategy-sampling/runs/v04-strategy-sampling-run01/)。全部 32 份执行计划各有 3 条记录。手写参照不计入 A、B 的比较。

- 用 `gamefiles.jsonl` 的 `id`、`gamefile` 核对同题初态映射。用 `execution_queue.jsonl` 的 `plan_id` 连接 `execution_summary.json`。生成计划再按 `blind_index.jsonl` 中的 `blind_id` 取 `condition` 和从 0 开始的 `sample`，回查 `plans/<task_id>.jsonl` 的提示与原文。统一题号为整数。
- 在 `executions/<plan_id>/sample_<sample_id>.json` 中，核对首条输入包含对应计划，末项的题号、游戏路径、计划号和执行样本号均吻合。这里的 `sample_id` 指执行重复，和生成编号不同。[审核页](../../experiments/strategy-sampling/audit.html#review)把 0 至 2 显示为 1 至 3。
- 按末项 `action_trace` 从 1 起计步，逐项比较 `action`、`observation`、`valid`。无效拿取计动作以 `take ` 开头且 `valid=false` 的次数。放置和加热要求相应动作有效，整题用 `success`。只比共同环境前缀时不含首条计划或模型文本。
- 按题查 A、B 是否各有一份生成计划实际执行。用 `coverage.json` 的 `B_only_routes` 复核入选 B 路线，比较两份计划各自三次的成功数。不能按执行编号把两边当作使用共同随机数的配对。

## 离线核查

在仓库根目录激活 `planner-eval` 环境，核对游戏和规划。运行模型只用公开题面与动作候选，评分与轨迹留作事后比较。

```bash
python src/recipe/stage-delegation/run.py --check-data \
  --data-dir data/alfworld --gamefiles data/alfworld/gamefiles.jsonl \
  --mpo-plans data/alfworld/mpo_test_plans.jsonl
```

[运行与导出命令](../../src/recipe/stage-delegation/README.md#mpo-首条消息对照) · [本地六组分析](/reviews/alfworld-mpo/analysis.html#scoring-rules)
