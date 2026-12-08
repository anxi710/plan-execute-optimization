# Planner-Centered Recipe

此 Recipe 运行已定稿的串行阶段委派，将模型、任务和预算传给 Toolkit。历史六配置的运行与复现说明见[实验记录](../../../experiments/planner-centered-v2/README.md)。[当前研究状态](../../../RESEARCH.md#当前判断)

## 串行阶段委派入口

使用 [Toolkit 的环境配置](../../toolkit/README.md#alfworld-与-scienceworld) 创建持久 Conda 环境 `planner-eval`。从仓库根目录启动一条开发任务。此入口读取进程环境或仓库 `.env` 中的 `TONGJI_API_BASE` 和 `TONGJI_API_KEY`，先用 `/models` 核对两种模型。

```bash
conda run --no-capture-output -n planner-eval \
  python src/recipe/planner-centered/stage_delegation.py \
  --run-dir experiments/sciworld-stage-delegation/runs/dev-01 \
  --executor-limit 35
```

默认运行 ScienceWorld 开发集导电性任务 variation 300。ALFWorld 使用 `--benchmark alfworld`，并提供 `--data-dir`、`--gamefiles` 和 `--task-id`。输出目录须为新目录。`trial.json` 保存实际请求、模型回复、动作、计划更新和原生结果。`manifest.json` 保存运行设置。可用 [`config.yaml`](config.yaml) 覆盖 Toolkit 的 `context_window` 配置。[角色提示词](../../toolkit/README.md#统一提示词) · [v0.4 定稿与实机证据](../../../experiments/alfworld-stage-delegation/README.md#v04-定稿协议)

运行器限制环境步数和 Executor 调用次数。Planner 默认无独立调用上限，显式指定 `--planner-limit` 可以单独设限。Executor 调用上限为环境步数上限的两倍，加上显式设置的 Planner 上限。所有模型调用计入成本，求助和未派发的动作不计环境步数。

v0.4 中，Planner 从 user 消息的 `<task>` 和 `<observation>` 生成整题计划。求助后，Planner 根据题面、求助、按原编号排序的证据和上一次计划决定保留或修订。两种 Planner 调用均先输出 `<think>`，再输出 `<plan>`。初始规划在 `<plan>` 中写编号步骤，重规划可写 `KEEP` 或修订后的完整剩余计划。运行器通过工具结果交回生效计划，Executor 在同一会话选择具体动作。任务由环境原生反馈判定终局。[消息格式](../../toolkit/README.md#统一提示词)

## 轨迹与报告

轨迹用 `event_id` 定位事件，用 `observation_id` 引用环境观察。协议或运行错误时，`outcome` 的成功与奖励字段为 `null`。有效的原生零分单独保留。

串行阶段委派验收页读取真实运行的 `trial.json` 和 `manifest.json`。从仓库根目录运行下列命令，生成复跑验收页。页面可以离线打开，导出过程没有模型调用。省略 `--output` 时，页面写到第一个 `--run-dir` 下的 `stage-delegation.html`。

```bash
run_dir=experiments/planner-centered-v2/runs/stage-delegation-adaptive-20261208
PYTHONPATH=src conda run --no-capture-output -n planner-eval \
  python src/recipe/planner-centered/export_stage_delegation.py \
  --run-dir "$run_dir/alfworld-98" \
  --run-dir "$run_dir/alfworld-4" \
  --run-dir "$run_dir/sciworld-300" \
  --run-dir "$run_dir/sciworld-300-retry-01" \
  --run-dir "$run_dir/sciworld-300-full-plan" \
  --output "$run_dir/stage-delegation-review.html"
```

## 最小检查

使用安装了主 requirements 的 Python 环境：

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m unittest discover \
  -s src/toolkit/tests -q
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m unittest discover \
  -s src/recipe/planner-centered/tests -q
```

真实后端检查按环境变量显式启用，范围见[工具集检查说明](../../toolkit/README.md#使用与检查)。阶段委派单元测试使用模拟响应，导出检查只读取已有轨迹。
