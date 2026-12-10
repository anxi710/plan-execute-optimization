# ScienceWorld 任务类型规则的来源

[规则表](rulebook.json)按原生 `subtask_name` 精确查找。24 个训练或开发类型共 61 条英文规则，每类 2–4 条。两种导电性任务共用相同文字。运行时只取类型对应的固定文本，物品、颜色、阈值和标本答案由具体任务及环境提供。

## 选取与复核

样本来自[训练任务](../../../data/sciworld/sciworld_train_tasks.jsonl)（1,483 行）和[开发任务](../../../data/sciworld/sciworld_dev_tasks.jsonl)（194 行）。按各文件原顺序取每类第一条，共 48 条。再从已见目标中选 8 条，覆盖较难加热的材料、固体熔点、固体配料、三级色的两次关注、四个动物阶段与太阳能供电。用[类型编号表](../../../data/sciworld/taskname2id.json)和对应的[训练索引](../../../data/sciworld/train_indices.json)、[开发索引](../../../data/sciworld/dev_indices.json)逐条核对类型和变体。

使用 ScienceWorld 1.2.3 的 `ScienceWorldEnv(envStepLimit=500)`，调用 `load(subtask_name, variationIdx, simplificationStr="", generateGoldPath=True)`、`reset()`、`get_gold_action_sequence()`。空字符串为原生无简化配置。56 条都返回了非空动作序列。另以同一版本、步数上限和简化配置，关闭示范生成，重置后逐动作重放至结束或序列耗尽。54 条重放以 100 分结束。剩余为开发 `2_19`（结束标记 False，82/100）、开发 `0_20`（结束标记 False，78/100）。重放分数仅用于核对来源。动作摘录逐项取自原序列，省略号表示省去的中间动作。

**冻结判据**　只保留任务描述要求的操作，或示范中可迁移的动作顺序与有条件分支。保留会改变完成方式的区别，例如将样本放入箱中与注视箱子。删除特定目标物品的名称、答案颜色、导航绕路、重复等待次数及消歧编号。类型名、每类条数及摘录核对完成后冻结 v1。本次作者只使用以上训练／开发数据和原生示范，未打开元计划内容、测试材料或其他评测结果，未调用语言模型 API。未在训练／开发中出现的类型没有规则。冻结后不依测试表现改动 v1。

## 每类示范

