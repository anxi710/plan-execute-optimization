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
