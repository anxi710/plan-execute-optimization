# 同任务战略采样 Recipe

在同一 ALFWorld 初态比较独立采样与提示探索其他路线，再由固定 Executor 检查执行分岔。[首轮实验](../../../experiments/strategy-sampling/README.md#首轮实验协议)的 Executor 使用一条示例，当前实现不加载示例。新实验使用新目录，复现首轮用[当次源码与实际设置](../../../experiments/strategy-sampling/README.md#运行与产物)。

`sample.py` 沿用首轮专用提示，要求 Planner 返回 `<route>` 和 `<plan>`。B 组用前序 `<route>` 构造下一次请求。改用[统一模板](../../toolkit/README.md#统一提示词)时，需另定路线摘要来源。

## 运行

从仓库根目录使用 [`planner-eval` 或项目容器](../../toolkit/README.md#环境与数据)。`sample.py` 和 `execute.py` 会调用模型，先确认授权与预算。`analyze.py` 只处理本地记录。

### 配置与输入

在 [`config.yaml`](config.yaml) 或用 `--config` 指定的配置中设置新 `run_dir` 和 ALFWorld `data_dir`，命令行同名参数优先。运行和数据路径相对于工作目录，指令路径相对于 `src/`。`toolkit` 覆盖[基础库默认值](../../toolkit/config.yaml)，例如 `toolkit.environments.alfworld.max_steps` 同时影响采样提示和执行上限。

| 阶段 | 运行目录中的输入 | 输出 |
| --- | --- | --- |
| `sample.py` | `tasks.jsonl` 中的任务 | `plans/`、`planner_settings.json` |
| `analyze.py blind` | 每题 A、B 全部候选 | `blinded/`、`blind_index.jsonl` |
| `analyze.py queue` | `labels/*.json`、`controls.jsonl` 和盲审索引 | `coverage.json`、`execution_queue.jsonl` |
| `execute.py` | 执行队列、`gamefiles.jsonl` 和环境数据 | `executions/` |
| `analyze.py report` | 执行设置、队列和采样轨迹 | `execution_summary.json` |

`planner.api_base`、`planner.api_key` 配置采样连接，`toolkit.executor` 配置执行连接。`api_key` 为空时使用 `OPENAI_API_KEY`。真实密钥只放在进程环境或未跟踪的本地配置中。请求字段见[模型推理设置](../../toolkit/README.md#模型推理设置与输出)。续跑严格核对设置，旧字段与指令路径不会自动迁移。

### 采样与盲审

`--samples` 可限制本次每组的采样数。生成盲审材料前须补齐配置指定的所有候选。

```bash
python src/recipe/strategy-sampling/sample.py
python src/recipe/strategy-sampling/analyze.py blind
```

只按 `blinded/` 中的计划标注路线。每个 `labels/*.json` 存一个数组，每份有效计划对应一条含 `blind_id` 和 `route` 的记录。无明确路线标为 `uncertain`。缺少、重复或多余的编号都会阻止生成队列。

### 执行与汇总

```bash
python src/recipe/strategy-sampling/analyze.py queue
python src/recipe/strategy-sampling/execute.py
python src/recipe/strategy-sampling/analyze.py report
```

盲审和汇总使用各运行记录中的实际采样次数。[离线集成检查](../../toolkit/README.md#使用与检查)使用模拟模型和环境。
