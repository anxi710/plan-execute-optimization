# 同任务战略采样 Recipe

在同一 ALFWorld 初态比较独立采样与提示探索其他路线，再由固定 Executor 检查执行分岔。[首轮实验](../../../experiments/strategy-sampling/README.md)已结束。首轮 Executor 使用一条示例，当前实现不再加载示例。新实验须换目录，复现首轮用[原运行记录和对应源码](../../../experiments/strategy-sampling/README.md#运行与产物)。

首轮 A/B 的 Planner 回复包括 `<route>` 和 `<plan>`，B 组用前序 `<route>` 构造下一次请求。`sample.py` 保留此次对照的提示和解析供历史复现。重新使用这套专用提示须取得明确授权。统一 Planner 模板的输出约定为 `<plan>`，采用它做同类采样时需要先确定路线摘要的来源。[统一提示词](../../toolkit/README.md#统一提示词)

## 首轮实验协议

首轮从 ALFWorld `dev` 的六种任务类型按目标分层抽取八个任务，随机种子 417。任务 ID 为 3、6、12、14、68、72、103、104。另选 2、17、18、77 检查四组预先写好的替代路线。全部 12 项都以完整初始观察核对了唯一的 `gamefile` 映射。两组条件收到同一初态和任务。

| 条件 | 生成方式 |
| --- | --- |
| A | 每任务独立请求 8 份高层计划。 |
| B | 每任务最多 8 份，后续调用请求考虑实质不同的可行路线。B 只看到自身先前生成的路线简介，每份截取前 30 个词。首个请求与 A 使用同一提示，两次调用独立。 |

两组均用 `deepseek-flash` 非思考模式，温度 0.8，最多 320 个输出 token，不启用自动重试。生成后打乱文本，按会改变信息获取、路线或子目标先后的关键决策归组。标注材料隐藏条件、生成顺序和执行结果。每任务报告从前 2、4、8 份中观察到的路线数。成本匹配使用每任务两组总 token 数的较小值，分别取其预算内的最长生成前缀，包含输入历史和输出。单独保留无明确路线的标记。

从 A 的常见路线和 B 在共同预算内新增的路线各取首个代表。若无 B 新路线，优先比较其他已出现的路线。当前缀内两组只有同类路线时，取 B 首个有效计划比较执行表现。每任务至多执行两份生成计划，另执行预先写好的八份参照计划。每份在同一 `gamefile` 独立重置三次。Executor 固定为 `deepseek-flash` 非思考模式，温度 0.6，最多 30 步，每步最多 256 个输出 token。使用一条 ALFWorld 示例，并在同一位置注入计划。服务端 seed 未指定。首轮规模上限为 192 份生成计划和 96 条完整轨迹。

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
