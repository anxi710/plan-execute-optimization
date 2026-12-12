# Planner-Centered Recipe

这个入口用 v0.5 单会话协议核查一条开发任务。批量评测和已完成的对照见[测试集 Recipe](../stage-delegation/README.md)。历史六配置已停用，复现范围见[原实验记录](../../../experiments/planner-centered-v2/README.md)。只看既有轨迹可直接[离线导出](#轨迹与报告)。

## 串行阶段委派入口

从仓库根目录使用 [`planner-eval` 环境](../../toolkit/README.md#alfworld-与-scienceworld)。以下命令会调用模型，先确认[授权和预算](../../../AGENTS.md#操作边界)。程序从进程环境或仓库 `.env` 读取 `TONGJI_API_BASE` 和 `TONGJI_API_KEY`，通过 `/models` 核对所选模型。默认用 Qwen3.8-27B 规划、DeepSeek-V4.1-Flash 执行。

```bash
conda run --no-capture-output -n planner-eval \
  python src/recipe/planner-centered/stage_delegation.py \
  --run-dir experiments/sciworld-stage-delegation/runs/dev-01 \
  --executor-limit 35
```

默认运行 ScienceWorld 开发集导电性任务 variation 300。切换到 ALFWorld 时指定 `--benchmark alfworld`、开发集目录 `--data-dir` 和开发集映射 `--gamefiles`。`--task-id` 默认取 `4`。输出目录须为新目录。`trial.json` 保存实际请求、模型回复、动作、计划更新和原生结果。`manifest.json` 保存运行设置。可用 [`config.yaml`](config.yaml) 覆盖 Toolkit 的 `context_window` 配置。[角色提示词](../../toolkit/README.md#统一提示词) · [v0.4 定稿与实机证据](../../../experiments/alfworld-stage-delegation/README.md#v04-定稿协议)

运行器限制环境步数和 Executor 调用次数。Planner 默认无独立调用上限，显式指定 `--planner-limit` 可以单独设限。Executor 调用上限为环境步数上限的两倍，加上显式设置的 Planner 上限。所有模型调用计入成本，求助和未派发的动作不计环境步数。

Executor 用 `Action: replan` 求助，收到 `KEEP` 或修订后在同一会话继续。任务按环境原生反馈判定。

## 轨迹与报告

轨迹用 `event_id` 定位事件，用 `observation_id` 引用环境观察。协议或运行错误时，`outcome` 的成功与奖励字段为 `null`。有效的原生零分单独保留。

先按[网站说明](../../../README.md#启动研究网站)安装前端依赖。导出器调用 `npm run build:alfworld`，将页面与轨迹写进一个可离线打开的 HTML，不调用模型。它接受 v0.3 和当前 v0.5 的成对 `trial.json`、`manifest.json`。v0.4 请使用对应版本的导出器或已保存的页面。

下例读取五条 v0.3 开发记录。核对新任务时，只保留对应的 `--run-dir`。省略 `--output` 会写入第一个运行目录的 `stage-delegation.html`，可能覆盖现有导出。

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

[离线测试与真实后端开关](../../toolkit/README.md#使用与检查)列出 Toolkit 和本方案的检查命令。阶段委派单元测试使用模拟响应。
