# Planner–Executor Optimization

研究智能体在长程任务中如何识别步骤依赖、利用执行反馈并调整行动。

[研究工作台](RESEARCH.md) · [讨论与反例](DISCUSSION.md#仍在讨论) · [提案草稿](DRAFT.md) · [正式提案](PROPOSAL.md) · [论文笔记](papers/README.md) · [实验记录](experiments/README.md) · [打开本地网站](http://localhost:5173/)

## 研究设置

接续研究时按需查阅[当前判断与下一步](RESEARCH.md#当前判断)、[决定与授权](RESEARCH.md#decisions)和[资源上限](RESEARCH.md#submission-constraints)。

下图展示[已有的单会话协议](src/toolkit/README.md#统一提示词)。规划器（Planner）先给整题计划。执行器（Executor）自主行动，遇阻时可以求助，收到答复后在同一会话继续。

```mermaid
flowchart LR
  P["Planner"] -->|初始计划| E["固定 Executor"]
  E -->|执行动作| T["任务环境"]
  T -->|可见观察| E
  E -.->|求助与证据| P
  P -.->|保留或修订计划| E
```

[阶段委派提案](PROPOSAL.md#阶段委派与反馈协议)还设想让执行器在每个阶段使用新上下文。已运行的单会话对照见[验证范围](RESEARCH.md#阶段委派的验证范围)。

## 怎么用

### 启动研究网站

网站只面向 PC 浏览器开发和验收。本机使用 Node.js 22.12 或更新版本，在仓库根目录运行以下命令。首次使用时安装依赖，此后直接运行第二条命令。

```bash
npm --prefix web ci --include=dev
npm --prefix web run dev
```

打开[研究总览](http://localhost:5173/)。网站直接读取仓库 Markdown，开发时随文档更新。使用容器时，按 [Docker 工作区说明](src/toolkit/README.md#docker-工作区)挂载仓库并启动网站。

网站自动收录 `papers/` 和 `experiments/` 的文档。根目录的 `RESEARCH-*.md` 专题会出现在首页和搜索结果中。跨文档引用经常改名的章节时，可在标题前加固定锚点，如 `<a id="training-target"></a>`。

在[实验记录](http://localhost:5173/experiments)按主题、记录类型或关键词筛选。查论文打开[文献](http://localhost:5173/literature)，查运行说明和模板打开[项目说明](http://localhost:5173/project)。按 `Ctrl+K`（macOS 用 `⌘K`）搜索全站，多词用空格分开。

### 核对实验与复用数据

从[对照与轨迹](experiments/README.md#对照与轨迹)选择分析页，再按题号对读规划、动作和环境反馈。开发服务和本地预览从工作区读取已导出的索引和轨迹。数据和完整轨迹不随 Git 分发，只有仓库源码时可先读实验报告。

| 实验报告 | 本地数据与配对方式 | 页面导出 |
| --- | --- | --- |
| [ALFWorld 判分规则与 MPO](experiments/alfworld-stage-delegation/phase-report.md) | [134 个未见游戏](data/alfworld/README.md)，按 `id` 和 `gamefile` 配对 | [六组对照](src/recipe/stage-delegation/README.md#mpo-首条消息对照) |
| [ScienceWorld 题型规则与 MPO](experiments/sciworld-stage-delegation/family-rules-v1/results.md) | [211 个测试实例](data/sciworld/README.md)，按原始字符串 `id` 配对 | [七组对照](src/recipe/stage-delegation/README.md#七组核查页与配对报告) |

Python 环境可用 [Conda](src/toolkit/README.md#conda) 或 [Docker](src/toolkit/README.md#docker-工作区)。共用组件见 [Toolkit](src/toolkit/README.md#基础库与-recipe)，现行命令与配置见 `src/recipe/<name>/`。复现旧实验时，按[实验记录](experiments/README.md#保存方式)取当次源码与配置。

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

## GitHub 与版本记录

日常推演留在对话里。值得保留的进展按[项目约定](AGENTS.md#项目约定)写入对应文档。判断、关键未知、下一步、决定或授权变化时再更新[工作台](RESEARCH.md)。[历史决定与审核记录](archive/RESEARCH_HISTORY.md)

普通修订用 Git 追溯。正式提案更新时将旧版移入 `archive/`。送审或被引用的版本用提交链接定位，未提交的版本按需保留原稿。

| 入口 | 记录内容 |
| --- | --- |
| Milestone / Issue | 阶段、任务范围、依赖、预算和验收条件。尚无 Issue 时可暂存工作台，建好后移交任务范围与验收。 |
| 分支 / commit / PR | 变更范围与个人检查结果。关联对应任务和研究记录。 |
| tag / Release | 按需固定复现或投稿版本。 |

日常讨论和小修可直接进行。仓库保持私有，分享与公开范围由研究者决定。[外部调研原件](papers/README.md#研究者提供的调研材料)仅存本地。

<details>
<summary>版本规则与当前配置</summary>

Codex 分支默认使用 `codex/` 前缀。提交信息用 `<type>(<scope>): <description>`，类型限 `feat`、`fix`、`docs`、`refactor`、`test`、`chore`、`experiment`。PR 用 `Refs #编号` 关联任务，全部验收完成后才用 `Closes #编号`。

个人检查通过后，可在[明确授权](AGENTS.md#授权边界)内合并，无需他人认领或审阅。[研究任务](.github/ISSUE_TEMPLATE/research-task.yml) · [PR 模板](.github/pull_request_template.md)

</details>
