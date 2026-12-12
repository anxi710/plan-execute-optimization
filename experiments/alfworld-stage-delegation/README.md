# 串行阶段委派协议

ALFWorld 本轮实验于 2026-12-09 收尾。给相同判分说明后，134 题中仅规则组成功 122 题，另加 MPO 规划成功 124 题。在线规划和训练集校准分别检验了求助行为与执行分岔，未更新模型参数。[阶段报告](phase-report.md) · [研究决定](../../RESEARCH.md#decisions) · [数据与成本口径](../../data/alfworld/README.md)

| 查什么 | 对应批次和证据 |
| --- | --- |
| 额外规划能否提高得分 | [相同判分说明](#同一判分规则下的-mpo-对照)和[原四组](#mpo-首条消息四组对照)使用同一批游戏。先看同批配对，再查[23 道重点题](v05-mpo-gains.md)。 |
| 两种在线 Planner 的差异 | [型号对照](#最新三组结果)纳入 Qwen 复跑、API 恢复与 [KEEP 复评](#keep-格式补充复评)。其中无规划组成功 108 题。 |
| 文本求助和原生工具的差异 | [求助渠道](#三组横向对照)另跑无规划，确认成功 103 题。[402 条轨迹分析](v05-three-arm-analysis.md)只对应这一批。 |
| 同一状态下换计划或答复 | [训练集八条后缀](#训练集八条后缀校准)来自两道训练题，和未见测试集分开统计。 |
| 协议如何确定 | [v0.3 草案](#v03-历史草案)推演跨会话交接。[v0.4 定稿](#v04-定稿协议)与后续全量对照使用单会话。 |

## 判分规则与首轮规划

### 同一判分规则下的 MPO 对照

在 23 道只描述物品应当干净或冷却的题中，补齐判分说明后净差由 14 题降至 1 题。仅规则组逐题复现了原 MPO 组的成败，原来只有 MPO 成功的 14 题这次两组全部成功。这次唯一的独胜是第 36 题，两组均洗了物品，仅规则组取到了 `butterknife`，MPO 组取到了目标 `knife`。新增 268 条计分轨迹全部获得原生评分，原四组的 536 项逐题结果、成本和轨迹路径均与此前一致。[六组网站](/reviews/alfworld-mpo/analysis.html#scoring-rules) · [23 道题的逐题结果](/reviews/alfworld-mpo/analysis.html?subset=focus#tasks) · [得分归因与实例](v05-mpo-gains.md)

| 范围 | 仅规则成功 | 规则＋MPO 成功 | 仅 MPO 组胜／仅规则组胜 | 配对成功率差，95% 区间（百分点） |
| --- | ---: | ---: | ---: | ---: |
| 主要比较，23 道形容词题 | 20/23 | 21/23 | 1／0 | +4.35 [0, +13.04] |
| 其中的清洁题 | 13/15 | 14/15 | 1／0 | +6.67 [0, +20.00] |
| 其中的冷却题 | 7/8 | 7/8 | 0／0 | 0 [0, 0] |
| 其余 111 题 | 102/111 | 103/111 | 6／5 | +0.90 [−4.50, +6.31] |
| 全部 134 题 | 122/134 | 124/134 | 7／5 | +1.49 [−3.73, +6.72] |

23 题中共同成功 20 题，共同失败 2 题。8 道冷却题的配对结果逐题相同，重采样这些观察值只能得到零差值。全量共同成功 117 题，共同失败 5 题。23 题的计分轨迹中，仅规则与规则＋MPO 分别用了 307 和 255 个环境步，已报告 token 为 954,749 和 655,538。计入所有归档尝试和重发时，这 23 题分别用了 352 和 272 步、1,036,569 和 673,109 个已报告 token。

| 全部 134 题的实际成本（含归档及重发） | 成功／失败／缺评 | 环境步 | Executor 请求 | 已报告 token | 无用量回执的请求 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 仅判分规则 | 122／12／0 | 2,123 | 2,252 | 5,584,628 | 96 |
| 判分规则＋MPO | 124／10／0 | 1,793 | 1,867 | 4,485,338 | 56 |

两组均无在线 Planner 请求。首轮加恢复共 51 分 22 秒，北京时间 22:03:56 至 22:55:18。两组的 22 条原生失败均用尽 30 个环境步。只统计全量最终计分过程时，仅规则组用了 1,728 步和 4,753,127 个 token，规则＋MPO 组用了 1,563 步和 4,072,904 个 token。离线 MPO 训练和原始规划生成的成本未知。本地环境、Executor 和执行预算沿用原四组，运行源码为 `0428698` 加工作区修改。[运行清单](runs/rules-v05-20261209/manifest.json) · [源码快照](runs/rules-v05-20261209/source.json) · [804 行 baseline 结果](../../data/alfworld/comparison/baseline_results.jsonl)

首轮自动重试后仍有 39 条未获评分。仅规则组 27 次限流、1 次超时，规则＋MPO 组 11 次限流，最后一次模型请求都没有回复。逐题复现请求并从中断处续跑后，前者 23 成功、5 失败，后者 7 成功、4 失败。23 道重点题中仅规则组的 #20、#56、#92 经过续跑，分别取得 0、1、1 分。续跑中有 25 次暂时性故障，均在同一请求重发。全部成本包含首轮自动重试前的 88 次无回复请求，以及上述 39 和 25 次故障。最后完全离线重放两组的 268 条计分轨迹，各步动作、观察、候选菜单、环境步数及全部原生分数逐项一致。[原中断记录与续跑](/reviews/alfworld-mpo/analysis.html#recoveries) · [首轮清单](runs/rules-v05-20261209/manifest-before-api-reevaluation.json) · [中断请求清单](runs/rules-v05-20261209/api-reevaluation.json)

#### 本轮协议

在原四组之外新增两组，各跑同一批 134 道未见游戏。工作假设是，如果原先的优势主要来自规则提示，固定规则后，两组在 23 道形容词题上的配对差会缩小。

两组均采用无在线 Planner 的 DeepSeek-V4.1-Flash，在首条 User 消息中、初始观察之后收到同一段英文规则。规则文字在所有 134 题上逐字相同，既不读取游戏的隐藏状态，也不指定物品编号或搜索路线。“规则＋MPO”组在规则后再收到既有的同题 MPO 规划原文。后续消息沿用原执行循环。

> For a goal that asks for a clean or cool object, the score checks the state of the same object that is placed. Cleaning the object with a sinkbasin sets its clean state. Cooling the object with a fridge sets its cool state. Placing the object alone does not set either state. An examine response that describes an object as "normal" does not certify either state.

运行前固定主要指标为下列 23 题中“规则＋MPO”减“仅规则”的原生成功率差。清洁题为 2、14、20、30、36、42、54、56、57、59、60、70、82、92、111。冷却题为 23、29、35、40、41、43、61、66。两组逐题配对，报告各自独胜、共同成功和共同失败。沿用按游戏重采样 10,000 次的 95% 区间（seed 417），单独列缺评。134 题总体、其余 111 题和旧两组的对应结果作参照。该子集由上一轮发现，本轮在读取新结果前固定。

每题每组各从同一游戏初态独立重置一次。共 268 条新轨迹，按题号奇偶交替安排两组的先后顺序。沿用温度 0.6、输出上限 768 token、无模型 seed、每条最多 30 个环境步和 60 次 Executor 调用，4 并发共用每分钟 100 次请求。暂时性 API 错误最多自动补跑一次，成本计入归档尝试。模型走同济接口，本地 CPU 运行环境，预计共用约 800 万至 1,200 万 token、35 至 60 分钟。既有四组沿用原评分。新组的原始消息、轨迹和计分结果随同一份 baseline 数据发布。

首批请求出现限流和超时。按研究者要求，在汇总成功数前确定恢复范围。两组中由暂时性 API 故障造成缺评、最后一次请求没有收到回复的轨迹全部纳入。从原初态重放已保存的回复，核对环境反馈、动作菜单和请求后，从中断点按剩余预算继续执行。续跑期间再遇暂时性接口故障时，等待后重发同一请求。原始中断轨迹归档，成本计入实际请求，重放前缀只计一次。已获原生评分的成功和失败均保留原终局。

### MPO 首条消息四组对照

固定 DeepSeek Executor 在本轮 134 个游戏上，无规划组成功率为 80.60%，首条消息加入 MPO 规划的组为 91.04%。18 题只有 MPO 成功，4 题只有无规划成功，104 题双方都成功，8 题双方都失败。配对成功率差为 +10.45 个百分点，95% 区间为 [+3.73, +17.16]。MPO 文本同时给出判分所需的操作和行动顺序，原四组同时改变了这两项。新增的两组固定了判分说明。原三组的 402 项逐题结果和成本已与先前导出的索引核对一致。[原四组得分分析](/reviews/alfworld-mpo/analysis.html#mpo-gains) · [逐组 baseline 结果](../../data/alfworld/comparison/baseline_results.jsonl) · [可复用的数据](../../data/alfworld/README.md)

| 条件 | 成功／失败／缺评 | 相对无规划的成功率差，95% 配对区间（百分点） | 共同获评 | 环境步 | Planner／Executor 请求 | 已报告 token |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MPO 初始规划 | 122／12／0 | +10.45 [+3.73, +17.16] | 134 | 1,598 | 0／1,619 | 4,151,072 |
| 最新无规划 | 108／26／0 | 参照 | 134 | 2,154 | 0／2,294 | 7,331,557 |
| DeepSeek 文本 Planner | 107／27／0 | −0.75 [−7.46, +5.97] | 134 | 2,109 | 233／2,200 | 7,768,425 |
| Qwen 文本 Planner | 101／22／11 | +0.81 [−4.88, +6.50] | 123 | 1,864 | 273／1,989 | 7,245,761 |

四组共同获评的 123 题中，MPO、无规划、DeepSeek 规划、Qwen 规划分别成功 111、100、97、101 题。两两比较时，MPO 相对 DeepSeek 规划在 134 题上高 11.19 个百分点，95% 区间为 [+5.22, +17.91]。相对 Qwen 规划在 123 题上高 8.13 个百分点，区间为 [+1.63, +15.45]。这两组辅助比较同时改变规划模型和重规划权限。

MPO 在线少用 25.8% 的环境步和 43.4% 的已报告 token。表中成本含所有尝试，MPO 有 3 次请求缺用量，无规划有 22 次。只取 134 题各自的计分轨迹，MPO 和无规划分别用 1,580／2,087 步和 4,126,494／7,075,776 token。在双方都成功的 104 题上，环境步共 1,043／1,245，逐题步数差的中位数为 0。发布方训练与生成这些规划的成本未知。

#### 设置与数据来源

本轮测量已发布 MPO 文本的作用。若要估计训练的贡献，还需同一基座、同样接口的训练前后对照。

复用三组已有评分，含 DeepSeek 的 KEEP 续跑。第四组在同一批 134 个 `valid_unseen` 游戏上分别重置一次。首条 User 消息在初始观察和动作候选之间增加 `<plan>` 段，内含发布的 `metaplan_test_mpo.jsonl` 中的 `workflow` 原文。后续回合通过会话历史保留首条消息。系统提示、环境候选、工具权限、采样和执行预算沿用最新无规划组。在线仅调用 DeepSeek-V4.1-Flash Executor。

题号映射、重复题面和 #50 措辞差异见[配对说明](../../data/alfworld/README.md#文件与配对)。Executor 仍收到原三组的题面。运行目录保存每题来源行和原文。

主比较预定为 MPO 减最新无规划的同题成功率差。按游戏配对重采样 10,000 次，报告 95% 区间、双方各自独胜题数及缺评。其余两组作辅助对照。成本包含归档尝试的环境步、模型调用和已报告 token。每题 30 环境步、60 次 Executor 调用，共用 4 并发和每分钟 100 次请求，暂时性 API 错误最多自动重试一次。按上一轮无规划组估计约 2,300 次请求、700 万至 800 万 token、25 至 45 分钟。本地 CPU 运行环境，离线规划沿用发布产物。每题每组一个终局，采样 seed 未指定。

本次执行使用 `temperature=0.6`、`max_tokens=768` 和 `reasoning_effort=none`。测试游戏和 PDDL 问题逐题核对。导出时逐次核对 Executor 实际收到的系统消息、首条用户消息、动作菜单和工具。全部 134 题取得原生评分，12 个失败均用尽环境步数。#9、#53 的限流和 #70 的超时各补跑一次。接口报告 4,107,476 输入 token 和 43,596 输出 token。配对重采样使用 seed 417。

评测清单计时为北京时间 19:58:26 至 20:17:55，共 19 分 29 秒。文本环境使用本地 i9-12900H CPU、Python 3.11.18、ALFWorld 0.4.2 和 TextWorld 1.7.0，模型经同济接口推理。运行源码为 `0428698` 加工作区修改，实际副本保存在运行目录。原三组与 MPO 分批运行，本轮没有跨模型采样 seed 的方差估计。[运行配置与源码](runs/mpo-initial-v05-20261209/manifest.json) · [原始轨迹](runs/mpo-initial-v05-20261209/trials/mpo-initial/) · [复现入口](../../src/recipe/stage-delegation/README.md#mpo-首条消息对照)

#### 哪些任务贡献了增益

[MPO 的得分差异与 ALFWorld 的判分规则](v05-mpo-gains.md)按题面措辞汇总成功数，对读第 2、54 题的规划和环境反馈。

| 任务类型 | 题数 | MPO 成功 | 无规划成功 | 仅 MPO／仅无规划成功 |
| --- | ---: | ---: | ---: | ---: |
| 清洁后放置 | 31 | 26 | 18 | 10／2 |
| 冷却后放置 | 21 | 20 | 16 | 4／0 |
| 加热后放置 | 23 | 20 | 19 | 2／1 |
| 灯下查看 | 18 | 18 | 17 | 1／0 |
| 普通放置 | 24 | 22 | 22 | 1／1 |
| 双物体放置 | 17 | 16 | 16 | 0／0 |

净增的 14 题中，清洁和冷却合计贡献 12 题。这两类共 52 题，按原题如何表达目标再分组，增益集中在用形容词描述物品状态的题上。

| 清洁或冷却题的原始措辞 | 题数 | 无规划成功 | MPO 成功 |
| --- | ---: | ---: | ---: |
| `put a clean …`，放置干净的物品 | 15 | 3 | 13 |
| `put a cool …`，放置冷却的物品 | 8 | 3 | 7 |
| `clean some … and put …`，先清洗再放置 | 16 | 15 | 13 |
| `cool some … and put …`，先冷却再放置 | 13 | 13 | 13 |

前两行合计 23 题。MPO 成功 20 题，无规划成功 6 题。此前的 DeepSeek 文本 Planner 成功 10/23，Qwen 文本 Planner 成功 8/21，另有 2 题缺评。把这 23 题从全测试集拿出后，剩余 111 题中 MPO 与无规划各成功 102 题。措辞分组来自现有游戏，每题每组只运行一次，尚未在同一游戏中单独替换措辞。[逐题结果与原始题面](../../data/alfworld/README.md)

23 题中有 14 题仅 MPO 成功。逐条核对环境反馈，无规划 Executor 在这 14 题都拿到了目标物品，也都把它放到了指定类型的位置，但没有完成目标物品的清洗或冷却。14 份 MPO 规划都写出了这一步，14 条轨迹也都收到环境确认。[规划原文](../../data/alfworld/mpo_test_plans.jsonl) · [逐题轨迹](/reviews/alfworld-mpo/trajectories.html?arms=mpo-initial,current-control)

#### 清洁状态的可见性与判分

按游戏清单核对上述 23 题的 `game.tw-pddl`。15 道清洁题的初态均无 `isClean` 标记，8 道冷却题的初态均无 `isCool` 标记。每题的目标都要求同一个物品取得相应标记并放到指定类型的位置。动作定义中，水槽清洗写入 `isClean`，冰箱冷却写入 `isCool`。原无规划 Executor 的首条提示给出题面、初始观察和可选动作，没有说明这套判分规则。[游戏清单与本地环境文件](../../data/alfworld/README.md) · [第 54 题实际输入与反馈](/reviews/alfworld-mpo/trajectories.html?task=54)

用同一文本环境重放下表两条计分轨迹。每个分支从原游戏初态重置，到水槽后、仍持物时检查两次。只在一个分支的两次检查之间执行原轨迹的清洗动作，随后走同一路线放置。表中的 `won` 取放置后的原生反馈。重放使用固定动作，没有调用模型，也没有计入四组评分。

| 游戏与动作来源 | 清洗前检查 | 清洗后检查 | 放置后的 `won`（跳过清洗／执行清洗） |
| --- | --- | --- | --- |
| [#54，Qwen 轨迹](/reviews/alfworld-mpo/trajectories.html?task=54&arms=qwen-text) | `This is a normal mug 3. In it, you see nothing.` | `This is a normal mug 3. In it, you see nothing.` | 0／1 |
| [#2，MPO 轨迹](/reviews/alfworld-mpo/trajectories.html?task=2&arms=mpo-initial) | `There's nothing special about cloth 1.` | `This is a clean cloth 1.` | 0／1 |

#54 的观察模板先描述可盛物的杯子及其内容，两种状态都返回 `normal`。#2 的布在清洗后能显示状态。#54 的 DeepSeek 和 Qwen 初始规划都给出条件清洗，两组看到 `normal` 后都洗了杯子并成功。#20 两组也给出条件清洗，检查同一杯子后，DeepSeek 组清洗并成功，Qwen 组直接放置并失败。轨迹支持环境知识影响得分这一解释。只给规则的得分另见[同一判分规则下的 MPO 对照](#同一判分规则下的-mpo-对照)。[#54 四组轨迹](/reviews/alfworld-mpo/trajectories.html?task=54&arms=deepseek-text,qwen-text,current-control,mpo-initial) · [#20 四组轨迹](/reviews/alfworld-mpo/trajectories.html?task=20&arms=deepseek-text,qwen-text,current-control,mpo-initial)

#### 清洁任务中的两次胜负反转

#2 和 #4 都要求清洁布再放上台面，MPO 的规划都明确写了用水槽清洗。两题是按项目题号遇到的首个 MPO 独胜与首个无规划独胜。

| 游戏 | MPO 首条规划 | 无规划 |
| --- | --- | --- |
| [#2 的同题轨迹](/reviews/alfworld-mpo/trajectories.html?task=2&arms=mpo-initial,current-control) | 前三步与无规划相同，都到柜 1 取出布。随后到水槽洗布，再放上台面，7 步成功。 | 取布后直接放上台面。多次查看台面和布，30 步预算用尽。 |
| [#4 的同题轨迹](/reviews/alfworld-mpo/trajectories.html?task=4&arms=mpo-initial,current-control) | 从毛巾架拿了 `towel 1`，一直没有完成题目要求的 `cloth`，30 步预算用尽。 | 打开柜 1，取出 `cloth 2`，清洗并放上台面，7 步成功。 |

#2 的 DeepSeek 和 Qwen 初始规划都要求寻找已经干净的布，两组均失败。MPO 写出 `clean cloth with sinkbasin`，执行器也完成了这步。#4 显示，即使规划写对了操作，执行器仍可能认错物品。[#2 的四组轨迹](/reviews/alfworld-mpo/trajectories.html?task=2)

## Planner 型号对照

### 最新三组结果

DeepSeek 文本 #109 的 API 复评用 16 个环境步完成，获得原生奖励 1。三组均无 API 缺评。最新总表纳入 DeepSeek 五条 KEEP 复评的原生零分。#29、#36 取第一次续跑，#14、#40、#132 取第二次续跑。合并前 DeepSeek 为 107／22／5。[#109 轨迹](runs/deepseek-planner-v05-20261209/trials/stage-delegation/109.json) · [合并前索引](runs/qwen-planner-v05-rerun-20261209/comparison-before-keep-merge.json) · [最新三组总表](/reviews/alfworld-planners/analysis.html#overview-title)

| 条件 | 成功／失败／缺评 | Planner／Executor 请求，含归档 | 已报告 token，含归档 |
| --- | ---: | ---: | ---: |
| DeepSeek Planner | 107／27／0 | 233／2,200 | 7,768,425 |
| Qwen Planner | 101／22／11 | 273／1,989 | 7,245,761 |
| 最新无规划 | 108／26／0 | 0／2,294 | 7,331,557 |

| 同题对照，左减右 | 共同获评 | 左／右成功 | 成功率差（百分点） | 95% 配对区间 |
| --- | ---: | ---: | ---: | ---: |
| DeepSeek Planner − 最新无规划 | 134 | 107／108 | −0.75 | [−7.46, +5.97] |
| Qwen Planner − 最新无规划 | 123 | 101／100 | +0.81 | [−4.88, +6.50] |
| DeepSeek Planner − Qwen Planner | 123 | 97／101 | −3.25 | [−9.76, +3.25] |

三组均有分的 123 题上，DeepSeek Planner、Qwen Planner 和无规划分别成功 97、101、100 题。各配对区间均跨零。Qwen 在较后批次单独复跑，且仍有 11 条协议缺评。DeepSeek 的五条格式复评属于定向续跑。报告成本包含实际生成的两次续跑后缀、归档尝试和原运行，重放前缀只计一次。

### KEEP 格式补充复评

DeepSeek 文本组 #14、#29、#36、#40、#132 五条重规划原文逐字相同，均为 `<plan>KEEP</plan>` 后换行再写一个 `</plan>`。五条响应的终止标记均为 `stop`。研究者批准从原求助点续跑。复用该点前已保存的模型回复，重放环境动作并核对观察、动作菜单和请求消息。到原回复时只删掉多余的闭标签一次，交回严格的 KEEP。随后重新采样 Executor，仍按原规则处理接下来的求助。五题合计余下 78 个环境步。[独立补充复评目录](runs/deepseek-keep-reevaluation-v05-20261209/)

五条都成功通过原来的解析点。#29、#36 继续到 30 步并获原生零分。#14、#40、#132 再次求助时，Planner 又返回完全相同的多余闭标签，分别在总计 11、8、21 步时停止。没有一条观察到原生成功。这轮只纠正了分叉点的一次回复，其结果估计不了始终容忍该格式时的成功率。重放前缀无新 API 请求，实际后缀共用 33 次 Executor 和 5 次 Planner 请求，报告 221,375 token。[复评清单](runs/deepseek-keep-reevaluation-v05-20261209/manifest.json) · [原始与修正回复对照](/reviews/alfworld-planners/analysis.html#keep-review)

#### 重复闭标签协议与三题续跑

研究者批准重规划解析额外接受 `<plan>KEEP</plan>` 后恰好多一个 `</plan>`，并指定从 #14、#40、#132 的第二个阻塞点各续跑一次。沿用原模型、采样设置、30 环境步、60 次 Executor 请求及无独立 Planner 上限。三题合计尚有 50 个环境步。离线重放逐项核对环境观察、动作菜单和请求，原样返回三个已保存的 Planner 回复。后缀重新采样，逐题读取原生奖励。总表计入这三条复评原生评分，并保留原始尝试。[运行脚本](runs/deepseek-keep-duplicate-continuation-v05-20261209/run.py)

| 任务 | 第二个卡点 | 环境步（续跑前 → 终局） | 原生奖励 | 停止原因 |
| --- | ---: | ---: | ---: | --- |
| [#14](runs/deepseek-keep-duplicate-continuation-v05-20261209/trials/14.json) | E37 | 11 → 30 | 0 | 环境步预算 |
| [#40](runs/deepseek-keep-duplicate-continuation-v05-20261209/trials/40.json) | E35 | 8 → 13 | 0 | 60 次 Executor 调用预算 |
| [#132](runs/deepseek-keep-duplicate-continuation-v05-20261209/trials/132.json) | E61 | 21 → 30 | 0 | 环境步预算 |

三个分叉点都确认收到原计划。续跑中 #14 和 #40 分别又出现 15 次和 34 次相同的重复闭标签，运行器逐次识别为 KEEP。#40 新发出 42 次求助，只增加了 5 个环境步。运行约 2 分 36 秒，新增 93 次 Executor 请求、59 次 Planner 请求和 1,157,003 个已报告 token。三条都拿到原生评分。样本专门选自重复格式失败的轨迹，只能说明这三条在原预算下的结果。[可视化验收](/reviews/alfworld-planners/analysis.html#keep-followup) · [清单](runs/deepseek-keep-duplicate-continuation-v05-20261209/manifest.json) · [解析改动](runs/deepseek-keep-duplicate-continuation-v05-20261209/keep-parser.diff)

## DeepSeek Planner 同期对照

2026-12-09，研究者批准在官方 `valid_unseen` 上重跑文本重规划与无规划，各 134 题。动机是检查历史 Qwen3.8-27B Planner 的能力或输出兼容性，能否解释带规划收益不明显。新文本组的两个角色都使用 DeepSeek-V4.1-Flash。同期无规划组只使用同一个 Executor。

| 项目 | 启动前固定设置 |
| --- | --- |
| 任务和协议 | 切换 Planner 型号，沿用 v0.5 文本 `replan` 的消息、严格 `<plan>KEEP</plan>` 识别和执行规则。沿用相同的官方 134 个游戏，每组从同一初态独立重置。两组交替入队，共用并发和限速。 |
| 角色配置 | Planner 温度 0.2、输出上限 1,536 token。Executor 温度 0.6、输出上限 768 token。两角色 `reasoning_effort: none`，服务端采样 seed 未指定。每题最多 30 环境步、60 次 Executor 调用，Planner 无独立调用上限。 |
| 资源与恢复 | 4 并发，共享 100 请求/分钟。每题仅对暂时 API 故障补跑一次。预计约 4,600 次模型请求、1,470 万 token、50–90 分钟，按完整一轮授权，无需本地 GPU。 |
| 主比较 | 对同批新文本组和无规划组，报告原生成功差、双方有分时的同题配对区间和全量缺评界限。报告环境步、Planner 和 Executor 成本，计入归档请求。 |
| 历史比较 | 对齐历史 Qwen 文本组和历史无规划组，分别报告新旧 Planner 结果、新旧无规划波动，以及四组均有分题上的净收益差。历史轮的并跑条件、服务时段和采样不同。 |
| 机制证据 | 比较相同初始输入下的计划接收和任务条件，分开记录格式缺评、成功下发、Executor 采纳和环境确认。重点复查冷却、逐件交付和修订是否真的解开求助前的卡点。 |

跨模型跑完仍无清晰收益，可以削弱「仅因为使用 Qwen Planner」的解释，范围限于当前任务、协议和采样预算。若缺评偏多或区间仍允许有用的提升，结论保持未决。同型号换角色也不保证规划能力更强。[历史三组证据](v05-three-arm-analysis.md) · [运行目录](runs/deepseek-planner-v05-20261209/)

本轮已通过 134 个游戏的原生重置检查。服务 `planner-alfworld-deepseek-planner-v05-20261209.service` 的评测清单于 2026-12-09 16:27:19（北京时间）进入运行状态。与历史快照相比，工作区的运行入口仅多了独立无规划选项。框架、两个角色的提示词和环境代码与历史一致。[本轮命令](runs/deepseek-planner-v05-20261209/run.sh) · [清单](runs/deepseek-planner-v05-20261209/manifest.json) · [日志](runs/deepseek-planner-v05-20261209/run.log)

### 定向网络恢复

首轮于 17:18:17 结束，两组各有 134 条终局。北京时间 17:04–17:06，文本重规划 #89–93 和无规划 #82、#89–93 各在两次尝试中遇到连接错误或超时，最终均缺评。两组 #94 的自动恢复已有原生评分。研究者要求重跑断线缺评。保持原配置，仅将这 11 条的第二次失败移入归档，再从各题初态运行一次。逐题核对，其他 257 条的终局结果与补跑前相同。[断网证据与归档路径](runs/deepseek-planner-v05-20261209/network-recovery.json) · [补跑前结果](runs/deepseek-planner-v05-20261209/comparison-before-network-recovery.json)

首次定向补跑于 17:24:22 结束。文本组 #90、#91 成功，#89、#92 获原生零分，#93 的 Planner 请求再次超时。无规划 #89、#90、#91、#93 成功，#82、#92 获原生零分。共恢复 10 条评分。文本组 #109、#112 的连接错误发生于 17:11 左右，无规划 #16 的连接错误发生于 16:34，均属于其他时间窗口。[首次恢复日志](runs/deepseek-planner-v05-20261209/recovery.log) · [首次恢复后的比较](runs/deepseek-planner-v05-20261209/comparison-before-api-retry.json)

研究者随后要求重跑剩余四条 API 缺评。补跑于 17:45:25 左右结束。文本 #93 和 #112 分别用 7 步和 4 步取得原生奖励 1。无规划 #16 用 9 步取得原生奖励 1。文本 #109 的首次 Planner 请求再次超时，当次缺评。其余 264 条结果经核对均未改变。无规划 #16 的旧轨迹第一次已走 6 步，第 7 次 Executor API 请求遇到连接错误。自动补跑从初态开始，首次 Executor 请求再次遇到连接错误。两次都在原生终局前停止，运行器按 `runtime_error` 记录缺评。此轮结束时无规划 134 题全部获评，文本组有 5 条协议缺评和 #109 的 API 缺评。[四条补跑清单](runs/deepseek-planner-v05-20261209/api-retry.json) · [#16 首次连接错误](runs/deepseek-planner-v05-20261209/attempts/executor-only/16/1-retry.json) · [当时的逐题结果](runs/deepseek-planner-v05-20261209/comparison-before-api-reevaluation.json)

### 型号对照结果

以下是 17:45 四条补跑后的中间结果。DeepSeek #109 的后续复评和 Qwen 复跑均已计入[型号对照总表](#最新三组结果)。

换用 DeepSeek Planner 后，当时与同期无规划的配对成功率差为 +1.56 个百分点，接近历史 Qwen 对照的 +1.60。两次区间都跨零。DeepSeek 的初始计划更常正确保留冷却和逐件交付条件，也观察到了总 token 下降。整体成功率收益仍未确认。

| 全量结果，含网络恢复 | DeepSeek 文本 | 同期无规划 | 历史 Qwen 文本 | 历史无规划 |
| --- | ---: | ---: | ---: | ---: |
| 原生成功／失败／缺评 | 106／22／6 | 108／26／0 | 99／26／9 | 103／30／1 |
| 环境派发，含归档 | 2,032 | 2,154 | 2,032 | 2,205 |
| Planner／Executor 请求，含归档 | 168／2,058 | 0／2,294 | 196／2,095 | 0／2,315 |
| 已报告 token，含归档 | 6,346,398 | 7,331,557 | 7,349,198 | 7,393,062 |
| 求助次数，最终轨迹 | 11 | — | 59 | — |
| 严格 KEEP／实际下发修订 | 2／4 | — | 48／8 | — |

| 同题对照，左减右 | 双方获评 | 左独胜／右独胜 | 差值（百分点） | 游戏配对 95% 区间 |
| --- | ---: | ---: | ---: | ---: |
| DeepSeek 文本 − 同期无规划 | 128 | 9／7 | +1.56 | [−4.69, +7.81] |
| Qwen 文本 − 历史无规划 | 125 | 12／10 | +1.60 | [−5.60, +8.80] |
| DeepSeek 文本 − Qwen 文本 | 120 | 8／5 | +2.50 | [−3.33, +8.33] |
| 同期无规划 − 历史无规划 | 133 | 11／6 | +3.76 | [−2.26, +9.77] |

配对区间按游戏做 10,000 次重采样，分析 seed 为 417。当时 134 题的任意缺评填补界限为 [−1.49, +2.99] 个百分点。在四组均有评分的 120 题内，DeepSeek 文本相对同期无规划多成功 1 题，Qwen 文本相对历史无规划多成功 3 题。两次净收益之差为 −1.67 个百分点，区间 [−10.83, +7.50]。历史无规划本身也有波动，跨轮差不能单独归因于 Planner 型号。逐条核对了四组 536 条终局、134 个相同初态，以及两模型逐字相同的 134 份初始 Planner 请求。[当时的四组逐题结果与方法](runs/deepseek-planner-v05-20261209/planner-comparison-before-api-reevaluation.json) · [复算脚本](runs/deepseek-planner-v05-20261209/compare_planners.py)

DeepSeek 文本组的全量报告 token 比同期无规划少 13.4%。在 128 道双方都有分的最终尝试上，报告 token 为 579.4 万对 657.2 万，总计少 11.8%。逐题差的中位数为文本多 1,150.5 token，平均差区间约为 [−15,256, +2,594] token。总量差受少数长轨迹影响。97 道双方都成功的题中，文本平均少 0.89 环境步，步差中位数为 0，累计 token 少 2.3%。首轮至首次恢复结束约 57 分钟，额外四条补跑约 4 分钟，用了 23 次模型调用和 26,005 个已报告 token。两组全量共 4,520 次模型调用、1,368 万已报告 token。44 次调用无用量回执，接口账单未纳入。

### 初始计划与在线修订

对两模型在相同输入下实际下发的计划，按是否要求主动用冰箱降温、是否先交付第一件再拿第二件盲判。未下发的计划不计作能力错误。下表同时给出两份计划都已下发的同题数。

| 已下发的条件 | DeepSeek | Qwen | 双方均交付时 |
| --- | ---: | ---: | --- |
| 21 道冷却题，明确用冰箱主动降温 | 12/21 | 2/18 | 9/18 对 2/18 |
| 17 道双物体题，先交付第一件再取第二件 | 12/17 | 7/15 | 10/15 对 7/15 |

12 道明确写入冰箱降温的 DeepSeek 计划都出现了目标物体的原生冷却回执。冷却题成功数从历史 Qwen 文本的 10/21 升到 DeepSeek 文本的 16/21，同期无规划同样是 16/21。#115 从 Qwen 的水槽路线改成冰箱，DeepSeek 轨迹 E14 得到原生冷却回执，两条同期轨迹均 7 步成功。#126 两种 Planner 都安排不成立的冷却路线，均失败，同期 Executor 自行使用冰箱成功。#51 的 DeepSeek 初始计划写明先存第一瓶，文本组做完用了 12 步，同期无规划自行找到同一顺序用了 14 步，历史 Qwen 文本维持先拿齐的错误顺序而失败。17 道双物体题上，两条同期路线最后均成功 16 道。[初始计划分类](runs/deepseek-planner-v05-20261209/initial-plan-assessment.json) · [初始 Planner 原始回复](runs/deepseek-planner-v05-20261209/planner-initial-review.json)

当时 DeepSeek 组收到 133 份初始 Planner 回复，全部交付了计划。#109 在初始 API 调用缺评。历史 Qwen 有 6 个初始格式或截断缺评。DeepSeek 的 5 个重规划协议缺评均返回 `<plan>KEEP</plan>` 再多一个 `</plan>`，严格规则拒收。4 次修订都进入了下一条 Executor 的实际消息。[逐次修订与下发](runs/deepseek-planner-v05-20261209/planner-revision-review-before-api-reevaluation.json)

| 修订 | 原始轨迹对读 |
| --- | --- |
| #31 E30 | 建议从已找过的柜子和水槽转向厕所等处，E32 找到香皂，E38 清洗并成功。这次修订促成了实际转向。无规划也在第 11 步后自行采取同样的六个动作，两组均用 17 步。 |
| #34 E36 | 背书 Executor 已提出的炉头路线，未获得原生加热回执。同期无规划能用微波炉加热同一件 mug，仍失败。游戏目标需要的是 cup，两组都选错类型。 |
| #132 E22 | 让 Executor 找灯下隐藏的碗，E24 先拿走桌上其他物品，之后反复搜索。文本组后来在 KEEP 格式处缺评，同期无规划直接把碗带回灯旁，12 步成功。 |
| #133 E54 | 修订要求继续手持第一卷再找第二卷。Executor 自己先在 E60 放下第一卷，再取第二卷，30 步成功。同期无规划独立执行了正确顺序，共 26 步。 |

DeepSeek 在两类可核对的规划决策上改善，而且部分改善兑现成了实际操作。历史 Qwen 的计划问题能解释若干具体失败，不能单独解释整个测试集的收益。两轮都没有确认 v0.5 文本 Planner 能提升固定 Executor 的整体成功率。这使「该接口下净成功收益有限」更可信。证据仍包含一些局部解卡和观察到的效率收益，也容许本轮配对区间内的正收益。两轮各题只有一次采样，结论限于这些模型、提示词、任务和预算。

## Qwen 文本重规划复跑

2026-12-09，研究者批准仅重跑 Qwen3.8-27B Planner 的文本重规划组，共 134 道官方未见题。Executor 仍为 DeepSeek-V4.1-Flash。使用与 DeepSeek 文本组相同的 v0.5 提示、严格 KEEP、采样配置和执行预算。4 并发，100 请求/分钟。历史同配置约为 2,300 次请求、735 万 token、25–45 分钟。无规划使用最近一次 134 题全获评的同配置结果。

新审阅页保留 DeepSeek Planner、重跑的 Qwen Planner 和最新无规划三组。主指标为同题原生成功率差与配对区间。核对双方的成功、失败、缺评和含归档成本。Qwen 组属于后续运行批次，Planner 型号差异仍与运行时段和独立采样重合。首轮完成后检查缺评原文，对 API 导致的终局缺评另做定向复评，原尝试归档。最新对照中 DeepSeek 组尚有 #109 的 API 缺评，也按原快照复评。[独立运行目录](runs/qwen-planner-v05-rerun-20261209/)

Qwen 首轮于 18:22:30（北京时间）结束，约 26 分钟。134 条终局中有 18 条缺评。#28、#32、#58、#97、#99、#100、#101 为 API 连接错误，#38 为 API 超时。另有 8 条因输出截断、2 条因回复未能解析为计划而停止。只将 API 类从同一初态复评，原轨迹归档。[首轮日志](runs/qwen-planner-v05-rerun-20261209/run.log) · [复评清单](runs/qwen-planner-v05-rerun-20261209/api-reevaluation.json)

8 条 API 复评中，#32、#97、#100、#101 原生成功，#28、#38、#58 获原生零分。#99 收到 Planner 回复，但没有可解析计划。Qwen 最终无 API 缺评。11 条协议缺评均来自 Planner。

| 阶段 | 原因 | 题号 |
| --- | --- | --- |
| 初始规划 | 回复含工具样式的正文或未编号建议，无可解析计划 | #1、#22、#99 |
| 初始规划 | 输出达到 1,536 token 上限 | #3、#5、#39、#59、#69、#102、#104 |
| 重规划 | 输出达到 1,536 token 上限，停止于第 29 次求助 | #60 |

#1、#22 在初始规划回复里写出了类似 `computer_use` 点击调用的文本。#99 初态复评后给出了两条具体建议，以未编号的字符串数组呈现，仍触发 `missing_plan`。#60 要求将清洁后的锅放上台面。Executor 将锅放好后继续求助，环境始终没有确认清洁。第 29 次重规划已写出 `<plan>KEEP</plan>`，API 返回的 `finish_reason: length` 仍触发协议停止。[#1](/reviews/alfworld-planners/trajectories.html?task=1&arms=qwen-text#qwen-text-event-2) · [#22](/reviews/alfworld-planners/trajectories.html?task=22&arms=qwen-text#qwen-text-event-2) · [#99](/reviews/alfworld-planners/trajectories.html?task=99&arms=qwen-text#qwen-text-event-2) · [#60](/reviews/alfworld-planners/trajectories.html?task=60&arms=qwen-text#qwen-text-event-173) · [复评后的运行清单](runs/qwen-planner-v05-rerun-20261209/manifest.json)

## v0.5 求助渠道复验

2026-12-09，研究者要求严格识别 `<plan>KEEP</plan>`，并批准在完整 ALFWorld 测试集上比较原生工具与文本 `replan` 动作。上一轮在首个环境动作前出现了 `test`、`x`、`placeholder` 等求助。工作假设是求助渠道会影响提前和低信息求助的频率。如果文本动作仍常在具体操作可用时被选择，需继续检查 Executor 的选择和提示。[历史求助案例](runs/full-test-v04-20261209/planner-replies-review.md)

| 项目 | 固定设置 |
| --- | --- |
| 两种条件 | `replan-tool` 保留原生 `request_help`。`replan-action` 不注册求助工具，在 `<available_actions>` 加入 `replan`，由 Executor 输出 `Action: replan`。动作组可用已有的 `Thought:` 行报告阻塞，运行器附上可见证据。两组求助均不消耗环境步。 |
| 共同 KEEP 规则 | 只有一对完整 `<plan>` 标签，且块内单独写大写 `KEEP`，才保留原计划。块内可换行，块外的推理文字沿用原格式。 |
| 样本和资源 | 上一轮同一批官方 `valid_unseen` 134 个游戏。两组分别重置，各 134 条。Qwen3.8-27B Planner 和 DeepSeek-V4.1-Flash Executor，采样、上下文和 30 步／60 次 Executor 调用预算沿用上轮。Planner 默认无独立调用上限。共享 100 请求/分钟，4 并发，暂时性 API 错误最多补跑一次。 |
| 主要诊断 | 在已进入 Executor 的任务中统计首轮就求助的题数，以及首个环境动作前的求助题数和次数。分开报告无理由求助和 `test` 一类明确占位文字。回读具体动作可用、Executor 说要尝试却转向求助的轨迹。 |
| 配对结果与限制 | 记录缺评原因、原生成功率、环境步、调用和 token。两组共享严格 KEEP，上一轮结果仅作为历史参照。渠道包括动作列表、工具注册和相应指令，单轮对照只能估计该变化组合在固定模型上的表现。 |

授权规模为 268 条终局轨迹。按上轮带 Planner 组粗估 5,500 次请求、约 2,200 万 token 和 1–2 小时。本地使用文本环境，模型调用经同济 API。[运行入口](../../src/recipe/stage-delegation/README.md#求助渠道复验) · [本地运行目录](runs/replan-channels-v05-20261209/)

评测于 2026-12-09 03:04:19（北京时间）结束，模型评测用时约 58 分 26 秒。服务 `planner-alfworld-replan-v05-channels-20261209.service` 退出码为 0。运行目录保留 `0428698` 加工作区改动的实际源码、配置与 268 条终局轨迹。[实际命令](runs/replan-channels-v05-20261209/run.sh) · [运行日志](runs/replan-channels-v05-20261209/run.log) · [清单](runs/replan-channels-v05-20261209/manifest.json) · [源码快照记录](runs/replan-channels-v05-20261209/source.json)

### 求助渠道复验结果

在两组均进入 Executor 的 125 道同题上，文本动作组 0 题首轮求助，原生工具组 57 题首轮求助。此时还没有重规划回复进入会话。结果支持原生工具渠道及其提示诱发了开局求助。动作组仍发出 59 次求助，全部发生在已执行环境动作之后。[逐题对照与事件定位](runs/replan-channels-v05-20261209/comparison.json)

| 指标 | 文本 `replan` | 原生 `request_help` |
| --- | ---: | ---: |
| 终局轨迹 | 134 | 134 |
| 首轮求助／进入 Executor 的任务 | 0／128 | 60／129 |
| 首个环境动作前的求助次数 | 0 | 188 |
| 字面占位求助次数 | 0 | 136 |
| 求助次数（最终轨迹） | 59 | 228 |
| 原生成功／失败／缺评 | 99／26／9 | 92／33／9 |
| 已报告 token（含恢复尝试） | 7,349,198 | 12,334,360 |

占位按 `test`、`test` 加数字、`x` 或 `placeholder` 匹配。原生工具组还出现了 287 次缺少可解析动作行的回复，分布在 26 道题，文本动作组出现 1 次。在双方均有评分的 119 题中，动作组成功 94 题（79.0%），工具组成功 90 题（75.6%）。差值为 +3.36 个百分点，95% 配对 bootstrap 区间为 [−5.04, +11.76] 个百分点。动作组已报告 token 少 40.4%，其中两次归档接口请求未返回用量。成功率差在这一轮仍不确定。[原始轨迹](runs/replan-channels-v05-20261209/trials/) · [接口恢复记录](runs/replan-channels-v05-20261209/attempts/)

任务 0 的两组 Executor 首轮都说要查看台面。动作组随即执行 `go to countertop 1`，工具组先发送 `test` 和三次 `x`，然后才执行同一动作。任务 56 的动作组没有清洗盘子，Executor 却反复判断任务已完成并选择 `replan`，共求助 28 次，Planner 维持原计划 27 次。动作入口减少了开场噪声，完成状态判断仍会导致求助循环。[任务 0 动作组](runs/replan-channels-v05-20261209/trials/replan-action/0.json) · [任务 0 工具组](runs/replan-channels-v05-20261209/trials/replan-tool/0.json) · [任务 56 动作组](runs/replan-channels-v05-20261209/trials/replan-action/56.json)

两组共生效 242 次 `KEEP`，逐条核对均符合严格规则。动作组有三条重规划回复同时写了 `KEEP` 块和另一段完成计划，运行器拒绝把它们视作保留原计划。测试固定了同一套 KEEP 规则。工具注册、动作菜单与相应说明共同变化，当前数据说明渠道整体效应。[缺评及 KEEP 事件](runs/replan-channels-v05-20261209/comparison.json)

### 原生工具调用成功，求助场景选择异常

这批轨迹可以把工具是否调用成功与求助时机是否合适分开核查。任务 0 的首轮响应包含「先查台面」的思考文字，同时返回了结构有效的 `request_help`，参数为 `{"summary": "test"}`。接口结束原因为 `tool_calls`，运行器成功接收了该调用。工具组 60 次首轮求助中有 45 次匹配字面占位规则。这些调用可被接口正确传输，内容却没有指出高层阻塞。文本 `replan` 条件的首轮占位求助为零。[任务 0 原生轨迹，事件 5–6](runs/replan-channels-v05-20261209/trials/replan-tool/0.json) · [两种渠道的求助事件](runs/replan-channels-v05-20261209/comparison.json)

### 三组横向对照

三组共 402 条终局轨迹的配对结果、任务分层、行动诊断、成本和 32 次实际下发修订见[全量轨迹分析报告](v05-three-arm-analysis.md)。同目录 `v05-trajectory-audit.csv` 保留逐轨迹核查表。

2026-12-09，研究者批准追加一轮无规划的单 Executor 全集测试。沿用同一批官方 `valid_unseen` 游戏、DeepSeek-V4.1-Flash、采样设置、上下文和执行预算。无规划组从每题初态独立执行，共 134 条，无 Planner 调用。使用 4 并发和共享 100 请求/分钟，暂时性接口故障最多补跑一次。估算约 2,300 次请求、730 万 token 和 25–40 分钟。两个已完成的带 Planner 条件作为同题比较来源。无规划组另一个时段运行，三组之间的比较仍受采样与服务时段影响。[实际命令](runs/executor-only-v05-20261209/run.sh) · [带 Planner 两组原始结果](runs/replan-channels-v05-20261209/comparison.json)

无规划组于 2026-12-09 11:36:27（北京时间）结束，评测用时 26 分 21 秒，服务退出码为 0。这次运行完成 134 道题，共派发 2,315 次 Executor 请求，含 7 次归档尝试。任务 36 首次被限流，补跑时请求超时，保留为缺评。正式导出核对了三组各 134 个游戏、相同初态及角色配置，并保留了原始轨迹与恢复前尝试。[本次清单](runs/executor-only-v05-20261209/manifest.json) · [任务 36 的恢复记录](runs/executor-only-v05-20261209/attempts/executor-only/36/1-retry.json) · [三组数据](runs/executor-only-v05-20261209/site/data/index.json)

| 三组全量结果 | 文本 `replan` | 原生 `request_help` | 无规划 |
| --- | ---: | ---: | ---: |
| 原生成功 | 99 | 92 | 103 |
| 原生失败 | 26 | 33 | 30 |
| 缺评 | 9 | 9 | 1 |
| Planner／Executor 请求 | 196／2,095 | 362／2,585 | 0／2,315 |
| 已报告 token | 7,349,198 | 12,334,360 | 7,393,062 |

无规划组按全量轨迹确认成功最多。对双方均有评分的同题比较时，文本动作组相对无规划为 +1.60 个百分点（125 题，95% 配对区间 −5.60 至 +8.80），原生工具组相对无规划为 −4.03 个百分点（124 题，−10.48 至 +3.23）。两个带 Planner 条件的差值为 +3.36 个百分点，区间也跨零。文本动作组与无规划组的已报告 token 相近，原生工具组开销最高。两组带 Planner 结果来自同次运行，无规划组从相同初态另行复跑。比较受单轮采样和运行时段差异限制。[正式分析页](/reviews/alfworld-channels/analysis.html)

按题号展开真实请求、工具参数、回执和恢复前尝试。[对话气泡轨迹](/reviews/alfworld-channels/trajectories.html) · [任务 0 的首轮工具调用](/reviews/alfworld-channels/trajectories.html?task=0&view=compare#replan-tool-event-5) · [网页复现命令](../../src/recipe/stage-delegation/README.md#生成三组审阅网页)

#### 文本 replan 与无规划的胜负反转复核

在双方均获评分的 125 题中，22 题结果相反。文本组独自成功 12 题，其中 11 题未求助，任务 50 两次得到 `KEEP`。无规划组独自成功 10 题，文本组有 6 次 `KEEP` 和 1 次修订。修订以 `plan_update.kind: revision` 为入口，再核对是否进入下一轮实际 Executor 消息。22 题中唯一符合此条件的是任务 51。完整文本组另有 7 次已交付修订，发生在双方结果相同的任务中。[逐题比较数据](runs/executor-only-v05-20261209/site/data/index.json)

任务 51 是可观察到修订后行为分岔的反例。两组前五个环境动作一致，手持 `peppershaker 1` 时尝试取第二瓶都返回 `Nothing happens`，双方 E16 的库存都确认手持第一瓶。这个证据进入了文本组 E21 的重规划请求。E22 的修订让 Executor 换台面再回来刷新，仍要求拿齐两瓶才入抽屉。Executor 在 E23 收到完整修订并明确说按计划移动，E24、E26 执行往返，候选里仍无拿第二瓶的命令。后续搜索用完 30 步。无规划组 E22 先存第一瓶，E24 返回同一台面。场景文字与文本组 E26 一致，动作菜单却出现 `take peppershaker 2 from countertop 3`。随后拿取并放进同一抽屉，14 步成功。[任务 51 的修订与下一轮执行](/reviews/alfworld-channels/trajectories.html?task=51&view=compare#replan-action-event-23)

| 任务 | 原始交互分岔 | 判读 |
| --- | --- | --- |
| 14，清洁锅铲放入抽屉 | 两组拿同一把锅铲。文本组按初始计划 E3 在 E28 清洗，再放进抽屉，14 步成功。无规划组 E16 直接放进同一抽屉，30 步失败。 | 成功对应原计划写出的清洁前置步骤。[轨迹](/reviews/alfworld-channels/trajectories.html?task=14&view=compare#replan-action-event-28) |
| 26，两串钥匙放进保险柜 | 初始计划 E3 写明先存第一串。文本组尝试拿第二串失败后，E28 先存，E36 放入第二串，16 步成功。无规划组也在 E58 先存第一串，但第 30 步刚拿到第二串。 | 初始计划给出可行顺序。两组搜索不同，且无规划组自行发现同一顺序。[轨迹](/reviews/alfworld-channels/trajectories.html?task=26&view=compare#replan-action-event-28) |
| 50，台灯下查看闹钟 | E30、E44 都返回 `KEEP`。文本组 E49 自己提出拿起闹钟打破反复查看，E50 第 19 步成功。无规划组 30 步内始终没有拿取。 | 关键动作由 Executor 提出，在线回复维持原计划。[轨迹](/reviews/alfworld-channels/trajectories.html?task=50&view=compare#replan-action-event-49) |
| 115，冷却锅后放上台面 | 文本组 E3 让 Executor 用水槽冷却。环境只确认物品移动，E59 的 Planner 却判断已冷却，E60 返回 `KEEP`。随后 Executor 仍认定任务完成，继续查看直到 30 步耗尽。无规划组 E30 用冰箱，环境确认冷却，16 步成功。 | `KEEP` 延续了错误的冷却假设。[轨迹](/reviews/alfworld-channels/trajectories.html?task=115&view=compare#replan-action-event-59) |
| 61，冷却番茄后放入微波炉 | 文本组 E3 漏掉冷却，E18 直接把番茄放入微波炉，未求助，30 步耗尽。无规划组 E32 先冷却同一个番茄，E38 再放入微波炉，18 步成功。 | 分岔发生在初始计划遗漏的前置步骤。[轨迹](/reviews/alfworld-channels/trajectories.html?task=61&view=compare#replan-action-event-3) |

这些单题对照能定位实际下发、被执行采纳或被保持的步骤。两组在各自轨迹中独立采样，这些案例无法估计替换某条计划后的反事实成功率。

#### 剩余已下发修订的复核

文本组全量共有 8 次实际下发的修订。除上文的任务 51 外，还有 3 次发生在两组都成功的题，4 次发生在两组都失败的题。逐次核对运行器记录和下一轮 Executor 的实际消息，7 次均收到完整新计划。随后用环境动作、反馈和无规划轨迹核对卡点是否解除。表中的 E 编号指各自轨迹中的事件。

| 两组都成功 | 求助前的卡点 | 新计划、后续行动与对照 |
| --- | --- | --- |
| 18，灯下看 CD | 灯在 `desk 1`，CD 在 `desk 2`。Executor 拿着碗，无法取 CD，求助前已考虑回 `desk 2`，也想过放碗。 | E32 让它回 `desk 2` 看 CD。E34、E36 重复到达和检查桌面，菜单仍无取 CD 的动作。E37–E42 由 Executor 自己发现持物限制，放碗、取 CD，拿着 CD 回开着灯的 `desk 1` 即成功。无规划组没有拿碗，E22 取同一张 CD，E30 带回灯旁即成功。两组用 17／14 步。[轨迹](/reviews/alfworld-channels/trajectories.html?task=18&view=compare#replan-action-event-33) |
| 21，加热杯子后放入咖啡机 | 手持已经加热的 `cup 1`，放入咖啡机的动作不出现，也拿不起台面的 `mug 2`。求助前 E41 已想出先放下 cup，再取 mug、加热和试放的路线。 | E44 明确选定这条路线。E45 表示按修订执行，E46 放下 cup 后出现取 mug 的动作，E48 取到 mug 后出现放入咖啡机的动作，E52 加热、E56 放入并成功。无规划组 E22 放 cup 失败后，在 E24–E34 自行完成相同换杯路线。两组用 24／16 步。[轨迹](/reviews/alfworld-channels/trajectories.html?task=21&view=compare#replan-action-event-45) |
| 83，灯下看杯子 | 灯和杯在两张桌上。Executor 已开灯，两次查看有杯的桌子，求助时已提出把杯带到灯旁，菜单中也有对应动作。 | E22 加入先搜抽屉、找不到再搬杯子的分支。E23 明确按新计划直接选搬杯分支，E24 拿到 `mug 3`，E26 持杯回灯旁即成功。无规划组 E20、E22 做了相同的最后两步。两组用 9／10 步。[轨迹](/reviews/alfworld-channels/trajectories.html?task=83&view=compare#replan-action-event-23) |

| 两组都失败 | 求助前的卡点 | 新计划、后续行动与对照 |
| --- | --- | --- |
| 13，两个钥匙扣放进保险柜 | 拿着第一个时看见沙发上的第二个，E22 拿取无效，E24 检查沙发、E26 再去沙发也未恢复拿取动作。 | E30 要求继续手持第一个，并猜测箱子或遥控器挡住了第二个。E31 采纳障碍猜想，实际在 E32 查了手中的第一个，随后改搜柜子和抽屉。无规划组 E54、E58、E62 也在手持第一个时取第二个失败。同一游戏文件的参考解法先将第一个放入保险柜，再去沙发取第二个。[轨迹](/reviews/alfworld-channels/trajectories.html?task=13&view=compare#replan-action-event-31) · [游戏文件](runs/data/alfworld-test/json_2.1.1/valid_unseen/pick_two_obj_and_place-KeyChain-None-Safe-219/trial_T20190909_011803_423115/game.tw-pddl) |
| 28，加热鸡蛋后放进垃圾桶 | 搜索 28 步未发现鸡蛋。求助称已搜遍，重规划输入的初态仍列出未访问的灶头和垃圾桶。 | E64 宣告没有鸡蛋并要求终止。E65 继续检查，最后两步只在两个灶头看到锅。无规划组检查四个灶头也没有鸡蛋。两组均未去垃圾桶，同一局的初态文件显示两枚鸡蛋都在里面。[轨迹](/reviews/alfworld-channels/trajectories.html?task=28&view=compare#replan-action-event-65) · [游戏文件](runs/data/alfworld-test/json_2.1.1/valid_unseen/pick_heat_then_place_in_recep-Egg-None-GarbageCan-10/trial_T20190908_113523_123938/game.tw-pddl) |
| 63，第 1 次，清洗抹布后入柜 | 将 `handtowel 1` 分别放进两处水槽，菜单中没有清洗动作。求助前已猜测需要找水龙头或改变操作顺序。 | E26 让它检查水龙头并试用清洗指令。E27–E48 检查毛巾、查询帮助、在两处水槽试清洗，环境均未确认清洗，E56 仅确认把手巾放进柜子。原游戏要求 `ClothType`，参考解法从柜里取抹布。此修订继续操作了错误类型。[轨迹](/reviews/alfworld-channels/trajectories.html?task=63&view=compare#replan-action-event-27) · [游戏文件](runs/data/alfworld-test/json_2.1.1/valid_unseen/pick_clean_then_place_in_recep-Cloth-None-Cabinet-424/trial_T20190908_022321_380927/game.tw-pddl) |
| 63，第 2 次 | 第一条手巾已入柜，清洗仍未成功。 | E60 改搜未访问的 `towelholder 1`，建议拿另一条毛巾试洗，失败也尝试入柜。E61 按要求改路线，E62、E64 找到并拿起 `towel 1`，E68 清洗、E72 入柜均返回 `Nothing happens`。无规划组 E38–E48 也自行找到并拿起这条毛巾。新计划扩大了搜索，但依然选错物品。[轨迹](/reviews/alfworld-channels/trajectories.html?task=63&view=compare#replan-action-event-61) |

在这三道成功题中，修订让任务 21 和 83 的 Executor 立即采用了求助前已提出的可行路线。任务 18 的关键动作由 Executor 在收到修订后自行推导。四次失败轨迹里的修订均未解除所报告的卡点。游戏文件及其自带参考解法用于事后核实物品、顺序和任务条件。两组仍各只有一条采样轨迹。

## 训练集八条后缀校准

八条后缀都获得原生成功，103 次真实生成合计 265,570 token。初始计划的两组执行在第 1 或第 5 步分岔。求助后的两条修订轨迹都在第一步腾手，随后八步动作逐项一致。两组各只有一个决策点，每个候选独立执行两次。[四列逐步对照、原始轨迹与用量](v05-train-suffix-calibration.md)

| 训练决策点与候选 | 两次后缀环境步 | 两次后缀报告 token | 观察到的行为 |
| --- | --- | --- | --- |
| 两支铅笔放茶几，A 先拿齐再放 | 13、11 | 21,650、16,206 | 两次都在第 4 步持笔取第二支，收到无效回执。两条轨迹后来改为分别交付。 |
| 同一初态，B 交付第一支后再找第二支 | 8、10 | 9,244、14,221 | B1 第 4 步已交付第一支。B2 的前四步与 A 相同，取第二支失败，第 5 步才转向茶几。 |
| 两本书放书桌，求助后 `KEEP` | 9、10 | 39,909、52,446 | 第一步分别去垃圾桶、查库存。两次都先将手持的书送到书桌，其中一次又自然求助并收到修订。 |
| 同一求助点，下发修订 | 8、8 | 34,578、34,540 | 两次都把手里的书放到床上腾手，随后取另一本。修订的第三步又要求同时取两本，Executor 跳过这一步，分两趟送到书桌。 |

铅笔题四次均未求助。另采的第一道训练游戏在 18 个环境动作、19 次 Executor 请求后自然求助。Executor 手持 `book 2`，在床上看见 `book 1`，实际拿取失败。四条分支的剩余预算均为 12 步和 41 次请求。R 是 Planner 对该真实求助的首次原提示采样，K 是指定的严格 `KEEP`。K2 在后缀第 4 个环境步后再次求助，Planner 建议直接先存手里的书。这里比较的是第一次答复的影响，之后仍允许正常修订。[求助点与实际消息](runs/train-suffix-v05-20261209/help-point.json) · [候选全文与来源](runs/train-suffix-v05-20261209/candidates.json)

初态四条后缀用 61,321 token，求助点四条用 161,473，共 222,794。另有 37,410 用于采集共用前缀，5,366 用于构造候选，含首次生成 A 时截断的 1,746。Planner 共 6 次请求、7,946 token，Executor 共 97 次、257,624 token。输入为 257,259，输出为 8,311，全部请求都有用量。模型运行耗时 2 分 17 秒，本机只运行文本环境，服务端硬件未记录。[账本分解](v05-train-suffix-calibration.md#所有真实生成请求) · [运行清单](runs/train-suffix-v05-20261209/manifest.json)

### 数据与运行口径

研究者确认首轮后训练实验固定 v0.5 文本 `Action: replan`，本次运行只做无参数更新的校准。问题是同一公开初态换计划、同一次自然求助换答复后，环境动作从哪一步分岔，真实请求花费多少 token。

使用官方发布包的 `json_2.1.1/train/` 双物体游戏，按文件名排序后用种子 20261209 洗牌，取首个可运行游戏作为初态。A 由固定 Planner 按原提示生成，B 在候选构造时另提一种交付或搜索顺序。两份计划在执行前确定，各独立执行两次。按 A1、B1、A2、B2 的预定顺序取首个行动后自然求助点。若四条轨迹均未触发，在同一洗牌序列余下的训练游戏上依次搜集，最多八个额外前缀，遇到首个合格点即停止。

求助点恢复原游戏、动作、观察、菜单、双方消息和剩余预算。分别交付严格 `KEEP` 和一份完整修订，各续跑两次。优先采用同一实际求助下的原生 Planner 修订；若只得到保留，可在候选构造时明确要求一份修订，另记来源与成本。两类分叉后的自然求助继续由原 Planner 回应。Qwen3.8-27B 和 DeepSeek-V4.1-Flash 的提示、采样、输出上限及 30 步／60 次 Executor 请求沿用 v0.5，服务端不固定采样 seed。候选构造提示只用于生成指定干预，不进入 Executor 的输入。

以真实派发动作和环境回执定位首次分歧，同时比较相同候选的两次执行。终局按原生评分，缺评单列。真实 API 请求按候选生成、额外前缀、八条后缀逐项记账。重放调用和复用前缀不重复计费。初始组若贡献求助前缀，其成本留在原轨迹，并标明共享部分。完整消息与动作保存于本地运行目录。

训练数据由官方 0.4.0 游戏发布包在本地提取。ALFWorld 0.4.2 的训练分区默认额外请求专家计划。校准使用相同的原生时间上限并关闭该专家回执，两个角色只看到 v0.5 的公开输入。生成初始 B 时给 Planner 看 A 并要求换顺序，该指令仅用于候选构造。实跑基线为 `0428698` 加工作区修改。运行目录保存当时源码、配置、游戏映射与逐请求原文。[复现入口](../../src/recipe/stage-delegation/README.md#训练集后缀校准) · [数据来源](runs/train-suffix-v05-20261209/data-source.json) · [运行设置与源码](runs/train-suffix-v05-20261209/settings.json)

## v0.4 定稿协议

研究者确认冻结 `stage-delegation-v0.4`，结束本轮小规模推演。冻结范围为单 Executor 会话与按需求助。复现各轮诊断时，使用相应运行保存的源码和配置。

| 环节 | 固定规则 |
| --- | --- |
| 初始规划 | Planner 读取公开题面和初始场景，返回覆盖整题的编号计划。其 system 指令要求先写 `<think>`，再写 `<plan>`。 |
| 执行 | 首条 Executor user 消息给出题面、可选初始场景、计划和动作候选。后续动作反馈给出观察原文和当轮候选。每轮选择一个文本 `Action:` 或一次原生 `request_help`。具体动作、导航与搜索由 Executor 决定。 |
| 求助与修订 | Planner 读取题面、受阻说明、按原编号排列的证据和上一次计划，返回编号的完整剩余计划，或用 `<plan>KEEP</plan>` 保留当前计划。运行器在同一 Executor 会话的工具结果中交回生效计划，沿用当前环境。 |
| 证据与停止 | Executor 可摘录观察，运行器将摘录对应到可见观察，单独记录待确认的状态主张。运行器限制环境步数和 Executor 调用次数。Planner 默认无独立调用上限。原生环境判定成败。预算耗尽记录停止原因和当时奖励，协议或运行错误记缺评。 |

实跑已覆盖整题计划、自然求助、修订后同会话续跑和 `KEEP`。四题中仍出现未尝试动作便求助、格式缺评及 ScienceWorld 较长的输入。斜面题的孤立 `</plan>` 兼容修复只用已保存回复离线核验。以上证据只覆盖开发题交互和运行边界。阶段切换、一般任务表现及学习收益仍需各自的证据。[消息与证据规则](../../src/toolkit/README.md#统一提示词) · [求助与 KEEP 四题记录](#求助边界与-keep-四题复验)

## 完整测试集配对对照

2026-12-09，研究者批准一轮完整 ALFWorld 测试，检验 v0.4 的初始规划与按需求助能否提高固定 Executor 的整题成功率。另一种可能是规划增加调用和上下文成本，或因求助和格式问题降低完成率。该比较测量整个 Planner 接入条件的净效果，初始规划和在线修订各自的贡献仍待测量。

| 项目 | 固定设置 |
| --- | --- |
| 数据 | 官方 `valid_unseen` 的 134 道题。每题两种条件各跑一次，共 268 条。按游戏文件配对，分别重置。开发题只用于此前诊断。 |
| 带 Planner | v0.4 整题规划与按需求助。Qwen3.8-27B，温度 0.2，输出上限 1,536 token，无独立调用上限。 |
| 无 Planner | 同一执行循环和角色提示词，省略计划和求助工具及其说明。两组共用 DeepSeek-V4.1-Flash，温度 0.6，输出上限 768 token。 |
| 采样与预算 | 两角色使用 `reasoning_effort: none`，模型采样 seed 与输入窗口上限沿用未指定。每条最多 30 个环境步和 60 次 Executor 请求。4 个并发槽，两组共享 100 请求/分钟。暂时性接口故障最多补跑一次，原尝试保留。 |
| 比较口径 | 主要指标是同任务均有原生评分时的成功率差，按游戏做配对 bootstrap。报告全量覆盖、缺评原因、缺评的全测试集差值上下界及原生零分。比较环境步、两角色调用与已报告 token，计入归档尝试。单轮评测无法估计跨模型采样 seed 的方差。 |

按历史用量粗估 5,000–7,000 次请求、1,300–2,000 万 token、1–2 小时。模型走同济接口，本地只运行文本环境。预算批准覆盖完整一轮和上述暂时性错误恢复。实际用量以保存的轨迹为准。[运行入口](../../src/recipe/stage-delegation/README.md) · [本地运行目录](runs/full-test-v04-20261209/)

数据来自 [ALFWorld 0.4.0 官方文本游戏发布](https://github.com/alfworld/alfworld/releases/tag/0.4.0)。该批运行环境为 ALFWorld 0.4.2 与 TextWorld 1.7.0。恢复后的 134 个游戏路径与旧任务表逐项对应，均完成离线重置。第 50 题的场景相同，当前发布的目标措辞有一处差异，两组使用相同的官方重置文本。[数据来源](runs/data/alfworld-test/data-source.json) · [差异证据](runs/data/alfworld-test/historical-task-text-differences.json)

运行于 2026-12-09 01:17:39（北京时间）结束，评测用时约 55 分 40 秒。服务 `planner-alfworld-stage-v04-test-20261209.service` 退出码为 0。两组各有 134 条终局轨迹，游戏和初态逐题配对。实际运行源码为 `0428698` 加工作区改动，原样保存在本地运行目录。[实际命令](runs/full-test-v04-20261209/run.sh) · [运行清单](runs/full-test-v04-20261209/manifest.json) · [源码快照清单](runs/full-test-v04-20261209/source.json)

### 完整测试结果

在双方都有原生评分的 121 道题上，带 Planner 成功 94 题（77.7%），无 Planner 成功 96 题（79.3%）。差值为 −1.65 个百分点，按任务配对 bootstrap 的 95% 区间为 [−9.09, +5.79] 个百分点。带 Planner 独自成功 10 题，无 Planner 独自成功 12 题，其余 99 题结果相同。这一轮未观察到明确的成功率提升。[逐题比较](runs/full-test-v04-20261209/comparison.json)

| 全量结果与成本 | 带 Planner | 无 Planner |
| --- | ---: | ---: |
| 终局轨迹 | 134 | 134 |
| 原生成功 | 94 | 105 |
| 原生失败 | 27 | 29 |
| 缺评 | 13 | 0 |
| 环境步 | 1,852 | 2,178 |
| Planner／Executor 请求 | 368／2,358 | 0／2,259 |
| 接口报告 token | 11,137,077 | 7,313,870 |

13 条缺评均由 Planner 回复触发。初始规划有 3 次缺少可解析计划和 6 次截断，重规划有 3 次缺少可解析计划和 1 次截断。保留缺评的未知状态时，全测试集成功率差的可行范围为 [−8.21, +1.49] 个百分点。若按本轮实际完成数计，完整覆盖的两组分别成功 94/134（70.1%）和 105/134（78.4%）。[原始轨迹](runs/full-test-v04-20261209/trials/)

逐条复核发现，3 条重规划 `missing_plan` 都明确写了 `KEEP`。任务 0、71 在说明后单列 `KEEP`，任务 88 多写了一个 `</plan>`。3 条初始 `missing_plan` 都没有计划正文。7 条截断含候选步骤，其中 6 条初始回复曾在正文中列齐候选步骤，终止由输出达到上限触发。[13 条原始回复](runs/full-test-v04-20261209/planner-replies-review.md)

全量成本包含带 Planner 组的两次暂时性接口故障尝试。这两次请求未返回用量。带 Planner 组已报告 token 多 52.3%，其中 230,495 token 来自 Planner，10,906,582 token 来自 Executor。在双方均获评分的 121 对最终轨迹内，环境步为 1,822 对 1,952，已报告 token 为 10,979,749 对 6,639,099。带 Planner 组共记录 232 次求助和 216 次 `KEEP` 决定。当前比较保留初始规划、求助和修订的联合影响，单项贡献和跨 seed 波动仍待核验。[接口故障档案](runs/full-test-v04-20261209/attempts/) · [控制台日志](runs/full-test-v04-20261209/run.log)

10 条带 Planner 独自成功的轨迹中，4 条无求助，其余 6 条的 33 次求助均得到 `KEEP`。对读可见，初始计划写入清洁条件后，任务 14 的 Executor 做了原生清洗。任务 109 的初始计划漏掉加热，任务 44 的重规划将手持物品时的临时限制判断为任务不可做，任务 124 的取回步骤在两个相同的加热结果后耗尽最后两步。案例用于定位当时的行为分岔。[胜负反转对读](runs/full-test-v04-20261209/paired-trace-review.md)

## v0.3 历史草案

2026-12-07 的草案用于开发题推演，后续全量测试采用[v0.4 单会话协议](#v04-定稿协议)。草案固定一个 Executor，由 Planner 每次委派一个阶段。新阶段开新会话，环境、环境状态记录和整题预算延续。

1. 协议管交接和求助。Planner 派发阶段目标。Executor 回报结果、受阻点和相关证据。缺信息时沿用原会话。阶段前提失效时，改派受影响的阶段并保留有效成果。
2. 单独维护环境状态记录。Executor 在交接或求助时提交有来源的更新，运行器保存。Planner 和下一阶段按需读取。不同任务可记录物品位置、测量结果或测试输出。任务目标来自公开输入，整题成功由环境判定。
3. 换任务验收协议。固定消息结构、角色说明和切换规则，只替换任务输入和环境接口。用未参与设计的任务检查能否完成交接和求助。策略收益另做配对比较。

## 实机运行

以下是 v0.4 与 v0.3 的开发题验收、失败与修复，按版本从新到旧排列。单题交互只用于核查接口。

### 求助边界与 KEEP 四题复验

按研究者指示，用新版 `request_help` 说明和重规划提示词各跑一次原四道开发题。沿用 Qwen3.8-27B Planner、DeepSeek-V4.1-Flash Executor 和上轮任务初态、采样设置及输出上限。ALFWorld 每题最多 30 个环境步，ScienceWorld 每题最多 35 步，Planner 无独立调用上限。两种环境分别串行运行，未指定模型 seed。

重点核对冷却盘子题首次求助前是否已有实际搜索动作，并用 `plan_action: keep` 识别 Planner 显式保留计划的决定。记录各题原始交互与终局。运行源码为 `f41f2b8` 加工作区改动。[启动命令](runs/keep-plan-review-v04-20261208/run.sh) · [源码补丁](runs/keep-plan-review-v04-20261208/source.patch)

| 任务 | 环境步 | Planner／Executor 调用 | 求助／生效 KEEP | 结果 | 实际 token |
| --- | ---: | ---: | ---: | --- | ---: |
| [双报纸](runs/keep-plan-review-v04-20261208/alfworld-4/trial.json) | 27 | 6／33 | 5／2 | 原生成功，奖励 1 | 195,557 |
| [冷却盘子](runs/keep-plan-review-v04-20261208/alfworld-98/trial.json) | 8 | 4／11 | 3／3 | 原生成功，奖励 1 | 27,492 |
| [导电性](runs/keep-plan-review-v04-20261208/sciworld-conductivity-300/trial.json) | 35 | 4／59 | 3／2 | 耗尽动作预算，奖励 0.29 | 9,617,253 |
| [斜面摩擦](runs/keep-plan-review-v04-20261208/sciworld-friction-692/trial.json) | 0 | 6／5 | 5／3 | 第五次求助后出现 `missing_plan`，缺评 | 17,057 |

冷却盘子题先发了三次求助，事件 #6、#10、#14 的正文均为 `placeholder`。Planner 在 #7、#11、#15 都明确返回 `KEEP`，后续 Executor 请求收到原计划正文。第一个环境动作发生在 #18，前往 `countertop 1`。之后 Executor 在餐桌找到并拿起盘子，第 8 步原生成功。

四题共记录 10 次生效的 `KEEP`，均核对了原计划和下一条 Executor 请求的工具结果。斜面摩擦题 Planner #24 的正文有 `KEEP` 和孤立的 `</plan>`。运行器未识别这次保留，随后的协议错误终止轨迹。四题共报告 9,857,359 token。[四题离线交互](runs/keep-plan-review-v04-20261208/stage-delegation.html) · [求助与 KEEP 原文核对](runs/keep-plan-review-v04-20261208/keep-decisions.md)

### 恢复双块输出四题复验

按研究者指示恢复 `<think>` 和 `<plan>`，用原四道开发题各实跑一次。双报纸与冷却盘子每题 30 个环境步，导电与斜面摩擦每题 35 步。沿用 Qwen3.8-27B Planner 和 DeepSeek-V4.1-Flash Executor，Planner 单次输出上限 1,536 token，无独立调用上限。保持上轮环境、采样设置和环境内串行的运行方式，未指定模型 seed。

逐条检查 Planner 原始回复、输出量和 `finish_reason`。用求助事件关联重规划调用，覆盖尚未形成规划决策的截断请求。运行源码为 `f41f2b8` 加工作区改动。[启动命令](runs/think-plan-review-v04-20261208/run.sh) · [源码补丁](runs/think-plan-review-v04-20261208/source.patch)

| 任务 | 环境步 | Planner／Executor 调用 | 重规划／截断 | 结果 | 实际 token |
| --- | ---: | ---: | ---: | --- | ---: |
| [双报纸](runs/think-plan-review-v04-20261208/alfworld-4/trial.json) | 19 | 3／21 | 2／0 | 原生成功，奖励 1 | 82,883 |
| [冷却盘子](runs/think-plan-review-v04-20261208/alfworld-98/trial.json) | 7 | 1／7 | 0／0 | 原生成功，奖励 1 | 15,464 |
| [导电性](runs/think-plan-review-v04-20261208/sciworld-conductivity-300/trial.json) | 35 | 6／51 | 5／0 | 耗尽动作预算，奖励 0.19 | 7,529,313 |
| [斜面摩擦](runs/think-plan-review-v04-20261208/sciworld-friction-692/trial.json) | 15 | 4／18 | 3／0 | 原生失败，奖励 −1 | 203,844 |

10 次重规划和 4 次初始规划均以 `stop` 结束。最长的重规划是斜面题事件 #8，报告 586 个输出 token。10 条重规划原始正文都缺少 `<think>` 开标签，其中 6 条仍带有对应结束标签。导电题事件 #20 还缺少 `<plan>` 开标签，运行器提取了编号步骤，末尾的 `</plan>` 进入了工具结果。该回复以 `stop` 结束，报告 209 个输出 token。模型返回原文与结束原因见逐条摘录。[四题离线交互](runs/think-plan-review-v04-20261208/stage-delegation.html) · [重规划原文与结束原因](runs/think-plan-review-v04-20261208/replan-replies.md)

### 无标签编号步骤四题复验

按研究者指示，阶段委派的初始规划和重规划只要求编号步骤。每题实跑一次。继续使用双报纸 `dev/4`、冷却盘子 `dev/98`、导电性 variation 300、斜面摩擦 variation 692。沿用 Qwen3.8-27B、DeepSeek-V4.1-Flash 与原生开发集初态。Planner 无独立调用上限，单次输出上限为 1,536 token。ALFWorld 和 ScienceWorld 每题分别最多 30 和 35 个环境步。两种环境各串行运行，未指定模型 seed。

核对 Planner 原始回复里的编号步骤、标签与截断状态，同时保留任务结果与求助轨迹。运行源码为 `f41f2b8` 加工作区改动。[运行命令](runs/numbered-steps-review-v04-20261208/run.sh) · [源码补丁](runs/numbered-steps-review-v04-20261208/source.patch)

| 任务 | 环境步 | Planner／Executor 调用 | 求助 | 结果 | 实际 token |
| --- | ---: | ---: | ---: | --- | ---: |
| [双报纸](runs/numbered-steps-review-v04-20261208/alfworld-4/trial.json) | 19 | 1／19 | 0 | 原生成功，奖励 1 | 69,050 |
| [冷却盘子](runs/numbered-steps-review-v04-20261208/alfworld-98/trial.json) | 9 | 6／15 | 5 | 原生成功，奖励 1 | 95,584 |
| [导电性](runs/numbered-steps-review-v04-20261208/sciworld-conductivity-300/trial.json) | 35 | 6／57 | 5 | 耗尽动作预算，奖励 0.1 | 9,662,769 |
| [斜面摩擦](runs/numbered-steps-review-v04-20261208/sciworld-friction-692/trial.json) | 15 | 1／15 | 0 | 原生成功，奖励 1 | 195,826 |

全部 14 次 Planner 回复都以编号步骤开头，正文中无 `<think>` 或 `<plan>` 标签。所有回复均正常结束，最长 874 个输出 token。冷却盘子题和导电题各触发五次重规划。四题共报告 10,023,229 token，导电题占大部分。[四题离线交互页](runs/numbered-steps-review-v04-20261208/stage-delegation.html)

### 重规划 user 消息复验

按研究者指示，用当次工作区代码复跑双报纸 `dev/4` 与导电性 variation 300，各一次。沿用 Qwen3.8-27B Planner、DeepSeek-V4.1-Flash Executor、公开题面和原生初态。Planner 无独立调用上限。双报纸题最多 30 个环境步，导电题最多 35 步。两题并行，未指定模型 seed。源码为 `f41f2b8` 加工作区改动。[运行命令](runs/replan-review-v04-20261208/run.sh) · [源码补丁](runs/replan-review-v04-20261208/source.patch)

| 任务 | 环境步 | Planner／Executor 调用 | 求助 | 结果 | 实际 token |
| --- | ---: | ---: | ---: | --- | ---: |
| [双报纸](runs/replan-review-v04-20261208/alfworld-4/trial.json) | 21 | 4／24 | 3 | 第三次重规划的回复截断，缺评 | 108,647 |
| [导电性](runs/replan-review-v04-20261208/sciworld-conductivity-300/trial.json) | 35 | 1／41 | 0 | 耗尽动作预算，环境奖励 0.19 | 5,707,812 |

双报纸题事件 #7 的求助正文是 `test`。事件 #44 收到第一次有实质内容的拾取阻塞报告，附观察 #8、#11、#13、#15 和上次计划。事件 #59 也发出了完整的请求，随后模型以 `length` 结束回复。三条实际请求的观察编号、动作、观察正文和上次计划均与原始轨迹核对。两题的 Executor 观察正文都省去了框架编号。[交互验收页](runs/replan-review-v04-20261208/stage-delegation.html) · [重规划 user 消息原文](runs/replan-review-v04-20261208/replan-user-prompts.md)

为核对求助前的环境能否复现，在 `planner-eval` 中用同一游戏文件重置 `dev/4` 两次，分别重放事件 #43 求助前已派发的 16 个动作。两次的初态、逐步观察、动作有效性和候选菜单都与留档一致。该点还剩 14 个环境步和 42 次 Executor 请求。此次回放只核对环境前缀，未调用模型或比较不同答复。[游戏映射](../planner-centered-v2/runs/stage-delegation-review-20261207/data/dev-selection.jsonl) · [原始动作与求助](runs/replan-review-v04-20261208/alfworld-4/trial.json)

### v0.4 四题交互验收

按研究者指示，在 ScienceWorld 和 ALFWorld 的开发集各实跑两道题。检查初始计划、场景、动作候选和后续观察在真实请求里的呈现，并记录自然发生的求助与修订。各次运行从公开题面和原生初态开始。

ScienceWorld 选导电性 variation 300 和斜面摩擦 variation 692，分别覆盖接线后的读数判断、两组测量后的比较。ALFWorld 选 `dev/4` 双报纸与 `dev/98` 冷却盘子，分别覆盖多个对象的追踪和放置前的状态要求。

四题共用 Qwen3.8-27B Planner 和 DeepSeek-V4.1-Flash Executor。按研究者确认，Planner 无独立调用上限。ScienceWorld 每题最多 35 个环境步和 70 次 Executor 调用，ALFWorld 每题最多 30 步和 60 次 Executor 调用。两种环境各串行运行，同一时刻至多两题。[运行命令](runs/interaction-review-v04-20261208-uncapped/run.sh) · [源码补丁](runs/interaction-review-v04-20261208-uncapped/source.patch)

打开[四题交互验收页](runs/interaction-review-v04-20261208-uncapped/stage-delegation.html)，从顶部切换轨迹，展开每次调用的「提示词」查看实际发出的完整消息。页内保留斜面题的两次结果。原始文件仅在本地保存。

| 任务 | 环境步 | Planner／Executor 调用 | 求助 | 原生奖励与停止原因 | 实际 token |
| --- | ---: | ---: | ---: | --- | ---: |
| [ALFWorld 双报纸](runs/interaction-review-v04-20261208-uncapped/alfworld-4/trial.json) | 30 | 4／33 | 3 | 0，耗尽动作预算 | 200,412 |
| [ALFWorld 冷却盘子](runs/interaction-review-v04-20261208-uncapped/alfworld-98/trial.json) | 8 | 1／8 | 0 | 1，原生成功 | 18,509 |
| [ScienceWorld 导电性](runs/interaction-review-v04-20261208-uncapped/sciworld-conductivity-300/trial.json) | 35 | 2／36 | 1 | 0.1，耗尽动作预算 | 4,634,801 |
| [ScienceWorld 斜面摩擦首跑](runs/interaction-review-v04-20261208-uncapped/sciworld-friction-692/trial.json) | 0 | 1／0 | 0 | 缺评，Planner 漏写 `<plan>` | 561 |
| [ScienceWorld 斜面摩擦复跑](runs/interaction-review-v04-20261208-uncapped/sciworld-friction-692-retry/trial.json) | 20 | 1／20 | 0 | −1，原生失败 | 388,571 |

双报纸题在拿着一份时遇到第二份无法拾取的阻塞。事件 #31 求助，#33 记录修订，#34 的 Executor 请求读到工具结果后继续。导电题未能确认电路有效，在事件 #51 求助，#53 得到先做对照电路的修订，#54 继续。两题共出现四次求助、四次修订和同会话续跑。导电题最后一次 Executor 请求报告 247,390 个输入 token，验收时开销主要来自这条长轨迹。

源码为 `f41f2b8` 加工作区改动。运行清单记录模型、采样与依赖版本，未指定模型 seed。斜面题因首跑未进入执行，使用相同设置补跑一次，仅替换输出目录。上述五次共报告 5,242,854 token。更改 Planner 上限前中止的两个尝试另存，已返回的用量共 44,780 token，两条各有一次待回复调用，用量未知。[中止的双报纸轨迹](runs/interaction-review-v04-20261208/alfworld-4/trial.json) · [中止的导电轨迹](runs/interaction-review-v04-20261208/sciworld-conductivity-300/trial.json)

### v0.3 历史轨迹

在[复跑验收页](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/stage-delegation.html)切换五条实机记录。两道 ALFWorld 各一条，ScienceWorld 的三次尝试均保留。左侧是环境观察，右侧是实际模型提示词和回复。新版 Planner 的有效计划更新会列出计划和触发修订的回执。页面可离线打开。[首轮验收页](../planner-centered-v2/runs/stage-delegation-live-alfworld-02/stage-delegation.html) · [导出命令](../../src/recipe/planner-centered/README.md#轨迹与报告)

### 按证据决定阶段跨度的复跑

2026-12-08，按研究者指示修改 Planner 提示词，让它根据当前证据决定规划跨度。沿用首轮协议和 Executor。三题各运行一次。每题沿用首轮的任务初态、模型、采样设置和预算。两道 ALFWorld 的 Executor 系统提示词与首轮一致。ScienceWorld 首轮使用过更早的 Executor 提示词，复跑采用当次修订版。Conda 环境与复跑参数见[环境说明](../../src/toolkit/README.md#alfworld-与-scienceworld)和[本地运行命令](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/run.sh)。[源码改动](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/source.patch)

| 任务 | 阶段与交接（首轮 → 复跑） | 环境步（首轮 → 复跑） | 复跑结果 | 复跑 token |
| --- | --- | --- | --- | --- |
| ALFWorld `dev/98`，冷却盘子 | 1 阶段、0 交接 → 1 阶段、0 交接 | 8 → 9 | 原生成功 | 20,136 |
| ALFWorld `dev/4`，双报纸 | 3 阶段、2 交接 → 1 阶段、0 交接 | 21 → 14 | 原生成功 | 34,845 |
| ScienceWorld 导电性，variation 300 | 1 阶段、0 交接 → 0 阶段 | 35 → 0 | `invalid_planner_json`，缺评 | 824 |

双报纸题在同一会话内找到并把两份报纸放进 `drawer 1`。Planner 允许分开放，实跑只验证了 Executor 实际选择的同抽屉路线。导电题首次 Planner 回复为自然语言，运行器在委派前终止。三题均无求助。这组单次诊断记录了可行路线及格式失败，阶段收益与格式失败的复现频率仍待验证。

#### 导电题单独复跑

两次导电尝试的初始 Planner 消息逐字一致，沿用 Qwen3.8-27B、DeepSeek-V4.1-Flash 和原预算。角色的请求均传 `reasoning_effort: "none"`，复跑的 38 次模型回复均报告推理 token 为 0。第一次因 `invalid_planner_json` 停止。第二次首轮通过 JSON 校验，将查找、测试和分类纳入同一阶段。[运行清单](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-retry-01/manifest.json)

第 32 步放入红盒，第 33 步查看盒内（观察 #34）。Executor 随后交付，运行器保存三个状态条目，Planner 启动第二阶段确认完成（事件 #73–76）。新会话收到盒内观察及位置、导电性、放置三个条目。导电性引用只记录了接线，原生观察未确认有效读数。整条轨迹没有执行题面要求的 `focus`。

第二阶段未执行新环境动作便交付。Planner 返回 `continue`，协议在 `complete_stage` 后要求 `dispatch`，因此以 `invalid_stage_decision` 停止，原生结果缺评。全程一次会话交接、零求助，共 3 次 Planner 调用、35 次 Executor 调用、418,724 token。[旧 JSON 失败](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300/trial.json) · [复跑原始轨迹](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-retry-01/trial.json)

#### 整题规划与反馈修订验收

本轮用 JSON 接入整题规划。Planner 首轮给出 `remaining_plan`，由现有 `instruction` 字段传给 Executor。后续 Planner 同时读到当前计划与 Executor 的交付或求助，可提交带理由的新剩余计划。运行器记录每次有效变更与触发报告的事件编号。离线测试走通了带回执的计划修订和后续执行。[本轮源码](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/full-plan-source.patch) · [当前入口](../../src/recipe/planner-centered/README.md#串行阶段委派入口)

ScienceWorld 第三次尝试沿用 variation 300、原初态、模型和预算。Planner 先给出查找、测试、分类、归位核查四步计划（事件 #2），首阶段只要求找样品。第 4 个环境动作选择了 `focus on glass jar`，原生结果为失败（奖励 −1）。运行在任何交付或求助前停止，未触发真实修订。共 1 次 Planner 调用、4 次 Executor 调用、52,759 token。[运行清单](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-full-plan/manifest.json) · [原始轨迹](../planner-centered-v2/runs/stage-delegation-adaptive-20261208/sciworld-300-full-plan/trial.json)

### 首轮实机诊断

已按 v0.3 接入真实 Planner 和固定 Executor。双报纸开发题中，Planner 实际派发三阶段。Executor 先回报持有 `newspaper 2`，再回报 `newspaper 1` 在沙发上。新阶段收到了带出处的状态条目，随后把两份报纸放进同一个抽屉，第 21 步原生成功。[真实提示词、回复与回执](../planner-centered-v2/runs/stage-delegation-live-alfworld-02/prompt-review.md) · [实机入口和复现](../../src/recipe/planner-centered/README.md#串行阶段委派入口)

| 开发题实机诊断 | 环境步／Planner 调用 | 原生结果 | 实际 token |
| --- | --- | --- | --- |
| ScienceWorld 导电性，Qwen Planner | 35／1 | 整题被委派成一个阶段，耗尽预算，原生分数 10 | 434,123 |
| ALFWorld 冷却盘子，Qwen Planner | 8／1 | 一个阶段内成功 | 17,849 |
| ALFWorld 双报纸，GLM Planner | 21／3 | 三阶段、两次交接，原生成功 | 56,025 |

三条诊断的 Executor 均为 `DeepSeek-V4.1-Flash`。提示词在诊断之间收紧了阶段边界。这些运行同时包含任务与配置变化，阶段机制的收益留待固定条件下验证。真实轨迹验证了正常交接。求助后沿用会话和改派后新开会话由离线测试覆盖。状态条目能回查原始观察。一次交接把 `newspaper 2` 写入名为 `newspaper_1_location` 的条目，说明引用校验与条目语义核验是两项不同的工作。

整理共享工具和接入现有上下文窗口后，以留档模型回复对双报纸题做零 API 回放。最终代码生成的 26 个模型请求和工具参数与实机记录一致，状态和原生终局也一致。[环境重建](../../src/toolkit/README.md#alfworld-与-scienceworld)

## 任务与原生证据

以下为 v0.3 交接草案的两道开发题。折叠部分保留当时拟议的对照与复核方法。

| 任务 | 影响协议的观察 |
| --- | --- |
| 双报纸 | 状态记录可保存两份报纸分别在哪。探针额外写明「放在同一抽屉」后，Planner 提出合并，实机回放成功。这条补充用于诊断。 |
| 冷却盘子 | 状态记录可保存 `plate 2` 的冷却观察，Planner 据此可让原会话继续。简略交接时 Executor 也选择直接放置，本例没有显示额外信息能省步。 |

上述证据来自两道 ALFWorld 开发题的脚本回放和单次消息探针。自然求助频率、环境状态记录的效果和整题策略收益仍待测。[ALFWorld 回放与模型调用](../planner-centered-v2/runs/stage-delegation-review-20261207/evidence.md) · [同一协议的 ScienceWorld 导电性推演](../sciworld-stage-delegation/README.md)

<details>
<summary>v0.3 的状态、接口与拟议对照</summary>

LongHorizon-Harness 在 Executor 会话外保存带证据的任务状态，由 Manager 根据只读 Auditor 的核查更新。这里借用跨会话保存状态的思路。拟由 Executor 在交接或求助时提交变更及其来源，运行器按任务保存可见的事实、产物和待确认事项。缺少可查证据的报告保持待确认。新观察推翻旧记录时，保留来源并更新其有效性。记录沿用角色的观察权限，实际环境仍按原生接口推进。首轮草案由固定 Executor 提交证据，独立 Auditor 可作为另设的对照。[LongHorizon-Harness §2.2–2.4](https://arxiv.org/html/2608.01964v2#S2.SS2)

任务按 benchmark 常规输入提供目标与可公开的约束。环境接口提供当前观察、可用工具和原生终局。初始 Planner 获得任务、初始观察和预算，后续读取状态记录、回执和求助。新阶段的 Executor 获得目标、完成条件、需处理的状态条目和剩余预算。回执列出结果和未完成项，求助说明哪里受阻、试过什么和缺少什么。Planner 可澄清（`continue`）、请求补证（`request_evidence`）或改派（`revise`）。改派写明失效前提、受影响的阶段和仍有效的成果。Executor 保留局部纠错权。

接口验收用未参与设计的不同任务类型走通委派、交接和求助，核对证据出处、状态和预算的延续、原生终局。正式主对照的各组共享 benchmark 通常提供的任务输入。若专门检验补充规则的作用，提前固定内容并单列该条件。

整题对照比较预设阶段与 Planner 选择阶段。各组固定初态、Executor 模型与提示、动作接口、采样预算、状态记录与读取规则、会话重置和求助规则。另列自主执行和一次初始指导。交接信息对照固定检查点与当前观察，只改变可读到的证据。可用等长的无关可见信息控制上下文长度，并单独检查会话重开的影响。若要估计外置记录的作用，以同一证据来源比较仅靠回执与可读取状态记录。求助对照重放同一动作前缀，并核对观察、环境状态记录和剩余预算，再比较澄清续跑与改派续跑。保留局部纠错对照。若要单独估计答复内容的作用，两组采用相同的会话规则。

记录原生成功、缺评、已派发的环境动作、Planner 调用和双方实际 token。计入初始委派、状态更新、交付、求助和重试。正式比较前固定划分、随机种子、预算、主要指标和停止规则，配对续跑估计波动。两道开发题用于诊断和回归，排除在正式评价外。原型范围、正式模型与预算待定。[研究提案](../../PROPOSAL.md)

</details>

<details>
<summary>回放与复核</summary>

两题来自 `valid_seen`。正常交接可安排在第 4 步。消息探针采用第 6 步，避免最新观察直接重复交接证据。前缀参考公开走法，模型只看到该决策时的可见信息。双报纸的交接探针改变了首个动作，两条对应回放仍均为 8 步。分放后，从同一第 9 步续跑，合并到抽屉 4 或 5 分别再用 3 步或 4 步成功，复查 3 步仍未成功。冷却盘子从同一第 6 步续跑，直接放置再用 1 步成功，重复冷却再用 4 步成功。放置动作合法也不能证明盘子已冷却。保留直接尝试作为本地对照。

先用同济 `/models` 确认可用模型。Executor 用 `DeepSeek-V4.1-Flash`，Planner 用 `Qwen3.8-27B`。每个条件调用一次，`temperature=0`，`reasoning_effort=none`，输出上限 384 token。未指定模型 seed，网络重试为 0。服务端报告 3,216 输入 token 和 501 输出 token。源码基线 `593ad0b`。Conda 环境使用 Python 3.11.18、ALFWorld 0.4.2、TextWorld 1.7.0 和 Fast Downward 20.6.4。TextWorld wheel 平台标签由项目脚本修复。场景随机化关闭，每条回放上限 40 个环境动作。来源为公开镜像。初始观察与本地映射核对，补入了环境索引所需的 `task_type`。[官方配置](https://github.com/alfworld/alfworld/blob/0.4.2/configs/base_config.yaml) · [文本游戏镜像](https://huggingface.co/datasets/awawa-agi/alfworld-raw/tree/196514e)

原始 JSON、动作候选、回放脚本和证据页生成脚本位于下方命令中的本地运行目录。从仓库根目录运行，可复跑双报纸修订分支，零模型调用。

```bash
run_dir=experiments/planner-centered-v2/runs/stage-delegation-review-20261207
ALFWORLD_DATA="$run_dir/data" PYTHONPATH=src \
  conda run --no-capture-output -n planner-eval python "$run_dir/native_replay.py" \
  --data "$run_dir/data" --case 4 --actions "$run_dir/actions/case4_revise.txt"
```

</details>
