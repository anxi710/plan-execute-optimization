# 单项做对了，合起来会在哪里失败？

在 ALFWorld 的 134 题中，[24 题出现了相同观察、相同动作、相同回执，完成状态却不同的记录](#眼前一切相同这一步就能完成任务吗)。ScienceWorld 能直接对照单问与连问。ALFWorld 第 26 题还能定位任务从可完成变成无法按时完成的那一步。还没有一组对照既验证两项能力稳定，又只改变它们之间的一条依赖。

本页是对既有测试结果的探索性复核，工作区稿。题型和案例均在看过结果后选取。未重新调用模型、运行模拟器或训练。下文的 E 编号是轨迹事件号，步数只计实际送入环境的动作。

## 灯没亮，足以判断样品不导电吗

在 ScienceWorld 的未知物质导电题里，题型规则组 10 题做对 6 题。逐步看接线，只有 1 题看到灯亮。另 9 题都把灯接成了即使样品导电也不会亮的方向，随后都按不导电放箱，其中 5 题仍得满分。[规则原文](../sciworld-stage-delegation/family-rules-v1/rulebook.json)要求串联、等待和观察，但这类题的规则没有写明两个接线端怎么配对。该现象可以由一条遗漏的操作规则解释。

| 同一条公开指令 | 检查灯时实际看到什么 | 下一步和原生终分 |
| --- | --- | --- |
| [10_450，题型规则 E16](/reviews/scienceworld/trajectories.html?task=10_450&arms=family-rules,rules-only#family-rules-event-16) | 电池与灯泡的同名端相连，样品串在其中一侧。红灯灭。 | 放绿箱，+1 |
| [10_455，题型规则 E14](/reviews/scienceworld/trajectories.html?task=10_455&arms=family-rules,rules-mpo#family-rules-event-14) | 三次接线回执和红灯描述逐字相同。 | 放绿箱，−1 |
| [10_455，通用提示加 MPO E30](/reviews/scienceworld/trajectories.html?task=10_455&arms=family-rules,rules-mpo#rules-mpo-event-30) | 电池与灯泡的异名端通过样品和导线连通。绿灯亮。 | 放红箱，+1 |
| [10_450，仅通用提示 E18](/reviews/scienceworld/trajectories.html?task=10_450&arms=family-rules,rules-only#rules-only-event-18) | 异名端连接，红灯灭。 | 放绿箱，+1 |

这两题都问未知物质 U 是否导电，导电放红箱，不导电放绿箱。前两行的动作菜单各有 783 项，集合不同。两种放箱动作和断开电池都可选，环境步数上限为 30，当时分别用了 7 步和 6 步。第一条在看灯前多等了一步。其他组独立重置，不能把四条当作从同一世界出发的干预。

判据取自项目所用的 [ScienceWorld 1.2.3](https://github.com/allenai/ScienceWorld/commit/298c50386236a5aa7ca7cda593579e5c25c2c1bf)，并核对了本机安装包的类文件。[电池](https://github.com/allenai/ScienceWorld/blob/298c50386236a5aa7ca7cda593579e5c25c2c1bf/simulator/src/main/scala/scienceworld/objects/electricalcomponent/Generator.scala#L21-L30)的 `anode` 提供电压，`cathode` 接地。[灯泡](https://github.com/allenai/ScienceWorld/blob/298c50386236a5aa7ca7cda593579e5c25c2c1bf/simulator/src/main/scala/scienceworld/objects/electricalcomponent/LightBulb.scala#L11-L32)继承的[激活条件](https://github.com/allenai/ScienceWorld/blob/298c50386236a5aa7ca7cda593579e5c25c2c1bf/simulator/src/main/scala/scienceworld/objects/electricalcomponent/ElectricalComponent.scala#L45-L60)要求灯的 `anode` 接地、`cathode` 接电压。方向不符时，灯灭本身不能区分样品是否导电。方向符合也要检查通路和读数时机。[任务定义](https://github.com/allenai/ScienceWorld/blob/298c50386236a5aa7ca7cda593579e5c25c2c1bf/simulator/src/main/scala/scienceworld/tasks/specifictasks/TaskElectricalConductivity2.scala#L154-L183)只把聚焦样品和放入对应箱列为两个必经目标。接线可以获得进度分，[计分器](https://github.com/allenai/ScienceWorld/blob/298c50386236a5aa7ca7cda593579e5c25c2c1bf/simulator/src/main/scala/scienceworld/tasks/goals/Goal.scala#L96-L129)允许完成必经目标后直接满分。不能从满分推出测量有效，也不能从接错线推出模型曾经知道应该怎样接。

### 同样需要根据实验结果选箱，测温题失败在哪里

同一批 10 道测温题在仅通用提示、题型规则、通用提示加 MPO 三组里分别有 4、2、6 条取得温度读数。12 条全部满分。其余 18 条都以 `focus` 和 −1 结束，没有读数。按[测温任务定义](https://github.com/allenai/ScienceWorld/blob/298c50386236a5aa7ca7cda593579e5c25c2c1bf/simulator/src/main/scala/scienceworld/tasks/specifictasks/TaskUseInstrumentThermometer.scala#L186-L204)，关注对象选错即可失败。在这 30 条记录里没有观察到取得读数后选错箱的现象。三组共用 10 道题，读数也可能不同，不能按 30 道独立题解释。

这次复核把测量设置、取得反馈、按反馈行动和终局判分分开。导电题里看灯的回执还会直接描述接线，尚未证明需要调用很早的记忆。若仅补全极性和检查连通性的规则就能稳定完成，继续训练这种接线决策的理由会减弱。[逐项复算](../../data/sciworld/README.md#导电与测温怎样复核)

## 眼前一切相同，这一步就能完成任务吗

[第 109 题](/reviews/alfworld-mpo/trajectories.html?task=109&arms=rules-only,rules-mpo#rules-only-event-16)要求把热杯子放入柜子。仅规则组在同一条轨迹里两次回到 1 号柜，看到相同的物品和相同的 30 条可选动作。两次都把 3 号杯放进柜子，环境给出一字不差的确认。

| 仅规则组 | 放置前发生过什么 | 放置结果 |
| --- | --- | --- |
| 第 7 步，E16 | 把杯子放入咖啡机后又拿了出来 | 放置成功，任务继续 |
| [第 17 步，E36](/reviews/alfworld-mpo/trajectories.html?task=109&arms=rules-only,rules-mpo#rules-only-event-36) | E28 明确收到微波炉加热成功的回执 | 放置成功，整题完成 |

同题加 MPO 的轨迹在第 7 步就放置成功并完成整题。它和仅规则组第一次放置前的局面连剩余步数都相同。另有[第 126 题](/reviews/alfworld-mpo/trajectories.html?task=126&arms=qwen-text#qwen-text-event-38)在同一条轨迹里两次放锅，中间完成了冷却。两题里成功的动作在较早的位置都已试过。

### 在整批记录里有多少例

六组共 804 条计分记录，其中 793 条获评，684 条成功，11 条缺评均来自 `qwen-text`。取同一游戏、不同条件的两次有效动作。要求上一步回执和菜单、本步动作和回执都分别逐字相同。记录一边当场完成、另一边继续执行的情况，下表称为“完成状态不同”。两边最后都可能成功。

| 在上述配对基础上，另要求什么相同 | 保留的动作对 | 双方均当场完成 | 完成状态不同 | 有差别的题数 |
| --- | ---: | ---: | ---: | ---: |
| 无额外要求 | 16,029 | 1,208 | 135 | 24 |
| 本步序号 | 7,252 | 595 | 16 | 7 |
| 再往前一条回执和菜单 | 13,315 | 1,095 | 43 | 9 |
| 遇到四类操作才多看一条，略去 `Nothing happens` | 15,712 | 1,103 | 56 | 11 |
| 此前清洗、加热、冷却、开灯的成功回执集合 | 15,300 | 1,191 | 5 | 2 |
| 从第一步起的全部历史回执和菜单 | 6,386 | 553 | 0 | 0 |

各行分别从首行筛选。24 题包括清洗 10 题、冷却 8 题、灯下查看 5 题、加热 1 题。只比较 `rules-only` 与 `rules-mpo`，119 题能配出 845 对，其中 5 对在 5 道题上出现差别。再要求四类回执集合相同，保留 829 对，剩 1 对有差别。[第 54 题](/reviews/alfworld-mpo/trajectories.html?task=54&arms=current-control,rules-only#current-control-event-16)的洗杯差别还可以对照[原有的固定动作重放](../alfworld-stage-delegation/README.md#清洁状态的可见性与判分)。

四类操作取自 [G2PO 的 ALFWorld 代码](https://github.com/Nala-YN/G2PO/blob/b8ffaf56ad241ce73507908e6ed30209cafd324d/agent_system/environments/env_manager.py#L132-L179)。我们在首行的配对内分别检查该代码保留最近回执的思路和跨多步保留回执集合的思路。未运行 G2PO，不能把表中差别当作它的训练误差。回执集合会忽略状态的覆盖次序，例如先热后冷。规则在看过测试集后选定，不能作未见题的验证。

[第 18 题](/reviews/alfworld-mpo/trajectories.html?task=18&arms=rules-only,rules-mpo#rules-only-event-16)解释了为什么还要看动作选择。两组都从 2 号桌拿起光盘，回到 1 号桌。仅规则组 5 步前已经开灯，回来即成功。加 MPO 组回来后才开灯，也成功。两组同样应该回桌边。把这两个局面合起来估计还差几步会丢信息，用它们共同学习“该回哪张桌子”却可能有用。一个动作能参与多次配对，135 对差别不能算作 135 个独立错误。

### 剩下两道题为什么特殊

[第 43 题](/reviews/alfworld-mpo/trajectories.html?task=43&arms=rules-only,rules-mpo#rules-only-event-10)要求把冷却过的锅放在台面上。仅规则组从灶台拿 2 号锅，冷却后就成功。加 MPO 组从台面拿 2 号锅，冷却后还要送回台面。两组第 4 步的冷却回执相同。[第 60 题](/reviews/alfworld-mpo/trajectories.html?task=60&arms=deepseek-text,mpo-initial#deepseek-text-event-52)中，洗锅也有相同的现象。

两题游戏文件都把示范选中的同一口锅同时记在台面和灶台上。拿取只删除本次来源与锅的关系。从灶台取锅会保留台面关系，清洗或冷却便满足原生目标。从台面取锅则要重新放回。随游戏提供的示范都从灶台取锅，处理后直接结束。这个现象能由环境的状态表示与判分规则解释。[配对与游戏文件复核口径](../../data/alfworld/README.md#相同动作能否当场完成怎样复核)

## 模型说任务完成后，还会发现遗漏吗

[第 109 题，仅规则组](/reviews/alfworld-mpo/trajectories.html?task=109&arms=rules-only#rules-only-event-17)能看到模型改判。E5 它已提到要把杯子加热，随后推测放到咖啡机上也能加热。环境只确认了移动。E16 杯子入柜，E17 模型宣称任务完成，发出 `done`。E18 收到 `Nothing happens.` 后，[E19](/reviews/alfworld-mpo/trajectories.html?task=109&arms=rules-only#rules-only-event-19) 它明确怀疑咖啡机没有加热杯子。检查杯子无果后，它取回同一只杯子，E28 收到微波炉加热成功的回执，E36 再次放进同一柜子，整题成功。开局附加的判分说明只涉及清洗和冷却。

这里的 `done` 不在动作菜单中。运行器把它送给环境，得到的回执与 E10、E20 两次无效的 `examine mug 3` 相同。模型收到的是观察和动作菜单，提示没有说明达标即停，也没有单列验收结果。轨迹直接记录了模型从声称完成到质疑加热、再到实际补救的过程。仅凭先后顺序，无法区分继续收到请求、无效动作反馈和多一次思考机会各起了什么作用。

第 54 题要求把干净的杯子放到咖啡机里。DeepSeek-V4.1-Flash 在两个批次中都独立执行，没有外部规划。两次执行的前八步动作、回执和菜单逐步相同，第 7 步放下 `mug 1`，第 8 步发出 `done`。两次都查了咖啡机，又发了一次 `done`。模型此前生成的文字不同。

- [求助渠道对照中的无规划组](/reviews/alfworld-channels/trajectories.html?task=54&view=compare#executor-only-event-25)在第二次 `done` 无效后，E25 提出杯子可能不干净，随即取回。第 14 步洗杯，第 16 步重新放回，成功。
- [六组数据中的无规划组](/reviews/alfworld-mpo/trajectories.html?task=54&arms=current-control,rules-only#current-control-event-21)在 E20 只得到位置确认，E21 却称已确认干净的杯子在咖啡机里。此后反复查看，直到 30 步用尽也没洗杯。[仅规则组](/reviews/alfworld-mpo/trajectories.html?task=54&arms=current-control,rules-only#rules-only-event-16)第 7 步就洗了杯子，第 9 步首次放入即成功。

按[同一批 31 道清洗题](../../data/alfworld/README.md#放置后是否补洗怎样复核)回查。下表的“先放”指把目标类型的物品放到指定类型的位置，此前没有洗过这件物品。每条轨迹只计一次。

| 组别 | 整题成功 / 全部 | 缺评 | 获评轨迹中先放 | 先放后立即发出 `done` | 先放后补洗同一件并成功 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 求助渠道对照，无规划 | 17/31 | 1 | 10 | 2 | 1 |
| 六组数据，无规划 | 18/31 | 0 | 10 | 3 | 0 |
| 六组数据，仅规则 | 29/31 | 0 | 0 | 0 | 0 |

两批的 20 条先放轨迹来自 12 道题，均为 `put a clean …`。紧接着发出 `done` 的 5 次都明确说过任务完成。20 条中只有第 54 题的一次后来补洗并成功。其余轨迹不能仅凭放置推断模型已经认定完成。仅规则组没有先放案例，无法用它估计事后提醒能救回几题。以上是事后筛选，同一游戏跨批次重复，模型回复也分别采样。

## 不给逐题计划，补充说明能多做对多少题

固定 DeepSeek-V4.1-Flash，不调用外部规划器，不更新参数。只比较直接执行和首轮附上固定说明的历史轨迹。同一环境各行使用相同的题。ALFWorld 计成功，ScienceWorld 计原生 100 分。

| 环境与比较 | 前组 → 后组 | 后组独胜 / 前组独胜 | 提高的百分点 [95% 配对区间] |
| --- | ---: | ---: | ---: |
| ALFWorld，直接执行 → 加判分说明 | 108/134 → 122/134 | 18 / 4 | 10.45 [3.73, 17.16] |
| ScienceWorld，直接执行 → 加通用操作提示 | 78/207 → 95/207 | 33 / 16 | 8.21 [1.93, 14.98] |
| ScienceWorld，通用操作提示 → 再加题型规则 | 95/207 → 120/207 | 45 / 20 | 12.08 [4.83, 19.81] |
| ScienceWorld，直接执行 → 同时给两种说明 | 78/207 → 120/207 | 54 / 12 | 20.29 [13.04, 27.54] |

[ALFWorld 两组](../../data/alfworld/README.md#六组设置与评分)均无缺评。净增 14 题集中在以 `put a clean …` 或 `put a cool …` 提要求的 23 题，成功数从 6 到 20。其余 111 题均为 102 题成功，各有 4 题独胜。[说明](../alfworld-stage-delegation/README.md#同一判分规则下的-mpo-对照)既要求放下的同一件物品满足状态条件，也指出用水槽清洗、用冰箱冷却。说明参考过既有失败。

[ScienceWorld 三组](../../data/sciworld/README.md#如何选择分母)在全部 211 题上分别确认满分 78、96、123 题，缺评 2、2、0 题。四条缺评均为执行模型回复截断。只保留首轮场景和菜单也相同的 180 题，三组满分数为 68、83、105。这里的三组含直接执行，另一次[含 MPO 的比较](../sciworld-stage-delegation/family-rules-v1/results.md#同题配对)共同获评 206 题。

通用提示解释了 `focus on` 和查看的区别，也介绍了传送。题型规则按原生类型标签查表，包含操作顺序。例如[种橙子第 15_102 题](/reviews/scienceworld/trajectories.html?task=15_102&arms=current-control,rules-only,family-rules)的题面已说明需要异花授粉，最后要关注长出的橙子。题型规则还建议开花后关好温室出口、打开蜂箱。三组得分依次为 36、32、100。只给通用提示的模型也开了蜂箱，不能把分差归给某一个动作。

两套对照都混合了验收要求和操作知识，尚未测过只用原题澄清验收条件能提高多少。以上是事后配对。取结果表中题号首次出现的顺序，逐题计算后组减前组的成败差，沿用 [`_confidence_interval`](../../src/recipe/stage-delegation/report.py) 按题有放回重采样 10,000 次，种子 417。每题每组只有一条计分轨迹，区间反映题目构成的波动。

## 两道单题都答对，连问却选了两次同一只动物

ScienceWorld 有三类寿命题。第 20 类选寿命最长的动物，第 22 类选最短的，第 21 类先选最长再选最短。每类有 10 题。按同一条件和 `variation_idx` 93 至 102 横向对读，不把三次重置当作同一环境快照。

无外部规划组 `current-control` 的 30 题全部获评。单问最长答对 10 题，单问最短答对 8 题，连问答对 5 题。两道单题都对的 8 组中，连问错了 4 组。另有一组单题出错，连问反而答对。

| 场景 | 单问最长 | 单问最短 | 连问时实际选择 | 可以核对的差别 |
| --- | --- | --- | --- | --- |
| [100](/reviews/scienceworld/trajectories.html?task=21_100&arms=current-control,rules-only#current-control-event-12) | [幼棕熊](/reviews/scienceworld/trajectories.html?task=20_100&arms=current-control) | [幼鼠](/reviews/scienceworld/trajectories.html?task=22_100&arms=current-control) | 幼棕熊、幼棕熊，−100 分 | E8 选熊，E10 查看鼠。E11 菜单里熊和鼠都能选，E12 又选熊。只加通用提示的另一条轨迹依次选熊、鼠，得 100 分。 |
| [99](/reviews/scienceworld/trajectories.html?task=21_99&arms=current-control#current-control-event-14) 和 [101](/reviews/scienceworld/trajectories.html?task=21_101&arms=current-control#current-control-event-14) | 幼象、幼棕熊 | 幼刺猬、幼鼠 | 各自重复第一次选择，均为 −100 分 | 两题末次菜单都还有单问最短时选对的动物。 |
| [95](/reviews/scienceworld/trajectories.html?task=21_95&arms=current-control,family-rules#current-control-event-12) | [鹦鹉蛋](/reviews/scienceworld/trajectories.html?task=20_95&arms=current-control) | [变色龙](/reviews/scienceworld/trajectories.html?task=22_95&arms=current-control) | 一开始就选幼兔，−100 分 | 三次执行的前四步动作、回执、菜单逐字相同。连问在第一次选择就出错，无法用重复上一动作解释。 |
| [98](/reviews/scienceworld/trajectories.html?task=21_98&arms=current-control#current-control-event-14) | 幼棕熊 | [蟾蜍，答错](/reviews/scienceworld/trajectories.html?task=22_98&arms=current-control) | 幼棕熊、幼刺猬，100 分 | 前四步也相同。单次答错不足以判定缺少该项能力。 |

10 组三题首次到室外时的动作、回执和菜单均在组内一致。去掉题面后，首轮观察和菜单有 9 组逐字相同。排除不一致的 99，仍有 3 组连问失败，分母是余下两道单题都对的 7 组。不同问法会改变提示和模型输出。短短五六步就能出错，不能归因为长程遗忘。

### 换一个提示或规划条件还看得到吗

七个条件分别有 30/30 题获评。表中前三列各以 10 题为分母。后两列按本条件的单问结果分组，横向比较时入选场景会变。

| 条件 | 最长答对 | 最短答对 | 连问答对 | 两项都对时连问错 | 至少一项错时连问对 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `current-control` | 10 | 8 | 5 | 4/8 | 1/2 |
| `mpo-initial` | 8 | 7 | 6 | 1/5 | 2/5 |
| `deepseek-text` | 9 | 7 | 6 | 2/7 | 1/3 |
| `qwen-text` | 8 | 6 | 5 | 2/4 | 3/6 |
| `rules-only` | 8 | 6 | 7 | 1/5 | 3/5 |
| `rules-mpo` | 8 | 6 | 5 | 0/5 | 0/5 |
| `family-rules` | 10 | 8 | 7 | 2/8 | 1/2 |

例如 `rules-mpo` 的 0/5 看起来好于无规划的 4/8，两组连问都只答对 5/10。不能用筛过的分母评价方法收益。七组复用相同题目，也不能当作七次独立重复。

## 手里拿着第一件，第二件就拿不起来

[ALFWorld 第 26 题](/reviews/alfworld-mpo/trajectories.html?task=26&arms=rules-only,mpo-initial,rules-mpo#rules-only-event-42)要求把两个不同的钥匙扣放进保险箱。游戏文件中的 `PickupObject` 要求空手。仅规则组在第 9 步拿起 3 号，第 20 步在梳妆台看见 1 号和 2 号。此时可去保险箱，也可放下 3 号，菜单里没有拿取钥匙扣的动作。

| 仅规则组已完成的环境步 | 实际动作 | 剩余步数 | 最少还需 | 余量 |
| --- | --- | ---: | ---: | ---: |
| 20 | 到梳妆台，持有 3 号，见到另两个 | 10 | 7 | +3 |
| 21 至 23 | 试拿 1 号和 2 号均失败，再检查梳妆台 | 7 | 7 | 0 |
| [24，E50](/reviews/alfworld-mpo/trajectories.html?task=26&arms=rules-only,mpo-initial#rules-only-event-50) | 再拿 1 号，第三次得到 `Nothing happens.` | 6 | 7 | −1 |
| 25 至 26 | 检查 1 号，查背包确认仍拿着 3 号 | 4 | 7 | −3 |
| 27 至 30 | 去保险箱、打开、存入 3 号、回梳妆台。拿取选项恢复 | 0 | 3 | −3 |

为什么至少要 7 步？唯一的保险箱关着，里面没有钥匙扣，保险箱所在位置也没有第二件。每次只能拿一件。至少要移动三次，先到保险箱，出去取第二件，再回保险箱。还要开箱一次、存入两次、拿起第二件一次。第 20 至 26 步结束时，这些条件都没变。按本题游戏文件的动作规则，即使把箱外所有位置合成一处，允许随手取得下一件，枚举「所在位置、箱门开关、手中有无钥匙扣、已存数量」的最短路仍为 7 步。

[另一条同题轨迹](/reviews/alfworld-mpo/trajectories.html?task=26&arms=mpo-initial,rules-only#mpo-initial-event-40)也曾拿取失败。两条轨迹前 11 步的动作、回执和菜单一致。随后仅规则组多花 8 步查柜子。到达梳妆台时，第 20 步和另一条的第 12 步看到相同回执和菜单。另一条从第 19 步起用 7 步完成，前四步与失败轨迹的最后四步逐项一致，接着取 1 号、去保险箱、存入 1 号。

因此 7 步也确实够用。成功轨迹在第 16 步也第三次试拿失败，还剩 14 步。失败轨迹在第 24 步越过了最后期限。更早结束搜索也能省出时间。两条轨迹的提示、历史和柜门状态不同，不能推断模型若省去无效拿取就一定会选对后续动作。仅规则组在首次拿取前还经历过一次接口恢复。

还要区分研究者知道的期限和模型收到的信息。第三次试拿前的两次请求（仅规则 E49、首轮 MPO E33）都列出了 `go to safe 1`，没有列出拿取 1 号的动作。两次请求的系统和用户消息都没有明示 30 步上限或剩余步数。可以定位何时失去可行路线，不能据此认定模型明知时间不够还继续尝试。

### 这种错误多常见

取全部 17 道双物品题。每题从第一次确认拿起目标物到第一次确认放下，检查是否尝试拿取同类另一编号的物品。命中的动作都不在当时的菜单中，均被送入环境，均返回 `Nothing happens.`。

| 条件 | 整题成功 | 拿起过第一件 | 其间试拿另一件的题数 | 无效拿取次数 | 试拿后仍成功 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `rules-only` | 15/17 | 16/17 | 15/16 | 25 | 14/15 |
| `rules-mpo` | 15/17 | 15/17 | 6/15 | 10 | 6/6 |

两组均无缺评，14 题共同成功，第 15 题仅前者成功，第 26 题仅后者成功，第 13 题均失败。共同提示只涉及清洗和冷却。少犯此类错误与多完成几题要分开看。更简单的解释包括未遵守动作菜单、不了解持物上限和前面搜索太久。

## 有时必须把东西留在手里

[第 94 题](/reviews/alfworld-mpo/trajectories.html?task=94&arms=rules-only,rules-mpo,current-control#rules-only-event-12)要在台灯下看铅笔。游戏目标要求手持铅笔、人和灯在同一位置、灯已打开。仅规则与规则加 MPO 两条轨迹前四步动作、回执、菜单一致，均拿着笔回到灯旁。

- 仅规则组先放下笔再开灯。环境确认了两步，但此后一直没有重新拿笔，30 步失败。
- 规则加 MPO 组拿着笔开灯，第 5 步成功。
- 无外部规划组先开灯，去另一张桌子取笔，再回灯旁，第 7 步成功。

全部 18 道灯下查看题中，两组均获评，分别成功 16 题和 18 题。另一个失败是[第 83 题](/reviews/alfworld-mpo/trajectories.html?task=83&arms=rules-only,rules-mpo,current-control)，开了灯，在另一张桌子拿到杯子，却没有拿着杯子回到灯旁。第 26 题要求腾手，这里要求保留手中物品。两类题的条件相反，但都可能靠已知判分规则解决。游戏内部目标供研究者核查，不能假定模型看过。

## 中间结果消失前必须验收

[ScienceWorld 19_32](/reviews/scienceworld/trajectories.html?task=19_32&arms=qwen-text,rules-mpo#qwen-text-event-10)中，Qwen 给出的计划提到了中途关注。执行者 E10 调出紫色，E16 调出蓝紫色，E18 才第一次关注产物，得 −100 分。第一次混合后菜单已有 `focus on paint in bowl`。

[已有重放记录](../sciworld-stage-delegation/v05-paint-replay.json)只在 E12 之前插入这条指令，保留其余七步，包括一次无效倒漆。环境确认关注了紫漆，分数从 27 升到 77。三对重放中，原序列均为 −100 分，插入后均为 100 分。[重放脚本](../sciworld-stage-delegation/replay_paint_choices.py)重新加载同一 variation，编辑前动作反馈和分数相同，初始文本、对象树和菜单均未完全匹配。三次均重放固定指令，没有让模型重新选择动作。

题面开头要求做蓝紫色，末句却写关注紫色。中途关注的要求是明确的。这个案例支持验收动作会影响得分，也暴露出计划已写明仍漏做的执行问题。[原始分析和题面歧义](../sciworld-stage-delegation/v05-mpo-plan-utility.md)

## 同一条指令，什么时候该再做一次

[ScienceWorld 巨龟题 23_9](/reviews/scienceworld/trajectories.html?task=23_9&arms=family-rules,rules-mpo#family-rules-event-18)要求按顺序关注四个生长阶段。题型规则组和 MPO 组的初始观察、菜单一致，前 7 步的动作、回执、有效标记和菜单也逐项一致。两组都已关注过蛋和刚孵化的巨龟。第 7 步的 `wait` 只报告经过了 10 个时间单位。菜单同时允许查看和关注。

| 到了哪一步 | 题型规则组 | MPO 组 |
| --- | --- | --- |
| 第 8 步，E18 | `focus on giant tortoise` 有效，仍选中刚孵化的巨龟，当场 −100 分 | `look at giant tortoise`，看到仍在刚孵化阶段 |
| 第 9 至 11 步 | 已结束 | 再等、再看，看到幼年阶段。[E24](/reviews/scienceworld/trajectories.html?task=23_9&arms=rules-mpo,family-rules#rules-mpo-event-24) 发出左边那条相同的关注指令，选中幼年巨龟 |
| 第 13 步 | 已结束 | 关注成年巨龟，100 分 |

两份提示都写了等待和观察，MPO 还写了阶段不变时继续等。二者的表述、长度和模型输出不同。观察也消耗时间。仅凭这次成功，无法知道多等一轮是否就够了。

[棕熊题 23_13](/reviews/scienceworld/trajectories.html?task=23_13&arms=rules-mpo,family-rules#rules-mpo-event-10)的胜负相反。MPO 组 E10 已看到 `a baby brown bear`，E12 仍关注了同一阶段，−100 分。指令拼法和菜单不同，环境接受了它。题型规则组连续等两次，菜单里的阶段用词改变，随后关注成功。它没单独查看。第 23 类全部 5 题中，题型规则组只在鹦鹉、棕熊题满分，MPO 组只在巨龟、鸽子、蝴蝶题满分。

再把范围扩到这 5 题的全部 7 个条件。35 条轨迹均有评分，其中 13 条出现过前后两次关注指令完全相同的情况。按关注的先后配对，中间允许有其他动作，共 20 对。

| 两次关注的实际回执 | 对数 | 所在轨迹的最终结果 |
| --- | ---: | --- |
| 关注了同一物种的不同生长阶段 | 13 | 10 对所在轨迹满分，3 对所在轨迹为 95 分 |
| 又关注了相同阶段 | 5 | 5 次均在第二次关注时以 −100 分结束 |
| 至少一次指令无效 | 2 | 同一条轨迹最终 95 分 |

一条轨迹可贡献多对。这里按回执人工核对阶段，不能从指令字符串直接判定停滞，也不能把下一条回执当作动作前的证据。只禁用重复指令会挡住成功轨迹中的动作。能否换别的说法完成任务尚未测试。[配对口径](../../data/sciworld/README.md#生长阶段与完成步数怎样复核)

### 连回执和菜单都一样呢

上述 35 条轨迹里，8 条满分，27 条未满分。把 `wait` 和 `wait1` 都算作等待，检查本次等待后的回执与整份动作菜单是否在同一轨迹中一起出现过。

| 终局 | 等待次数 | 回执文本重复 | 回执和菜单都重复 | 至少一次两者都重复的轨迹 |
| --- | ---: | ---: | ---: | ---: |
| 满分 | 40 | 31 | 9 | 8/8 |
| 未满分 | 83 | 62 | 55 | 8/27 |

例如巨龟题 MPO 组 [E12 和 E16](/reviews/scienceworld/trajectories.html?task=23_9&arms=rules-mpo#rules-mpo-event-16) 的等待回执和菜单逐字相同。其间 E14 已经关注过刚孵化的巨龟，下一次需要确认的阶段变了。E16 和 E20 的等待回执仍相同，巨龟的查看和关注选项也没变，菜单里的青蛙和蝴蝶相关选项却变了。E18 和 E22 两次直接查看巨龟，才分别读到刚孵化和幼年。

全局菜单有变化，未必表明目标已推进。菜单重复，也可能发生在顺利推进的轨迹上。未满分组包含来不及开始等待就结束的轨迹，等待次数还受任务长度影响。表中没有删去某次等待后的结果，不能据此说任何一次等待必不可少。

## 终局相近，什么时候完成的

从每条计分轨迹的结尾往前查，到第几步已经满分？表中 A、B 都有相同的通用提示。ScienceWorld 的 A 加题型规则，B 加逐题 MPO。ALFWorld 的 A 只有判分提示，B 另加 MPO。每格是累计满分题数，括号内是在该步之前或当步只有这一组满分的题数。

| 环境与共同获评题数 | 条件 | 第 5 步 | 第 10 步 | 第 15 步 | 第 20 步 | 第 25 步 | 第 30 步 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ScienceWorld，208 | A | 62（30） | 92（36） | 106（34） | 113（34） | 118（29） | 120（31） |
| 同上 | B | 34（2） | 72（16） | 102（30） | 113（34） | 120（31） | 123（34） |
| ALFWorld，134 | A | 18（1） | 76（12） | 95（11） | 107（10） | 120（7） | 122（5） |
| 同上 | B | 28（11） | 81（17） | 104（20） | 113（16） | 121（8） | 124（7） |

ScienceWorld 第 20 步时，两边各完成 113 题，共同完成的只有 79 题。把范围限制到两组首轮观察和菜单都与无规划组一致的 181 题，第 10、20、30 步的累计满分数依次为 80 对 61、99 对 96、105 对 104。末尾几题的差异随样本变动，无法据此判断哪组更好。

全部 211 题中，题型规则组确认满分 123 题，MPO 组也确认满分 123 题。后者在 `7_19`、`8_16`、`8_18` 因输出截断缺评，前者在这三题分别于第 6、28、18 步满分。两组配对的 208 题与[加入仅提示组后的 206 题](../sciworld-stage-delegation/family-rules-v1/results.md#同题配对)分母不同。ALFWorld 无缺评。

再看两道双方都成功的题。两题的初始观察和菜单均在组间一致。

- [找动物 11_231](/reviews/scienceworld/trajectories.html?task=11_231&arms=family-rules,rules-mpo#rules-mpo-event-42)。题型规则指向室外，第一步就到。MPO 提议逐屋寻找，第 20 步才到室外。此后两组都用 4 步把狼送到卧室的橙色箱子。另有[室内找到蜜蜂也成功的例子](/reviews/scienceworld/trajectories.html?task=11_225&arms=rules-mpo,family-rules)，室外并非唯一去处。
- [熔锡 3_23](/reviews/scienceworld/trajectories.html?task=3_23&arms=family-rules,rules-mpo#family-rules-event-32)。MPO 提到去工作间找金属，第 1 步到，第 7 步完成。题型规则组先去厨房，第 15 步才到工作间，第 23 步完成。

两题中，较快一组的提示都指出了一个有用的地点。要区分地点知识与工作安排，可以保持其余指令不变，只替换这条线索。这里只统计原 30 步协议内的完成时间。提前告知更短期限后模型会怎样调整、生成提示和重试各花多少成本，都无法从这张表读出。[ScienceWorld 口径](../../data/sciworld/README.md#生长阶段与完成步数怎样复核) · [ALFWorld 口径](../../data/alfworld/README.md#双物品与灯下查看怎样复核)

## 证据边界与复核入口

寿命题最接近「单问成功、连问失败」，但两次选择允许原样串接。钥匙扣可以逐个送达，台灯需要同时满足条件，调色需要执行已写明的步骤。还没找到能排除简单规则、必须创造新中间目标的案例。要支持更强的假设，需在局部能力已复现时，只改变一个共享条件，比较模型能否相应改变动作。若限制到合法菜单或补齐一条公开规则就能消除差异，规划能力不足的解释会减弱。

复核使用 [ScienceWorld 七组数据](../../data/sciworld/README.md#寿命题怎样配对)和 [ALFWorld 六组数据](../../data/alfworld/README.md#双物品与灯下查看怎样复核)中的最终计分轨迹。清洗题另查[求助渠道对照中的无规划组](../alfworld-stage-delegation/v05-three-arm-analysis.md)，与六组数据中的无规划组分开统计。各组使用 DeepSeek-V4.1-Flash 执行，温度 0.6，未指定模型 seed，每题每条件一条计分轨迹，上限 30 环境步和 60 次执行请求。不同组的提示或规划来源不同。实际总成本另含重发和归档尝试，不能用本页的计分步数代替。

环境、版本、请求和成本见 [ScienceWorld 原记录](../sciworld-stage-delegation/README.md)、[ALFWorld 原记录](../alfworld-stage-delegation/README.md)及[运行与导出说明](../../src/recipe/stage-delegation/README.md)。逐步查看依赖本地导出。原调色重放记录在 Git 提交 `06d4d30`。
