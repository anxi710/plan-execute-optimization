# 阶段委派测试集对照

本目录运行 v0.5 单会话对照。只读结果可从[实验与轨迹](../../../experiments/README.md#对照与轨迹)进入。单题验收用 [Planner-Centered Recipe](../planner-centered/README.md)。以下命令从仓库根目录执行，先激活 [`planner-eval`](../../toolkit/README.md#conda) 环境。

## 离线核查与网页导出

[ALFWorld 数据检查](../../../data/alfworld/README.md#离线核查)和 [ScienceWorld 数据检查](../../../data/sciworld/README.md#离线核查)用 `run.py --check-data` 重置原生环境、核对任务与规划。ScienceWorld 需要本机 Java 回环连接。两者都不调用模型。

本地已有 `data/index.json` 和配套轨迹时，直接[启动研究网站](../../../README.md#怎么用)。网站通过 `/reviews/` 读取下列默认目录的数据，页面由网站统一渲染。

只剩原始运行目录时，可选下列对应的 `export_channel_review.py` 命令重建索引和轨迹副本。若还要生成独立 HTML，先安装前端依赖并执行同组的 `npm` 构建命令。重新导出会更新目标文件，要保留旧导出可将 `site_dir` 先改为空目录。

| 核对内容 | 默认位置（相对仓库根目录） |
| --- | --- |
| [求助渠道](#生成三组审阅网页) | `experiments/alfworld-stage-delegation/runs/executor-only-v05-20261209/site/` |
| [Planner 型号](#审阅-planner-型号对照) | `experiments/alfworld-stage-delegation/runs/qwen-planner-v05-rerun-20261209/site/` |
| [ALFWorld 判分规则](#mpo-首条消息对照) | `data/alfworld/comparison/` |
| [ScienceWorld 题型规则](#七组核查页与配对报告) | `data/sciworld/comparison/` |

以下四组命令只读取已完成的运行记录，导出到 `site_dir`。网页通过 HTTP 按题读取原始轨迹。单独迁移时需保留整个导出目录。

### 生成三组审阅网页

[求助渠道分析](/reviews/alfworld-channels/analysis.html)使用原生工具、文本求助和同期单独执行的无规划组。[逐题轨迹](/reviews/alfworld-channels/trajectories.html)可核对求助和实际交付的答复。早期导出中有 23 条轨迹缺少 `delivered_revisions` 定位字段。原始事件和评分保留，可查[32 次修订](../../../experiments/alfworld-stage-delegation/v05-three-arm-analysis.md#32-次已下发修订的逐次对读)或用下列命令重新导出。

```bash
base=experiments/alfworld-stage-delegation/runs
site_dir="$PWD/$base/executor-only-v05-20261209/site"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
python src/recipe/stage-delegation/export_channel_review.py \
  --channels-run "$base/replan-channels-v05-20261209" \
  --executor-run "$base/executor-only-v05-20261209" --output-dir "$site_dir"
```

### 审阅 Planner 型号对照

[型号分析](/reviews/alfworld-planners/analysis.html)比较重跑的 Qwen 文本、DeepSeek 文本与同批无规划。`--keep-review` 读入五条首次格式复评，`--keep-followup` 读入[三条第二次续跑](../../../experiments/alfworld-stage-delegation/README.md#重复闭标签协议与三题续跑)。总表计入最近获评的终局，可回查 402 条终局轨迹及相应的归档尝试。[续跑记录](/reviews/alfworld-planners/analysis.html#keep-review)

```bash
base=experiments/alfworld-stage-delegation/runs
site_dir="$PWD/$base/qwen-planner-v05-rerun-20261209/site"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
python src/recipe/stage-delegation/export_channel_review.py \
  --qwen-run "$base/qwen-planner-v05-rerun-20261209" --planner-run "$base/deepseek-planner-v05-20261209" \
  --keep-review "$base/deepseek-keep-reevaluation-v05-20261209" \
  --keep-followup "$base/deepseek-keep-duplicate-continuation-v05-20261209" --output-dir "$site_dir"
```

[对话页](/reviews/alfworld-planners/trajectories.html?task=34&arms=deepseek-text%2Cqwen-text&filter=revision)按勾选组并排显示，链接保留组别与筛选。[调用过 replan](/reviews/alfworld-planners/trajectories.html?filter=replan)保留任一显示组曾求助的题。[实际下发修订](/reviews/alfworld-planners/trajectories.html?task=31&filter=revision#deepseek-text-event-30)还要核对 Executor 后续输入中有新计划，会排除只收到 `KEEP` 的题。

### MPO 首条消息对照

[ALFWorld 六组分析](/reviews/alfworld-mpo/analysis.html#scoring-rules)复用上面的三组和 KEEP 复评，再加入 MPO 首条规划、仅判分规则、规则加 MPO。导出逐题检查初始消息、规划原文、动作菜单和求助权限。只复现原四组时省略 `--rules-run`，另选输出目录。[第 54 题轨迹](/reviews/alfworld-mpo/trajectories.html?task=54&arms=rules-only,rules-mpo) · [规则与范围](../../../experiments/alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照)

```bash
base=experiments/alfworld-stage-delegation/runs
site_dir="$PWD/data/alfworld/comparison"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
python src/recipe/stage-delegation/export_channel_review.py \
  --planner-run "$base/deepseek-planner-v05-20261209" --qwen-run "$base/qwen-planner-v05-rerun-20261209" \
  --keep-review "$base/deepseek-keep-reevaluation-v05-20261209" \
  --keep-followup "$base/deepseek-keep-duplicate-continuation-v05-20261209" \
  --mpo-run "$base/mpo-initial-v05-20261209" --rules-run "$base/rules-v05-20261209" --output-dir "$site_dir"
```

### 七组核查页与配对报告

[ScienceWorld 七组分析](/reviews/scienceworld/analysis.html#family-rules)逐条核对原生任务、评分、模型、共用操作提示、MPO 原文和冻结题型规则。只导出[六组](#两组操作提示与六组核查页)时省略 `--family-run`，原四组再省略 `--rules-run`。历史版本另选输出目录。

```bash
run_root=experiments/sciworld-stage-delegation/runs/four-arm-v05-20261209
site_dir="$PWD/data/sciworld/comparison"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
python src/recipe/stage-delegation/export_channel_review.py \
  --planner-run "$run_root/deepseek-control" --qwen-run "$run_root/qwen" --mpo-run "$run_root/mpo" \
  --rules-run "$run_root/operation-hints" --family-run "$run_root/family-rules" --output-dir "$site_dir"
```

七组数据齐全后可重新生成[配对报告](../../../experiments/sciworld-stage-delegation/family-rules-v1/results.md)。下例只写临时文件并比较内容。[同题轨迹](/reviews/scienceworld/trajectories.html) · [分歧题解读](../../../experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md)

```bash
report=$(mktemp)
python src/recipe/stage-delegation/family_rules_report.py --site "$site_dir" --output "$report"
diff -u experiments/sciworld-stage-delegation/family-rules-v1/results.md "$report"
```

## 运行前的共同设置

以下评测与恢复会调用模型。按[操作边界](../../../AGENTS.md#操作边界)核对预算和授权。脚本从仓库 `.env` 或进程环境读取 `TONGJI_API_BASE` 和 `TONGJI_API_KEY`。默认每条轨迹最多 30 个环境步、60 次 Executor 请求，Planner 无单独上限。并发 4，共享每分钟 100 次请求，暂时性 API 故障自动补跑一次。

新实验使用独立目录。续跑前看 `manifest.json`、`settings.json` 和实际进程，确认运行已停、范围和设置不变，再重复同一命令。终局保存在 `trials/`，恢复前的尝试在 `attempts/`。运行目录另存任务表、环境配置和源码。重现旧成绩需用对应批次的设置和快照。

## ALFWorld 测试集

使用[配对数据](../../../data/alfworld/README.md)中的 134 个 `valid_unseen` 游戏，逐题从同一游戏文件独立重置。数据目录需有 `alfworld_test_tasks.jsonl`、`gamefiles.jsonl`、`base_config.yaml`、逻辑文件和游戏。默认对照为 Qwen3.8-27B 文本规划与无规划，均用 DeepSeek-V4.1-Flash Executor。旧 [v0.4 全集结果](../../../experiments/alfworld-stage-delegation/README.md#完整测试集配对对照)另列。

```bash
run_dir=experiments/alfworld-stage-delegation/runs/execution-baseline-v05
python src/recipe/stage-delegation/run.py --data-dir data/alfworld \
  --gamefiles data/alfworld/gamefiles.jsonl --run-dir "$run_dir"
```

### 求助渠道复验

换新目录并加 `--compare-replan-channels`，比较原生 `request_help` 和动作菜单中的文本 `replan`，两组共用 [KEEP 解析规则](../../toolkit/README.md#统一提示词)。[实验协议](../../../experiments/alfworld-stage-delegation/README.md#v05-求助渠道复验)

默认双组和渠道复验均可离线运行 `python src/recipe/stage-delegation/report.py --run-dir "$run_dir"`。`comparison.json` 包括逐题成败、配对差、缺评范围和全部尝试成本。渠道报告另列求助时机和占位求助。

### 无规划复跑

`--executor-only` 只运行无规划组，`--replan-action-only` 只运行文本求助组。两者各用新目录。复现型号对照中的 DeepSeek 与无规划同批运行时，在默认命令中加 `--planner-model DeepSeek-V4.1-Flash`。[三组横向对照](../../../experiments/alfworld-stage-delegation/README.md#三组横向对照) · [型号对照](../../../experiments/alfworld-stage-delegation/README.md#最新三组结果)

### 同题规划与判分规则

- 在默认命令中加 `--mpo-plans data/alfworld/mpo_test_plans.jsonl`，只跑首条消息附逐题规划的 Executor。加上 `--compare-scoring-rules` 则跑两组相同判分说明，仅 `rules-mpo` 另收规划。运行清单保留规则和预定的 23 个题号。
- 若需从发布文件重建本地规划，在数据检查中用 `--mpo-data-dir /path/to/MPO/data/alfworld --export-mpo-plans` 替换 `--mpo-plans`，保留 `--check-data`。这会写入数据目录的 `mpo_test_plans.jsonl`。
- 对判分规则两组，`python src/recipe/stage-delegation/resume_scoring_rules.py --run-dir "$run_dir" --check` 离线核对中断前缀。原运行结束后，若已获准恢复，去掉 `--check` 可从未获回复的 Executor 请求继续。完成后换成 `--verify-scores` 可离线重放全部 268 条轨迹，核对动作、观察、菜单与原生评分。

## ScienceWorld 四组对照

[四组协议](../../../experiments/sciworld-stage-delegation/README.md#v05-四组测试集对照)沿用上述模型、采样和预算。先做[数据检查](../../../data/sciworld/README.md#离线核查)。如需重建规划文件，在检查命令中用 `--mpo-data-dir data/sciworld --export-mpo-plans` 替换 `--mpo-plans` 及其参数。下例从新目录启动，依次处理 DeepSeek 与无规划、Qwen、MPO 三个批次，每组各 211 个实例。

```bash
run_root=experiments/sciworld-stage-delegation/runs/scienceworld-v05
python src/recipe/stage-delegation/run_sciworld.py "$run_root"
```

四组共用源码快照。默认只用主凭据。历史运行的 `provider-key-order.json` 记录当时获准使用的环境变量名与顺序。仅当接口明确返回额度耗尽时按顺序切换，普通限流和超时沿用原重试流程。切换记录保留变量名、时间、模型和原因。

### 两组操作提示与六组核查页

在同一 `run_root` 下另跑两组共用操作提示的对照。`operation-hints/` 保留独立源码快照，沿用同一测试清单和配置。两组都有操作提示，只有一组另加 MPO。[同提示结果](/reviews/scienceworld/analysis.html#scoring-rules) · [导出四至七组](#七组核查页与配对报告)

```bash
python src/recipe/stage-delegation/run_sciworld.py "$run_root" --compare-scoring-rules
```

### 单独运行冻结的题型规则

依赖同一目录下已完成的 `operation-hints/`。运行器核对任务、模型、环境、预算、共用提示及源码。`--prepare-only` 仅在本地准备和核对 `family-rules/`，会保存配置与规则。去掉它会调用模型。该批使用已知类型查表，每类实际有 2–4 条规则。[冻结协议](../../../experiments/sciworld-stage-delegation/family-rules-v1/protocol.md)

```bash
book=experiments/sciworld-stage-delegation/family-rules-v1/rulebook.json
python src/recipe/stage-delegation/run_sciworld.py "$run_root" --family-rules "$book" --prepare-only
```

### 核对缺评与定向恢复

下列命令分别离线检查原四组、操作提示两组、题型规则组。在已有运行目录上使用时，先将 `run_root` 设为对应路径。

```bash
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --check
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --compare-scoring-rules --check
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --family-rules --check
```

只有原批次已结束且获准补跑时，才对相应命令去掉 `--check`。恢复从头重采样未获回复且可重试的题，保留归档尝试。并发最多 2，每分钟 60 次请求。Planner 重试逐次记录，Executor 每次 HTTP 请求计入 60 次上限。截断或格式缺评保留原判。

## 训练集后缀校准

[八条后缀](../../../experiments/alfworld-stage-delegation/v05-train-suffix-calibration.md)从相同初态或求助点继续，替换指定 Planner 回复，再让固定 Executor 独立采样。该过程不更新参数。[数据和成本](../../../experiments/alfworld-stage-delegation/README.md#训练集八条后缀校准)

准备时需要官方训练游戏压缩包，以及 `experiments/alfworld-stage-delegation/runs/data/alfworld-test/` 中的 `base_config.yaml` 和 `logic/`。下例第一条 Python 命令只准备数据，第二条调用模型，第三条从 `api/` 请求和 `trials/` 轨迹生成离线报告。

```bash
run_dir=experiments/alfworld-stage-delegation/runs/train-suffix-reproduction
python src/recipe/stage-delegation/calibrate.py --run-dir "$run_dir" --prepare-from /path/to/json_2.1.2_tw-pddl.zip
python src/recipe/stage-delegation/calibrate.py --run-dir "$run_dir"
python src/recipe/stage-delegation/suffix_report.py --run-dir "$run_dir" --output "$run_dir/comparison.md"
```
