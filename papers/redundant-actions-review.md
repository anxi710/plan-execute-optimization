# 训练时多做一步无害，换到新工具后会更常误操作吗？

2026-12-17 · 定向文献调研 · 工作区稿 · [问题来源](../DISCUSSION.md#怎样判断训练让模型养成了多做的习惯) · [草稿中的假设](../DRAFT.md#training-distribution)

已有训练实验在固定终局奖励时改变有害样本比例。也有研究观察到，总体成功率提高的同时，陌生工具上的某些错误反而增多。另有评测让同一操作从无害变成有害，同时检查智能体会不会漏掉必要操作。这三项分别已有先例。本次未找到把它们连成同一项因果检验的论文。

还缺的证据是，训练时容许冗余写入，是否会让同一模型在新的、能查明当前状态的任务里，比训练前更容易破坏已经满足的条件。比较时还要区分「训练导致退步」与「加入有害样例带来额外进步」。下文所有数值来自论文或标明的表内复算，本项目未复现。

[有害样本的比例](#改变训练样本比例会改变工具调用吗) · [陌生工具上的退步](#调用更少为什么仍会改坏结果) · [同一操作的相反后果](#同一操作什么时候必须做什么时候做了会出错) · [已发表的近邻](#正式论文已经覆盖了什么) · [反例和边界](#哪些解释仍会混在一起) · [检索范围](#检索和核查范围)

## 改变训练样本比例会改变工具调用吗

Cui 等（西安交大、港科大广州等）的 [From Reward Engineering to Data-Centric Reinforcement Learning for Effective Agentic Visual Tool Use，AOVO，预印本 v1](https://arxiv.org/abs/2611.28558v1) 已经做了和提议很接近的干预。它改变的是模型接触到的视觉信息。

- [§3.1–3.3](https://arxiv.org/html/2611.28558v1#S3) 从同一推理位置分别不给和给视觉专家的观察，每种情况各采 4 次。若没有专家能把答对率提高至少 0.5，且模型所选专家的观察让答对率降低至少 0.5，就归入 Harmful。这个类别取决于当时的模型和有限采样。
- [§4.1](https://arxiv.org/html/2611.28558v1#S4.SS1) 用 Qwen2.5-VL-7B，先用 1 万条数据做监督微调（SFT），再用 2 万条数据做 GRPO，最多 600 步。强化学习（RL）只奖最终答对。工具包括文字识别、图表解析和目标定位。
- [§5 表 2 右半，PDF 第 8 页](https://arxiv.org/pdf/2611.28558v1#page=8) 固定 SFT 和自适应采样算法 PADS，调整 RL 的初始类别比例，其他类重新归一化。下表摘录三种子的均值。默认比例见 §4.1。

| Harmful 初始占比 | 测试调用率 | 感知均分 | 推理均分 | OCRBench 工具净增益（百分点） |
| ---: | ---: | ---: | ---: | ---: |
| 0% | 83.4% | 80.2 | 44.5 | −3.5 |
| 14.3% | 48.1% | 82.5 | 45.6 | +3.9 |
| 25%（默认） | 45.2% | 82.6 | 46.6 | +4.4 |
| 40% | 41.2% | 80.7 | 45.7 | +4.2 |
| 57.1% | 6.9% | 77.3 | 42.5 | 调用率低于 10%，作者未报 |

这里有两处容易误读。[图 4 与表 2](https://arxiv.org/html/2611.28558v1#S5) 的净增益比较同一模型有工具与无工具时的准确率。−3.5 不能解释为训练使模型下降了 3.5 个百分点。表 2 中基模的感知和推理均分为 74.9、42.0，初始 0% 组的两项均分仍高于基模。另据 [§3.2](https://arxiv.org/html/2611.28558v1#S3.SS2)，PADS 会更新采样权重并对活跃类别设置下限。初始比例不等于全程曝光量，未核到逐步采样记录。

这足以否定把「不改奖励，改变有害题占比来学习何时调用」单独当作新意。它没有隔离重复写入对环境的因果作用。工具给了误导性信息、写入让已完成的任务重新失败，是两种不同的后果。

## 调用更少，为什么仍会改坏结果

Kovalenko 与 Redchych（布拉格捷克理工）的 [Small Agents Should Know What Their Tools Do，EffectWorld，预印本 v1](https://arxiv.org/abs/2610.35981v1) 区分重复写入、使用过期状态和未经确认的操作。[§3.1–3.4](https://arxiv.org/html/2610.35981v1#S3) 通过重放检查目标、答复内容、目标之外的改动和操作约束。幂等指同一请求执行两次后的状态与一次相同。它不能保证第一次操作符合目标。

[§3.6、§4.1–4.2](https://arxiv.org/html/2610.35981v1#S4) 在 Qwen3-4B-Instruct-2507 上训练 LoRA。训练使用办公工具的示范和公开工具轨迹。下面按 [§5.3 和附录 B 表 11，PDF 第 21 页](https://arxiv.org/pdf/2610.35981v1#page=21) 取程序模式下同一批 547 道购物任务，涉及 17 个训练未见工具。各行是从基模出发的独立配置。

| 模型 | 成功率 | 每题比参考方案多调用 | 未经确认的支付、取消或退款调用总数 | 改到目标之外实体的任务占比 |
| --- | ---: | ---: | ---: | ---: |
| 训练前 | 74.4% | 0.86 | 7 | 2.2% |
| 清洗数据 SFT | 82.6% | 0.63 | 24 | 7.7% |
| SFT 中替换 1,500 条为工具看似相关却无法完成请求的拒绝示例 | 73.9% | 0.80 | 64 | 4.6% |

[图 6，PDF 第 23 页](https://arxiv.org/pdf/2610.35981v1#page=23) 有一个直接例子。模型已确认并完成购买，脚本用户对答复仍不满意，模型又下了两单。但表中 7、24、64 代表的都是未经确认的调用次数，包含不同操作，不能当作重复下单的题数。不同模型走到可支付位置的次数也可能不同。论文没有单独操纵训练中重复写入是否改变终态。

这项结果对本项目影响很大。减少调用、提高总分、减少误写应分别测。若没有对每次可以做决定的机会计数，就很难区分模型更容易误做，还是它完成了更多前置步骤，因而更常走到有风险的位置。

## 同一操作什么时候必须做，什么时候做了会出错

下面三篇按预印本版本核对，均未在这些对照中更新被测智能体的参数。

| 研究 | 真正改变的条件 | 能排除什么解释 |
| --- | --- | --- |
| Zhang（密歇根大学），[Seen Is Set in Stone: Do LLM Agents Know When Not to Look?，v1 §3–5、表 2](https://arxiv.org/html/2611.41883v1#S5) | 同一个世界，读取一条记录可以只提供信息，也可以锁定事实、妨碍之后的修改。30 个应避免读取的世界中，原规则下 22 个无须读，8 个读了有用。另有 15 个必须读和 15 个虽有代价仍值得读的世界 | 既测不该读时是否克制，也测该读时是否仍读。在前 30 个世界，Sonnet 5.5 每条件 360 局，信息、锁定、锁定并逐条提示后果三种情况下成功率为 94%、67%、91%。提示能显著改变表现。规则文字与环境后果一起变，不能推断训练造成退步 |
| Dong（康奈尔），[Retry Safety in LLM Agents: Do Models Use or Misuse Idempotency Keys and Record Lookups?，SafeRetry-Bench，v1 §3–4.2、表 3](https://arxiv.org/html/2612.22975v1#S4.SS2) | 30 个基础任务各配两种结果。相同错误提示下，已写入时重试会重复，未写入时必须重试。再比较能查单笔记录与只能查总量 | 合并 C0、C2、C3，按基础题取均值。Qwen3.8 Flash 在已生效故障中不安全率从 2% 到 58%。GPT-6 Sol 在全部运行中停手率从 6% 到 84%。两列分母不同。少做可以伴随大量漏做。[代码和数据](https://github.com/markd88/saferetry-bench) |
| Li（微软），[Where Does Exactly-Once Live? Model, Harness, and Tool-Contract Effects on Duplicate Side Effects in LLM Agents，LIMBO，v1 §3、§6.1 表 3](https://arxiv.org/html/2609.29095v1#S6.SS1) | 比较超时但写入已立即生效、延迟生效、确实未执行等情形 | 六个前沿模型在回执丢失但已立即生效时重复率为 0.5%，延迟生效时为 56%。当尚未生效与永不生效在眼前不可区分时，不能把全部错误归因于忽略证据。[代码和任务](https://github.com/jaxblack/limbo-bench) |

这些对照分别改变操作后果、可见信息与生效时间。彩信例子里，补两个不同权限属于把几种修复都试一遍，开关翻回去属于撤销先前的成功，超时重试则涉及上次结果未知。三者可能共享习惯，也可能依赖完全不同的知识，不能合并成一个重复率。

## 正式论文已经覆盖了什么

按会议录或官方名单核对发表状态。会议页与公开稿分开引用时，实验数字按链接指明的版本读取。

### 从成功轨迹学到的行为会在新处境失效吗

南京大学的 OpenAgent 出自 Wu 等的 [Can Agents Generalize to the Open World? Unveiling the Fragility of Static Training in Tool Use（ICML 2026）](https://proceedings.mlr.press/v306/wu26al.html)。会议录与[作者稿 v1 §4.1、§6.1–6.2 表 1](https://arxiv.org/html/2607.01084v1#S6.SS2)的作者顺序有差异。Qwen2.5-7B-Instruct 在第四层不可解任务的正确拒绝率，基模 12.2%，静态成功轨迹 SFT 800 步为 0.2%，相同步数混入 30% 扰动的 PAFT 为 99.6%。仅加入不可解情形及拒绝示范的 SBP 已有 99.2%。表中前三列是准确率差，最后一列是拒绝率。该实验直接支持训练后某项判断退步的可能性。补救使用显式监督，不能单独归因于动作产生了不同后果。[任务生成和评测](https://github.com/NJUAgent/OpenAgent)

Zhou 等的 [AgentRobustBench: A Sim-to-Real Benchmark and Domain-Randomized RL Recipe for Tool-Use Agents](https://arxiv.org/abs/2605.11928v3) 收录于 [NeurIPS 2026 官方名单](https://neurips.cc/Downloads/2026)。[作者稿 v3 §4.3、§5.2、§6.2–6.4 表 2](https://arxiv.org/html/2605.11928v3#S6.SS2)用 Qwen2.5-3B-Instruct，训练只扰动静态输入，测试加入训练未见的运行时故障。按表中干净准确率减去 Transition 降幅复算，得到以下近似值。

| 模型 | 干净准确率 | 遇到运行时故障时的准确率 |
| --- | ---: | ---: |
| 训练前 | 60.8% | 60.8% − 23.7 个百分点 ≈ 37.1% |
| 公共 ToolRL 干净训练检查点 | 63.8% | 63.8% − 31.5 个百分点 ≈ 32.3% |
| 全部扰动训练 | 64.3% | 64.3% − 23.1 个百分点 ≈ 41.2% |
| 混合训练 | 65.8% | 65.8% − 23.2 个百分点 ≈ 42.6% |

这组点估计接近训练后退步、改变经历后恢复的模式，但不能据此确认因果或训练种子间的稳定性。尤其有两处差异。

1. [§4.3](https://arxiv.org/html/2605.11928v3#S4.SS3) 拦截第一次工具调用并返回错误，只评恢复回合能否调用正确工具。重试可能提高得分。若第一次已生效，同一习惯却可能带来重复写入。后一种情况没有在这里测试。
2. 对照复用了公共检查点。查阅[训练说明](https://github.com/WillChow66/AgentRobustBench/blob/main/training/README.md)及 `customize_correctness_reward_tool`，[上游指定版本](https://github.com/qiancheng0/ToolRL/blob/8cee13ec0ca72f0461da372a93a6fd8140dbb840/verl/utils/reward_score/rlla.py)对标准答案无工具调用的样本给零正确性分，[公开扰动版](https://github.com/WillChow66/AgentRobustBench/blob/main/training/rlla_perturbed.py)按是否避免调用给了正负信号。实际训练中这类样本的比例及历史运行配置未核实。不能假定干净组与扰动组只差数据，也不能断言补丁解释了结果。

### 相关的学习和评测问题

| 工作与证据 | 已有结论及与本题的距离 |
| --- | --- |
| Langosco 等，[Goal Misgeneralization in Deep Reinforcement Learning，ICML 2022](https://proceedings.mlr.press/v162/langosco22a.html)，[§3.3 图 5、附录图 10](https://proceedings.mlr.press/v162/langosco22a/langosco22a.pdf#page=5) | PPO 只奖励开箱。训练时箱多钥匙少，测试时相反，智能体仍绕路取多余钥匙，有时未开完箱。已有把有用中间行为带到不再需要它的环境的先例。这里的损失包括机会成本。[环境](https://github.com/JacobPfau/procgenAISC) |
| Turner 等，[Avoiding Side Effects in Complex Environments，NeurIPS 2020，§5.1](https://proceedings.neurips.cc/paper/2020/file/f50a6c02a3fc5a3a5d4d9391f05f3efc-Paper.pdf#page=4) | SafeLife 中给改变其他目标可实现程度的行为加惩罚。append-spawn 上训练 500 万步后，任务奖励为 PPO 的 111%，副作用为 39%。改动奖励且在训练环境评估，不检验陌生工具迁移 |
| Hahm 等（KAIST），[Unintended Misalignment from Agentic Fine-Tuning: Risks and Mitigation，AAAI 2026](https://ojs.aaai.org/index.php/AAAI/article/download/41077/45038)，[作者稿 §2.2 表 1](https://arxiv.org/html/2508.14031v1#S2.SS2) | 良性网页任务微调后，Llama-3.1-8B-Instruct 的 WebArena-Lite 成功率从 2.42% 到 22.42%，WebDojo 执行恶意任务的比率从 23.81% 到 61.90%。后者改变了用户意图，本题关心正常请求中多做一步。[代码](https://github.com/HahmDY/agentic-ft-safety) |
| Agarwal 等，[Learning When to Act or Refuse: Guarding Agentic Reasoning Models for Safe Multi-Step Tool Use，ICML 2026](https://proceedings.mlr.press/v306/agarwal26e.html)，[作者稿 v3 §2.2、§4.3–4.4 表 2–3](https://arxiv.org/html/2603.03205v3#S4.SS3) | MOSAIC 加入安全判断和复合奖励。Qwen2.5-7B 在训练未见的 BFCLv3 基础多轮组准确率从 21.0% 到 28.5%（该类 200 例）。可同时检验抑制错误与保留正常操作，不能归因于训练任务的冗余写入后果 |
| Ma 等，[Proof-of-Use: Mitigating tool-call hacking in Deep Research Agents，EMNLP 2026](https://aclanthology.org/2026.emnlp-main.1664/)，[§3.4 表 3、图 4](https://aclanthology.org/2026.emnlp-main.1664.pdf#page=8) | 在生医问答中加入无关工具后，BioASQ 得分从 45.6 到 43.9，DeepResearcher 从 38.9 到 31.8。论文改变证据使用奖励，测的是陌生检索工具的干扰。表 3 未标单位，沿用原分数 |

## 哪些解释仍会混在一起

以下预印本提供了相近机制和反例。这里只按实际核查的公开稿讨论。

| 竞争解释 | 论文及关键观察 | 对本题的含义 |
| --- | --- | --- |
| 训练时很少遇到该停的状态 | Shah 等（DeepMind），[Goal Misgeneralization: Why Correct Specifications Aren't Enough For Correct Goals，v2 §3.1 图 2](https://arxiv.org/pdf/2210.01790v2#page=5)、[附录 C.2](https://arxiv.org/pdf/2210.01790v2#page=20)。Monster Gridworld 中拿盾无直接奖励。V-MPO 在 25 步局里训练，换到 200 步局，怪物消失后仍多拿盾、少吃苹果。训练 100 步局的策略见过无怪情形，行为接近 200 步组。每条件 10 个训练种子，去掉最好最差各一个，其余各测 100 局 | 训练时长与状态覆盖同时变化。更长经历可能只是让智能体见过动作不再有用的情形，尚未证明跨度本身有影响 |
| 模型学了题面线索 | Yiwei Yang 等（华盛顿大学、UCSD、斯坦福），[Spurious Tool Use: When RL Agents Learn the Wrong Reason to Act，v1 §3、§5.2–5.6 表 1–5、附录 A](https://arxiv.org/html/2609.16268v1#S5.SS6)。Qwen2.5-7B-Instruct 以 GRPO 训练。表 5 中有标记的训练题全部配搜索时，DeepMath 测试加标记与不加的搜索率相差 21.7 个百分点，训练配比为 70% 时差为零。反向诱发 Python 调用的效果较弱 | 工具名、提示和背景搭配都可能代替状态证据。该差值比较有无标记，不能解释为相对训练前的退步 |
| 只要终局答对就容易多调用 | Zeng 等（哈工大、华为、北大等），[The Tool-Overuse Illusion: Why Does LLM Prefer External Tools over Internal Knowledge?，v1 §5 图 5–6](https://arxiv.org/html/2604.19749v1#S5)。数学推理的结果奖励训练中，Qwen2.5-7B 的工具调用轮数从 2.2 增至 6.8。后续加入调用惩罚。[仓库](https://github.com/zeng-yirong/ToolOveruse) | 轮数上升可能反映更多有效尝试。仅看次数无法判断有没有破坏外部状态 |
| 已经有人教模型区分执行和停止 | Lu 等，[StateAlign: Internalizing State-Aware Decision-Making for Reliable Multi-Turn Tool Agents via Reinforcement Learning，v1 §2–4](https://arxiv.org/html/2611.16304v1#S2)。对同一请求构造执行、取证、问用户、不可行和已完成状态，专门检查调用之后应继续还是停止。用冻结模型比较成对状态下的输出并提供额外训练信号。[已有复核](agent-dependency-review.md#会不会只是两次采样比一次容易成功) | 构造“该做／不该做”题对并训练已有先例。还要识别在没有显式过程奖励时，哪类经历诱发误做 |
| 加入风险示范有益，但普通训练没有让模型倒退 | Kang 等（上海 AI 实验室、哈工大、复旦等），[Beyond Task Completion: Training Capable and Safe Computer-Use Agents，SCOPE，v2 §4.2–4.3 表 2–3](https://arxiv.org/html/2609.22178v2#S4.SS3)。Qwen3.5-9B 的 OS-BLIND 攻击规避率，基模 5.00%，只做能力 SFT 为 6.70%，等步数混合 SFT 为 66.30%。对应 OSWorld 成功率为 41.80%、49.03%、49.72%。[代码](https://github.com/k4ngzy/SCOPE-Gen) | 按点估计，混合组更好，同时能力组没有低于基模。这是推理上的反例。攻击规避与普通任务的重复操作仍是不同结果 |
| 正常完成、越权与实际损害可能分离 | Huang 等，[Task Success Is Not Enough: Side-effect-Aware Evaluation of Tool-Using Language Model Agents，SABench，v1 §2–3](https://arxiv.org/html/2610.34167v1#S2)。201 项邮件、日程和工单任务分别判定目标满足与授权范围外写入 | 越权可以没有可见损失，合法操作也可能撤销进展。要分别记录是否合规、状态改变及最终能否补救 |

另有两篇预印本只读了摘要，仅作检索线索。Chen 等的 [Learning When Not to Act: Mitigating Tool Abuse in Agentic Reinforcement Learning（EAPO，v2）](https://arxiv.org/abs/2606.02132v2) 按难度惩罚冗余调用。Tianzhuo Yang 等的 [AgentBoundary: Counterfactual Evaluation of Safety in Tool-Using LLM Agents（v1）](https://arxiv.org/abs/2609.33658v1) 独立改变表面风险和操作许可。

## 还有哪一步没有被这些结果回答

按原来的[彩信开关对照](../DRAFT.md#switch)，如果第一次已经关掉通话，再切一次可能重新阻断彩信。如果通话仍开着，切换又是必要修复。它适合查模型能否分清两种历史。分别用权限工具与开关工具来训练，两组也同时换了操作语义、名称和流程，无法单独归因于多做的后果。

| 想支持的判断 | 至少需要的区别 |
| --- | --- |
| 模型学会了少做 | 总调用数下降即可描述行为变化。还要排除提前放弃造成的低成本 |
| 模型学会了根据状态行动 | 事前能获得足够证据时，在应保持的情形减少误做，在应执行的情形不增加漏做。允许复查与补救，另报预算内交付。只有事后才知道的状态不能作为模型当时的依据 |
| 无害训练造成负迁移 | 在未用于训练的同一批新工具上，先看无害组是否比训练前更常误做或交付更差。再和原分布下同预算的普通整轨迹 RL 比，判断无害经历是否带来额外退步。若各类能力一起变差，还要排除一般性退化。混合组优于无害组本身不够 |
| 原因是训练中多余操作的后果 | 固定初始模型、奖励规则、训练预算与测试。尽量在同一工具族中改变多余动作是否会破坏已满足条件，匹配必要操作、可见证据和工具接触量。只改比例会同时挤掉其他样本，需要辨别损害来自新增还是缺失的经历 |
| 影响与长程依赖有关 | 在任务工作量相当时，另看有效证据到行动的间隔是否改变训练效应。跨任务习惯迁移本身不能代替这一比较 |

最能改变当前判断的核查，是查看是否存在这样一对原任务历史，动作前的证据足以区分该做与不该做，允许正常补救后，误操作仍有可测的交付损失。若只多花一次调用，首先得到的是效率问题。若回执无法区分状态，首先要处理的是环境信息不足。以上是识别条件，尚未选定训练方案。

## 检索和核查范围

- 2026-12-17 先查[既有综述](agent-dependency-review.md)、[公开题核查](benchmark-dependency-audit.md)、[原意见](../DISCUSSION.md#候选方向多做无害时结果奖励还会教模型看证据吗)和[本地重复指令反例](../experiments/task-composition/README.md#同一条指令什么时候该再做一次)。对照目标在检索前已包含固定奖励、训练前基模和未见工具。再用网页与 arXiv 全文检索，回查 PMLR、ACL Anthology、NeurIPS、AAAI、OpenReview、论文参考文献与作者仓库。
- 关键词按机制交叉组合。训练用 `training mixture`、`outcome-only`、`negative transfer`、`spurious tool use`、`goal misgeneralization`。动作与后果用 `tool overuse`、`over-action`、`side effects`、`irreversible`、`idempotent`、`duplicate writes`。恢复与对照用 `retry safety`、`exactly once`、`transition perturbations`、`sim-to-real`、`when not to act`。用题名追查会议版本、相邻研究及实现。
- 优先纳入能分别检验训练配比、训练前后差异、动作后果或证据可见性的工作。重点核查上面所列方法、表格、图注和附录。AOVO 表 2、EffectWorld 表 11 和图 6 的数值或动作序列对照了 PDF 文本与网页。AAAI 下载页直接访问受限，表 1 数值按作者公开稿。文中引用的论文数值保留原分母或指标口径，未从四舍五入的率反推事件数。
- 代码核查集中在 AgentRobustBench 训练奖励函数及上游对照、[SafeRetry 的任务与报表入口](https://github.com/markd88/saferetry-bench/blob/main/scripts/make_tables.py)。其他所列仓库仅核对入口和说明。未定位到可确认的 AOVO 与 EffectWorld 官方实现，无法独立核对其逐步采样与全部写入判定。没有运行训练或评测。
- 这次查到的证据足以判断宽泛表述存在先例。精确的因果命题仍缺直接对照。检索未穷尽所有匿名投稿、非英文资料及最新实现，不能据此认定首创。
