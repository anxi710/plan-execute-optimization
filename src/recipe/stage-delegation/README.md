# 阶段委派测试集对照

用同一批 134 道 ALFWorld `test`（`valid_unseen`）任务，比较阶段委派与无 Planner 执行。每题两组各从同一游戏文件独立重置，使用同一 DeepSeek-V4.1-Flash Executor、环境动作候选、采样参数和执行预算。无 Planner 组省略计划和求助。当前带 Planner 组用 v0.5 协议，Planner 为 Qwen3.8-27B。[v0.4 历史完整测试](../../../experiments/alfworld-stage-delegation/README.md#完整测试集配对对照)

使用 `planner-eval` 环境，从仓库根目录运行。数据目录须包含 `alfworld_test_tasks.jsonl`、`base_config.yaml`、逻辑文件和完整测试游戏。`gamefiles.jsonl` 须与任务表逐项对应。以 `--check-data` 代替 `--run-dir` 可离线验证全部 134 条初态。

```bash
data_dir=experiments/alfworld-stage-delegation/runs/data/alfworld-test
run_dir=experiments/alfworld-stage-delegation/runs/execution-baseline-v05
conda run --no-capture-output -n planner-eval \
  python src/recipe/stage-delegation/run.py \
  --data-dir "$data_dir" --gamefiles "$data_dir/gamefiles.jsonl" \
  --run-dir "$run_dir"
```

程序通过项目 `.env` 或进程环境读取同济接口设置。默认每条轨迹最多 30 个环境步和 60 次 Executor 请求。Planner 无独立上限。默认并发 4，两组共享每分钟 100 次请求。只对暂时性 API 故障补跑一次。重复相同命令可续跑，已完成的轨迹保留原结果。

`manifest.json` 记录运行状态和两组进度，`settings.json` 保存固定配置。最终轨迹按条件保存在 `trials/`，恢复前的尝试保存在 `attempts/`。运行目录同时保留任务表、环境配置和实际运行源码。用下列命令生成离线比较：

```bash
python src/recipe/stage-delegation/report.py --run-dir "$run_dir"
```

`comparison.json` 保存逐题结果、配对成功率差、缺评范围，以及包含恢复尝试的动作和 token 成本。

## 求助渠道复验

使用 `--compare-replan-channels` 比较原生 `request_help` 与 `<available_actions>` 中的 `replan`。两组使用同一套 KEEP 解析规则，从同一批 134 个测试游戏分别独立重置。用新的运行目录保存结果。[当前 KEEP 格式](../../toolkit/README.md#统一提示词)

```bash
data_dir=experiments/alfworld-stage-delegation/runs/data/alfworld-test
run_dir=experiments/alfworld-stage-delegation/runs/replan-channels-v05-20261209
conda run --no-capture-output -n planner-eval \
  python src/recipe/stage-delegation/run.py \
  --data-dir "$data_dir" --gamefiles "$data_dir/gamefiles.jsonl" \
  --run-dir "$run_dir" --compare-replan-channels
```

完成后用同一 `report.py --run-dir "$run_dir"` 入口比较求助时机、明确占位求助、缺评、成功率和成本。[实验协议](../../../experiments/alfworld-stage-delegation/README.md#v05-求助渠道复验)

## 无规划复跑

用 `--executor-only` 单独运行 134 个测试游戏。该入口只加载 Executor 模型。保存到新的 `--run-dir`，以便与此前两种求助渠道逐题比较。[三组横向对照](../../../experiments/alfworld-stage-delegation/README.md#三组横向对照)

## 生成三组审阅网页

在两次运行均结束后，从仓库根目录构建页面并导出真实数据。导出会核对各组的任务、初态、模型和预算，并将每条原始轨迹按需供页面读取。

导出后启动[研究网站](../../../README.md#怎么用)，再从网站打开下列实验入口。下文各组页面也由研究网站提供。

```bash
channels_run=experiments/alfworld-stage-delegation/runs/replan-channels-v05-20261209
executor_run=experiments/alfworld-stage-delegation/runs/executor-only-v05-20261209
site_dir="$PWD/$executor_run/site"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
conda run --no-capture-output -n planner-eval \
  python src/recipe/stage-delegation/export_channel_review.py \
  --channels-run "$channels_run" --executor-run "$executor_run" --output-dir "$site_dir"
```

打开[三组分析](/reviews/alfworld-channels/analysis.html)或[对话轨迹](/reviews/alfworld-channels/trajectories.html)。代码与数据可以随整个 `site/` 目录保留。页面用 HTTP 读取按题存放的轨迹。

## 审阅 Planner 型号对照

用 `--replan-action-only` 单独复跑文本重规划组。随后用 `--qwen-run` 和 `--planner-run` 导出三组。前者提供 Qwen 文本重规划，后者同时提供 DeepSeek 文本重规划和最新无规划。终局成绩使用 API 定向补跑后的版本，补跑前的尝试可在对应轨迹里选择。

```bash
qwen_run=experiments/alfworld-stage-delegation/runs/qwen-planner-v05-rerun-20261209
planner_run=experiments/alfworld-stage-delegation/runs/deepseek-planner-v05-20261209
keep_run=experiments/alfworld-stage-delegation/runs/deepseek-keep-reevaluation-v05-20261209
keep_followup=experiments/alfworld-stage-delegation/runs/deepseek-keep-duplicate-continuation-v05-20261209
site_dir="$PWD/$qwen_run/site"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
conda run --no-capture-output -n planner-eval \
  python src/recipe/stage-delegation/export_channel_review.py \
  --qwen-run "$qwen_run" --planner-run "$planner_run" --keep-review "$keep_run" \
  --keep-followup "$keep_followup" --output-dir "$site_dir"
```

打开[型号分析](/reviews/alfworld-planners/analysis.html)或[三组对话轨迹](/reviews/alfworld-planners/trajectories.html)。导出共 402 个逐题终局结果及相应的归档尝试，保留原始 JSON。`--keep-review` 载入五条首次格式复评，`--keep-followup` 载入三条从第二次格式卡点续跑的复评。总表采用各题最近一次获评的续跑终局，配对统计随之更新。对话页可切回原始尝试。[续跑记录](/reviews/alfworld-planners/analysis.html#keep-review)

在对话页的「对照组」勾选要阅读的组。选中的组直接并排显示。分享链接会保留所选的组和轨迹筛选。[对照 DeepSeek 和 Qwen](/reviews/alfworld-planners/trajectories.html?task=34&arms=deepseek-text%2Cqwen-text&filter=revision)

在对话页将「轨迹筛选」设为「调用过 replan」。筛选使用计分轨迹中已记录的求助，只要当前显示的一组发生过求助，就会保留该题。任务菜单和上下题按钮使用同一组筛选结果。[打开筛选后的对话页](/reviews/alfworld-planners/trajectories.html?filter=replan)

选择「实际下发修订」时，网站核对 Executor 随后的实际输入是否含有新的计划。只有 KEEP 的任务会被过滤掉。点击各组轨迹顶部的「修订 E…」查看下发的新计划，点击计划内的链接查看 Executor 收到它后给出的回复。[打开实际下发修订](/reviews/alfworld-planners/trajectories.html?task=31&filter=revision#deepseek-text-event-30)

## MPO 首条消息对照

第四组在无规划 Executor 的首条 User 消息中加入已发布的 MPO 测试规划。后续各轮沿用该会话。直接使用仓库内的[配对测试数据](../../../data/alfworld/README.md)，每题以原三组的游戏编号和相对路径配对。以下命令从仓库根目录运行，Python 使用 `planner-eval` 环境。

```bash
data_dir=data/alfworld
base=experiments/alfworld-stage-delegation/runs
python src/recipe/stage-delegation/run.py --data-dir "$data_dir" --gamefiles "$data_dir/gamefiles.jsonl" \
  --mpo-plans "$data_dir/mpo_test_plans.jsonl" --check-data
```

要重新评测，将 `--check-data` 换成 `--run-dir 新的运行目录`。如需从上游发布文件重新生成本地规划，在离线检查命令中将 `--mpo-plans "$data_dir/mpo_test_plans.jsonl"` 替换为 `--mpo-data-dir /path/to/MPO/data/alfworld --export-mpo-plans`。这会核对游戏、公开题面和原始编号，并写入本地 `mpo_test_plans.jsonl`。

补测两组判分规则对照时，给同一条评测命令增加 `--compare-scoring-rules`，使用新的运行目录。它在全部 134 道题都注入同一份规则，仅在 `rules-mpo` 组附上规划。运行清单保存规则原文及事前指定的 23 个题号。

若最后一次 Executor 请求因限流、超时或连接故障没有返回回复，用 `python src/recipe/stage-delegation/resume_scoring_rules.py --run-dir 运行目录 --check` 离线核对中断前的轨迹。原评测结束后，去掉 `--check` 可从同一请求继续。已经获得原生分数的轨迹沿用原结果。恢复清单、原始中断请求和新增调用均保存在运行目录。完成后使用同一脚本的 `--verify-scores` 可离线重放全部 268 条轨迹，逐步核对动作、观察、候选菜单和最终原生评分。

下列命令将三组首条消息对照加入原三组。原任务的 KEEP 复评仍参与计分。导出时逐条核对首条消息、同题规划原文、动作菜单和求助权限，并复制原始轨迹。单独复现历史四组时可省略 `--rules-run`。

```bash
site_dir="$PWD/data/alfworld/comparison"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
python src/recipe/stage-delegation/export_channel_review.py \
  --planner-run "$base/deepseek-planner-v05-20261209" --qwen-run "$base/qwen-planner-v05-rerun-20261209" \
  --keep-review "$base/deepseek-keep-reevaluation-v05-20261209" \
  --keep-followup "$base/deepseek-keep-duplicate-continuation-v05-20261209" \
  --mpo-run "$base/mpo-initial-v05-20261209" --rules-run "$base/rules-v05-20261209" --output-dir "$site_dir"
```

[六组分析](/reviews/alfworld-mpo/analysis.html#scoring-rules) · [两组判分规则对照的同题轨迹](/reviews/alfworld-mpo/trajectories.html?task=54&arms=rules-only,rules-mpo) · [实验协议与结果](../../../experiments/alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照)

## ScienceWorld 四组对照

使用与 ALFWorld 相同的 v0.5、模型、采样、请求频率和逐条预算。ScienceWorld 按 MPO 的测试清单选择 211 个 variation，每题四组独立重置。同一时刻只运行一个批次，DeepSeek Planner 与无规划同批，随后运行 Qwen 和 MPO。[实验协议](../../../experiments/sciworld-stage-delegation/README.md#v05-四组测试集对照) · [数据来源](../../../data/sciworld/README.md)

从仓库根目录、在 `planner-eval` 环境执行。第一条命令用本地发布文件生成配对规划，只启动模拟器。第二条命令运行模型，原样重复可以续跑，已完成题目和归档尝试均会保留。

```bash
run_root=experiments/sciworld-stage-delegation/runs/four-arm-v05-20261209
python src/recipe/stage-delegation/run.py --benchmark sciworld --data-dir data/sciworld \
  --mpo-data-dir data/sciworld --export-mpo-plans --check-data
python src/recipe/stage-delegation/run_sciworld.py "$run_root"
```

四组共用同一份模型和协议源码快照。本轮运行目录的 `provider-key-order.json` 保存研究者授权的环境变量名和顺序。学校接口明确报告套餐额度耗尽时，依次使用主凭据、LX、XH 和 CSX。切换记录只保存变量名、时间、模型和服务端原因。普通 HTTP 429 或超时沿用原重试流程。调用地址、模型采样和每条请求预算沿用原设置。

第一条命令离线统计缺评的错误、调用角色和阶段。四组结束且接口负载下降后，运行第二条命令。它只补跑最后一次请求未收到回复且出现暂时性接口错误的题。每个 variation 重新取样，补跑最多两条并发、每分钟 60 次请求。Planner 的同一请求可以退避重试，逐次记录。每次 Executor HTTP 请求都占用该次轨迹的 60 次调用预算。模型已回复但因截断或格式无法执行的题保留原判。

```bash
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --check
python src/recipe/stage-delegation/recover_sciworld.py "$run_root"
```

### 两组操作提示与六组核查页

另跑两组相同操作提示的对照时，使用同一测试清单、原配置和独立源码快照。以下命令只写入 `operation-hints/` 批次以及矩阵共用的额度记录。第一条运行模型，第二条离线核查缺评，第三条只处理该批未收到模型回复的可重试请求。

```bash
python src/recipe/stage-delegation/run_sciworld.py "$run_root" --compare-scoring-rules
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --compare-scoring-rules --check
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --compare-scoring-rules
```

从同一目录构建六组核查页。导出逐条校验原生任务、评分、调用模型、相同提示和 MPO 原文。分析页可跳到缺评请求和补跑前的原始轨迹。只导出原四组时，省略 `--rules-run` 参数。

```bash
site_dir="$PWD/data/sciworld/comparison"
npm --prefix web run build:channel-review -- --outDir "$site_dir"
python src/recipe/stage-delegation/export_channel_review.py --planner-run "$run_root/deepseek-control" \
  --qwen-run "$run_root/qwen" --mpo-run "$run_root/mpo" --rules-run "$run_root/operation-hints" --output-dir "$site_dir"
```

题型规则组完成后，在上述导出命令中另传 `--family-run "$run_root/family-rules"`，即可加入第七组。导出器逐条核对冻结规则、首轮输入及环境配置。随后根据同一份核查数据生成报告。

```bash
python src/recipe/stage-delegation/family_rules_report.py --site "$site_dir" \
  --output experiments/sciworld-stage-delegation/family-rules-v1/results.md
```

[ScienceWorld 对照分析](/reviews/scienceworld/analysis.html) · [相同操作提示下的 MPO 对照](/reviews/scienceworld/analysis.html#scoring-rules) · [同题对话轨迹](/reviews/scienceworld/trajectories.html)

### 单独运行冻结的题型规则

每个原生类型只查一次规则表。新批次复用已有的通用提示和 Executor，把一至四条固定规则放在原 MPO 规划位置。用与旧实验相同的 `planner-eval` Conda 环境，在仓库根目录执行。准备命令只核对数据和配置。正式命令会调用学校接口，并从已有终局继续。[归纳与评分协议](../../../experiments/sciworld-stage-delegation/family-rules-v1/protocol.md)

```bash
run_root=experiments/sciworld-stage-delegation/runs/four-arm-v05-20261209
book=experiments/sciworld-stage-delegation/family-rules-v1/rulebook.json
python src/recipe/stage-delegation/run_sciworld.py "$run_root" --family-rules "$book" --prepare-only
python src/recipe/stage-delegation/run_sciworld.py "$run_root" --family-rules "$book"
python src/recipe/stage-delegation/recover_sciworld.py "$run_root" --family-rules --check
```

七组结束后，使用上一节的 `export_channel_review.py` 命令，额外传入 `--family-run "$run_root/family-rules"`。主报告可用 `python src/recipe/stage-delegation/family_rules_report.py --site "$site_dir" --output experiments/sciworld-stage-delegation/family-rules-v1/results.md` 重新生成。[三组同题报告](../../../experiments/sciworld-stage-delegation/family-rules-v1/results.md) · [实际规划与原生动作的逐题解读](../../../experiments/sciworld-stage-delegation/family-rules-v1/residual-cases.md)

若核查定位到可重试且未收到模型回复的请求，去掉 `--check` 启动该批次的定向恢复，然后再次核查。计分轨迹、归档尝试和实际使用的规则保存在 `$run_root/family-rules/`。

## 训练集后缀校准

`calibrate.py` 从官方发布的 `json_2.1.2_tw-pddl.zip` 选取训练游戏，使用同目录完整测试入口所用的协议、模型和预算设置。数据准备读取已保存的 ALFWorld 基础配置和逻辑文件。选择新的运行目录，用 `planner-eval` 环境在仓库根目录执行。第二条命令调用模型，第三条只读取本地结果。

```bash
run_dir=experiments/alfworld-stage-delegation/runs/train-suffix-reproduction
python src/recipe/stage-delegation/calibrate.py --run-dir "$run_dir" --prepare-from /path/to/json_2.1.2_tw-pddl.zip
python src/recipe/stage-delegation/calibrate.py --run-dir "$run_dir"
python src/recipe/stage-delegation/suffix_report.py --run-dir "$run_dir" --output "$run_dir/comparison.md"
```

运行器在原协议内重放已保存的模型回复与环境动作，逐项核对决策前的消息、动作菜单和观察。它只替换指定的 Planner 回复，此后的模型调用由同一接口重新采样。`api/` 按真实请求保存输入、回复和用量，`trials/` 保存包含公共前缀的完整轨迹。[本轮结果](../../../experiments/alfworld-stage-delegation/v05-train-suffix-calibration.md) · [数据和成本口径](../../../experiments/alfworld-stage-delegation/README.md#训练集八条后缀校准)
