# 串行阶段委派协议

2026-12-07 · 待审稿 v0.3

## 待审协议

固定一个 Executor，由 Planner 每次委派一个阶段。新阶段开新会话，环境、环境状态记录和整题预算延续。

1. 协议管交接和求助。Planner 派发阶段目标。Executor 回报结果、受阻点和相关证据。缺信息时沿用原会话。阶段前提失效时，改派受影响的阶段并保留有效成果。
2. 单独维护环境状态记录。Executor 在交接或求助时提交有来源的更新，运行器保存。Planner 和下一阶段按需读取。不同任务可记录物品位置、测量结果或测试输出。任务目标来自公开输入，整题成功由环境判定。
3. 换任务验收协议。固定消息结构、角色说明和切换规则，只替换任务输入和环境接口。用未参与设计的任务检查能否完成交接和求助。策略收益另做配对比较。

## 实机运行

在[复跑验收页](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/stage-delegation.html)切换五条实机记录。两道 ALFWorld 各一条，ScienceWorld 的三次尝试均保留。左侧是环境观察，右侧是实际模型提示词和回复。新版 Planner 的有效计划更新会列出计划和触发修订的回执。页面可离线打开。[首轮验收页](../planner-centered-v2/runs/stage-delegation-live-alfworld-02/stage-delegation.html) · [导出命令](../../src/recipe/planner-centered/README.md#轨迹与报告)

### 按证据决定阶段跨度的复跑

2026-12-08，按研究者指示修改 Planner 提示词，让它根据当前证据决定规划跨度。协议和当前 Executor 保持原样。三题各运行一次。每题沿用首轮的任务初态、模型、采样设置和预算。两道 ALFWorld 的 Executor 系统提示词与首轮一致。ScienceWorld 首轮使用过更早的 Executor 提示词，本轮使用当前版本。Conda 环境与复跑参数见[环境说明](../../src/toolkit/README.md#alfworld-与-scienceworld)和[本地运行命令](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/run.sh)。[源码改动](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/source.patch)

| 任务 | 阶段与交接（首轮 → 复跑） | 环境步（首轮 → 复跑） | 复跑结果 | 复跑 token |
| --- | --- | --- | --- | --- |
| ALFWorld `dev/98`，冷却盘子 | 1 阶段、0 交接 → 1 阶段、0 交接 | 8 → 9 | 原生成功 | 20,136 |
| ALFWorld `dev/4`，双报纸 | 3 阶段、2 交接 → 1 阶段、0 交接 | 21 → 14 | 原生成功 | 34,845 |
| ScienceWorld 导电性，variation 300 | 1 阶段、0 交接 → 0 阶段 | 35 → 0 | `invalid_planner_json`，缺评 | 824 |

双报纸题在同一会话内找到并把两份报纸放进 `drawer 1`。Planner 允许分开放，实跑只验证了 Executor 实际选择的同抽屉路线。导电题首次 Planner 回复为自然语言，运行器在委派前终止。三题均无求助。这组单次诊断记录了可行路线及格式失败，阶段收益与格式失败的复现频率仍待验证。

#### 导电题单独复跑

两次导电尝试的初始 Planner 消息逐字一致，沿用 Qwen3.8-27B、DeepSeek-V4.1-Flash 和原预算。角色的请求均传 `reasoning_effort: "none"`，复跑的 38 次模型回复均报告推理 token 为 0。第一次因 `invalid_planner_json` 停止。第二次首轮通过 JSON 校验，将查找、测试和分类纳入同一阶段。[运行清单](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-retry-01/manifest.json)

第 32 步放入红盒，第 33 步查看盒内（观察 #34）。Executor 随后交付，运行器保存三个状态条目，Planner 启动第二阶段确认完成（事件 #73–76）。新会话收到盒内观察及位置、导电性、放置三个条目。导电性引用只记录了接线，原生观察未确认有效读数。整条轨迹没有执行题面要求的 `focus`。

第二阶段未执行新环境动作便交付。Planner 返回 `continue`，协议在 `complete_stage` 后要求 `dispatch`，因此以 `invalid_stage_decision` 停止，原生结果缺评。全程一次会话交接、零求助，共 3 次 Planner 调用、35 次 Executor 调用、418,724 token。[旧 JSON 失败](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300/trial.json) · [复跑原始轨迹](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-retry-01/trial.json)

#### 整题规划与反馈修订验收

本轮用 JSON 接入整题规划。Planner 首轮给出 `remaining_plan`，由现有 `instruction` 字段传给 Executor。后续 Planner 同时读到当前计划与 Executor 的交付或求助，可提交带理由的新剩余计划。运行器记录每次有效变更与触发报告的事件编号。离线测试走通了带回执的计划修订和后续执行。[本轮源码](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/full-plan-source.patch) · [当前入口](../../src/recipe/planner-centered/README.md#串行阶段委派入口)

ScienceWorld 第三次尝试沿用 variation 300、原初态、模型和预算。Planner 先给出查找、测试、分类、归位核查四步计划（事件 #2），首阶段只要求找样品。第 4 个环境动作选择了 `focus on glass jar`，原生结果为失败（奖励 −1）。运行在任何交付或求助前停止，未触发真实修订。共 1 次 Planner 调用、4 次 Executor 调用、52,759 token。[运行清单](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-full-plan/manifest.json) · [原始轨迹](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-full-plan/trial.json)

### 首轮实机诊断

已按 v0.3 接入真实 Planner 和固定 Executor。双报纸开发题中，Planner 实际派发三阶段。Executor 先回报持有 `newspaper 2`，再回报 `newspaper 1` 在沙发上。新阶段收到了带出处的状态条目，随后把两份报纸放进同一个抽屉，第 21 步原生成功。[真实提示词、回复与回执](../planner-centered-v2/runs/stage-delegation-live-alfworld-02/prompt-review.md) · [提示词源码](../../src/toolkit/prompts/stage_delegation.py) · [实机入口和复现](../../src/recipe/planner-centered/README.md#串行阶段委派入口)

| 开发题实机诊断 | 环境步／Planner 调用 | 原生结果 | 实际 token |
| --- | --- | --- | --- |
| ScienceWorld 导电性，Qwen Planner | 35／1 | 整题被委派成一个阶段，耗尽预算，原生分数 10 | 434,123 |
| ALFWorld 冷却盘子，Qwen Planner | 8／1 | 一个阶段内成功 | 17,849 |
| ALFWorld 双报纸，GLM Planner | 21／3 | 三阶段、两次交接，原生成功 | 56,025 |

三条诊断的 Executor 均为 `DeepSeek-V4.1-Flash`。提示词在诊断之间收紧了阶段边界。这些运行同时包含任务与配置变化，阶段机制的收益留待固定条件下验证。真实轨迹验证了正常交接。求助后沿用会话和改派后新开会话由离线测试覆盖。状态条目能回查原始观察。一次交接把 `newspaper 2` 写入名为 `newspaper_1_location` 的条目，说明引用校验与条目语义核验是两项不同的工作。

整理共享工具和接入现有上下文窗口后，以留档模型回复对双报纸题做零 API 回放。最终代码生成的 26 个模型请求和工具参数与实机记录一致，状态和原生终局也一致。[环境重建](../../src/toolkit/README.md#alfworld-与-scienceworld)

## 任务与原生证据

| 任务 | 影响协议的观察 |
| --- | --- |
| 双报纸 | 状态记录可保存两份报纸分别在哪。探针额外写明「放在同一抽屉」后，Planner 提出合并，实机回放成功。这条补充用于诊断。 |
| 冷却盘子 | 状态记录可保存 `plate 2` 的冷却观察，Planner 据此可让原会话继续。简略交接时 Executor 也选择直接放置，本例没有显示额外信息能省步。 |

上述证据来自两道 ALFWorld 开发题的脚本回放和单次消息探针。自然求助频率、环境状态记录的效果和整题策略收益仍待测。[ALFWorld 回放与模型调用](../planner-centered-v2/runs/stage-delegation-review-20261207/evidence.md) · [同一协议的 ScienceWorld 导电性推演](../sciworld-stage-delegation/README.md)

<details>
<summary>状态、接口和对照细节</summary>

LongHorizon-Harness 在 Executor 会话外保存带证据的任务状态，由 Manager 根据只读 Auditor 的核查更新。这里借用跨会话保存状态的思路。拟由 Executor 在交接或求助时提交变更及其来源，运行器按任务保存可见的事实、产物和待确认事项。缺少可查证据的报告保持待确认。新观察推翻旧记录时，保留来源并更新其有效性。记录沿用角色的观察权限，实际环境仍按原生接口推进。首轮草案由固定 Executor 提交证据，独立 Auditor 可作为另设的对照。[LongHorizon-Harness §2.2–2.4](https://arxiv.org/html/2608.01964v2#S2.SS2)

任务按 benchmark 常规输入提供目标与可公开的约束。环境接口提供当前观察、可用工具和原生终局。初始 Planner 获得任务、初始观察和预算，后续读取状态记录、回执和求助。新阶段的 Executor 获得目标、完成条件、需处理的状态条目和剩余预算。回执列出结果和未完成项，求助说明哪里受阻、试过什么和缺少什么。Planner 可澄清（`continue`）、请求补证（`request_evidence`）或改派（`revise`）。改派写明失效前提、受影响的阶段和仍有效的成果。Executor 保留局部纠错权。

接口验收用未参与设计的不同任务类型走通委派、交接和求助，核对证据出处、状态和预算的延续、原生终局。正式主对照的各组共享 benchmark 通常提供的任务输入。若专门检验补充规则的作用，提前固定内容并单列该条件。

整题对照比较预设阶段与 Planner 选择阶段。各组固定初态、Executor 模型与提示、动作接口、采样预算、状态记录与读取规则、会话重置和求助规则。另列自主执行和一次初始指导。交接信息对照固定检查点与当前观察，只改变可读到的证据。可用等长的无关可见信息控制上下文长度，并单独检查会话重开的影响。若要估计外置记录的作用，以同一证据来源比较仅靠回执与可读取状态记录。求助对照重放同一动作前缀，并核对观察、环境状态记录和剩余预算，再比较澄清续跑与改派续跑。保留局部纠错对照。若要单独估计答复内容的作用，两组采用相同的会话规则。

记录原生成功、缺评、已派发的环境动作、Planner 调用和双方实际 token。计入初始委派、状态更新、交付、求助和重试。正式比较前固定划分、随机种子、预算、主要指标和停止规则，配对续跑估计波动。两道开发题用于诊断和回归，排除在正式评价外。原型范围、正式模型与预算待定。[研究提案](../../PROPOSAL.md)

</details>

<details>
<summary>回放与复核</summary>

两题来自 `valid_seen`。正常交接可安排在第 4 步。消息探针采用第 6 步，避免最新观察直接重复交接证据。前缀参考公开走法，模型只看到该决策时的可见信息。双报纸的交接探针改变了首个动作，两条对应回放仍均为 8 步。分放后，从同一第 9 步续跑，合并到抽屉 4 或 5 分别再用 3 步或 4 步成功，复查 3 步仍未成功。冷却盘子从同一第 6 步续跑，直接放置再用 1 步成功，重复冷却再用 4 步成功。放置动作合法也不能证明盘子已冷却。保留直接尝试作为本地对照。

先用同济 `/models` 确认可用模型。Executor 用 `DeepSeek-V4.1-Flash`，Planner 用 `Qwen3.8-27B`。每个条件调用一次，`temperature=0`，`reasoning_effort=none`，输出上限 384 token。未指定模型 seed，网络重试为 0。服务端报告 3,216 输入 token 和 501 输出 token。源码基线 `593ad0b`。Conda 环境使用 Python 3.11.18、ALFWorld 0.4.2、TextWorld 1.7.0 和 Fast Downward 20.6.4。TextWorld wheel 平台标签由项目脚本修复。场景随机化关闭，每条回放上限 40 个环境动作。来源为公开镜像。初始观察与本地映射核对，补入了环境索引所需的 `task_type`。[官方配置](https://github.com/alfworld/alfworld/blob/0.4.2/configs/base_config.yaml) · [文本游戏镜像](https://huggingface.co/datasets/awawa-agi/alfworld-raw/tree/196514e)

原始 JSON、动作候选、回放脚本和证据页生成脚本位于下方命令中的本地运行目录。从仓库根目录运行，可复跑双报纸修订分支，零模型调用。

```bash
run_dir=experiments/planner-centered-v2/runs/stage-delegation-review-20261207
ALFWORLD_DATA="$run_dir/data" PYTHONPATH=src \
  conda run --no-capture-output -n planner-eval python "$run_dir/native_replay.py" \
  --data "$run_dir/data" --case 4 --actions "$run_dir/actions/case4_revise.txt"
```

</details>
