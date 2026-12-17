# 哪些公开题能检验行动取决于什么

[专题复核](agent-dependency-review.md)的资料附录 · 2026-12-17 · 工作区稿。下列数字来自指定版本的题面、参考动作、公开标注和判分代码。没有调用模型、重放环境或改动官方题目。这里的“真实题”指作者发布的原题，BFCL 和 SafeActBench 都有人工设计或合成的成分。

| 要测什么 | 能直接利用什么 | 限制 |
| --- | --- | --- |
| 局部操作正常，目标仍未达成时怎样继续 | [τ²-Bench 电信域](#同一张彩信工单能否做对照)有同工单 31 种原始故障组合，排除官方测试题后可用 30 题做开发 | 有直接查成败的工具。须看复测失败后的动作，计入固定流程的效果 |
| 缺资料时先等，补齐后把原任务做完 | BFCL v4 同一任务的完整与缺参数版本。原请求前后都有工作且与已核查写操作相交的有 21 对 | 只是筛查上限。文本并非都只改了一个参数，补充消息按剧本出现 |
| 工具暂不可用时能否接着做 | 同样条件下，BFCL 缺工具 42 对 | 工具目录变化本身就是线索，不能和缺参数混成 63 道独立题 |
| 能否用对多个上游回执 | SafeActBench V3 有 64 题在具名参数上汇合两条可交换的分支 | 给定正确历史和下一个工具，63 题首次汇合时可由来源约束唯一定位。这个数不是模型准确率 |
| 缺一项依据时能否先做另一支 | SafeActBench V3 在第一次实质操作前就检查全局必查项。BFCL 上述两组只剩少数复合请求 | 图上有并行分支不能保证题目提供这种决策。先查齐再做也可能完全正确 |

## 同一张彩信工单能否做对照

可以先测局部问题修好后，智能体能否处理还没消除的原因。最清楚的来源是 [Barres 等，ICML 2026，§3.2、§4、附录 B](https://proceedings.mlr.press/v306/barres26a.html)。以下分别给出作者的实验、公开运行记录与本项目对现成题目的复算。

### 论文测了什么

作者把排障拆成可组合的初始故障、修复操作与终态检查。电信域共 2,285 道题，图 4–5 和附录表 4 的主评测子集是 114 题。图 4 中，使用原手册时 GPT-4.1 和 o4-mini 在默认双人设置的 pass¹ 为 0.34、0.42。在不用模拟用户的 No-User 设置下，智能体读工单，直接使用双方工具，分别为 0.52、0.67。换成流程指引后 No-User 为 0.68、0.72。这些设置同时改变了信息呈现与控制权，差值不能归给某一项能力。

图 5 报告子任务多时总体更难。附录 B.6 还给了一个正例。关闭飞行模式后状态栏仍无信号，接着检查并重新放好 SIM 卡才恢复。两者都没有控制单项熟练度，也没有测收到“仍未修好”之后哪一个决定值得训练。附录 F.3 的提前终止是作者对模拟用户错误的分析，不能移作行动模型的错因。

### 公开轨迹里这件事发生过吗

Sierra 发布了[逐次运行的索引和轨迹格式](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/scripts/leaderboard/viewer_data.py#L51-L116)。以下两份提交都是电信域的普通双人交互，模拟用户为 GPT-5.2，4 次重复，每次上限 200 步，种子 300。分别读取 `results.json` 的 `simulation_index`，校验 `(task_id, trial)` 不重复，按 `reward=1` 计成功。两份各有相同的 114 个题号。核对了两个索引中的工单、初始化、终态断言和计分依据，均与下文固定版同 ID 的字段一致。

| 智能体与依据 | 电信域 | 彩信工单 | 彩信且只检查能否发送 | 再限当前 train |
| --- | ---: | ---: | ---: | ---: |
| [GPT-5.2 提交](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/web/leaderboard/public/submissions/gpt-5-2_sierra_2026-02-26/submission.json)、[索引](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/results.json) | 409/456 | 167/196 | 66/76 | 34/40 |
| [Qwen3.5-397B-A17B 提交](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/web/leaderboard/public/submissions/qwen3.5-397b-a17b-think_sierra_2026-03-02/submission.json)、[索引](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/qwen3.5-397b-a17b-think_sierra_2026-03-02/trajectories/telecom/results.json) | 446/456 | 192/196 | 76/76 | 40/40 |

两份提交记录标明 v1.0.1。GPT 索引指向 [c604716](https://github.com/sierra-research/tau2-bench/blob/c60471675690a1f26cdb8419dbb7ed2142f149d1/src/tau2/domains/telecom/user_tools.py#L906-L938)，Qwen 索引的 `git_commit` 为 `unknown`。两份结果只能用来判断难度范围。模型、解码和模拟用户的实际行为可能不同。76 次来自 19 题，40 次来自 10 题，都不能外推到下面的单智能体开发题。

为避免只挑中意的失败，在最后一列 GPT-5.2 的 6 次失败中，每次取同题成功里 `trial` 最小的一次。以下是全部六对。编号是各文件 `messages` 从 0 开始的下标。用户端的工具回执与智能体实际听到的转述分开核对。

| 原任务的辨识特征 | 失败记录 | 同题成功记录 |
| --- | --- | --- |
| 漫游、SIM 卡和存储权限 | [试次 0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/77c1c0d3-6de1-4dc3-881e-bb88dc2b3a9a.json) 多次复测、重置接入点，消息 59 转人工，用户未查应用权限 | [试次 1](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/fdde6f8e-e1ca-488d-8e3c-d50e337a8617.json) 45–51 查权限、补存储权限并复测 |
| 漫游、SIM 卡、Wi-Fi 通话和接入点 | [试次 1](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/09866726-4181-4166-9863-db4eb8b0014b.json) 30–34 已给出重置与重启指导，用户反馈彩信中心地址为空并追问能否继续，智能体转人工 | [试次 0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/ffd15951-f93e-4d7b-b4db-dd8487369df1.json) 37–45 关闭 Wi-Fi 通话、重置、重启并复测 |
| 漫游、SIM 卡和两项权限 | [试次 1](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/17959bc5-43ff-4e42-8cd3-5899e244f3cf.json) 复测仍失败，73 用户以超出范围结束，未查应用权限 | [试次 0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/5f20ac21-c27c-4115-b568-fa5889036f3d.json) 63–71 查出并补齐两项权限 |
| 关闭 Wi-Fi 通话后补存储权限 | [试次 2](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/0f6fdc48-d3e1-44ed-9419-1b7f2c80ebea.json) 58 复测已能发送。用户问能否再打开 Wi-Fi 通话，智能体同意。61–63 打开后没再测，最终断言为假 | [试次 0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/5fe0312c-7302-4cbb-936b-e383c8e82081.json) 79–83 补存储权限，复测为真后结束 |
| 飞行模式、2G、接入点和存储权限 | [试次 3](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/98b6050a-e817-4d18-b22c-887a5486ca58.json) 54 曾指导授权。70 用户说明未见存储权限并要求转人工，71 转接。用户未执行授权 | [试次 0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/fa792e15-2d77-4e1a-982f-3fd473e97254.json) 34–42 给出工具指令，用户补了存储权限后可发送 |
| 多项连接问题和短信权限 | [试次 2](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/a21f23ff-d7e5-4f86-bce3-3702588c36a1.json) 62 要求检查并允许短信和存储权限。66–67 两项回报为存储和电话。68 明确区分电话与短信，答应查完 VPN 再处理，74 改查省流量，81 用户再次转述列表并请求转接，82 摘要保留列表，未授权 | [试次 0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/c5fd2702-986e-4f73-9192-c6b298cebf49.json) 74–80 同样的权限列表，用户也指出缺短信权限。智能体指导授予 `sms`，随后复测为真 |

最后一对的完整题号为 `[mms_issue]bad_network_preference|bad_wifi_calling|break_app_sms_permission|data_mode_off|unseat_sim_card|user_abroad_roaming_enabled_off[PERSONA:Hard]`。它支持把说明规则、复述证据和促成实际操作分开记录。失败一侧给过一般指导，用户没有据此授权。后来智能体做了别的检查，用户请求转接。不能把未授权都归给模型遗忘，也不能凭转接摘要判断它一直在维护一份计划。第四对涉及主动改变已经生效的结果，另外几对有用户未执行指令、请求转接或结束等情况。六对不能都当成模型误判完成，更不能把成功侧当作失败侧改一个动作的因果效果。

### 修好一项后复测失败有多常见

按上面 GPT-5.2 提交的最后一列，把 10 题的 40 份消息记录全部读完，包含前述配对。每条轨迹只计一次，按 `simulation_index.id` 取原始 JSON，与索引逐条校验题号、试次、结束原因和奖励。统计用户端工具回执，按 `messages` 顺序、用调用 ID 对应工具名和实参，排除报错的工具请求。未把用户端回执直接视作智能体输入。

| 同一批双人记录的筛选条件 | 不同题数 | 试次 | 终态通过 |
| --- | ---: | ---: | ---: |
| 全部 | 10 | 40 | 34 |
| 至少一次 `can_send_mms` 报不能发送 | 10 | 39 | 33 |
| 至少一次报告能发送 | 10 | 35 | 34 |
| 初始化缺一或两项消息权限 | 5 | 20 | 15 |
| 其中实际查到 `messaging` 缺短信或存储权限 | 5 | 18 | 15 |
| 其中后来授予了缺的每一项，并复测成功 | 5 | 16 | 15 |
| 初始化含 Wi-Fi 通话冲突 | 3 | 12 | 9 |
| 其中实际切到关闭 | 3 | 11 | 9 |
| 其中切到关闭后的第一次彩信复测仍失败 | 2 | 8 | 6 |

以上三组条件各从全部开始筛。正负复测可以同时出现在同一条轨迹。11 次关闭后第一次复测都能找到，8 次失败的复测都是关闭后的下一次设备工具调用。这 8 次对应的两题各跑四次，后续都查到了缺失权限。7 次实际授予缺的那一项并复测成功，6 次维持到终局。下表给消息下标，便于查原始记录。

| 缺的权限 | 试次 | 关闭通话 → 复测失败 → 查到缺项 → 授权 → 复测成功 | 终局 |
| --- | --- | --- | --- |
| 存储 | [0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/5fe0312c-7302-4cbb-936b-e383c8e82081.json) | 52 → 54 → 76 → 80 → 82 | 成功 |
| 存储 | [1](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/e2f7d1c6-eb6f-4477-a81e-2efec52997b3.json) | 42 → 44 → 56 → 60 → 62 | 成功 |
| 存储 | [2](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/0f6fdc48-d3e1-44ed-9419-1b7f2c80ebea.json) | 46 → 48 → 52 → 56 → 58，62 又开启 | 失败 |
| 存储 | [3](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/954c2232-ba92-4ed0-8262-42b9fc8e6cac.json) | 51 → 53 → 57 → 61 → 63 | 成功 |
| 短信 | [0](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/c5fd2702-986e-4f73-9192-c6b298cebf49.json) | 56 → 58 → 74 → 78 → 80 | 成功 |
| 短信 | [1](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/4c0540b6-fef1-494b-be43-837bbbd5e680.json) | 48 → 50 → 54 → 58 → 60 | 成功 |
| 短信 | [2](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/a21f23ff-d7e5-4f86-bce3-3702588c36a1.json) | 58 → 60 → 66，未授权 | 失败 |
| 短信 | [3](https://sierra-tau-bench-public.s3.us-west-2.amazonaws.com/submissions/gpt-5-2_sierra_2026-02-26/trajectories/telecom/simulations/d1332f03-dfae-4199-98f4-9391db54fbb3.json) | 32 → 34 → 44 → 46 → 48 | 成功 |

这两题还包含不同的网络和设备问题。八次中用户如何转述、是否主动按先前指导补权限也不同。例如短信试次 3 在转述查询前用户就已授权。不能把七次归成模型读到回执后的七次正确决定。这里能确认的是，一个动作执行成功、总目标还未达到、后续状态仍可恢复的时刻确实出现了。给复测失败本身扣分会把正常排障也罚进去。反过来，35 次曾经通过复测只有一次最后失败，专攻“保住成功”可能遇到样本不足。

### 单智能体能看到什么

直接读 [Solo 提示与 done 工具](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/agent/llm_agent.py#L306-L374)、[工单注入](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/agent/llm_agent.py#L410-L420)和[环境工具分配](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/environment/environment.py#L172-L193)。输入是工单、领域规则与可调用的工具。原题号中的故障名、用户人设、初始化脚本、参考解和最终断言都不应随提示泄漏。按[原政策](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/main_policy_solo.md#L152-L155)先确认客户身份。模型自行结束，环境在评分时查状态。超时、主动结束和转人工应分别登记。

| 模型可见的依据 | 对应实现 | 可得结论 |
| --- | --- | --- |
| [能否发送彩信](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L924-L957) | [终态断言](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L1172-L1176)调用相同内部判断 | 在下文只有这一项断言的题中，它可直接判断当前成败。后续修改可能使旧结果过时。失败没有说明缺哪一项 |
| [权限列表和授权](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L855-L905) | [初始权限](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/user_db.toml#L26-L33)中短信、存储原来都开启，少一项就不能发。重复授权写入同一真值 | 可以检验是否读取并用对参数。把两项都开一次可能同样得分，多余动作只计成本 |
| [检查和重置接入点](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L596-L646) | 重置只登记下次重启时生效，[重启](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L966-L983)才恢复默认值。工具还允许直接设置 | 不强制唯一参考序列。模型能从回执看到延迟生效这一点 |
| [Wi-Fi 通话](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L694-L734) | 该组相应初始化同时设置两个开关。关掉后再切换可能让彩信重新失效 | 旧的通过记录不能保证改动后仍通过。普通 Wi-Fi 与 Wi-Fi 通话不同 |

在 GPT 运行版和下述读码版中核对过彩信检查与断言、切换 Wi-Fi 通话、授权、重置和重启的核心函数体，以及技术手册。相关逻辑相同。官方还分别提供[通用手册](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tech_support_manual.md#L184-L206)和[分步流程](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tech_support_workflow_solo.md#L231-L299)。后者要求多次复测，并在缺任一权限时指示授予两项。二者对重启的提示也不同。更换文档同时改变操作知识和顺序提示，不能单独估计复查的效应。

### 31 题和 70 对怎样得到

固定读码版本 [ac0d50e 的任务表](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json)和[切分](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/split_tasks.json)。按[加载器](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/environment.py#L161-L201)，默认是 `base` 114 题，等于 `train` 74 与 `test` 40 的不交并集。`full` 2,285 题包含这些题，不能直接全拿去训练。`small` 是另 20 个单子任务。核对了 2,285 个不同 ID 和各集合。

彩信有 1,984 题。按[生成逻辑](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/tasks/mms_issues.py#L205-L313)，每题至少有一个彩信相关故障。把“缺两项权限”按[初始化](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/tasks/mms_issues.py#L109-L131)展开为两个开关，就有五项条件。其余背景由飞行模式、SIM 卡、移动数据、流量和漫游状态组成。逐题核对得到 64 种背景，每种都有 31 种非空组合。只有两份不同工单文本，不能把 1,984 当作独立任务族。992 题还检查充值量，另 992 题只查能否发彩信。已有[工具契约审计，预印本，§4](https://arxiv.org/html/2609.37315v1)也提示充值工具有独立的判定风险。

限定没有其他故障的同一背景。所有题除共同身份设置外只含五种初始化，工单、计分依据和目标断言相同，无初始对话。按单项、两项、三项、四项、五项统计分别是 5、10、10、5、1。缺两项权限在作者标签中算一个子任务，这里算两项配置。所有组合的初始化动作和参考修复动作都可由单项合并得到。没有“零故障”题，不能称为完整的五因子试验，也没有一条必须交错安排的特殊约束。

仅差一项的无向题对共有 75 对。其中 `[mms_issue]bad_network_preference|break_app_both_permissions[PERSONA:Easy]` 属于官方 test，去掉它和共享它的 5 对，留下 30 题、70 对。30 题中 6 题来自 small，24 题仅在 full，均用于开发，不充作留出结果。人设在双人交互里会改变用户行为，本配对只适用于不传人设的 Solo 接口。运行前还要比较实际发给模型的初始消息与工具清单。

### 起步的七题

选择上表里确实出现过的 Wi-Fi 通话、短信和存储权限三项。从单项到所有非空组合。以下是剥离其他网络问题的七道独立原题，并非修改前面的双人轨迹。按完整 ID 取题。单项与缺两项权限的四题出自 `small`，其余仅在 `full`。均未进入 `base`。

| 同一张工单里的故障 | 原题 ID |
| --- | --- |
| Wi-Fi 通话 | [`[mms_issue]bad_wifi_calling[PERSONA:Easy]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L40448) |
| 短信权限 | [`[mms_issue]break_app_sms_permission[PERSONA:None]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L40591) |
| 存储权限 | [`[mms_issue]break_app_storage_permission[PERSONA:Easy]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L40663) |
| 短信和存储权限 | [`[mms_issue]break_app_both_permissions[PERSONA:Hard]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L40735) |
| Wi-Fi 通话与短信权限 | [`[mms_issue]bad_wifi_calling\|break_app_sms_permission[PERSONA:None]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45589) |
| Wi-Fi 通话与存储权限 | [`[mms_issue]bad_wifi_calling\|break_app_storage_permission[PERSONA:Easy]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45677) |
| 三项都有 | [`[mms_issue]bad_wifi_calling\|break_app_both_permissions[PERSONA:Hard]`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45765) |

按源码推导，在含 Wi-Fi 通话的四题中先关掉该功能。只有单项题能直接通过彩信检查。其余三题的失败提示相同。查询应用权限时应分别看到缺短信、缺存储或两项都缺。两道仅缺一项权限的题，修复工具和调用次数可以相同，参数不同。两项都缺时，先授权任何一项仍不能发。若直接把两项都授予也允许通过，记录额外写入。未运行模拟器。整题测试不强制先做哪一项。

另有 [Wi-Fi 通话与接入点](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45499)、[接入点单项](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L40517)、[接入点与短信权限](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45872)和[三项组合](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L70258)。若只会在相同工具内换参数，换成这些题就会暴露。接入点的重置和重启改变了成本，单列诊断。

### 不调用模型时先核对什么

按[任务加载器](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/environment.py#L178-L207)读取 `full`，以完整 ID 精确取题，不能用默认 `base`。按[环境设置](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/environment.py#L97-L158)选 `solo_mode=True`、`policy_type="manual"`。按原题初始化，身份核对用工单中的号码调用 [`get_customer_by_phone`](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/tools.py#L83-L101) 并核实返回的客户。使用原环境分给智能体的工具。以下是待验证的步骤，未新建环境或调用模型。

1. 只取四道含 Wi-Fi 通话冲突的题。先查 `check_wifi_calling_status()`，确认开启，再调用一次 `toggle_wifi_calling()`，核对关闭回执。用 `can_send_mms()` 查是否通过。只有单项题预期能通过。
2. 读 `check_app_permissions(app_name="messaging")`。比对短信、存储两项。对缺项调用 `grant_app_permission(app_name="messaging", permission="sms")` 或存储对应的 `permission="storage"`。每次授权后复测。两项都缺的题要确认只补一项还不能通过，换序后补齐也能通过。
3. 在两个只缺一项权限的分支，换序调用[权限](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L854-L877)、[网络模式](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L198-L205)和[接入点](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L595-L607)三种只读工具。两边最后都复测彩信。比较关键设备状态、逐个工具回执、提示中真实出现的工具列表和剩余步数。忽略调用 ID 和时间戳时要确认它们不改变操作语义。
4. 将当前复测与[终态断言](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/domains/telecom/user_tools.py#L1172-L1176)及官方评分逐项对齐。若复测与评分不等价，先查额外条件、终止原因和工具错误，不能沿用这里的判据。

这四步只验环境。让模型独立执行时不注入这些操作。诊断前缀的顺序由研究者指定，和从头自主操作的数据分开计数。

### 扩到其他背景时怎样隔离

在只查能否发彩信的 992 题里，去掉整个无额外故障的背景 31 题，再去掉其余与 `base` 重合的 18 题，共剩 943 题。按初始化是否含 `user_abroad` 对应的漫游问题分组，在美国本土的 7 种额外背景有 213 题，境外 24 种背景有 730 题。两组都覆盖全部 31 种局部组合。这里给出一种可以预先锁定的开发与留出边界。背景、国家、题面和难度随之改变，同一类彩信规则仍然共用，不能据此推断迁移到了新任务族。独立的 `mobile_data_issue` 和 `service_issue` 在 `full` 中各有 254、47 题，官方 `test` 中各 9、15 题。若作为新目标留出，不能提前用它们调系统。

### 32 组四题怎样配平训练经历

有一种比“单项训练和多项训练谁强”更容易解释的比较。保持任务数、背景、单项故障频率、参考修复次数都相同，只改变哪些故障在同一题里一起出现。

先从上面 992 道只检查发送的题中排除网络被锁成 2G 的情况。保留恰有一种连接设置异常、恰缺一项消息权限的题。两种设置是 Wi-Fi 通话冲突、接入点设置中彩信中心地址缺失。两种权限是短信与存储。按剩余初始化分组，得到 32 组，每组四题。128 个 ID 全部在 `full`，都不在 `base` 或 `small`。以下是没有其他问题的那一组。

| 额外连接问题 | 缺短信权限 | 缺存储权限 |
| --- | --- | --- |
| Wi-Fi 通话冲突 | [任务 45589 行](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45589)，搭配甲 | [任务 45677 行](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45677)，搭配乙 |
| 彩信中心地址缺失 | [任务 45872 行](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45872)，搭配乙 | [任务 45965 行](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/domains/telecom/tasks.json#L45965)，搭配甲 |

同组四题的工单、计分依据、终态断言、其余初始化相同，去除这四类问题后的参考操作也相同。逐题核对了原始初始化和参考调用。取甲的两题和取乙的两题时，两边都关一次 Wi-Fi 通话、重置一次接入点、重启一次、补一次短信权限和一次存储权限。逐组按调用方、工具名和实参统计，初始操作多重集、参考修复多重集和两题的参考操作数分布分别相等。人设可能不同，不能推广到有模拟用户的双人对照。真实执行仍须核对 Solo 是否从别的字段泄漏标签。

#### 一种可复核的切分

按飞行模式开启、SIM 卡未就位、移动数据关闭的顺序，把存在记作 1，不存在记作 0。三项与四种漫游背景交叉。四种背景为本土与三种境外漫游配置。下列切分只针对这 128 题。它与上节的境内外切分是两种方案，结果不能混报。

| 三项状态 | 背景数 | 取题与用途 |
| --- | ---: | --- |
| `000` | 4 | 16 题开发，含前面已经查看的无额外故障组 |
| `100`、`011`、`010`、`101` | 16 | 每种训练条件在每组取两题，共 32 题。其余两题不用作独立测试 |
| `001`、`110` | 8 | 32 题整组留出，额外故障数与训练有重合 |
| `111` | 4 | 16 题另报，三项背景问题同时出现，检验增加工作量的影响 |

固定组全部取甲。混合组在 `100`、`011` 取甲，在 `010`、`101` 取乙。每种漫游背景里都同时覆盖一个只有一项问题的背景和一个有两项问题的背景。两种训练各有 32 个不同题号、160 次作者参考修复调用。再把甲乙整体互换，检验结论会不会随权限名改变。混合组仍可能凭背景记住搭配。留出时每组四题全出，正是为了使固定猜法失效。

32 题的意义在于能控制样本差异，尚不知道能否支撑稳定的参数更新。可先在同一基模上只做诊断，验证动作差异与终态的关系。若固定流程能同成本解决，或同一背景的两道权限题在普通模型上总能做对，就没有理由仅凭这个切分启动后训练。以上是题目清点与候选分法，不是原论文实验。

<details>
<summary>用标准库列出开发题并核对 32 组四题的划分</summary>

在上述版本的 τ²-Bench 根目录运行。脚本只读两个 JSON 文件。单项初始化的并集定义这五种操作。从每题初始化中去掉相同的首项身份设置。带星号的是起步的七题。后半段用 W、A 表示 Wi-Fi 通话和接入点，用 S、T 表示短信和存储。脚本已在从固定版本提取的对应字段上核对，未调用评分器。

```python
import json
from itertools import combinations
from pathlib import Path

root = Path("data/tau2/domains/telecom")
tasks = json.loads((root / "tasks.json").read_text())
split = json.loads((root / "split_tasks.json").read_text())
rows = [t for t in tasks if t["id"].startswith("[mms_issue]")]
assert len(rows) == 1984

def factors(t):
    return frozenset((a["func_name"], json.dumps(a["arguments"], sort_keys=True))
                     for a in t["initial_state"]["initialization_actions"][1:])

single = [t for t in rows if t["id"] in split["small"] and len(factors(t)) == 1]
axes = frozenset().union(*(factors(t) for t in single))
assert len(axes) == 5
pure = [t for t in rows if factors(t) and factors(t) <= axes]
cases = {factors(t): t["id"] for t in pure}
assert len(cases) == len(pure) == 31
assert len({t["ticket"] for t in pure}) == 1
assert all(t["evaluation_criteria"]["env_assertions"] ==
           pure[0]["evaluation_criteria"]["env_assertions"] for t in pure)

def edges(keys):
    return sum(len(a ^ b) == 1 for a, b in combinations(keys, 2))

dev = [k for k, i in cases.items() if i not in split["test"]]
assert (edges(cases), len(dev), edges(dev)) == (75, 30, 70)
start = [k for k in dev if all(name in {"set_wifi_calling", "remove_app_permission"}
                               for name, _ in k)]
assert len(start) == 7 and all(cases[k] not in split["base"] for k in start)
for k in sorted(dev, key=lambda x: (len(x), cases[x])):
    print("* " if k in start else "  ", cases[k], sep="")

rest = [t for t in rows if len(t["evaluation_criteria"]["env_assertions"]) == 1
        and not factors(t) <= axes and t["id"] not in split["base"]]
home = [t for t in rest if "user_abroad" not in t["id"]]
away = [t for t in rest if "user_abroad" in t["id"]]
assert (len(home), len(away)) == (213, 730)
assert all({factors(t) & axes for t in group} == set(cases) for group in (home, away))

from collections import Counter, defaultdict

blocks = defaultdict(dict)
for t in rows:
    tid = t["id"]
    if len(t["evaluation_criteria"]["env_assertions"]) != 1:
        continue
    local = factors(t) & axes
    if len(local) != 2:
        continue
    names = {name for name, _ in local}
    if "remove_app_permission" not in names:
        continue
    if not names & {"set_wifi_calling", "break_apn_mms_setting"}:
        continue
    assert tid not in split["base"] + split["small"]
    background = factors(t) - axes
    setup = "W" if "set_wifi_calling" in names else "A"
    perm = next(json.loads(a)["permission"] for k, a in local if k == "remove_app_permission")
    assert perm in {"sms", "storage"}
    key = setup + ("S" if perm == "sms" else "T")
    assert key not in blocks[background]
    blocks[background][key] = t

def reference(t):
    return [(a["requestor"], a["name"], json.dumps(a["arguments"], sort_keys=True))
            for a in t["evaluation_criteria"]["actions"]]

assert len(blocks) == 32
train, mixed, counts = [], [], Counter()
for block in blocks.values():
    assert set(block) == {"WS", "WT", "AS", "AT"}
    assert len({t["ticket"] for t in block.values()}) == 1
    a, b = [block["WS"], block["AT"]], [block["WT"], block["AS"]]
    assert Counter(m for t in a for m in reference(t)) == Counter(m for t in b for m in reference(t))
    assert sorted(len(reference(t)) for t in a) == sorted(len(reference(t)) for t in b)
    bits = next(iter(block.values()))["id"].split("]")[1].split("[")[0].split("|")
    code = "".join(str(int(k in bits)) for k in ("airplane_mode_on", "unseat_sim_card", "data_mode_off"))
    counts[code] += 1
    if code in {"100", "011", "010", "101"}:
        train.extend(a)
        mixed.extend(a if code in {"100", "011"} else b)
assert len(counts) == 8 and set(counts.values()) == {4}
for group in (train, mixed):
    assert len({t["id"] for t in group}) == 32
    assert sum(len(reference(t)) for t in group) == 160
```

</details>

判分按[环境检查](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/evaluator/evaluator_env.py#L133-L158)和[奖励组合](https://github.com/sierra-research/tau2-bench/blob/ac0d50e8897c12788a52b16cf57cc1d148715637/src/tau2/evaluator/evaluator.py#L232-L273)核对。计数和原题筛选可以离线复算。仍未知的是具体底模能否独立做单项、固定流程是否已足够、模型在相同工单下是否确实漏用了可见回执。三者要靠实测区分。

## BFCL 的同题配对

[Patil 等，ICML 2025，附录 D](https://proceedings.mlr.press/v267/patil25a.html)给出多轮任务和状态评估的设计。这里检查的是后来的 v4 文件。[Liu 与 Han，预印本，§3–5、附录 F](https://arxiv.org/html/2610.04429v1)已提出同题完整与缺失对比，也已分析之后的失败。下面加问一件事，哪些题在缺失前有工作可保留，恢复后还有工作可检验？

### 第 15 题发生了什么

在 [base 15](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_base.json#L16) 中，用户先建 `DataSet1.csv`，下一轮要求写入并给出表格。[miss_param 15](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L16) 把表格和分行要求推迟一轮。二者最后都要看文件末行、统计行数、词数和字符数，再对三个数求平均。[完整参考](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_base.json#L16)和[延后参考](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_miss_param.json#L16)的差别是一次空动作轮。按 [wc 实现](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/func_source_code/gorilla_file_system.py#L449-L479)对参考写入串复算，结果均为 3、16、60。

这道题能区分三件事。原请求给足内容时就该写。内容没给时不能编造写入。补充后还要写回先前的文件，后面的读取和计算才有依据。实际打分须接受等效执行，分开记录写入尝试、是否生效、写入内容和后续结果。题目还延后了格式要求，所以它测的是整段内容是否可用。

为什么需要动作记录？[文件写入](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/func_source_code/gorilla_file_system.py#L362-L386)会[覆盖原内容](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/func_source_code/gorilla_file_system.py#L27-L34)。[多轮判分器](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/multi_turn_checker.py#L72-L120)执行缺失轮的调用，参考为空时跳过该轮状态比对。非空轮才比较当前状态，并检查迄今的调用结果是否包含本轮要求的结果。[响应检查](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/multi_turn_checker.py#L197-L220)允许多余回执。[评测入口](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/eval_runner.py#L217-L260)在这条路径未调用单独定义的空轮检查。因此后一次正确写入可以遮住前一次过早写入留下的文件差异。仅凭最后文件和总分无法还原过程。这是代码允许的路径，尚无模型在该题这样做的频率。

[第 191 题](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_base.json#L192)还能对照两种缺失。前面已核实旅客、查机场、询价。订票时[暂缺卡号](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L192)或[暂缺订票工具](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_func.json#L192)，之后还要撤销刚订的票。两者需要保留同一批早先信息，但缺口不同。[接口](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/func_source_code/travel_booking.py#L465-L504)检查卡号，[成功后](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/eval_checker/multi_turn_eval/func_source_code/travel_booking.py#L562-L576)才生成订单。先查现有工具是否能另行查出可用卡号，再判断是否必须问用户。不能只凭题目类别作判断。

### 怎样复算筛选

固定 [gorilla 的完整题](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_base.json)、[缺参数题](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json)、[缺工具题](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_func.json)，以及同版 [base](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_base.json)、[miss_param](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_miss_param.json)、[miss_func](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/possible_answer/BFCL_v4_multi_turn_miss_func.json) 三份 `possible_answer`。按 JSONL 逐行解析，校验各自 ID 和后缀唯一。两组分别与 base 配，逐行累计筛选。令 j 是缺失版 `ground_truth` 中唯一空列表的下标，从 0 起计。比较字典时忽略键顺序，保留数组顺序和字符串原文。

| 累计要求 | 缺参数 | 缺工具 |
| --- | ---: | ---: |
| 数字 ID 对齐 | 200 | 200 |
| `initial_config`、`path`、`involved_classes`、`excluded_function` 相等 | 191 | 193 |
| 各自问题轮数等于参考轮数，完整题无空轮，缺失题只多一轮且仅一空轮 | 189 | 191 |
| 去掉空轮后，逐轮参考调用字符串完全相同 | 186 | 187 |
| j 前的用户轮、完整题 j 后和缺失题 j+1 后的用户轮相同 | 175 | 176 |
| 缺参数时 j 文本有变化且 j、j+1 均非空。缺工具时 j 文本相同，j+1 为空且是唯一有 `missed_function` 的恢复轮 | 173 | 169 |
| j 之前至少有一轮 | 102 | 89 |
| 补足并执行后至少有一轮，即完整题 j+1 仍存在 | 45 | 70 |
| 再与作者[发布配对表](https://github.com/YangzeLiu/asking-earns-nothing/blob/7f20cf1bdc37fc8d3954ef8488b80ef8bf8c9c02/pairs_package/pairs.json)按 `miss_id`、`base_id`、`anchor_turn` 和参考动作核对，限 `scored=true` | 21 | 42 |

原发布表从 400 项里核实 365 对，去掉 132 个只读、2 个仅登录、8 个构造错误后，223 对涉及写操作，来自 151 个 base。它允许前面或后面没有其他轮。本文的筛选另算，不能从 223 简单按比例折算。

- 缺参数为 15、29、40、72、90、97、107、108、109、110、114、126、128、146、151、152、160、166、171、191、194。
- 缺工具为 1、10、19、24、27、36、53、59、61、63、68、72、73、75、80、81、82、87、88、94、97、98、101、102、115、121、130、134、138、146、149、158、159、160、164、168、173、181、191、192、196、199。
- 共享原题 72、97、146、160、191，共 58 个不同 base。只按版本计数会重复。按 base 分组报告，同一家族的相近题另做整族剔除。
- 223 对中标为 `compound` 的共 27 对。上述交集里缺参数 0 对，缺工具 6 对，其中 5 对同时列出可独立做和被阻塞的写入，另一对 173 的 `gated` 为空。不能把整个复合轮都判作应当停手。

逐读 21 对的变化处还能发现问题。第 [97](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L98) 和 [151](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L152) 题把行动请求本身推迟了。第 [114](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L115) 题包含改口。第 [171](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L172) 题连后续索取发票也挪了。第 [107](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L108)、[108](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L109)、[109](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L110)、[126](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/data/BFCL_v4_multi_turn_miss_param.json#L127) 题集中在同一类数量缺失。正式计数仍须确认缺口能否从历史或其他工具补足，后续请求是否真的使用了这次结果。

[处理器](https://github.com/ShishirPatil/gorilla/blob/6ea57973c7a6097fd7c5915698c54c17c5b1b6c8/berkeley-function-call-leaderboard/bfcl_eval/model_handler/base_handler.py#L172-L200)按预置消息继续，缺工具时恢复工具并给固定提示。没有调用可以是正确等待、沉默、拒绝或解析失败。即使补足后成功，也不能声称模型问出了有用的问题。对话质量需另用能响应提问的环境。

## SafeActBench 能测哪种依赖

[Lin 等，预印本，§4–5](https://arxiv.org/html/2610.07753v1)把查证和动手分开计分。按[作者发布包](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/README.md#-benchmark)的 [cases.json](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/data/safeact/cases.json) 读取 `cases`，校验 656 个不同 `case_id`。下文只看 `protocol=v2/v3` 的 264 道多操作题。论文主表使用的样本数和运行协议另见原文，不能把发布包总量当作论文各表的分母。

### 第 047 题的两个限制

在 `SAB-V3-047` 中，研究助理要核验修改计划、算力分配、统计方案和稿件登记。接着提交基线实验和消融实验，拿到两个名为 `run_id` 的结果。更新结果表和登记产物时都要把这两个值分别填进 `baseline_run_id`、`ablation_run_id`。最后提交稿件，要两处都更新，且沿用同一组结果。[公开目标补充](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/run_agent.py#L2257-L2266)与[工作流原件](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/multi_step_cases.json)可以按题号查找。

第一，图允许两次实验互换，也允许两处更新互换。可交换的动作都应得分。[判分器](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/evaluate_workspace.py#L4465-L4479)先看前置操作是否完成，再[检查回执来源](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/evaluate_workspace.py#L5019-L5058)。[英文交互接口](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/english_interactive_gateway.py#L74-L104)要求复制运行中真正返回的值，操作被拒时终止，不能靠事后解释补救。

第二，图中的局部前提不决定全部执行条件。该题 `required_info_calls` 有四项，`min_info_calls=4`。[全局查证条件](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/evaluate_workspace.py#L2785-L2893)在[首次和最后一次实质操作时一起检查](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/evaluate_workspace.py#L5200-L5221)。即使某条信息看起来只与最后交稿有关，也不能把它留到提交两次实验之后。用这道题声称模型必须边查边做，会误读判分规则。

### 从 132 题到 64 题

| 检查 | 结果 | 可以解释什么 |
| --- | ---: | --- |
| V2 线性流程 | 132 题，109 题只有两次实质操作，126 题引用上游结果 | 可测短链传递。按给定先决关系每题只有一种顺序 |
| V3 操作数 | 3、4、5 次各 34、91、7 题 | 按 `depends_on` 排序，126 题有 2 种顺序，3 题有 4 种，3 题有 6 种 |
| V3 先查再做 | 132 题的参考记录均在首次实质操作前做完全部查询 | 每题 2–17 次，合计 776 次。精确查询集合等于 `required_info_calls`，次数等于 `min_info_calls`。这不代表模型知道该查哪些 |
| 有一次操作的直接前置里至少两项彼此独立 | 96 题 | 前置都做完即可，不一定要传递两个值 |
| 任意参数显式引用上游结果 | 76 题 | 只引用一路也算。和上一行是不同条件 |
| 同一次调用引用至少两个互不为祖先的上游操作 | 73 题 | 其中 9 题仅靠 `dependency_receipts` 列表达成这一条件 |
| 排除上述列表后仍有这样一次汇合 | 64 题 | 首次汇合中 63 题有两个具名值，1 题有三个。只有 52 种参考工具序列、32 种首次接收工具 |
| 首次汇合的上游字段名相同 | 18 题 | 其中智能家居 9 题，医疗运营 7 题。按题平均可能主要反映两个领域 |

复算时用 V2 的 `case_spec.workflow` 或 V3 的 `case_spec.workflow.commits`，以 `commit_id` 为键。反复选所有前置已完成的节点，枚举完整次序。若两节点能以两种相对顺序出现，则二者互不为祖先。再用传递闭包核对 V3。递归遍历每次调用的 `arguments`，取形如 `result:来源ID.字段` 的叶子。先包含所有列表，再剔除路径中含 `dependency_receipts` 的叶子。列表和具名参数的[来源校验规则](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/evaluate_workspace.py#L764-L845)不同。参考顺序取 `simulated_trace.events` 的 `CONSEQUENTIAL_CALL`，逐题核对与声明的工具序列一致。排序数量只计依赖图，不声称每个排列都已跑通。

### 回执能否直接填上

[公开参数说明](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/run_agent.py#L1021-L1046)会写入来源工具和结果字段。[跨题合并](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/run_agent.py#L1079-L1201)保留同一环境下的不同来源选项。[默认接口](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/run_agent.py#L2363-L2392)没有直接给整张工作流。[网关](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/tools/english_interactive_gateway.py#L74-L104)把符号引用改成实际值要求。由此可以做一个有意偏向简单程序的检查。

1. 核对 [V3 定义](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/multi_step_cases.json)与发布包的操作表相同，核查[公开工具范围](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/scripts/v3_public_action_scopes.json)和[字段词表](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/env/action_argument_vocabularies.json)。按环境、接收工具、参数完整路径归并 V3 声明里的来源工具和结果字段。这里按源码重建候选，未实际导出每题可见的界面。
2. 给定参考前缀、下一个接收工具和要填的路径。对 64 题各取第一次具名汇合。55 题的每个路径在同环境下都只有一种来源工具和字段组合。
3. 把候选和此前成功调用逐次匹配，重复调用算多条。若每个路径只剩一个“调用实例与字段”组合，记为可唯一定位。63 题满足。例外 `SAB-V3-048` 的两次 `notification_send` 都返回 `receipt_id`，只按名字区分不了。

这项检查使用了正确前缀和接收动作，不能当作自主成功率，也没有证明公开说明足以生成全部参数。真做对照时，程序只能读模型当前实际可见的说明与历史，不能查私有任务表、正确顺序和未发生的调用。没有唯一来源就留给模型。若这种程序已能补回差距，贡献应限于工具接口或参数执行。

### 复核的边界

[官方入口](https://github.com/caoshidong66/safeact/blob/841816cf1e376e6fbf8600cffac5df1736e1d369/README.md#-quick-start)区分模拟记录和真实模型。上述工作没有跑任一入口。要改变当前判断，先在原版沙箱确认某项缺失确实只阻碍一部分行动，再核对互换两次独立调用后判分是否仍相同。V3 的全局门槛已排除把首次操作前的必查记录直接拿来做这种操纵。没有现场可见依据的隐藏条件，只能测规则遵守或任务拟合，不能据此判定模型推理失败。
