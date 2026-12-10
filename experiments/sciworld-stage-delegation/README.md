# ScienceWorld 阶段委派实验

[三种规划原文对读、六组效果与规则解释](v05-mpo-plan-utility.md) · [211 题首轮规划并排表（含完整测试题面与发布规划，仅本地）](v05-initial-plans.csv)

## 把逐题 MPO 规划换成冻结的题型规则

同一批 206 道三组均获评的题中，仅通用提示成功 96 题，加题型规则 119 题，加 MPO 122 题。题型规则复现了此前净增的 23/26（88.5%）。MPO 相对题型规则净多做对 3 题，成功率差 +1.46 个百分点，按题重采样的 95% 区间为 −5.83 至 +8.74 个百分点。旧 37 道 MPO 独胜中，规则组只保住了 18 道，也做对了旧两组均失败的 25 道。两组单独可比较的 208 题里，34 道仅 MPO 成功，31 道仅题型规则成功，65 道均已逐题对读。[七组核查页](/reviews/scienceworld/analysis.html#family-rules) · [配对、分层与成本](family-rules-v1/results.md) · [65 道逐题分歧](family-rules-v1/residual-cases.md)

题型规则作者与此前测试分析隔离，在开测前用 56 条训练和开发示范归纳出 24 个类型的规则，每类 2–4 条。新增 211 条最终均获原生评分。首轮两条缺评是 `16_95` 超时、`16_100` 限流，都停在未收到回复的 Executor 请求。定向补跑后分别得到 36 分和 100 分。首轮运行约 23 分钟，定向补跑约 1 分钟。含归档尝试共 2,140 次 Executor 请求，87,119,641 个已报告 token。[测试前协议](family-rules-v1/protocol.md) · [逐类规则的来源](family-rules-v1/rule-sources.md) · [原始失败与补跑](/reviews/scienceworld/analysis.html#recoveries)

## 相同操作提示下的 MPO 对照

给固定 Executor 相同的操作提示后，再给 MPO 规划，仍净多做对 26 题。两组共同获评的 206 题中，仅提示组满分 96 题，提示＋MPO 组满分 122 题。其中 37 题只有加 MPO 才成功，11 题只有仅提示组成功，85 题双方成功，73 题双方未满分。配对成功率提高 12.62 个百分点，按题重采样的 95% 区间为 [+6.31, +18.93]。共同获评题的平均原生分也提高 21.69 分。[同提示配对与独胜题](/reviews/scienceworld/analysis.html#scoring-rules) · [六组逐题结果](/reviews/scienceworld/baseline_results.jsonl)

| 条件（各 211 题） | 满分 | 已评未满分 | 缺评 | 已评平均原生分 | 环境步 | Executor 请求 | 已报告 token |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 仅操作提示 | 96 | 113 | 2 | 18.63 | 2,640 | 2,660 | 115,867,235 |
| 操作提示＋MPO | 123 | 85 | 3 | 40.34 | 2,549 | 2,570 | 109,148,603 |

表中 123 个满分含 1 道仅 MPO 组获评的题。将全部缺评分别取为成功或失败，全 211 题上 MPO 净多做对的范围为 25 至 30 题（+11.85 至 +14.22 个百分点）。两组自身的首轮观察与动作菜单逐字相同的有 185 题，其中 180 题共同获评。这个子集里，提示＋MPO 成功 104 题，仅提示成功 85 题，独胜分别为 28 对 9，净增 19 题（+10.56 个百分点，95% 区间 [+4.44, +17.22]）。在全部共同获评题中，按模拟器任务类型合并，物态变化净增 7 题，寻找生物或物品、植物生长与结果、混合与调色各净增 6 题。导电性净减 1 题，寿命判断净减 2 题。[首轮一致子集与 24 类任务明细](/reviews/scienceworld/analysis.html#scoring-rules)

此前无通用提示时，MPO 在 207 道共同获评题上净增 29 题。取新旧四个条件都获评的同一批 204 题，原比较为 107 对 78，净增 29 题。加入通用提示后为 121 对 95，净增 26 题。两次增量相差 −3 题，即 −1.47 个百分点，按题配对的 95% 区间为 [−9.80, +6.86]。此前 41 道仅 MPO 成功的题里，这次仅给提示就成功了 19 道。通用提示能覆盖一部分原先的独胜题，在这批任务上，逐题 MPO 规划仍有额外收益。各题各组只保留一次计分执行，新旧批次分别运行。规划中的逐题操作知识、步骤顺序与上游训练各自贡献多少，仍待区分。[原四组参照](#v05-四组测试集对照) · [对应的 ALFWorld 比较](../alfworld-stage-delegation/v05-mpo-gains.md#给两组相同的判分规则后)

三道首轮观察和动作菜单一致的题展示了不同结果。煮沸锡时，仅提示组关注了锡杯，得到 −100 分。加 MPO 组关注杯中的锡，得到 100 分。测导线温度时，仅提示组依题面先关注温度计、再关注导线，得到 100 分。加 MPO 组第二次执行 `focus on object`，环境返回实际关注的是枕头，得到 −100 分。未知物导电题在原对照中只有 MPO 组成功，这次两组都关注了样品，并按读数放入紫盒，均得 100 分。[煮沸锡 0_23](/reviews/scienceworld/trajectories.html?task=0_23&arms=rules-only,rules-mpo) · [测温 6_407](/reviews/scienceworld/trajectories.html?task=6_407&arms=rules-only,rules-mpo) · [导电性 10_454](/reviews/scienceworld/trajectories.html?task=10_454&arms=rules-only,rules-mpo)

### 新增两组的缺评与用量

首轮 422 条中有 417 条取得原生评分。逐条核对剩余 5 条的模型请求与停止事件，4 条有截断回复，只有 `8_16` 的提示＋MPO 组在第 11 个环境步后遇到 HTTP 429，请求 E25 没有回复。只对这一条从同题起点补跑。补跑执行了 19 个环境步，请求 E41 确实收到正文，接口记录为 `finish_reason=length`、输出 768 token。因此这题最终仍缺评，直接原因已查实为回复截断。[8_16 原始 429](/reviews/scienceworld/trajectories.html?task=8_16&arms=rules-mpo&attempt=2-api-reevaluation#rules-mpo-api-error) · [8_16 补跑的截断回复](/reviews/scienceworld/trajectories.html?task=8_16&arms=rules-mpo#rules-mpo-event-41)

最终 5 条缺评均有达到 768 token 上限的 Executor 回复。仅提示组是 `7_15`、`8_19`，提示＋MPO 组是 `7_19`、`8_16`、`8_18`。最终因接口或网络中断而缺评的有 0 条。加上原四组，六组共 1,266 条，1,247 条获评，其余 19 条均能追到实际模型回复。[逐条缺评证据](/reviews/scienceworld/analysis.html#missing-scores) · [补跑前后轨迹](/reviews/scienceworld/analysis.html#recoveries)

新增两组共记录 5,189 个环境步、5,230 次 Executor 请求、225,015,838 个已报告 token，在线 Planner 调用为 0。表中用量含 17 份归档尝试，其中 12 份遇到 HTTP 429，1 份超时，4 份因人为暂停中断。这 17 份的最后一次请求均未取得用量。北京时间 12 月 10 日 08:02 开始，08:17 暂停时已完成 98 条，13:21 恢复，14:05 完成定向补跑。按两个运行时段合计约 58 分钟。13:24 学校接口明确报告 LX 套餐额度用尽，随后用 XH 完成剩余请求。CSX 已列入后备顺序，本轮实际使用到 XH。表中只计本次在线执行，上游 MPO 的规划生成和训练用量未知。[运行清单](runs/four-arm-v05-20261209/operation-hints/manifest.json) · [额度切换记录](runs/four-arm-v05-20261209/provider-key-switches.json)

### 新增两组的预定协议

2026 年 12 月 10 日运行前固定本轮对照。主问题是两组都收到相同的 ScienceWorld 操作提示时，额外提供已发布的 MPO 规划能让固定 Executor 净多做对几题。提示据前四组轨迹归纳，说明 `focus on` 的对象和时机、容器与内容物的区别、可用的 `teleport to` 命令，以及如何按题面使用观察或测量结果。所有题目使用同一份英文原文，不含逐题答案、房间、器材、类别或操作路线。[固定提示原文与运行配置](runs/four-arm-v05-20261209/operation-hints/manifest.json) · [评测源码清单](runs/four-arm-v05-20261209/operation-hints/source.json) · [原四组的同题证据](#规划文本怎样影响执行)

两组在同一批次覆盖全部 211 个 test variation，按题交错提交，两组的先后随题号清单交替。首条 User 消息均含同一 `<scoring_rules>` 文本，仅 `rules-mpo` 在其后另附同题发布的 `<plan>` 原文。两组都由 DeepSeek-V4.1-Flash 独立执行，沿用原温度、环境、动作菜单、30 个环境步、60 次 Executor 请求、4 条并发及每分钟 100 次请求的上限。未启用在线 Planner 或求助。本机 CPU 运行模拟器，模型通过同济接口访问。

主要结果为两组共同获评题中的净增满分数，即仅提示加 MPO 成功的题数减去仅提示成功的题数。按题配对重采样 10,000 次（种子 417），给出成功率差的 95% 区间，并报告全部 211 题的缺评上下界。次要指标为原生分、环境步、请求及已报告 token。两组独立重置同一 variation，另报这两组自身的首轮观察和原生菜单逐字相同的子集。接口缺评经核查后定向补跑，保留所有尝试和成本，模型实际输出造成的缺评保留。此前四组的结果作为历史参照，不进入本次主要比较的分母。

## v0.5 四组测试集对照

在 MPO 和无规划组都取得原生评分的 207 题上，固定 Executor 读入已发布的 MPO 规划后做对 107 题，无规划做对 78 题。满分成功率提高 14.01 个百分点，按题配对的 95% 区间为 [+7.25, +20.77]。仅 MPO 成功 41 题，仅无规划成功 12 题。即使把其余 4 题的缺评取遍成功和失败，全 211 题的差值仍在 +13.74 至 +15.64 个百分点之间。[MPO 与无规划的同题结果](/reviews/scienceworld/analysis.html#mpo-gains) · [逐题对话、模型请求与原始轨迹](/reviews/scienceworld/trajectories.html)

| 条件（各 211 题） | 满分 | 已评未满分 | 缺评 | 已评题的平均原生分 |
| --- | ---: | ---: | ---: | ---: |
| 无规划 | 78 | 131 | 2 | 9.75 |
| 首条 MPO 规划 | 109 | 100 | 2 | 33.65 |
| DeepSeek 在线规划 | 76 | 132 | 3 | 15.13 |
| Qwen 在线规划 | 74 | 130 | 7 | 15.62 |

两种在线规划与无规划比较，DeepSeek 在共同获评的 206 题上相差 −0.97 个百分点（95% 区间 [−7.28, +5.34]），Qwen 在 202 题上相差 −1.98 个百分点（[−9.90, +5.94]）。两项区间均跨零。表中各组的满分数包含仅该组获评的题，因此可以与同题配对的计数不同。[按条件读取逐题结果](../../data/sciworld/comparison/baseline_results.jsonl)

MPO 与无规划有 184 题的首轮可见观察和环境菜单逐字一致。其中 180 题共同获评，MPO 满分 90 题，无规划满分 68 题，差值为 +12.22 个百分点（95% 区间 [+5.56, +18.89]）。结果支持这些已发布规划对当前 Executor 的效用。两组只比较是否向 Executor 提供规划，每题每组一次采样，训练本身的贡献与跨模型泛化仍待验证。[首轮一致的子集与分类核查](/reviews/scienceworld/analysis.html#mpo-gains)

### MPO 多做对了哪些题

24 个任务类型中，MPO 相对无规划有 15 类净增、5 类持平、4 类净减。按模拟器的任务类型前缀合并后，物态变化、导电性、植物生长以及温度测量四类合计贡献 23 道净增。寿命判断净减 2 题。三级调色的 9 题，两组均没有满分。表中为同题满分数的差，每列只比较该条件与无规划均获评的题。[24 类任务的独胜题与轨迹](/reviews/scienceworld/analysis.html#mpo-gains)

| 任务族 | MPO 与无规划共同获评 | 仅 MPO 成功 / 仅无规划成功 | MPO 净增 | DeepSeek 在线净增 | Qwen 在线净增 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 物态变化 | 35 | 11 / 2 | +9 | −5 | −5 |
| 导电性测试 | 20 | 5 / 0 | +5 | −1 | −1 |
| 植物生长与结果 | 20 | 5 / 0 | +5 | +3 | +4 |
| 使用温度计与测熔点 | 20 | 6 / 2 | +4 | +3 | +5 |
| 混合与调色 | 25 | 3 / 0 | +3 | +1 | −1 |
| 寻找生物或物品 | 40 | 5 / 3 | +2 | −2 | −2 |
| 识别生命阶段 | 9 | 2 / 0 | +2 | 0 | +1 |
| 给电器供电 | 8 | 2 / 1 | +1 | 0 | −1 |
| 按寿命选择动物 | 30 | 2 / 4 | −2 | −1 | −4 |
| 合计 | 207 | 41 / 12 | +29 | −2 | −4 |

共同获评的 207 题中，MPO 的平均原生分比无规划高 23.39 分（配对 95% 区间 [+11.23, +35.86]）。25 题从无规划的 −100 分变为 MPO 的 +100 分，反向有 9 题。这两种变化的净贡献占全部原生分增量的 66%。以任务类型为单位有放回地抽取 24 类，保留抽中类型的全部共同获评题，重复 10,000 次（种子 417）。满分成功率差的 95% 区间为 [+6.34, +21.61] 个百分点。再只看首轮观察、菜单都相同且两组都没有重试或补跑记录的 133 道共同获评题，仍有 21 题仅 MPO 成功、6 题仅无规划成功，差值为 +11.28 个百分点。这些是主比较之外的敏感性分析。[配对数据与缺评记录](../../data/sciworld/README.md)

### 规划文本怎样影响执行

211 道公开题面都写了 `focus`。MPO 的 211 份规划都保留这个词，186 份还写了 `teleport`。在线 Planner 的提示要求给出抽象子目标，将具体环境命令留给 Executor。实际交付的初始计划中，DeepSeek 有 81/211 份写了 `focus`，Qwen 有 58/204 份，两组均没有写 `teleport`。首个环境动作实际选择传送的题数为 MPO 141、无规划 72、DeepSeek 77、Qwen 68。词频按不区分大小写的英文完整单词统计，只计 Executor 收到的初始计划步骤，未包含模型推理文字。词频描述了提示的具体程度，不能估算某个词带来的成功率变化。[MPO 规划原文](../../data/sciworld/metaplan/metaplan_test_mpo.jsonl) · [在线 Planner 收到的实际提示](/reviews/scienceworld/trajectories.html?task=10_454&arms=deepseek-text,qwen-text)

41 道仅 MPO 成功的题中，无规划有 25 道在最后一个环境动作 `focus on …` 后以 −100 分终止，其余 16 道耗尽执行预算。反过来，12 道仅无规划成功的题里，MPO 也有 9 道在 `focus on …` 后得到 −100 分。三条首轮可见输入一致的轨迹说明了对象、顺序和实际执行的区别。

| 同题对照 | 原始动作与原生分 |
| --- | --- |
| [熔化铅 3_21](/reviews/scienceworld/trajectories.html?task=3_21&arms=current-control,mpo-initial) | 两组前四个动作相同。MPO 组按计划先关注铅，再加热，得到 100 分。无规划组先拿铅加热，直到铅已气化才执行关注，得到 −100 分。 |
| [未知物导电性 10_454](/reviews/scienceworld/trajectories.html?task=10_454&arms=current-control,mpo-initial,deepseek-text,qwen-text) | MPO 和无规划都观察到灯灭，都把样品放入紫盒。MPO 组先按题面关注样品，得到 100 分。无规划组只查看样品，放盒后反复读取题面，30 步结束得 10 分。两个在线初始计划也省去了明确的关注动作，两条轨迹各得 10 分。 |
| [测量导线温度 6_407](/reviews/scienceworld/trajectories.html?task=6_407&arms=current-control,mpo-initial) | MPO 规划写明先关注温度计、再关注导线。Executor 拿起温度计后直接关注导线，得到 −100 分。无规划组按题面顺序关注两者，测得 −18 °C，放入蓝盒，得到 100 分。 |

文本求助只覆盖部分轨迹。DeepSeek 有 27/211 道进入执行的题求助，3 道最终成功，20 道耗尽执行预算。Qwen 分别为 28/204、4 道和 18 道。求助由 Executor 主动触发，困难题更可能求助，不能用求助题的低成功率估算修订的效果。两种在线条件相对无规划分别有 20 对 22、29 对 33 道独胜，收益与损失相互抵消。即使按最有利于在线 Planner 的方式填满所有缺评，当前 211 题上的增幅上界也分别只有 +0.47 和 +1.42 个百分点。[在线求助与配对汇总](/reviews/scienceworld/analysis.html)

有些任务中，MPO 把题面已有的验收要求写成了明确的动作对象和顺序。这可能帮助 Executor 在正确状态下执行操作。测温反例也表明，Executor 有时会跳过正确的指示。MPO 与在线组的规划来源、具体程度和内容均有差别，在线组还开放了求助。后续两组固定通用操作提示，测得逐题 MPO 文本的增量。高层步骤安排的独立作用还需要控制规划中的逐题操作知识。[ScienceWorld 同提示对照](#相同操作提示下的-mpo-对照) · [ALFWorld 同规则对照](../alfworld-stage-delegation/v05-mpo-gains.md)

### 缺评与补跑

首轮 844 条中有 734 条获评。逐条核对其余 110 条的终局和最后一次模型调用，98 条收到 HTTP 429，均无模型回复，其中 53 条停在初始 Planner，45 条停在 Executor。其余 12 条已经收到模型内容，10 条达到输出上限，2 条缺少编号规划。待其他评测结束后，只对这 98 条重新取样，使用相同模型、提示和逐条预算，并发降到 2 条，每分钟最多 60 次请求。补跑得到 26 条满分、70 条已评未满分和 2 条模型输出缺评。[逐条补跑及归档](/reviews/scienceworld/analysis.html#recoveries)

最终 830 条获评。剩余 14 条都有模型回复。7 条 Executor 回复用满 768 token，4 条 Qwen 初始规划用满 1,536 token，均以 `length` 停止。另有 3 条 Qwen 初始规划以 `stop` 正常结束，但没有编号步骤。举例说，`0_26` 返回 145 token 的文字，`9_677` 返回一条动作。对照组 `1_23` 首轮在第 2 个环境步之后收到 HTTP 429，补跑后环境给出 −100 分。最终由接口或网络中断造成的缺评为 0 条。[14 条缺评的原始回复](/reviews/scienceworld/analysis.html#missing-scores) · [0_26 的规划回复](/reviews/scienceworld/trajectories.html?task=0_26&arms=qwen-text#qwen-text-event-2) · [1_23 的接口错误](/reviews/scienceworld/trajectories.html?task=1_23&arms=current-control&attempt=2-api-reevaluation#current-control-api-error) · [1_23 的最终轨迹](/reviews/scienceworld/trajectories.html?task=1_23&arms=current-control)

北京时间 12 月 9 日 23:38:01 至 23:39:38，Qwen 批次在最后一次正常回复后连续 88 次收到 HTTP 429，含自动重试。43 条首轮终局轨迹在这段时间因初始 Planner 请求遭拒而缺评。23:39，使用相同主凭据向同一模型发送一次最多输出 1 token 的诊断请求。学校接口明确返回“套餐额度已用尽”，没有返回模型内容或用量。23:42 切换到授权的 `TONGJI_API_KEY_LX`，此后使用 LX 直至实验结束。早期逐条轨迹只记录 SDK 错误类，无法从每次 429 单独判定服务端原因。[脱敏诊断响应](runs/four-arm-v05-20261209/provider-checks.jsonl) · [实际额度切换记录](runs/four-arm-v05-20261209/provider-key-switches.json)

### 实际用量

| 条件 | 环境步 | Planner 请求 | Executor 请求 | 已报告 token | 未返回用量的请求 | 归档尝试 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 无规划 | 3,716 | 0 | 3,858 | 227,908,861 | 79 | 79 |
| 首条 MPO 规划 | 2,784 | 0 | 2,832 | 136,340,159 | 5 | 5 |
| DeepSeek 在线规划 | 4,046 | 325 | 4,179 | 244,006,236 | 65 | 65 |
| Qwen 在线规划 | 3,638 | 433 | 3,769 | 235,577,340 | 118 | 118 |
| 合计 | 14,184 | 758 | 14,638 | 843,832,596 | 267 | 267 |

总用量覆盖 844 条最终轨迹和 267 条归档尝试。归档中 259 条以 HTTP 429 中断，8 条超时。另有上文的一次额度诊断请求。含补跑的墙钟为 3 小时 22 分钟，北京时间自 12 月 9 日 21:59 至 10 日 01:21。各组经历的接口故障数不同。仅统计各组 211 条最终轨迹时，MPO 共用 2,760 个环境步和 135,277,791 个在线 token，无规划共用 2,992 步和 189,734,728 个在线 token。MPO 规划的上游训练与生成用量未知。[成本与逐题明细](../../data/sciworld/README.md)

只取 207 道共同获评题的最终轨迹，MPO 比无规划少用 44,183,555 个在线 Executor token（24.8%）。其中 41 道仅 MPO 成功的题合计少用 44,476,416 个，其他题合起来略有抵消。在两组都成功的 66 题上，MPO 从 601 步降到 567 步，token 却从 14,180,238 增到 15,159,272（+6.9%）。因此，这批任务的总节省主要来自一组成功、另一组失败时的成本差，每次成功执行的 token 开销仍可能更高。子集按两组实际结果选取，只描述成本构成。[最终轨迹和归档成本口径](../../data/sciworld/README.md)

### 对照设置与复现

本轮检验首轮提供 MPO 已发布规划，能否改变固定 Executor 在 ScienceWorld 的任务成功率。MPO 文本可能补充操作知识，也可能给出不适合当前观察的步骤。主比较是 MPO 减无规划，另外两组用 DeepSeek 或 Qwen 在线规划并允许文本求助。后两组同时改变初始规划和求助权限。[ALFWorld 对照设置](../alfworld-stage-delegation/README.md#mpo-首条消息四组对照)

四组使用 MPO 测试清单的全部 211 个 variation，覆盖 24 类任务。按任务类型和 variation 编号配对，每组独立重置，每题每组保留一条最终轨迹。接口故障的早先尝试另行归档。MPO 组按原始 ID 和公开题面载入 `metaplan_test_mpo.jsonl` 的 `workflow`，只在 Executor 首条 User 消息插入。程序只向模型提供公开任务、可见观察、可选动作和本组允许的规划消息。环境使用 ScienceWorld 1.2.3 的 `easy` 模式，关闭参考路径生成。

四组固定 DeepSeek-V4.1-Flash Executor，温度 0.6，最多输出 768 token。在线 Planner 使用 DeepSeek-V4.1-Flash 或 Qwen3.8-27B，温度 0.2，最多输出 1,536 token。各角色使用 `reasoning_effort=none`，模型 seed 沿用未指定设置。每条上限为 30 个环境步和 60 次 Executor 请求。首轮最多 4 条并发，共享每分钟 100 次请求，暂时性接口故障按原协议最多自动补跑一次。本机 i9-12900H CPU 运行 Java 21.0.13.1 模拟器，同济接口运行模型。Python 版本为 3.11.18。三批使用同一份工作区源码快照，Git 基线为 `0428698`。[评测源码清单](runs/four-arm-v05-20261209/deepseek-control/source.json) · [复现命令](../../src/recipe/stage-delegation/README.md#scienceworld-四组对照)

主要指标为同题达到原生满分（100 分）的成功率差。按 ALFWorld 口径，在两组均获评的 variation 上配对重采样 10,000 次，随机种子为 417。95% 区间描述按题抽样的不确定性，全清单上下界描述缺评可取成功或失败的范围。环境终止或执行预算用尽时读取当时的原生分，均分保留部分分与负分。模型请求出错或回复违反协议而中断时，成功与奖励均记为缺评。

原生后端独立重置同一 variation 时，物品的描述顺序和部分动作别名可能变化。首批的 `0_27` 两组都在画室看到三杯相同颜色的颜料，但三杯的列出顺序和可选动作中的指代不同。主比较按预定的 variation 配对。网页另外标记各题首轮观察和原生动作菜单与无规划组是否逐字一致，并在 MPO 与无规划一致的题上补充配对统计。这个子集按可见输入确定。

## v0.3 导电性推演

2026-12-07 · 串行阶段委派协议 v0.3 · 审核材料

用 v0.3 在 ScienceWorld 推演同一套交接和求助。Executor 提交带出处的更新，运行器保存跨会话记录，Planner 和下一阶段读取需要的条目。任务换成开发集 `test-conductivity-of-unknown-substances` variation 300。按公开题面，先关注样品 O，导电放红盒，不导电放绿盒。[待审协议](../alfworld-stage-delegation/README.md#待审协议) · [ScienceWorld 官方任务表](https://github.com/allenai/ScienceWorld#tasks)

| 时点 | Executor 提交、运行器保存 | 下一阶段或当前会话读到什么 |
| --- | --- | --- |
| 第 5 步，准备后正常交接 | Executor 引用第 3、5 步。O 已被关注，样品和测试器材都在工作间。运行器保存这些观察，并记录读数待确认。 | Planner 派发测试阶段。新会话读取样品 O、器材所在位置、读数尚待确认，以及余下 35 步。 |
| 第 11 步，测试中途求助 | Executor 回报红灯灭并附观察。运行器写入「本次灯灭」，保留「导电性待确认」。 | Planner 请求检查蓝线。当前会话继续，读取补证要求和余下 29 步。第 12 步原生观察确认蓝线有一端未接。Executor 在本阶段补接并重测。 |
| 第 16 步，测试结果交接 | Executor 引用补接、等待和灯亮的原生事件。运行器更新当前读数，早先的灯灭仍可按出处回看。 | Planner 派发分类阶段。新会话读取 O、补接后灯亮的观察、题面给定的盒子规则和余下 24 步。第 17 步放入红盒，原生终局为 100 分。 |

从相同的 11 步前缀直接按灯灭分类，放入绿盒后原生终局为 −100 分。这说明在本题中，状态需要区分「观察到灯灭」和「样品不导电」。交接和求助消息由脚本设定，动作、观察与评分来自原生环境。这个推演用于检查信息流，模型的自然求助和在线策略收益仍待验证。[逐步回放与状态快照](../planner-centered-v2/runs/stage-delegation-review-20261207/sciworld/evidence.md)

<details>
<summary>设置与复现</summary>

ScienceWorld 1.2.3、Py4J 0.10.9.9、OpenJDK 25.0.5.1、Python 3.11.18。沿用仓库 ScienceWorld 适配器和 `easy` 设置。每个分支预算 40 个环境动作，模型调用 0 次。公开任务内容由模拟器加载，官方参考走法仅用于准备本地脚本。两条回放分别重置同一 variation 后重放相同前缀。阶段切换和同会话继续属于对轨迹的标注，两条原生回放各自在一个持续的环境内执行。

本地运行目录内的 `walkthrough.json`、`dark-direct-classification.json` 和 `state-handoff.json` 保存原生轨迹与标注。`annotate.py` 检查共享前缀、原生终局、证据编号和读取内容。从仓库根目录用下列命令可重放主分支。ScienceWorld 的 Python 与 Java 通过本机回环通信。

```bash
run_dir=experiments/planner-centered-v2/runs/stage-delegation-review-20261207/sciworld
PYTHONPATH=src conda run --no-capture-output -n planner-eval python "$run_dir/replay.py" \
  --actions "$run_dir/walkthrough.actions" --output /tmp/sciworld-v03-replay.json
```

</details>

## v0.4 实机验收

2026-12-08，按研究者指令，用最新工作区代码实跑一次导电题 variation 300。使用开发集公开题面，沿用 Qwen3.8-27B、DeepSeek-V4.1-Flash、35 个环境步和 8 次 Planner 调用的上限。此次验收检查整题计划能否进入 Executor 会话、文本动作能否执行，以及自然求助若发生，是否能将修订计划送回同一会话。按原生终局或预算停止，观察计划更新、环境步、模型调用和实际 token。[运行清单](runs/v04-dev-300-20261208/run/manifest.json)

运行在第 12 步结束，原生奖励 −1。Planner 输出的七步计划被接受。Executor 正确关注样品 O（事件 #14），接线后观察到红灯灭（#26），下一步把样品放入绿盒（#28）。没有求助，实跑因此只覆盖初始计划和文本动作。共调用 Planner 1 次、Executor 12 次，接口报告 139,091 token，其中输入 137,971、输出 1,120。墙钟约 44 秒。[离线验收页](runs/v04-dev-300-20261208/stage-delegation.html) · [原始轨迹](runs/v04-dev-300-20261208/run/trial.json)

运行使用本地工作区修改，基线为 `f41f2b8`。未指定模型 seed。运行清单记录采样参数和依赖版本。下列产物仅在本地保存。[启动命令](runs/v04-dev-300-20261208/run.sh) · [本轮源码补丁](runs/v04-dev-300-20261208/source.patch)

后续按新版消息格式复跑导电题，并增加斜面摩擦题。一并查阅两条 ScienceWorld 记录和 ALFWorld 对应轨迹。[四题交互验收](../alfworld-stage-delegation/README.md#v04-四题交互验收)

调整重规划消息后，按原设置再跑一次导电题。该次耗尽 35 个环境步，奖励 0.19，未触发求助。[本次与双报纸的交互记录](../alfworld-stage-delegation/README.md#重规划-user-消息复验)

Planner 改为直接输出编号步骤后，两道 ScienceWorld 题各复跑一次。导电题触发五次求助，耗尽 35 步，奖励 0.1。斜面摩擦题在第 15 步成功。[编号步骤四题复验](../alfworld-stage-delegation/README.md#无标签编号步骤四题复验)

恢复双块输出后，两题各复跑一次。导电题耗尽 35 步，奖励 0.19。斜面摩擦题在第 15 步原生失败。两题共发出 8 次重规划，全部以 `stop` 结束。[恢复双块输出四题复验](../alfworld-stage-delegation/README.md#恢复双块输出四题复验)

加入 `KEEP` 后，导电题跑满 35 步，奖励 0.29。斜面题最后一次 Planner 回复包含 `KEEP`，但缺少 `<plan>` 开标签，运行器以 `missing_plan` 停止。[求助边界与 KEEP 四题复验](../alfworld-stage-delegation/README.md#求助边界与-keep-四题复验)
