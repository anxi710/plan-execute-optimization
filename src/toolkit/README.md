# Planner Experiment Toolkit

本库提供模型、环境、提示词、规划、执行和轨迹组件。可运行方案在 `src/recipe/`，结果与证据在 [`experiments/`](../../experiments/README.md)。[环境准备](#环境与数据) · [离线测试](#使用与检查) · [组件索引](#当前实现)

## 基础库与 Recipe

依赖从 Recipe 指向 Toolkit，分工参考 [veRL recipe](https://github.com/verl-project/verl-recipe)。优先复用现有组件。探索时可直接使用原环境，按需扩展或替换提示词、解析逻辑和其他组件。保留原基线并记录差异。[正式比较](../../experiments/README.md#保存方式)前固定模型、提示词、任务、对照、预算、重复次数与分析方式。

| 需要做什么 | 入口与适用范围 |
| --- | --- |
| 核对一个开发任务 | [单题运行与导出](../recipe/planner-centered/README.md)。保留实际消息和原生结果。 |
| 比较求助、规则或规划 | [测试集对照](../recipe/stage-delegation/README.md)。先看[离线核查与网页导出](../recipe/stage-delegation/README.md#离线核查与网页导出)。 |
| 同一初态采样不同路线 | [战略采样](../recipe/strategy-sampling/README.md)。按已生成的路线设置后续请求，固定 Executor 检查实际行为。 |

[v0.5 执行协议](frameworks/stage_delegation.py)复用 `RolloutSession`、`EventLog` 和 `ContextWindow`。Planner 先给整题计划，Executor 用文本 `Action: <command>` 执行。默认通过 `Action: replan` 求助，生效的计划回到同一会话。求助渠道对照也支持原生 `request_help` 工具。运行器在求助期间保留环境和预算。[求助渠道复验](../recipe/stage-delegation/README.md#求助渠道复验)

## 统一提示词

普通 rollout、固定计划生成和阶段委派共用 `prompts/<benchmark>.py` 的角色提示词。阶段委派的初始规划和重规划均先输出 `<think>`，再用 `<plan>` 输出编号步骤。Executor 初始执行和求助后续跑共用同一提示词。调用方可以用 `environments.<benchmark>.instruction_path` 指定 UTF-8 Executor 指令文件。[固定计划执行示例](../recipe/strategy-sampling/README.md#运行)

阶段委派的 Planner system 消息给出角色职责和输出格式。初始规划的 user 消息用 `<task>` 给出题面，用 `<observation>` 给出初始场景。重规划用 `<task>`、`<help_request>` 和 `<evidence>` 给出题面、求助和执行证据，并用 `<previous_plan>` 附上最近一次下发的计划。证据里的动作和观察按发生顺序排列，沿用轨迹中的观察编号。上次计划可能仍含已完成的动作，Planner 根据证据判断进度。[实机请求与前缀回放](../../experiments/alfworld-stage-delegation/README.md#重规划-user-消息复验)

阶段委派的首条 Executor 用户消息用 `<task>` 给出题面、用 `<plan>` 交付初始计划，用 `<available_actions>` 列出动作候选。有初始场景时，用独立的 `<observation>` 块呈现。动作反馈使用 `<observation>` 和 `<available_actions>`，分别给出观察原文和每行一条的动作候选。

在 `run_stage_delegation` 中传入 `planner=None` 时，可用 `scoring_rules` 和 `initial_plan` 分别在首条用户消息中加入判分说明和离线规划。系统提示、动作候选与工具权限沿用直接执行条件。[ALFWorld 的 MPO 和判分规则对照](../recipe/stage-delegation/README.md#mpo-首条消息对照)

Executor 自行选择具体动作和搜索位置。局部尝试后，若证据表明需要改变高层计划，可以从动作候选中选择 `replan`，并在 `Thought:` 写明尝试、结果和受阻的计划部分。运行器拦截该动作，附上可见观察，将更新后的计划与动作候选一起送回 Executor。工具条件用 `request_help` 提交结构化求助。运行器将摘录匹配到可见观察，找不到匹配时附上当前上下文中的动作和观察。两种求助都不消耗环境步。

若原计划可行、问题可通过局部探索解决，或阻塞证据不足，Planner 返回 `<plan>KEEP</plan>`。重规划解析也接受这段原文后恰好多出一个 `</plan>`，两段之间可以有空白。证据支持改变高层路线时，Planner 返回修订后的完整剩余计划。Executor 在同一会话继续。轨迹保存求助渠道、结构化事件、预算和实际发送的 `model_call.messages`。

环境适配器在每次重置和动作后更新候选，供 Executor 选择。普通 rollout 用 `Available actions` 显示候选。Planner 读取公开观察与执行证据，不直接接收动态菜单。

| 后端 | 候选来源 |
| --- | --- |
| ALFWorld | 原生 reset/step 的 `info["admissible_commands"]`。 |
| ScienceWorld | 原生 reset/step 的 `info["valid"]`。 |
| WebShop | 当前页面的 `get_available_actions()`。搜索词由 Executor 给出。 |

ALFWorld 的候选已填入对象名称。[TextWorld 1.7.0](https://github.com/microsoft/TextWorld/blob/1.7.0/textworld/envs/wrappers/tw_inform7.py#L267-L272) 根据[内部状态](https://github.com/microsoft/TextWorld/blob/1.7.0/textworld/generator/game.py#L995-L998)筛选可行动作。列表提供了语法之外的状态信息，动作合法也可能无助于任务。比较不同计划时固定候选生成规则，实际菜单随到达的状态变化。[动作接口边界](../../DISCUSSION.md#参数实例化状态筛选与-planner-评价)

## 当前实现

| 目录 | 职责 |
| --- | --- |
| `models/` | `BaseModel` 定义调用和计量接口。`AsyncChatClient` 支持限并发的 OpenAI 兼容请求，`MeteredChatModel` 复用该客户端并计量用量。`ContextWindow` 按输入预算维护完整交互单元的窗口。模型类接收调用方解析后的配置，不绑定 Planner 或 Executor；角色标签由执行层记录。 |
| `tasks/` | 按任务 ID、划分和分片选择任务，校验计划与任务的对应关系。ALFWorld 支持生成 `task_id → gamefile` 映射，SciWorld 按子任务与 variation 加载。 |
| `envs/` | `BaseEnv` 管理环境状态、动作轨迹和步数。ALFWorld、SciWorld 和 WebShop 适配器处理初态、动作反馈和 benchmark 的终局判定。 |
| `prompts/` | 按 benchmark 保存 Planner 和默认 Executor 提示词。提供渲染、注入和解析。 |
| `planning/` | `generate_plans()` 使用统一模板批量生成计划，记录用量并支持校验与续跑。 |
| `frameworks/` | 串行阶段委派运行器与原生工具调用校验。 |
| `rollout/` | 共享执行会话与运行循环，组合批量采样、记录输出和已有轨迹读取。 |
| `utils/` | 读写 JSON 和 JSONL，写入时原子替换目标文件。 |

旧四框架和后续六配置均已停用，控制器、提示词、矩阵入口和导出器保留在 Git 历史。复现使用对应的源码、协议和配置。[早期协议](../../experiments/planner-centered/README.md#协议变更与撤回项) · [六配置矩阵](../../experiments/planner-centered-v2/README.md#实验标识与范围)

## 模型推理设置与输出

两角色分别配置 `thinking` 和 `reasoning_effort`。[客户端](models/openai.py)把前者写到 `extra_body.thinking.type`，后者用同名字段。值为 `null` 时省略字段，不能据此认定已关闭推理。按对应接口检查实际请求、回复和用量。项目的[同济接口](https://agi.tongji.edu.cn/docs/reasoning)使用 `reasoning_effort: none`，[DeepSeek 直连](https://api-docs.deepseek.com/guides/thinking_mode/)使用 `thinking: disabled`。[默认配置](config.yaml) · [历史用量差异](../../experiments/planner-centered/README.md#two-phase-v1-实机验收)

区分服务端推理字段、模型在正文中生成的 `<think>` 或 `Thought:`，以及旧六配置 JSON 中的 `assessment`。最后一项是对可见状态的判断。核对训练范围时，以实际生成的 token 和损失掩码为准，预填标签和环境观察要与模型输出分开。

## 输入上下文窗口

[`ContextWindow`](models/context.py) 处理每次请求的输入预算。默认 `context_window.max_input_tokens` 为 `null`。调用方设为正整数时，窗口按完整交互淘汰最早的可移除记录。角色请求的输出 `max_tokens` 单独设置。

阶段委派为两角色分别维护窗口。Executor 窗口保留阶段入口、最新交互、当前观察及最近的重规划记录。原生工具调用和结果成对保留。若必要内容仍超限，运行器在请求派发前记录 `context_window_error`。完整轨迹保留原始请求和回复。[运行器](frameworks/stage_delegation.py)

调用方可注入 `count_tokens(payload)`。默认采用保守的 UTF-8 字节估计。`model_call.context_window` 记录估计量、保留与移除的记录和作用于后续估算的服务端输入用量。单次请求的窗口占用按该次输入计算。

## 执行与采样的组合

| 部分 | 接口与职责 |
| --- | --- |
| 执行会话 | [`RolloutSession`](rollout/session.py) 统一环境初始化、模型调用、同步或异步动作推进和持续执行。返回边界处保留同一环境与对话，供控制策略继续使用。 |
| 阶段委派 | [`run_stage_delegation()`](frameworks/stage_delegation.py) 交付初始计划、回应求助，在同一 Executor 会话中继续，直到终局或触发停止条件。 |
| 批量采样 | [`sample_jobs()`](rollout/batch.py) 负责并发和结果顺序。调用方的 `open_worker` 异步上下文提供单样本执行函数，并管理模型和环境资源。 |
| 记录输出 | [`rollout/log.py`](rollout/log.py) 处理事件和状态记录。保存回调决定落盘方式，执行会话不依赖文件路径或某一种磁盘格式。 |

`RolloutRunner.run(row, plan, save)` 接收外部生成的固定计划，组合上述执行会话进行固定计划采样；同一计划可独立采样多次。`plan=None` 时执行无计划采样。普通 rollout 的状态轨迹与框架的事件轨迹使用各自的保存和读取接口。

在异步函数中组合控制逻辑。先提供环境 `env`、异步模型回调 `executor` 和决定何时暂停的 `controller`。

```python
from toolkit.rollout.session import RolloutSession

session = RolloutSession(env, {"executor": executor})
session.reset()
await session.run(after_step=controller)
```

`executor(messages)` 返回含 `text` 的响应字典。`controller(tool_event)` 可同步或异步执行；返回 `None` 时继续，返回停止或暂停理由时交还控制权。暂停后可更新对话，再次调用 `session.run()`，延续同一环境和执行历史。每个独立样本创建新的会话。调用方通过 `EventLog` 的保存回调接入记录输出；会话不自行选择文件路径。

## 组合运行

[默认配置](config.yaml)由 `resolve_config()` 合并方案覆盖项，公共文件保持不变。客户端将 `api_base` 传入 SDK 的 `base_url`。按入口配置连接，真实密钥留在环境变量或未跟踪的本地文件，运行记录不保存密钥。

- [单题](../recipe/planner-centered/README.md#串行阶段委派入口)和[测试集阶段委派](../recipe/stage-delegation/README.md#运行前的共同设置)读取进程环境或仓库 `.env` 中的 `TONGJI_API_BASE`、`TONGJI_API_KEY`。
- [战略采样](../recipe/strategy-sampling/config.yaml)按角色设置连接。`api_key` 为空时读 `OPENAI_API_KEY`。

- `tasks.rows.load_task_rows()` 可选择 canonical 任务并绑定计划文件。`tasks.alfworld.prepare_gamefile_map()` 从本地环境生成映射。并发执行时，每条 ALFWorld 轨迹用已确认的游戏文件重新初始化。
- `toolkit.planning.generation.generate_plans()` 接收任务行或任务 JSONL，用指定 benchmark 的统一模板为每个任务生成一份计划。输出记录回复、用量和实际设置，续跑时跳过已经保存且通过校验的任务。
- `rollout.batch.run_rollouts()` 为固定计划采样装配任务、模型、环境和状态日志，再调用共享的 `sample_jobs()`。Recipe 提供每条样本的 seed 和结果路径，决定是否续跑。`load_saved_rollout()` 校验记录属于哪条样本，显式重试时调用 `archive_incomplete_rollout()` 保留中断轨迹。
- `rollout.traces.load_trace()` 校验一份已完成的普通 rollout 轨迹；`load_records()` 只读取 `<task_id>/sample_<id>.json`，按任务、样本和成功状态筛选；`conversation_parts()` 核对每条环境反馈与消息记录。

ALFWorld 的 [`AlfWorldRolloutPool`](tasks/alfworld.py) 提供显式 `with pool.reuse_slots():` 作用域。在其中，`open_slot()` 从空闲池借出完整后端，归还后才允许复用；并发借出的 slot 互相独立。每条任务仍通过 `slot.load_task()` 重载指定游戏并恢复初态，框架会话和历史逐条新建。调用方负责并发上限，预检和正式调度应共用同一作用域；正常或异常退出时统一关闭所有底层环境。作用域外的 `open_slot()` 仍即开即关，不改变其他 Recipe 的生命周期。

该作用域用于限制 TextWorld／`fast_downward` native 库副本增长：当前上游关闭环境后仍保留已删除动态库的进程映射，因此逐条新开后端会持续占用临时文件配额；复用完整后端使副本数受并发 slot 数限制，不全局共享 native 库句柄，也不声称已修复上游卸载。顺序复用、并发隔离、异常清理和域外行为见[测试](tests/test_alfworld_slot_reuse.py)；真实无模型资源检查见[本轮实验记录](../../experiments/planner-centered-v2/README.md#run02-quota-中断与恢复)。

SciWorld 可用 `tasks.sciworld.SciWorldTask.load_tasks()` 和 `envs.sciworld_env.open_sciworld_backend()` 装配。默认使用安装包内的 JAR。历史环境如需指定自己的 JAR，显式传入 `jar_path`。

## 环境与数据

| 后端 | Python 3.11 运行依赖 | 旧评测目录如何复用 |
| --- | --- | --- |
| [ALFWorld 0.4.2](https://pypi.org/project/alfworld/0.4.2/) | [TextWorld 1.7.0](https://pypi.org/project/textworld/1.7.0/)、`base_config.yaml` 和配置指向的游戏数据。上游用 `traj_data.json` 筛选任务类型，用 `game.tw-pddl` 加载可运行游戏。文本模式不需要 Java 或视觉权重。 | 可挂载原 `data/alfworld/`，复用 `json_2.1.1/` 下的游戏和配套 `logic/`。`alfworld_<split>_tasks.jsonl` 是项目的选题文本；重复 rollout 使用已核对的 JSONL 游戏映射，不读取旧 `gamefile_id.txt`。 |
| [ScienceWorld 1.2.3](https://pypi.org/project/scienceworld/1.2.3/) | OpenJDK 21 或已验证的宿主机 OpenJDK 25.0.5.1，以及 Py4J 0.10.9.9。Python 和 Java 通过本机回环连接。安装包内置模拟器 JAR 和任务。 | 可挂载原 `data/sciworld/`。`sciworld_<split>_tasks.jsonl` 固定任务和 variation；`max_steps.json` 提供项目的逐类预算。Toolkit 不直接读取旧 `*_indices.json` 或 `taskname2id.json`，默认也不读取旧 JAR。 |

ALFWorld 无现成数据时，按[官方指南](https://github.com/alfworld/alfworld#quickstart)准备游戏数据。官方 `alfworld-download` 默认也下载视觉检测器，但文本回放不使用它；已有游戏数据无需重复下载。上游游戏数据不替代项目选题 JSONL。ScienceWorld 不需要预先打开所有容器；[官方说明](https://github.com/allenai/ScienceWorld#simplifications)中的 `easy` 不含 `openContainers`。

ScienceWorld 的 `environments.sciworld.max_steps` 为 `null` 时读取数据目录中的逐类预算。Recipe 可将它覆盖为正整数。两种文本环境均已回放至真实成功终局。ALFWorld 回放了已保存的 `dev` 任务 2 的四步动作，ScienceWorld 回放了非生物分类任务 variation 225 的七步官方参考动作。

WebShop 使用 Princeton 官方源码快照 `64fa2a5` 的文本 API。Python 3.11、Java 21、PySerini 0.17.0 和 NumPy 1.26.4 已用 1,000 商品索引验证任务选取和两次完整 rollout。脚本 Executor 各用三步完成搜索、点击和购买，原生奖励均为 1。完整目录与 500 个官方测试目标的核验见 Planner-Centered 评测记录。测试数据来自公开镜像 `ce990ff`，与 Google Drive 原件的字节一致性未核实。浏览器环境未验证。[Princeton 官方源码快照](https://github.com/princeton-nlp/WebShop/tree/64fa2a5c15c7daa698b9ac93f5bb5437b634c9bd) · [公开镜像](https://huggingface.co/datasets/YWZBrandon/webshop-data/tree/ce990ff) · [完整目录核验](../../experiments/planner-centered/README.md#完整测试集评测)

任务文件 `webshop_<split>_tasks.jsonl` 每行需要 `id`、`task` 和整数 `session`。固定商品目录、索引和 `environments.webshop.catalog_seed` 后，用同一个 goal index 重置，并核对目标文本。购买时记录原生分数，仅满分算成功。

### Conda

按 Recipe 选用的 benchmark 创建对应环境。ALFWorld 和 ScienceWorld 共用 Python 3.11。WebShop 文本后端单独安装旧版 Gym、NumPy 1.26 和 Java 搜索依赖。拆分方式参考 [verl-agent 的环境安装说明](https://github.com/langfengQ/verl-agent#install-supported-environments)。

从仓库根目录运行命令。当前本机使用 `planner-eval` 运行 ALFWorld 和 ScienceWorld。早期实验的 `plan-test` 环境见各自的实验记录。

#### ALFWorld 与 ScienceWorld

在 Linux x86_64 从 `conda-forge` 创建环境。Python 3.11.18 供两个后端使用，OpenJDK 21.0.13.1 供 ScienceWorld 使用。编译 TextWorld 的依赖需要 C/C++ 编译器、`make` 和 CMake。已有系统工具可以直接使用。缺少这些工具时，在创建命令中加入 `c-compiler cxx-compiler make cmake`。

```bash
conda create -n planner-eval --override-channels -c conda-forge \
  python=3.11.18 pip=26.3 wheel=0.48.0 openjdk=21.0.13.1
conda activate planner-eval

textworld_dir=$(mktemp -d)
python -m pip download --index-url https://pypi.org/simple --only-binary=:all: --no-deps \
  --dest "$textworld_dir" textworld==1.7.0
textworld_wheel=$(python src/toolkit/scripts/repair_textworld_wheel.py \
  "$textworld_dir"/textworld-1.7.0-*.whl "$textworld_dir/fixed")
python -m pip install --index-url https://pypi.org/simple \
  -r src/toolkit/requirements.txt "$textworld_wheel"
python -m pip check
java -version
```

[依赖清单](requirements.txt)引用[核心包列表](requirements-core.txt)，固定两个后端及模拟器依赖版本。命令先修复 TextWorld Linux wheel 多余的空行，让 pip 能读取 `Tag` 平台字段。[修复脚本](scripts/repair_textworld_wheel.py)重建安装记录，并逐文件核对包内代码和数据。安装后，临时 wheel 目录可清理。[官方发布包](https://pypi.org/project/textworld/1.7.0/)

上述版本组合在一个新建环境通过 `pip check`，并重放了两个后端的已有原生轨迹。记录中的早期 ScienceWorld 模型运行使用宿主机 OpenJDK 25.0.5.1。

运行 ALFWorld 前，将 `ALFWORLD_DATA` 设为游戏数据目录。ScienceWorld 可以直接从安装包加载任务。[离线与后端检查](#使用与检查)

#### WebShop 文本后端

```bash
conda create -n planner-webshop --override-channels -c conda-forge \
  python=3.11 pip openjdk=21
conda activate planner-webshop
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.13.0
python -m pip install -r src/toolkit/requirements-webshop.txt
python -m pip install --no-deps pyserini==0.17.0
java -version
```

这组命令使用 Linux 的 CPU PyTorch。激活 Conda 环境会设置 `JAVA_HOME`，供 PyJNIus 加载 Java 21。PySerini 声明的 Cython、SentencePiece、nmslib 和 LightGBM 仍会出现在 `pip check` 的缺项中，文本索引与检索路径用不到这些包。下一步准备源码、商品数据和索引。[WebShop 文本检查](#webshop-文本检查)

### Docker 工作区

[项目 Dockerfile](../Dockerfile) 和构建上下文都在 `src/`。项目镜像包含 Python 3.11、ALFWorld、ScienceWorld、Java 21 和 Node.js 22。进入容器后，从仓库根目录启动 Recipe、网站或测试。仓库挂载到 `/workspace`，配置修改与实验产物留在宿主机。环境数据单独只读挂载。

```bash
docker --context default build --builder default --load \
  -t planner-research:py311 src
docker --context default run --rm -it --init \
  --user "$(id -u):$(id -g)" -e HOME=/tmp \
  -e OPENAI_API_KEY \
  --mount "type=bind,source=$PWD,target=/workspace" \
  --mount "type=bind,source=$BENCHMARK_DATA_DIR,target=/data,readonly" \
  -p 127.0.0.1:5173:5173 planner-research:py311
```

`BENCHMARK_DATA_DIR` 指向含 `alfworld/` 和 `sciworld/` 的目录。进入后可运行 `python src/recipe/strategy-sampling/execute.py --run-dir "$RUN_DIR" --data-dir /data/alfworld`，其中 `RUN_DIR` 是已备好执行队列的容器内路径。要开发网站，运行 `npm --prefix web ci --include=dev`，再从 `web/` 运行 `npm exec -- vite --host 0.0.0.0 --port 5173 --strictPort`。仅运行 Python 时可省略端口映射，仅使用网站时可省略数据挂载和模型密钥。构建与运行显式指定同一个 Docker context，不依赖 Kiri 的全局构建器选择。

依赖相同的 Recipe 共用项目镜像。模型、数据路径和采样协议在各自的 `config.yaml` 中设置。Recipe 需要容器化的专用依赖时，可按 Python、系统库或硬件要求派生镜像。WebShop 的专用依赖目前通过上面的 Conda 环境安装。

## 扩展组件

新增使用同类提示和动作格式的环境时，继承 `BaseEnv` 并实现 `execute_action()`。环境返回观察、奖励、动作有效性和终局结果。`success` 由 benchmark 判定，即使部分完成给出正奖励，也可以报告失败。

新增模型后端时，继承 `BaseModel` 并实现 `_complete()` 和 `_async_complete()`。后端负责请求参数、重试和响应解析，每收到一条回复就把解析出的模型名称与 token 用量交给基类。日志字段 `requests` 统计逻辑调用，单次调用内部重试共用一次计数。

## 使用与检查

以下命令从仓库根目录运行工具集离线测试。使用上文的 `planner-eval`、`planner-webshop` 或项目 Docker 工作区。各 Recipe 的测试使用本地夹具或模拟响应。

```bash
PYTHONPATH=src python -m unittest discover -s src/toolkit/tests -q
PYTHONPATH=src python -m unittest discover -s src/recipe/planner-centered/tests -q
PYTHONPATH=src python -m unittest discover -s src/recipe/stage-delegation/tests -q
PYTHONPATH=src python -m unittest discover -s src/recipe/strategy-sampling/tests -q
```

运行第一条 Toolkit 测试命令时，设置 `TOOLKIT_ALFWORLD_DATA` 与 `TOOLKIT_ALFWORLD_GAMEFILES` 可测试一个已匹配的 `dev` 游戏；后者指向现成的 `gamefiles.jsonl`。设置 `TOOLKIT_SCIWORLD_DATA` 可测试一个非生物分类任务。未配置的后端跳过。检查不调用模型 API。

### WebShop 文本检查

先创建并激活上面的 `planner-webshop` 环境。[安装命令](#webshop-文本后端)

把官方快照检出到 `WEBSHOP_ROOT`，在其 `data/` 放入 `items_shuffle_1000.json`、`items_ins_v2_1000.json` 和 `items_human_ins.json`。按[上游数据准备说明](https://github.com/princeton-nlp/WebShop/blob/64fa2a5c15c7daa698b9ac93f5bb5437b634c9bd/setup.sh)取这些文件，不要直接运行其中的旧版依赖安装步骤。只建文本测试需要的一个索引：

```bash
(
  cd "$WEBSHOP_ROOT/search_engine" || exit 1
  mkdir -p resources resources_100 resources_1k resources_100k
  python convert_product_file_format.py
  python -m pyserini.index.lucene --collection JsonCollection \
    --input resources_1k --index indexes_1k --generator DefaultLuceneDocumentGenerator \
    --threads 1 --storePositions --storeDocvectors --storeRaw
)
PYTHONPATH="src:$WEBSHOP_ROOT" TOOLKIT_WEBSHOP_SMOKE=1 \
  python -m unittest discover -s src/toolkit/tests -p test_live_backends.py -q
```
