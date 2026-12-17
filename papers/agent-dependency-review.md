# 从局部成功到整题交付，哪些论文值得跟进

2026-12-17 · [提案草稿](../DRAFT.md)的专题复核 · [原题、判分器和公开轨迹](benchmark-dependency-audit.md) · 工作区稿。本文给出筛选依据和研究建议，尚未选定训练方法或批准实验。

建议先复现一项可被推翻的行为判断。完成一次正确操作后，任务仍未达标。如果下一个必要条件已经出现在回执里，模型还会丢下它、重复旧操作、转向无关检查或提前退出吗？先测固定流程能补回多少，再决定是否值得为这个位置设计训练信号。

从指定讨论末尾的 20 个主题和补充表开始。第 14 项是项目对照，第 6 项重复出现 G2PO，合并同文不同版本后得到 36 篇。下文[逐篇表](#原清单逐篇核对)保留全部去向。为获得可直接使用的环境和强对照，另查任务组合、验证与终止、错误恢复、工具参数、训练预算和迁移。新增文献与原清单分开，不把检索命中数当作阅读数。

## 时间有限先读哪几篇

筛选顺序取决于这份提案需要做的决定。优先看能核对题目、动作和成败的正式论文，再看用什么信号训练同一个行动模型，最后查更近的预印本有没有已经做过。会议级别能帮助选择起点，具体结论仍看实验和接口。以下数字都在各自论文内比较。

### 从哪道题开始

[Barres 等，τ²-Bench，ICML 2026，§3–4、图 4–5、附录 B](https://proceedings.mlr.press/v306/barres26a.html)提出的问题是如何把智能体自己解决问题的困难，与指导用户在设备上执行操作的困难分开。作者提供同一电信环境的双人交互、独立操作和给定参考计划等设置。在独立操作条件下，原手册换成排障流程，GPT-4.1 的 pass¹ 从 0.52 到 0.68，o4-mini 从 0.67 到 0.72。只算多故障题的总分，仍无法辨认是单项操作困难、用户沟通，还是修完第一项后遗漏了第二项。

我们从这个设计中取两样东西。[公开失败与成功记录](benchmark-dependency-audit.md#公开轨迹里这件事发生过吗)说明要查哪个具体失误。[同一工单的原始组合](benchmark-dependency-audit.md#起步的七题)可以在去掉用户后查失误还在不在。只有前者已经观察到模型行为。后者是可执行的问题来源。公开榜单还有一份提交在只查彩信能力的 76 次双人交互中全部通过，不能保证任一底模都会在这里出错。

[Lu 等，ToolSandbox，Findings of NAACL 2025，图 1、§2–4](https://aclanthology.org/2025.findings-naacl.65/)让工具改变共享状态，用允许多条路线的里程碑和禁止事件评价。例如给联系人发消息前要处理停用的蜂窝服务。可借用其[状态检查](https://github.com/apple-aiml-research/ToolSandbox/blob/c8571d7854316d2e1c5f288e59fe1e34e53f6dd1/tool_sandbox/common/evaluation.py)区分“走过某一步”和“条件已经满足”。[用户模拟和搜索工具](https://github.com/apple-aiml-research/ToolSandbox/blob/c8571d7854316d2e1c5f288e59fe1e34e53f6dd1/README.md#L23-L60)会引入新成本。适合后续验证跨接口变化，不要求第一轮接第二套环境。

### 怎样知道反馈有用

[Kong 等，InfoPO，ICML 2026，§3–5、表 1 和 3](https://proceedings.mlr.press/v306/kong26g.html)问，最终奖励稀疏时，哪些互动值得鼓励？它用遮去反馈后下一步分布的变化构造信息奖励，再结合外部奖励。Qwen3-4B 的电信列，UserRL 为 0.100，InfoPO 为 0.156，去掉外部奖励为 0.095。它还比较了不同模拟用户。不能把分布变化等同于有用行动，错误反馈也可能让模型大幅改变选择。我们可对同一检查机会比较真实回执和只保留一次交互的控制条件，再用终态判断改变有没有用。[作者代码入口](https://github.com/kfq20/InfoPO/blob/d230e78afb3890eb1c7eec2f27f75bcc6dceed8d/README.md)

[Zhang 等，Fission-GRPO，ACL 2026，§3–4、表 1](https://aclanthology.org/2026.acl-long.1880.pdf#page=7)把训练时产生的执行错误转成后续纠正机会。Qwen3-8B 的 BFCL v4 多轮准确率，未训练为 28.75，普通 GRPO 为 42.75，该方法为 46.75。τ² 电信列相应为 40.0、52.5、55.0。要区分它相对未训练模型和相对普通 RL 的收益。训练包含基于参考信息的反馈模拟，不能直接当作环境原生奖励。我们关心的一类例子中，工具调用合法、子操作也成功，只有查总目标才看得出工作未完。需要专门量出这部分相对显式报错的增量。

### 哪一步值得多采一次

[Feng 等，GiGPO，NeurIPS 2025，§3、表 1](https://proceedings.neurips.cc/paper_files/paper/2025/file/420c9f777c0b4f78d515e53cf74d58b2-Paper-Conference.pdf#page=8)用同题采样中重复遇到的状态比较后续回报，同时保留整题信号。Qwen2.5-1.5B 三种子，GRPO 与不除标准差的 GiGPO 在 ALFWorld 分别为 72.8 和 86.1，在 WebShop 成功率分别为 56.8 和 67.4。这种做法不要求在每一步重置环境。[分组代码](https://github.com/langfengQ/verl-agent/blob/20bd331bdbc9026a5668e11362178e10ab7400c8/gigpo/core_gigpo.py#L163-L181)依赖状态键。两次看到相同的“仍不能发送”却可能各缺不同的条件。先用真实完整前缀比较行动，再问粗粒度合并会错在哪里。

[Wang 等，BEACON，ICML 2026，§3–4、表 1–2、附录 C](https://proceedings.mlr.press/v306/wang26jm.html)按进度里程碑给局部训练信号。在其 ALFWorld 设置里，普通 GRPO、随机五段、完整方法、去掉整轨迹项依次为 72.8、74.2、91.4、23.4。按最优步数大于 7 分组的结果是 53.5 对 92.9。这个组同时可能改变题型和难度。[参考序列](https://github.com/ZJU-REAL/BEACON/blob/c88af45736b0a178106bc14ea89603ff02d8b222/migpo/alfworld.json)、[加载器](https://github.com/ZJU-REAL/BEACON/blob/c88af45736b0a178106bc14ea89603ff02d8b222/migpo/milestone_loader.py)和 [ScienceWorld 适配](https://github.com/ZJU-REAL/BEACON/blob/c88af45736b0a178106bc14ea89603ff02d8b222/agent_system/environments/env_package/sciworld/envs.py#L82-L111)显示里程碑有环境知识成本。附录记载 3,321/140/140 划分和评估抽样设置，不能与本项目 134 题逐题对接。可做便宜对照，按每个条件首次恢复给进度奖励。若同样有效，估计两条后续路径就缺少理由。

[Zou 等，TRACE，EMNLP 2026，§4、§5.3.1 表 1](https://aclanthology.org/2026.emnlp-main.1610.pdf#page=9)同时选择哪道题多采、已有前缀从哪里续跑，优先获得一组有成有败的样本。HotpotQA 的 8B 消融中，两处均匀分配和两处主动分配的平均准确率为 49.5 和 50.6，有效比例为 42.8 和 52.3。有效样本多与交付变好是两项指标。若在目标复测处加一次采样，必须与同预算随机位置、普通失败后的位置以及同样易产生不同结局的位置比较。

### 哪种结论最容易高估

[Peng 等，HiPER，ICML 2026，表 2](https://proceedings.mlr.press/v306/peng26h.html)在同一研究中比较 ReAct 和显式计划执行。Qwen2.5-1.5B 在 ALFWorld 上，成对得分为未训练 8.3 与 2.9，PPO 68.2 与 81.3，GRPO 71.1 与 69.8。改变组织方式的收益随训练方法变动。这些是训练和评估设置的组合对照，不能拿两个数直接估计单次提示中加一份计划的作用。

[Lim 等，Learning to Comply，COLM 2026，§5.2–5.3、表 3](https://proceedings.colm.cc/paper_files/paper/2026/file/c1aaf7c3f306fe94f77236dc0756d771-Paper-Conference.pdf#page=7)从流程生成可执行任务，测试遵循流程的迁移。Qwen3-4B 的整轨迹 GRPO 在留出任务 54.5，逐步奖励 PPO 为 47.4。后者在 FlowBench 也有自己的优势。算法和奖励同时改变，不能判定哪种奖励更好。作者明确排除了需要用户调用工具的电信域。要给普通整轨迹训练相同数据、相同调用预算，避免把任务构造的增益记在新算法名下。

[原题的 32 组四题](benchmark-dependency-audit.md#32-组四题怎样配平训练经历)能直接检验这一点。令 Wi-Fi 通话和接入点故障各出现一次，缺短信和缺存储权限各出现一次，可以固定搭配，也可以交叉搭配。两边训练各 32 题，作者参考动作各 160 次。先改变搭配再测未见背景，保留不刻意配对的普通采样组。由此能检验用回执和记住常见故障组合这两种解释。不能预先保证 32 道题足以让模型学会。


## 最接近的工作已经做到哪一步

### 能否把问题缩成一次结束检查

只问智能体会不会过早报喜，可能在错误的地方花预算。[Advani，§3 表 1 与留域评估，作者标为 ICML 2026 FAGEN 工作坊](https://arxiv.org/html/2606.09863v1)在电信域 4,050 次运行中记录 442 次失败，只有 15 次归入错误宣告成功。这衡量的是对外承诺。转人工、反复做无效检查和已成功又被改坏是不同事件。这与[六组配对记录](benchmark-dependency-audit.md#公开轨迹里这件事发生过吗)一致，不能假定拦住最后一句就能挽回大多数错误。

以下按预印本看待。[Done, But Not Sure，v4，§3–4](https://arxiv.org/html/2605.08747v4)分开记录环境中已经完成和模型是否据此做出承诺，能捕捉做对后仍不肯停的情况。[When May an Agent Stop，§3–4](https://arxiv.org/html/2608.23623v1)要求拿出可检查的完成证据。我们可以利用原生工具直接复测，测出“报告还差什么”“实际补了什么”和“最后仍然有效”各自的比例。知道没做好与知道怎样做好之间还隔着一次行动选择。

### 成果能否归给识别依赖

[ProSPECT，预印本，§4、表 3](https://arxiv.org/html/2612.12854v1)显式跟踪进展并用于纠错。Qwen3-8B 去掉恢复时的状态信息，WebShop 违规检测 F1 保持 76.97%，成功率从 52.0% 降至 44.4%。τ² 汇总列从 33.81% 降至 29.86%，不宜解作电信单域效果。外部维护哪项已经完成，以及只在请求结束时反馈是否通过，都应先与原系统实测。若它们解决问题，系统改进就有价值，暂时没有必要为同一错误训练模型。

[StateAlign，预印本，§2–4、表 2 和附录](https://arxiv.org/html/2611.16304v1)已经造出成对状态，让模型区分直接做、问用户、先查工具、不能做和结束。训练还检查执行后继续还是停止，并利用固定参考模型给行动打分。其 8B 模型在构造数据上，BFCL 仅结果奖励为 53.0 ± 0.9，完整方法为 55.2 ± 1.3。不能把构造数据相对原始数据的全部差距算给对比信号。现有工作已经覆盖“构造状态对，判断下一步是否还要做”。还值得核实的是，在有真实状态变化、顺序不唯一的原题中，行动模型自己产生的成功回执之后，有多少位置换一种做法能改善最终交付。

[PivotOPD，预印本，图 1](https://arxiv.org/html/2609.40285v1)在 Qwen3-8B 的 111 条 ALFWorld 失败中选出 72 条有关键错误的轨迹。直接续跑成功约 8%，改首次关键错误约 59%，保留错误、指导随后两步约 58%。指导量不同，挑选错误又用了环境内部状态。这个结果支持测修复空间，没承诺任意失败都有两个可用的动作。[Repairs for Whom，v2，§4](https://arxiv.org/html/2610.38610v2)和[作者复算](https://github.com/lyj20071013/repairs-for-whom/blob/60cd8d52087ecbb839d596bc8ebcd212906dacc0/experiments/out_612/report_612.md)还显示，在固定 60 条失败和候选后，用目标 7B 自己的后续表现选修复，比用 14B 替它选平均多获 25.5 个百分点。检验时要让实际部署的模型接着做，并换采样再验一次。

### 会不会只是两次采样比一次容易成功

[PCCC-RL，v2，§3](https://arxiv.org/html/2606.05263v2)已经在取证任务从同一前缀重放行动并比较后续结果。[PaRe，表 2](https://arxiv.org/pdf/2612.07066v1)用轨迹快照重分配采样，[SIPO，§4.4](https://arxiv.org/html/2609.34805v1)讨论选择采样带来的偏差。再加上 TRACE，单凭恢复快照、增加分支或挑出有胜负的样本，难支持新方法的贡献。

小实验要记三本账。第一，每百次工具调用能遇到多少次局部成功但总目标仍失败。第二，其中多少次基模能提出不同的可行动作，并在重新续跑后仍有差别。第三，把相同计算用来从头多跑、在普通位置或报错后续跑，各自可以多完成几题。不能把挑出的最佳分支算成一次部署的成功率。若只有定位价值，就保留诊断，删去训练算法主张。

### 哪些旧设想还有可直接使用的题

| 想保留的问题 | 已经有的依据 | 一次能否证伪的检查 |
| --- | --- | --- |
| 缺资料先问，拿到后能否完成原请求 | [When2Call，NAACL 2025](https://aclanthology.org/2025.naacl-long.174/)区分提问、调用和其他回答。[BFCL，ICML 2025](https://proceedings.mlr.press/v267/patil25a.html)提出函数调用评测。现在的 [v4 数据和运行器](benchmark-dependency-audit.md#bfcl-的同题配对)须另核 | 先比第 15、107 和 114 题，排除用户改口。把固定补充消息之后仍丢掉原操作与没有正确提问分开。若只差一个显眼的参数，限于参数执行 |
| 做完两支后能否用对两份回执 | [SafeActBench，预印本，§4–5](https://arxiv.org/html/2610.07753v1)同时检查信息收集与影响后续的调用。[V3 的 64 题](benchmark-dependency-audit.md#回执能否直接填上)支持查多个具名值的来源 | 先让程序只用当前可见的工具说明和成功回执补值。若它足够，保留接口诊断。不能把“查齐再做”违反不了规则的题当作交错规划的证据 |
| 上游变化后哪些结果必须重做 | [SkillHorizon，预印本，§3–4](https://arxiv.org/html/2610.14966v1)提供[工作流](https://github.com/HKUST-KnowComp/SkillHorizon/blob/1749e7439fdafb75426d7bfecbd4b657509ebe1c/manifests/FinanceOps.json)、[执行语义](https://github.com/HKUST-KnowComp/SkillHorizon/blob/1749e7439fdafb75426d7bfecbd4b657509ebe1c/src/skillhorizon/dataflow_v5/runtime.py)与[可行解](https://github.com/HKUST-KnowComp/SkillHorizon/blob/1749e7439fdafb75426d7bfecbd4b657509ebe1c/src/skillhorizon/dataflow_v5/witness.py) | 先找原题中确会让一部分下游结果失效的合法写入，同时保留一路仍有效的结果。没有实际触发和可见提示就只作为环境候选 |
| 模型是否早已选定后续路线 | [Hanna 与 Ameisen，ICLR 2026，§2、4–5](https://proceedings.iclr.cc/paper_files/paper/2026/hash/1e88850d283305af8cba1ec8ed2f4cae-Abstract-Conference.html)在生成词语时干预内部表示。[DeCostanzo 等，预印本，§5](https://arxiv.org/html/2612.17960v1#S5)发现冠词本身能传递大部分后续效应 | [已有核对](../DISCUSSION.md#模型何时决定调用哪个程序)解释了为什么先看行为。移除训练时的辅助信息后再测行动。只要旧回执还在，模型就可能临场读出来。两类结果都不能单独定位内部计划 |

[LoopTool，ACL 2026](https://aclanthology.org/2026.acl-long.968/)提供多轮工具训练的另一条数据路线。[Asking Earns Nothing，预印本](https://arxiv.org/html/2610.04429v1)和 [CAREFUL-Bench，预印本](https://arxiv.org/html/2611.02978v2)提醒我们核清提问究竟会不会得到有用回答、保守地少做是否反而得高分。它们不能代替对当前判分器的核查。


## 原清单逐篇核对

下表按研究问题重排。编号按原清单首次出现的顺序，前 25 篇来自编号主题，后 11 篇来自补充表。链接指向本次所读原文或正式出版入口。章节、表和代码列表示实际核过的部分，未逐行审读全文或复现作者训练。

出版情况单独核对。10 篇有正式论文集入口。另有 4 篇在 [NeurIPS 2026 会议下载页](https://neurips.cc/Downloads/2026)核到题名，技术细节按链接版本。1 篇是作者标注的 COLM 工作坊，1 篇是作者自报 ACML 接收，余下 20 篇在这里按预印本处理。未找到独立发表记录不等于未获接收。“会议表”不提供录用类别、口头报告或最终版本的保证。

### 评测到底测到了什么

| 编号与原文 | 读到的发现或主张 | 对本项目的约束 |
| --- | --- | --- |
| 01 [Benchmarking the Residual](https://arxiv.org/html/2607.27283v1#S3)，观点预印本 | §3 提议先用匹配的短任务估算普通局部错误能解释多少损失 | 没有替我们测出剩余差距。能分支、重试时不能直接相乘 |
| 02 [The Long-Horizon Task Mirage?](https://arxiv.org/html/2604.11978v1#S3.SS1)，预印本 | §3.1 区分增加串行要求与组合独立工作，关注最低必要操作 | 多项故障同时增加工作量。不能称为更远的前瞻 |
| 03 [Rethinking Task Success for Embodied LLM Agents](https://arxiv.org/pdf/2611.38531v1#page=3)，预印本 | 表 1、Lookout 实验。50 步下，按训练频率搜索、读观察或动作菜单的 Patrol 能过 ALFWorld 134/134 | 本项目上限 30 步。借用菜单与规则对照，不搬上限 |
| 04 [EnvProbe](https://arxiv.org/html/2606.31422v3#S4.SS2)，预印本 | §4.2 和[生成器](https://github.com/Hik289/Environment-reduce-error/blob/07c01926c9d6514495c770124844fdd08db9b9b5/src/environments/tool_dag_world.py#L41-L67)中，工具前置来自更小编号。按号调用能覆盖[静态 S1](https://github.com/Hik289/Environment-reduce-error/blob/07c01926c9d6514495c770124844fdd08db9b9b5/src/environments/__init__.py#L64-L72)的顺序要求 | 先跑固定顺序。不能推至所有动态设置 |
| 21 [SkillHorizon](https://arxiv.org/html/2610.14966v1#S2)，预印本 | §2、附录与[清单](https://github.com/HKUST-KnowComp/SkillHorizon/blob/1749e7439fdafb75426d7bfecbd4b657509ebe1c/manifests/FinanceOps.json#L365-L400)有结算时撤回证据，旧结果部分失效 | [参考程序](https://github.com/HKUST-KnowComp/SkillHorizon/blob/1749e7439fdafb75426d7bfecbd4b657509ebe1c/src/skillhorizon/dataflow_v5/witness.py#L65-L84)能按来源更新。须比较显式版本追踪，不能把参考程序能见的字段都算成模型输入 |
| 26 [SWE-CoWork](https://arxiv.org/html/2611.20218v1#S6.SS2)，预印本 | §6.2 表 3，提前给需求后 GPT-6-Astra 的 F2P 从 62.91% 升至 78.84%，全过仍为 8/101 | 同时报局部和终局。不能把不同指标的差额当作因果分解 |
| 27 [OptionWorld](https://arxiv.org/html/2610.28491v1)，预印本 | 主文失败分析，六系统各三次运行，2,096 次失败中 1,038 次在限期前取得指定主要事实 | 已取得不代表理解，更不保证信息充分。可以单查执行，而非只测检索 |

### 比较哪些状态和行动

| 编号与原文 | 读到的发现或主张 | 对本项目的约束 |
| --- | --- | --- |
| 05 [G2PO](https://arxiv.org/html/2606.22995v2#S4.SS1)，NeurIPS 2026 会议表 | §4.1 按图上价值变化归因。[算法](https://github.com/Nala-YN/G2PO/blob/b8ffaf56ad241ce73507908e6ed30209cafd324d/g2po/core_g2po.py#L76-L97)与 [ALFWorld 适配](https://github.com/Nala-YN/G2PO/blob/b8ffaf56ad241ce73507908e6ed30209cafd324d/agent_system/environments/env_manager.py#L132-L179)可用菜单与先前锚点补当前观察 | 先复原实际分组键。[本地观测冲突](../experiments/task-composition/README.md#在整批记录里有多少例)没有直接测其训练错误率 |
| 06 [GiGPO](https://proceedings.neurips.cc/paper_files/paper/2025/file/420c9f777c0b4f78d515e53cf74d58b2-Paper-Conference.pdf#page=5)，NeurIPS 2025 | §3、表 1。同题重复状态分组，复用自然采样结果 | 同前缀续跑要证明值得额外成本。先报[自然匹配](https://github.com/langfengQ/verl-agent/blob/20bd331bdbc9026a5668e11362178e10ab7400c8/gigpo/core_gigpo.py#L163-L181)的覆盖率 |
| 07 [GraphGPO](https://proceedings.mlr.press/v306/cheng26e.html)，ICML 2026 | 表 1、6 和[构图实现](https://github.com/langfengQ/verl-agent/blob/20bd331bdbc9026a5668e11362178e10ab7400c8/recipe/GraphGPO/core_graph.py)。以成功路径图距离归因。在广告概率 0.6、每次两条的 WebShop 中，原文匹配 74.22，向量匹配 78.26 | 表面不同被拆散与表面相同被误合并是两个方向。后者需要历史条件对照 |
| 08 [BEACON](https://proceedings.mlr.press/v306/wang26jm.html)，ICML 2026 | 表 2、附录 C、[匹配实现](https://github.com/ZJU-REAL/BEACON/blob/c88af45736b0a178106bc14ea89603ff02d8b222/migpo/core_migpo.py#L59-L95)。里程碑优于随机切段，仍需整题奖励 | 参考轨迹与判分状态是额外信息。强对照应拿到相同的训练信息 |
| 09 [BLPO](https://arxiv.org/html/2611.03005v2)，预印本 | 表 4，ALFWorld 域外列中同题 81.97、去进度项 83.53、完整 91.54。[手写键](https://github.com/Tdadada/BLPO/blob/7ebf07971c4eed955c080e652c52776ca60eb710/blpo/keys.py#L64-L92)含持有与已放件数 | 手写进度能否跨任务迁移需另测。不能当作自主发现条件的结果 |
| 10 [DeMem](https://arxiv.org/html/2605.10870v1#S3.SS3)，NeurIPS 2026 会议表 | §3.3 定理 1 在其设定下要求同组所有决策情境的可接受动作集合有公共交集 | 两两相交未必整体相交。终态不同也未必需要改动作 |
| 11 [MemCredit](https://arxiv.org/html/2611.15600v2)，预印本 v2 | §3 和实验按当前状态、参考上下文与策略估计一条记忆的边际作用，再训练选择器。部署不改原策略 | 能改善历史供给。要检验本项目的参数学习，须在同样完整的历史下比较 |
| 12 [When Harnesses Lose the Signal](https://arxiv.org/html/2610.00372v1)，预印本 | §5 表 2。总分析 67 题，其中 65 题双方都实际执行刷新。真刷新减遮挡刷新为 +3.08 个百分点，95% 区间 [−4.62, 10.77] | 多一次交互就有可能恢复。区间跨零也不表明信息无用 |
| 28 [ProSPECT](https://arxiv.org/html/2612.12854v1)，预印本 | 表 3 可分别移除检测与恢复时的状态信息 | 评估复查、复查后的下一步和最终交付。外部维护状态不等于训练行动模型 |
| 29 [Executable Prefix Values](https://arxiv.org/html/2610.17633v1#S6.SS7)，预印本 | §6.7 中可定位的 47 条代码任务轨迹里，35 条最大估计跌幅在第一次编辑之前或当时 | 失败位置依赖后续策略和重建质量。不能拿筛选子集作总体发生率 |

### 计划和训练信号从何而来

| 编号与原文 | 读到的发现或主张 | 对本项目的约束 |
| --- | --- | --- |
| 13 [HiPER](https://proceedings.mlr.press/v306/peng26h.html)，ICML 2026 | §3、表 2。显式计划执行的优势随 PPO、GRPO 而变 | 分开报告系统结构与学习信号，不能用基模提示效果预判后训练 |
| 14 [StraTA](https://arxiv.org/html/2605.06642v2#S4.SS2)，NeurIPS 2026 会议表 | 表 5、[实现](https://github.com/xxyQwQ/StraTA/blob/4d31bb79c16ee0dae350bc85a412575c4e291116/rllm/workflows/strata_workflow.py#L406-L418)。每题四策略、各八条执行。3B 的 ALFWorld 取较好一半为 88.6，取平均为 85.0 | 奖励存在成功路径与奖励稳定执行不同。需按一次自主执行复评 |
| 15 [PivotOPD](https://arxiv.org/html/2609.40285v1#S2)，预印本 | §2 图 1。保留错误、纠正接下来两步也能救回部分失败 | 隐藏状态与教师干预不作主测试。优先找能在已有错误后恢复的行动 |
| 16 [Repairs for Whom?](https://arxiv.org/html/2610.38610v2#S4)，预印本 v2 | §4 和[候选复算](https://github.com/lyj20071013/repairs-for-whom/blob/60cd8d52087ecbb839d596bc8ebcd212906dacc0/experiments/out_612/report_612.md#L9-L15)表明挑修复的人和执行的人换掉会变结果 | 学生单独复评。教师当下觉得好不等于学生能收尾 |
| 17 [EAGLET](https://aclanthology.org/2026.acl-long.597.pdf#page=7)，ACL 2026 | 表 4 固定 GPT-4.1 执行。ALFWorld 未见集完整 83.6，删冷启动 74.6 | 删去整个阶段同时减少数据和训练量。只训练规划器列为系统对照 |
| 18 [SDPO](https://proceedings.mlr.press/v306/hubotter26a.html)，ICML 2026 | §3–4 让同一模型看到额外反馈或成功示范，给原回答提供词元级分布目标 | 成功示范可能靠后续纠错。单独检查失败后哪段值得模仿 |
| 19 [SCoRe](https://proceedings.mlr.press/v306/lyu26j.html)，ICML 2026 | Lyu 等的学生蒸馏，§3–4 用 72B 教师在学生访问的状态纠正，再交还学生 | 同位置用学生自己采样作对照，计教师和后续执行成本。此处指该文的 SCoRe |
| 20 [GCPO](https://arxiv.org/html/2605.11461v2#S3.SS2)，NeurIPS 2026 会议表 | §3.2 在推理答案组内估计质量与多样性的边际贡献 | 组内多样性与某一候选在同一环境下的可执行收益要分开 |
| 30 [TRACE](https://aclanthology.org/2026.emnlp-main.1610.pdf#page=9)，EMNLP 2026 | §3–4、§5.3.1 表 1。对题目和续跑位置同时分预算 | 必须固定总预算，比较参与更新的比例与部署成功率 |
| 31 [PaRe](https://arxiv.org/pdf/2612.07066v1)，预印本 | §3、表 2。选轨迹快照重采。作者 100 步配置下 Avg@3 从 0.302 到 0.313 | 快照选择已有先例。还要核对恢复开销和必需的分项判据 |
| 32 [SIPO](https://arxiv.org/html/2609.34805v1#S4.SS4)，预印本 | §4.4 讨论树内选取与次序统计量带来的偏差 | 同一批续跑既用来挑赢家又用来报效果会偏高 |
| 33 [PCCC-RL](https://arxiv.org/html/2606.05263v2#S3)，作者标为 [ACML 2026 接收](https://arxiv.org/abs/2606.05263) | §3 同前缀比较行动，并用抽查概率校正预测值 | 若只挑局部成功后的失败去续跑，结论只适用于该条件。未独立核到正式出版页 |

### 能否推到其他任务或内部机制

| 编号与原文 | 读到的发现或主张 | 对本项目的约束 |
| --- | --- | --- |
| 22 [Transformers Struggle to Learn to Search](https://proceedings.iclr.cc/paper_files/paper/2025/file/28d43a64147bf94921041599efdf791d-Paper-Conference.pdf#page=4)，ICLR 2025 | §3 图 2，图中下一跳所需的前瞻深度与训练覆盖有关 | 图是显式输入，不能直接对应工具回合数 |
| 23 [The Depth Ceiling](https://arxiv.org/html/2604.06427v1#S4)，预印本 | §4，部分模型发现策略的训练深度低于学到后可执行的深度 | 浅题到深题可作数据对照，不能据此假设真实任务有同一深度上限 |
| 24 [Xi 等，Can RL Improve Generalization?](https://arxiv.org/html/2603.12011v1#S5)，预印本 | 表 3，Qwen2.5-7B-Instruct 在 SearchQA 训练后，WebShop 的 avg@8 从 28.59 到 47.07，ALFWorld 从 26.56 到 16.75 | 每个留出族单报，展示退化，不能只取平均 |
| 25 [Mehta 等，Cross-Benchmark Generalization](https://arxiv.org/html/2608.00181v1#S6)，作者标为 COLM 2026 工作坊 | §6，Qwen3.5-122B-A10B 在 363 个任务上经 SFT 和 RL，两个软件评测有正迁移。Toolathlon 参与早期模型选择 | 整套训练相对原模型的正例，不证明小模型单种奖励足够 |
| 34 [RAP](https://aclanthology.org/2023.emnlp-main.507.pdf#page=4)，EMNLP 2023 | §3–4 结合模型预测与外部树搜索 | 可以测多算几次的价值，不能计为撤掉搜索后的参数能力 |
| 35 [Measuring Faithfulness in Chain-of-Thought Reasoning](https://arxiv.org/pdf/2307.13702#page=5)，预印本 | 干预中间文字后，不同任务上的答案依赖程度不同 | 自述曾打算复查不能代替实际动作 |
| 36 [Mixture-of-Depths](https://arxiv.org/html/2404.02258v1#S3.SS4)，预印本 | §3.4 固定预算下选择各层参与计算的词元 | 动态计算路由本身不能证明前瞻或分支比较 |

## 查到什么程度可以开始

这轮改变最大的是题目的选择。原先希望用两道原题迫使模型反转准备顺序。现有本地轨迹能说明判分、工具动作和最终成绩可能分离，尚未给出这样一对题。电信域提供了另一种直接可查的差别。相同目标、相同修复后，能否结束取决于其他故障，失败后还能向环境查明原因。两种研究问题不能混用证据。

发表和团队按论文首页分别核对。[τ²-Bench](https://proceedings.mlr.press/v306/barres26a.html)有 Sierra、多伦多大学与 Vector Institute、普林斯顿大学作者。[InfoPO](https://proceedings.mlr.press/v306/kong26g.html)列有北京大学、DeepWisdom、香港科技大学（广州）和蒙特利尔大学。[BEACON](https://proceedings.mlr.press/v306/wang26jm.html)来自浙江大学与百度。[TRACE](https://aclanthology.org/2026.emnlp-main.1610.pdf)来自清华大学与腾讯。代码链接只表明相关部分可读，不保证与最终论文实验完全一致。

资源量级也会改变第一轮设计。BEACON 附录 C.3 写明 8 张 A100 80 GB，每轮 16 个提示各采 8 条，训练 150 轮，ALFWorld 和 ScienceWorld 约 10 小时量级。另有一份[τ² 电信域 4B 模型卡](https://huggingface.co/MANGSEOK123/qwen3-4b-tau2-telecom-grpo)自报用 74 题、6 张 A100 80 GB 和模拟用户，改过提示和奖励。它是工程线索，不能据此估计本项目 Solo 的预算。第一项验证只需工具环境，先别复现整套训练。

检索截至 2026-12-16 UTC。先对照项目原有[调研索引](README.md)与指定清单，再按题名、作者、同机制关键词从 arXiv、PMLR、ACL Anthology、NeurIPS、ICLR、COLM、OpenReview、作者仓库和评测发布页追查。相邻检索包括 `multi-fault troubleshooting`、`task completion premature termination`、`progress tracking error recovery`、`tool use missing parameters`、`paired task states`、`trajectory branching credit assignment`、`state matching`、`counterfactual replay` 和 `cross-benchmark transfer`。以本文能影响的实验选择为界，未做全库穷尽检索或论文间效果汇总。

仍有两项影响新颖性、暂未核到全文的线索。一个是 [State-Grounded Credit Assignment for Dual-Control Tool Agents](https://openreview.net/forum?id=39K1xGfbLb)，另一个是 [What Makes Two States the Same?](https://openreview.net/forum?id=UutWRcG1RQ)。这里只作追查入口，不据题名描述其方法。准备声称训练算法有新意之前要核对是否已在相同环境和相同位置设置过对照。目前没有声称首创。下一件能改变判断的事是跑通原环境的四个确定性检查，再观察目标基模是否重复出现同类可修复失误。

实验设计中的配对、分组和重复计数参照 K-Dense 的 experimental-design 技能，工具出处见 [Kassis 等，Scientific Agent Skills，2026，v2](https://arxiv.org/abs/2609.00065v2)。它不提供本项目的实证结果。
