# Planner–Executor Optimization

固定执行器（Executor）后，规划器（Planner）能否从执行反馈中学会减少返工，在相同预算内完成更多未见任务？这个个人研究项目以强化学习（RL）后训练为目标，计划投稿 [ICML 2027](RESEARCH.md#submission-constraints)。

[打开本地网站](http://localhost:5173/) · [首次启动](#怎么用) · [当前提案](PROPOSAL.md) · [研究工作台](RESEARCH.md) · [论文笔记](papers/README.md) · [实验与轨迹](experiments/README.md#对照与轨迹)

| 想了解什么 | 从哪里读 |
| --- | --- |
| 已经确认了什么 | [当前判断](RESEARCH.md#当前判断) · [实验依据](RESEARCH.md#judgment-context) · [研究决定、提案审核与授权](RESEARCH.md#decisions) |
| 还在讨论什么 | [候选问题、反例和待验证对照](DISCUSSION.md#仍在讨论) · [下一步](RESEARCH.md#下一步) |
| 哪些工作已经结束 | [撤回或替代的做法](DISCUSSION.md#已撤回被替代或已结束) · [历史实验与待审项](RESEARCH.md#experiment-context) · [旧提案和训练背景](RESEARCH.md#proposal-history) |

## 研究设置

主对照只优化 Planner，固定 Executor 的模型、提示词、工具权限、采样策略和预算规则。各环境分别比较整题成功率、环境步数、规划调用次数和双方实际消耗的 token。改变 Executor 的对照单独报告。[研究判断原则](AGENTS.md#研究判断) · [结果口径](experiments/README.md#如何解释结果)

下图是[已实现的单会话协议](src/toolkit/README.md#统一提示词)。Planner 先给整题计划。Executor 自主行动，遇阻时可以求助，收到答复后在同一会话继续。

```mermaid
flowchart LR
  P["Planner"] -->|初始计划| E["固定 Executor"]
  E -->|执行动作| T["任务环境"]
  T -->|可见观察| E
  E -.->|求助与证据| P
  P -.->|保留或修订计划| E
```

[当前提案](PROPOSAL.md#阶段委派与反馈协议)进一步设想由 Planner 划分阶段，每个新阶段使用新上下文，环境与已有产物延续。跨会话交接和训练能否改善整题表现仍待验证。选题从任务本身的困难出发，训练与部署需求决定架构选择。[工作假设](PROPOSAL.md#2-研究目标与工作假设) · [已有证据的范围](RESEARCH.md#experiment-context)

## 怎么用

### 启动研究网站

网站只面向 PC 浏览器开发和验收。本机使用 Node.js 22.12 或更新版本，在仓库根目录运行以下命令。首次使用时安装依赖，此后直接运行第二条命令。

```bash
npm --prefix web ci --include=dev
npm --prefix web run dev
```

打开[研究总览](http://localhost:5173/)，先看当前判断、最大未知与下一步。网站直接读取仓库 Markdown，开发时随文档更新。使用容器时，按 [Docker 工作区说明](src/toolkit/README.md#docker-工作区)挂载仓库并启动网站。

在[实验记录](http://localhost:5173/experiments)按主题、记录类型或关键词筛选。查论文打开[文献](http://localhost:5173/literature)，查运行说明和模板打开[项目说明](http://localhost:5173/project)。按 `Ctrl+K`（macOS 用 `⌘K`）搜索全站，多词用空格分开。

### 核对实验与复用数据

从[对照与轨迹](experiments/README.md#对照与轨迹)选择分析页，再按题号对读规划、动作和环境反馈。开发服务和本地预览从工作区读取已导出的索引和轨迹。数据和完整轨迹不随 Git 分发，只有仓库源码时可先读实验报告。

| 实验报告 | 本地数据与配对方式 | 页面导出 |
| --- | --- | --- |
| [ALFWorld 判分规则与 MPO](experiments/alfworld-stage-delegation/phase-report.md) | [134 个未见游戏](data/alfworld/README.md)，按 `id` 和 `gamefile` 配对 | [六组对照](src/recipe/stage-delegation/README.md#mpo-首条消息对照) |
| [ScienceWorld 题型规则与 MPO](experiments/sciworld-stage-delegation/family-rules-v1/results.md) | [211 个测试实例](data/sciworld/README.md)，按原始字符串 `id` 配对 | [七组对照](src/recipe/stage-delegation/README.md#七组核查页与配对报告) |

Python 实验可用 [Conda](src/toolkit/README.md#conda) 或项目 Docker 工作区。`src/toolkit/` 提供[共用组件](src/toolkit/README.md#基础库与-recipe)，`src/recipe/<name>/` 放可运行方案，`experiments/<topic>/` 保存[协议、结果与证据](experiments/README.md#保存方式)。复现旧实验时用对应跑次保存的源码与配置。

<details>
<summary>网站架构、构建与检查</summary>

网站使用 React、TypeScript、Vite 和 Ant Design，配色采用 [Catppuccin Mocha](https://catppuccin.com/palette/)。`web/src/content/` 读取文档、图片和搜索内容。`App.tsx` 定义路由，`layouts/` 和 `pages/` 组织页面。`components/Markdown.tsx` 用 react-markdown、GFM 和 Mermaid 渲染正文与图表，样式在 `styles.css`。

```bash
npm --prefix web test
npm --prefix web run test:e2e
npm --prefix web run build
npm --prefix web run preview
```

浏览器测试需要本机 Chrome 或 Playwright Chromium，可用 `CHROMIUM_PATH` 指定浏览器。构建产物在 `web/dist/`，启动预览后访问 [http://localhost:4173/](http://localhost:4173/)。

</details>

## 让 Astra 接续研究

说明要做的判断、可用资源和完成条件。接续时先读[工作台](RESEARCH.md)，再按问题核对原文、协议或轨迹。

> 我想判断题型规则能否替代逐题规划。只读现有 ScienceWorld 数据，不重跑。独立复算净增量和同题覆盖，找一条最能改变判断的反例。说明哪些结论可以写进组会、哪些还需要新对照。

科研质量优先时，建议用 GPT-6.3 Astra 的 `max`。若能反复获得测试、重放或计算反馈，且已明确允许的动作和停止条件，可选 Persistent。多个会话分工时指定一处汇总，避免同时改写同一文件。模式选择不改变实验模型、审核要求或预算。

<details>
<summary>推理档位的选择依据与限制</summary>

2026-12-12 核对的[发布报告](https://openai.com/index/introducing-gpt-6-3-astra/)中，内部数学题限时最长 24 小时，Persistent 得分高于 max。[Artificial Analysis 评测](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence)在 Terminal-Bench-Science 各自的时限下测得 max 得分更高。任务和时限不同，本项目没有同预算的科研任务对照。

[提示指南](https://developers.openai.com/api/docs/guides/latest-model?model=gpt-6.3-astra#prompting-best-practices)和[技能设计经验](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)供按问题选用技能时参考。[系统卡 §4.1.1.4.1](https://deploymentsafety.openai.com/gpt-6-3-astra/model-safety-and-behavior)记录了遇阻后继续尝试的行为。使用 [Persistent](https://learn.chatgpt.com/docs/long-running-work?surface=app) 时同样遵守[操作边界](AGENTS.md#操作边界)。

</details>

<details>
<summary>技能配置与人工审核</summary>

本机通过用户服务 `codex-skill-scopes.service` 为研究目录下的新 Git 仓库补充技能链接。技能副本不入库，其他机器需单独配置。[技能分工](AGENTS.md#默认科研技能) · [工作流来源与审核记录](RESEARCH.md#research-process)

授权内可以连续核查和修正。后续研究依赖中间产出时，需审核对应版本。若豁免审核，请明确覆盖的产出、允许的动作和停止条件。批量任务可先共同审阅一份代表样例。

</details>

## GitHub 与版本记录

研究判断与授权记在工作台，提案正文只维护 [PROPOSAL.md](PROPOSAL.md) 最新版，旧版归入 `archive/`。文献核查见[论文笔记](papers/README.md#保存方式)。[外部调研原件和证据矩阵](papers/README.md#研究者提供的调研材料)保留在本地。

| 入口 | 记录内容 |
| --- | --- |
| Milestone / Issue | 阶段、任务范围、依赖、预算和验收条件。尚无 Issue 时可暂存工作台，建好后移交任务范围与验收。 |
| 分支 / commit / PR | 变更范围与个人检查结果。关联对应任务和研究记录。 |
| tag / Release | 按需固定复现或投稿版本。 |

日常讨论和小修无需逐项建 Issue。任务关闭或 PR 合并不代表研究假设成立。仓库计划保持私有，对外分享与公开代码的范围由研究者决定。

<details>
<summary>版本规则与当前配置</summary>

Codex 分支默认使用 `codex/` 前缀。提交信息用 `<type>(<scope>): <description>`，允许的类型见[记录与 GitHub](AGENTS.md#记录与-github)。PR 用 `Refs #编号` 关联任务，全部验收完成后才用 `Closes #编号`。

创建远端任务、提交、推送、创建或合并 PR、发布 tag 或 Release 均需明确授权。高成本实验还需确认预算。[操作边界](AGENTS.md#操作边界) · [研究任务](.github/ISSUE_TEMPLATE/research-task.yml) · [PR 模板](.github/pull_request_template.md)

</details>
