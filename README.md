# Planner–Executor Optimization

个人研究仓库，计划投稿 ICML 2027。研究固定 Executor 时，Planner 怎样通过阶段委派和路线修订改善长程任务的成功率与执行效率。

[打开研究网站](http://localhost:5173/) · [当前提案](PROPOSAL.md) · [研究工作台](RESEARCH.md) · [研究讨论](DISCUSSION.md) · [历史方案](RESEARCH.md#proposal-history) · [论文](papers/README.md) · [实验](experiments/README.md)

提案的[审核记录](RESEARCH.md#decisions)和[下一步](RESEARCH.md#下一步)见研究工作台。

## 研究设置

```mermaid
flowchart LR
  P["Planner · 优化参数"] -->|阶段目标与必要背景| E["固定 Executor · 新阶段新上下文"]
  E --> T["环境交互"]
  T -->|可见观察| E
  E -.->|阶段交付或中途求助| P
```

研究先将多 Harness 调度简化为单个固定 Executor 的串行委派，在多个交互 benchmark 上检验阶段划分、信息交接与求助后的回应。各环境内比较整任务成功率、环境步数、Planner 调用次数及双方的实际 token。已有 ALFWorld 六配置试验的结果与缺评范围见[实验记录](experiments/planner-centered-v2/README.md)。

不预设长时程特异性。按[研究判断原则](AGENTS.md#研究判断)定位真实困难、核查近邻与简单基线，再选择优化方法。研究问题不受现有训练基座或奖励实现限制；研究者可以按问题需要搭建新框架，已有实现仅作背景与复用参考。

研究按“工作假设—构建—评价—修正”循环推进，系统与实验也用于完善问题理解。讨论足以指导本轮实现后，可逆设计允许暂定；需要完整训练闭环才能观察的现象，应由相应系统与实验回答。小规模测试用于回答其能覆盖的问题，不代替学习收益与适用范围的评估，当前安排见[研究工作台](RESEARCH.md#research-process)。

本次投稿的核心贡献应落在 Planner 的训练方法、训练信号或学习效率。选题同时考虑截止前完成证据的可行性，导师要求、投稿日期核查与资源条件统一见[投稿筛选约束](RESEARCH.md#submission-constraints)。

## 怎么用

可用[项目 Docker 工作区](src/toolkit/README.md#环境与数据)运行 Python 实验和研究网站；仓库与产物留在宿主机。也可继续使用本机 Conda 和 Node.js。

复用 ALFWorld baseline 时，可按同一题号读取 134 个未见游戏、MPO 规划和逐组评分。清洗、冷却判分规则对照沿用相同游戏，并单列 23 道只描述目标状态的题。[本地配对数据](data/alfworld/README.md)

ScienceWorld 核查页覆盖 MPO 测试清单的 211 个 variation，七组共 1,477 条结果。可以比较固定 Executor 收到通用提示、按类型查表的规则或逐题 MPO 规划时的表现，并排核对每题的原生得分、实际指令、动作和环境反馈。[七组核查页](/reviews/scienceworld/analysis.html#family-rules) · [逐题轨迹](/reviews/scienceworld/trajectories.html) · [本地数据](data/sciworld/README.md) · [题型规则实验报告](experiments/sciworld-stage-delegation/family-rules-v1/results.md)

研究网站的维护范围仅包括 PC 端浏览器。

网站采用“看现状 → 阅读提案 → 查阅历史”的阅读入口：总览展示判断、未知、下一步与提案审核状态；当前提案和配套调研独立阅读；旧题卡、编号对照与证据作为历史材料保留。

`RESEARCH.md` 保存当前状态，`PROPOSAL.md` 保存提案正文，`archive/` 保存历史方案。网站直接读取这些 Markdown，开发时内容变化会自动更新。详细证据就近保存在论文或实验目录，不在网站维护第二份研究状态。

首次安装依赖，再启动网站：

```bash
npm --prefix web ci --include=dev
npm --prefix web run dev
```

浏览 [http://localhost:5173/](http://localhost:5173/)。

实验分析和逐题轨迹与研究网站共用一个服务。开发模式和本地预览都从工作区读取已导出的页面和轨迹。[网页导出说明](src/recipe/stage-delegation/README.md#生成三组审阅网页)

## 让 Astra 接续研究

本机 Codex 的默认推理档位已设为 `max`。科研技能随工作区加载。用户级服务 `codex-skill-scopes.service` 会为研究目录中的新 Git 仓库补充本地链接。仓库无需提交技能副本，其他机器须自行配置。

先说这次要做什么判断、可以动用哪些资源、怎样才算完成。接续时从[工作台](RESEARCH.md)首屏进入。需要追问原因时，沿链接回到原文、协议、逐题数据或失败轨迹。已有结论可以被新证据推翻。

例如，审查现有结果可以直接这样问：

> 我想判断题型规则能否替代逐题规划。只读现有 ScienceWorld 数据，不重跑。独立复算净增量和同题覆盖，找一条最能改变判断的反例。说明哪些结论可以写进组会、哪些还需要新对照。

以科研质量为首要目标时，建议默认用 GPT-6.3 Astra 的 `max`。能多次获得测试、重放或计算反馈，且已明确允许的动作和停止条件时，可切换到 Persistent。把有独立材料的核查交给不同会话时，指定一处汇总，避免同时改写同一文件。模式选择不改变实验模型、审批或资源预算。见[选择依据和限制](DISCUSSION.md#科研助手的工作方式)。

<details>
<summary>技能分工与人工审核</summary>

auto-research 管接续、证据与审核。按任务选用 K-Dense 的科学方法模块和 ARS 的文献、写作或评审模块。英文、工程和范围控制技能各自处理对应问题。项目规则见[默认科研技能](AGENTS.md#默认科研技能)，版本见[研究推进方式](RESEARCH.md#research-process)。

授权内可以连续核查证据和修正错误。若要让助手使用未经逐项审核的中间产出推进后续研究，请明确豁免哪些产出、允许哪些动作和何时结束。批量处理新任务时，可以先一起审一份代表样例。已有授权不重复询问。

</details>

<details>
<summary>网站架构、构建与检查</summary>

网站使用 [React](https://react.dev/)、TypeScript、[Vite](https://vite.dev/guide/) 和 [Ant Design](https://ant.design/components/overview/)。界面采用 [Catppuccin Mocha](https://catppuccin.com/palette/) 深色配色。导航与页面通过 React Router 组织，正文使用 react-markdown、GFM 与 Mermaid 渲染。

| 位置 | 职责 |
|---|---|
| `web/src/content/` | 从仓库 Markdown 读取当前状态、提案与历史题卡，组织文档、图片、实验可视化和搜索 |
| `web/src/App.tsx` | 主题入口与页面路由 |
| `web/src/layouts/`、`web/src/pages/` | 应用布局与研究页面 |
| `web/src/components/Markdown.tsx` | 文档阅读、表格、折叠内容、图和站内链接 |
| `web/src/styles.css` | 阅读排版与响应式布局 |

历史 Dxx 题卡保留原有编号与定位点，不自动列入当前候选。当前内容更新其权威 Markdown，网站不单独保存研究状态。

使用 Node.js 22.12 或更新版本。检查与构建：

```bash
npm --prefix web test
npm --prefix web run build
```

PC 端浏览器检查使用 `npm --prefix web run test:e2e`。需要本机 Chrome 或 Playwright Chromium，可通过 `CHROMIUM_PATH` 指定浏览器。

产物在 `web/dist/`。本地预览构建结果：

```bash
npm --prefix web run preview
```

浏览 [http://localhost:4173/](http://localhost:4173/)。网站通过本地服务阅读，不再依赖直接打开单个 HTML 文件。对外发布另行确定。

</details>

## GitHub 与版本记录

| 入口 | 保存什么 |
|---|---|
| `RESEARCH.md` | 当前判断、提案审核状态、缺口与下一步 |
| `DISCUSSION.md` | 按主题持续更新的讨论、假设与候选对照 |
| `PROPOSAL.md` | 当前关注的提案正文 |
| [`papers/`](papers/README.md) | 核查过的文献与专题笔记。外部调研原件与证据矩阵保留在本地 `investigation-report/`，从相关讨论引用 |
| [`experiments/`](experiments/README.md) | 按问题组织协议、结果、轨迹和原始产物入口 |
| `data/`、`src/` | 数据说明与复用入口、[工具集和可运行方案](src/toolkit/README.md#基础库与-recipe) |
| `archive/` | 历史方案、题卡、证据与决定 |
| Milestone / Issue | 阶段与任务范围、依赖、预算和验收 |
| 分支 / commit / PR | 有范围的变更与个人检查记录 |
| tag / Release | 按需固定复现或投稿版本 |

通过链接关联，不重复维护待办。Issue 关闭或 PR 合并不代表假设成立。日常讨论和小修无需逐项创建任务。

<details>
<summary>版本规则与当前配置</summary>

Codex 创建的分支默认使用 `codex/` 前缀。提交信息用 `<type>(<scope>): <description>`。PR 用 `Refs #编号` 关联任务，全部验收完成后才用 `Closes #编号`。交付与审核的版本追踪使用 Git，具体约定见 [助手规范](AGENTS.md#记录与-github)。

模板：[研究任务](.github/ISSUE_TEMPLATE/research-task.yml)、[PR](.github/pull_request_template.md)。尚无 Issue 的任务卡暂存在研究工作台，建立 Issue 后迁移任务范围与验收。

创建远端任务、提交、推送、创建或合并 PR、发布 tag / Release，按用户明确授权的范围执行。范围内连续推进，无需逐步重复确认。高成本实验仍须预算与授权。助手规范见 [AGENTS.md](AGENTS.md)。

</details>

<details>
<summary>固定边界与已有基础</summary>

主对照固定 Executor 的模型、prompt、工具权限、采样策略和预算规则。实际轨迹与调用次数可以不同，差异须计入成本。改变 Executor 的对照单独报告。

已有基础由研究者提供，代码和结果尚未迁入或核验：

既有研究关注 planning hallucination、error accumulation、reward shaping 和 credit assignment。

| 内容 | 起始基础 |
|---|---|
| 架构 | Planner 一次生成 full-plan，固定 Executor 执行 |
| 训练 | 已探索 SFT→GRPO，奖励含 `r_exec` 与 `r_fmt`；研究者确认 `r_exec` 只按任务完成结果计算，不包含 ECGR 或有／无计划比较，原讨论见[历史 D03](archive/pre-v04/RESEARCH.md#d03) |
| 技术栈 | VeRL、verl-agent、vLLM |
| 环境 | ALFWorld、SciWorld、WebShop |
| 资源偏好 | 优先 1.5B～13B；实际硬件与预算在实验前核对 |

这些基础本身不构成新贡献。工具、memory、reflection 和重规划按问题需要引入。

本仓库计划保持 Private。对外分享和公开代码的范围由研究者决定。

</details>