| 原生任务类型 | 训练样本与动作摘录 | 开发样本与动作摘录 |
|---|---|---|
| `task-1-boil` | `0_4` `focus on ice` … `move metal pot to stove` … `use thermometer in inventory on steam` | `0_14` `activate stove` … `use thermometer in inventory on gaseous ice cream` |
| `task-1-change-the-state-of-matter-of` | `1_1` `focus on substance in metal pot` … `move metal pot to freezer` … `examine ice` | `1_14` `focus on ice cream` … `move metal pot to stove` … `activate stove` |
| `task-1-freeze` | `2_9` `focus on apple juice` … `move metal pot containing apple juice to freezer` … `wait` | `2_19` `activate blast furnace` … `use thermometer in inventory on liquid rubber` … `move metal pot to freezer` |
| `task-1-melt` | `3_2` `move metal pot to freezer` … `examine ice` … `move metal pot to stove` | `3_14` `focus on ice cream` … `move metal pot to stove` … `activate stove` |
| `task-10-measure-melting-point-(known-substance)` | `4_99` `focus on thermometer in inventory` … `focus on mercury` … `move metal pot containing mercury to freezer` … `use thermometer in inventory on mercury` | `4_326` `use thermometer in inventory on mercury` … `focus on yellow box` |
| `task-10-use-thermometer` | `6_45` `focus on thermometer in inventory` … `focus on unknown substance B in inventory` … `use thermometer in inventory on unknown substance B in inventory` … `move unknown substance B in inventory to blue box` | `6_384` `use thermometer in inventory on unknown substance B in inventory` … `move unknown substance B in inventory to blue box` |
| `task-2-power-component` | `7_1` `focus on red light bulb` … `connect battery anode to yellow wire terminal 1` … `connect yellow wire terminal 2 to cathode in red light bulb` | `7_11` `connect battery cathode to red wire terminal 1` … `connect red wire terminal 2 to anode in blue light bulb` … `look around` |
| `task-2-power-component-(renewable-vs-nonrenewable-energy)` | `8_7` `focus on green light bulb` … `connect red wire terminal 2 to anode in green light bulb` … `activate nuclear generator` | `8_14` `open door to outside` … `connect wind generator anode to orange wire terminal 1` … `connect black wire terminal 2 to anode in electric motor` |
| `task-2a-test-conductivity` | `9_412` `focus on metal pot containing nothing in inventory` … `connect metal pot terminal 1 to orange wire terminal 2` … `connect metal pot terminal 2 to yellow wire terminal 1` … `move metal pot to blue box` | `9_587` `connect black wire terminal 2 to anode in blue light bulb` … `move plastic fork to orange box` |
| `task-2a-test-conductivity-of-unknown-substances` | `10_262` `focus on unknown substance` … `connect red wire terminal 2 to anode in blue light bulb` … `connect unknown substance M terminal 2 to red wire terminal 1` … `move unknown substance M to blue box` | `10_418` `connect blue wire terminal 2 to cathode in electric motor` … `move unknown substance S to orange box` |
| `task-3-find-animal` | `11_0` `focus on butterfly` … `pick up butterfly` … `move egg butterfly egg in inventory to red box` | `11_193` `focus on egg turtle` … `move egg turtle egg in inventory to green box` |
| `task-3-find-living-thing` | `12_147` `focus on egg giant tortoise` … `pick up egg giant tortoise` … `move egg giant tortoise egg in inventory to orange box` | `12_186` `focus on baby baby beaver` … `move baby baby beaver in inventory to red box` |
| `task-3-find-non-living-thing` | `13_99` `focus on cup` … `move cup to orange box` | `13_150` `focus on counter` … `move counter to red box` |
| `task-3-find-plant` | `14_70` `focus on adult apple tree` … `pick up flower pot 1` … `move flower pot 1 containing apple tree and soil in inventory to yellow box` | `14_179` `focus on adult cherry tree` … `move flower pot 9 containing cherry tree and soil in inventory to purple box` |
| `task-4-grow-fruit` | `15_53` `move banana seed in seed jar to flower pot 1` … `move banana seed in seed jar to flower pot 2` … `pour jug into flower pot 1` … `open bee hive` | `15_85` `close door to hallway` … `open bee hive` … `focus on lemon` |
| `task-4-grow-plant` | `16_29` `move soil in inventory to flower pot 2` … `move avocado seed in seed jar to flower pot 2` … `focus on avocado seed in flower pot 2` … `pour jug into flower pot 2` | `16_65` `focus on cherry seed in flower pot 1` … `pour jug into flower pot 1` … `wait1` |
| `task-5-chemistry-mix` | `17_8` `read recipe in inventory` … `move sodium chloride to cup` … `mix cup` … `focus on salt water` | `17_21` `mix ceramic cup` … `focus on dough` |
| `task-5-chemistry-mix-paint-(secondary-color)` | `18_15` `pour cup containing red paint in art studio in jug` … `pour cup containing yellow paint in art studio in jug` … `mix jug` … `focus on orange paint` | `18_25` `mix bowl` … `focus on paint in bowl` |
| `task-5-chemistry-mix-paint-(tertiary-color)` | `19_15` `mix jug` … `focus on orange paint` … `mix jug` … `focus on paint in jug` | `19_25` `focus on paint in bowl` … `mix bowl` … `focus on paint in bowl` |
| `task-6-lifespan-(longest-lived)` | `20_2` `go to outside` … `focus on egg giant tortoise` | `20_83` `focus on egg giant tortoise` |
| `task-6-lifespan-(longest-lived-then-shortest-lived)` | `21_52` `focus on egg parrot` … `focus on baby baby dragonfly` | `21_87` `focus on baby baby elephant` … `focus on ant` |
| `task-6-lifespan-(shortest-lived)` | `22_40` `go to outside` … `focus on baby baby dragonfly` | `22_69` `focus on baby baby mouse` |
| `task-7-identify-life-stages-1` | `23_4` `focus on egg common toad in outside` … `focus on tadpole common toad in outside` … `focus on adult common toad in outside` | `23_7` `wait1` … `focus on tadpole frog in outside` … `focus on adult frog in outside` |
| `task-7-identify-life-stages-2` | `24_2` `focus on avocado seed in the seed stage in self watering flower pot 2` … `focus on avocado tree in the seedling stage in self watering flower pot 7` | `24_5` `focus on grapefruit tree in the adult stage in self watering flower pot 1` … `focus on grapefruit tree in the reproducing stage in self watering flower pot 5` |

## 另外核对的变体

- 训练 `4_167` `activate blast furnace` … `go to kitchen` … `focus on red box`。
- 训练 `4_126` `move metal pot to stove` … `activate stove` … `focus on blue box`。
- 训练 `19_3` `focus on green paint` … `mix cup containing blue paint and green paint` … `focus on green-blue paint`。
- 训练 `17_4` `read recipe in inventory` … `mix cup containing banana and bread` … `focus on banana sandwich`。
- 训练 `0_13` `activate blast furnace`。
- 训练 `23_2` `focus on hatchling crocodile in outside` … `focus on juvenile crocodile in outside` … `focus on adult crocodile in outside`。
- 训练 `8_0` `go to outside` … `connect solar panel anode to black wire terminal 1`。
- 开发 `0_20` `activate blast furnace` … `use thermometer in inventory on gaseous lead`。

动物寿命示范直接选中物种，比较寿命是任务要求，规则中没有物种寿命表。三级色训练样本 `19_3` 的首句要求制作 green-blue，末句却再次提到 green。原生示范先关注 green，二次混合后关注 green-blue，规则据此保留两次操作。部分相变示范的动作没有明确命名最终物态，摘录只支持实际出现的操作。该抽样用于提取和核对规则，不能估计规则成功率，也未穷尽每类变体。
