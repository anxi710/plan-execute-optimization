# ScienceWorld 导电性推演

2026-12-07 · 串行阶段委派协议 v0.3 · 审核材料

用 v0.3 在 ScienceWorld 推演同一套交接和求助。Executor 提交带出处的更新，运行器保存跨会话记录，Planner 和下一阶段读取需要的条目。任务换成开发集 `test-conductivity-of-unknown-substances` variation 300。按公开题面，先关注样品 O，导电放红盒，不导电放绿盒。[待审协议](../alfworld-stage-delegation/README.md#待审协议) · [ScienceWorld 官方任务表](https://github.com/allenai/ScienceWorld#tasks)

| 时点 | Executor 提交、运行器保存 | 下一阶段或当前会话读到什么 |
| --- | --- | --- |
| 第 5 步，准备后正常交接 | Executor 引用第 3、5 步。O 已被关注，样品和测试器材都在工作间。运行器保存这些观察，并记录读数待确认。 | Planner 派发测试阶段。新会话读取样品 O、器材所在位置、读数尚待确认，以及余下 35 步。 |
| 第 11 步，测试中途求助 | Executor 回报红灯灭并附观察。运行器写入「本次灯灭」，保留「导电性待确认」。 | Planner 请求检查蓝线。当前会话继续，读取补证要求和余下 29 步。第 12 步原生观察确认蓝线有一端未接。Executor 在本阶段补接并重测。 |
| 第 16 步，测试结果交接 | Executor 引用补接、等待和灯亮的原生事件。运行器更新当前读数，早先的灯灭仍可按出处回看。 | Planner 派发分类阶段。新会话读取 O、补接后灯亮的观察、题面给定的盒子规则和余下 24 步。第 17 步放入红盒，原生终局为 100 分。 |

从相同的 11 步前缀直接按灯灭分类，放入绿盒后原生终局为 −100 分。这说明在本题中，状态需要区分「观察到灯灭」和「样品不导电」。交接和求助消息由脚本设定，动作、观察与评分来自原生环境。这个推演用于检查信息流，模型的自然求助和在线策略收益仍待验证。[逐步回放与状态快照](../planner-centered-v2/runs/stage-delegation-review-20261207/sciworld/evidence.md)

<details>
<summary>设置与复现</summary>

ScienceWorld 1.2.3、Py4J 0.10.9.9、OpenJDK 25.0.5.1、Python 3.11.18。沿用仓库 ScienceWorld 适配器和 `easy` 设置。每个分支预算 40 个环境动作，模型调用 0 次。公开任务内容由模拟器加载，官方参考走法仅用于准备本地脚本。两条回放分别重置同一 variation 后重放相同前缀。阶段切换和同会话继续属于对轨迹的标注，两条原生回放各自在一个持续的环境内执行。

本地运行目录内的 `walkthrough.json`、`dark-direct-classification.json` 和 `state-handoff.json` 保存原生轨迹与标注。`annotate.py` 检查共享前缀、原生终局、证据编号和读取内容。从仓库根目录用下列命令可重放主分支。ScienceWorld 的 Python 与 Java 通过本机回环通信。

```bash
run_dir=experiments/planner-centered-v2/runs/stage-delegation-review-20261207/sciworld
PYTHONPATH=src conda run --no-capture-output -n planner-eval python "$run_dir/replay.py" \
  --actions "$run_dir/walkthrough.actions" --output /tmp/sciworld-v03-replay.json
```

</details>

## v0.4 实机验收

2026-12-08，按研究者指令，用最新工作区代码实跑一次导电题 variation 300。使用开发集公开题面，沿用 Qwen3.8-27B、DeepSeek-V4.1-Flash、35 个环境步和 8 次 Planner 调用的上限。此次验收检查整题计划能否进入 Executor 会话、文本动作能否执行，以及自然求助若发生，是否能将修订计划送回同一会话。按原生终局或预算停止，观察计划更新、环境步、模型调用和实际 token。[运行清单](runs/v04-dev-300-20261208/run/manifest.json)

运行在第 12 步结束，原生奖励 −1。Planner 输出的七步计划被接受。Executor 正确关注样品 O（事件 #14），接线后观察到红灯灭（#26），下一步把样品放入绿盒（#28）。没有求助，实跑因此只覆盖初始计划和文本动作。共调用 Planner 1 次、Executor 12 次，接口报告 139,091 token，其中输入 137,971、输出 1,120。墙钟约 44 秒。[离线验收页](runs/v04-dev-300-20261208/stage-delegation.html) · [原始轨迹](runs/v04-dev-300-20261208/run/trial.json)

运行使用本地工作区修改，基线为 `f41f2b8`。未指定模型 seed。运行清单记录采样参数和依赖版本。下列产物仅在本地保存。[启动命令](runs/v04-dev-300-20261208/run.sh) · [本轮源码补丁](runs/v04-dev-300-20261208/source.patch)

后续按新版消息格式复跑导电题，并增加斜面摩擦题。一并查阅两条 ScienceWorld 记录和 ALFWorld 对应轨迹。[四题交互验收](../alfworld-stage-delegation/README.md#v04-四题交互验收)

调整重规划消息后，按原设置再跑一次导电题。该次耗尽 35 个环境步，奖励 0.19，未触发求助。[本次与双报纸的交互记录](../alfworld-stage-delegation/README.md#重规划-user-消息复验)

Planner 改为直接输出编号步骤后，两道 ScienceWorld 题各复跑一次。导电题触发五次求助，耗尽 35 步，奖励 0.1。斜面摩擦题在第 15 步成功。[编号步骤四题复验](../alfworld-stage-delegation/README.md#无标签编号步骤四题复验)

恢复双块输出后，两题各复跑一次。导电题耗尽 35 步，奖励 0.19。斜面摩擦题在第 15 步原生失败。两题共发出 8 次重规划，全部以 `stop` 结束。[恢复双块输出四题复验](../alfworld-stage-delegation/README.md#恢复双块输出四题复验)

加入 `KEEP` 后，导电题跑满 35 步，奖励 0.29。斜面题最后一次 Planner 回复包含 `KEEP`，但缺少 `<plan>` 开标签，运行器以 `missing_plan` 停止。[求助边界与 KEEP 四题复验](../alfworld-stage-delegation/README.md#求助边界与-keep-四题复验)
