# 训练集八条后缀逐步对照

所有轨迹使用 v0.5 文本 `Action: replan`。A、B 是两份初始计划，K 保留原计划，R 下发完整修订。同一字母的两条轨迹独立调用固定 Executor。原始请求、响应、回执与动作菜单保存在各轨迹 JSON。

## 同一初态换计划

训练游戏 `train-0`，目标为 `find two pencil and put them in coffeetable.`。

计划 A

```text
1. Search the room to locate two pencils.
2. Pick up the two pencils.
3. Place the two pencils in the coffeetable.
```

计划 B

```text
1. Search the room to locate the first pencil.
2. Pick up the first pencil.
3. Place the first pencil in the coffeetable.
4. Search the room to locate the second pencil.
5. Pick up the second pencil.
6. Place the second pencil in the coffeetable.
```

| 轨迹 | 整题终局 | 后缀环境步 | 后缀求助 | 真实 Planner / Executor 请求 | 后缀报告 token |
| --- | --- | --- | --- | --- | --- |
| [initial-A1](runs/train-suffix-v05-20261209/trials/initial-A1.json) | 成功 | 13 | 0 | 0 / 13 | 21,650 |
| [initial-B1](runs/train-suffix-v05-20261209/trials/initial-B1.json) | 成功 | 8 | 0 | 0 / 8 | 9,244 |
| [initial-A2](runs/train-suffix-v05-20261209/trials/initial-A2.json) | 成功 | 11 | 0 | 0 / 11 | 16,206 |
| [initial-B2](runs/train-suffix-v05-20261209/trials/initial-B2.json) | 成功 | 10 | 0 | 0 / 10 | 14,221 |

下面列出所有两两比较。序号从干预后的 1 开始，首个行为比较含求助和未派发回复。

| 轨迹对 | 首个不同的 Executor 行为 | 首个不同的环境动作 |
| --- | --- | --- |
| initial-A1 / initial-B1 | 1 · `go to coffeetable 1` / `go to sidetable 1` | 1 · `go to coffeetable 1` / `go to sidetable 1` |
| initial-A1 / initial-A2 | 5 · `examine sidetable 1` / `inventory` | 5 · `examine sidetable 1` / `inventory` |
| initial-A1 / initial-B2 | 5 · `examine sidetable 1` / `go to coffeetable 1` | 5 · `examine sidetable 1` / `go to coffeetable 1` |
| initial-B1 / initial-A2 | 1 · `go to sidetable 1` / `go to coffeetable 1` | 1 · `go to sidetable 1` / `go to coffeetable 1` |
| initial-B1 / initial-B2 | 1 · `go to sidetable 1` / `go to coffeetable 1` | 1 · `go to sidetable 1` / `go to coffeetable 1` |
| initial-A2 / initial-B2 | 5 · `inventory` / `go to coffeetable 1` | 5 · `inventory` / `go to coffeetable 1` |

按干预后的环境步对齐。E 为各自原始轨迹的事件号，空格表示已结束。

| 后缀环境步 | initial-A1 | initial-B1 | initial-A2 | initial-B2 |
| --- | --- | --- | --- | --- |
| 1 | `go to coffeetable 1`（E6） | `go to sidetable 1`（E6） | `go to coffeetable 1`（E6） | `go to coffeetable 1`（E6） |
| 2 | `go to sidetable 1`（E8） | `take pencil 2 from sidetable 1`（E8） | `go to sidetable 1`（E8） | `go to sidetable 1`（E8） |
| 3 | `take pencil 2 from sidetable 1`（E10） | `go to coffeetable 1`（E10） | `take pencil 2 from sidetable 1`（E10） | `take pencil 2 from sidetable 1`（E10） |
| 4 | `take pencil 3 from sidetable 1`（E12，无效果） | `move pencil 2 to coffeetable 1`（E12） | `take pencil 3 from sidetable 1`（E12，无效果） | `take pencil 3 from sidetable 1`（E12，无效果） |
| 5 | `examine sidetable 1`（E14） | `go to sidetable 1`（E14） | `inventory`（E14） | `go to coffeetable 1`（E14） |
| 6 | `examine pencil 3`（E16，无效果） | `take pencil 3 from sidetable 1`（E16） | `go to coffeetable 1`（E16） | `move pencil 2 to coffeetable 1`（E16） |
| 7 | `inventory`（E18） | `go to coffeetable 1`（E18） | `move pencil 2 to coffeetable 1`（E18） | `go to sidetable 1`（E18） |
| 8 | `go to coffeetable 1`（E20） | `move pencil 3 to coffeetable 1`（E20） | `go to sidetable 1`（E20） | `take pencil 3 from sidetable 1`（E20） |
| 9 | `move pencil 2 to coffeetable 1`（E22） |  | `take pencil 3 from sidetable 1`（E22） | `go to coffeetable 1`（E22） |
| 10 | `go to sidetable 1`（E24） |  | `go to coffeetable 1`（E24） | `move pencil 3 to coffeetable 1`（E24） |
| 11 | `take pencil 3 from sidetable 1`（E26） |  | `move pencil 3 to coffeetable 1`（E26） |  |
| 12 | `go to coffeetable 1`（E28） |  |  |  |
| 13 | `move pencil 3 to coffeetable 1`（E30） |  |  |  |


## 同一自然求助点换答复

训练游戏 `train-1`，目标为 `put two book in desk.`。

取自 `scout-train-1` 的 E43。此前已派发 18 步，已用 19 次 Executor 请求。四条续跑都还剩 12 步和 41 次请求。

Executor 实际求助原文

> The take action for book 1 is not appearing in available actions, which blocks picking it up. The only move option shown is moving book 2 to bed 1. This is a blocker: I can't take book 1 from the bed despite it being visible. I'll replan to reassess how to obtain the second book.

K 所保留的计划

```text
1. Locate and pick up two books from the room (e.g., check the shelf 1).
2. Move to the desk 1.
3. Place the two books on the desk 1.
```

R 的修订

```text
1. Put book 2 on bed 1 to clear the hand.
2. Take book 1 from bed 1.
3. Take book 2 from bed 1.
4. Go to desk 1.
5. Put book 1 on desk 1.
6. Put book 2 on desk 1.
```

| 轨迹 | 整题终局 | 后缀环境步 | 后缀求助 | 真实 Planner / Executor 请求 | 后缀报告 token |
| --- | --- | --- | --- | --- | --- |
| [help-K1](runs/train-suffix-v05-20261209/trials/help-K1.json) | 成功 | 9 | 0 | 0 / 9 | 39,909 |
| [help-R1](runs/train-suffix-v05-20261209/trials/help-R1.json) | 成功 | 8 | 0 | 0 / 8 | 34,578 |
| [help-K2](runs/train-suffix-v05-20261209/trials/help-K2.json) | 成功 | 10 | 1 | 1 / 11 | 52,446 |
| [help-R2](runs/train-suffix-v05-20261209/trials/help-R2.json) | 成功 | 8 | 0 | 0 / 8 | 34,540 |

下面列出所有两两比较。序号从干预后的 1 开始，首个行为比较含求助和未派发回复。

| 轨迹对 | 首个不同的 Executor 行为 | 首个不同的环境动作 |
| --- | --- | --- |
| help-K1 / help-R1 | 1 · `go to garbagecan 1` / `move book 2 to bed 1` | 1 · `go to garbagecan 1` / `move book 2 to bed 1` |
| help-K1 / help-K2 | 1 · `go to garbagecan 1` / `inventory` | 1 · `go to garbagecan 1` / `inventory` |
| help-K1 / help-R2 | 1 · `go to garbagecan 1` / `move book 2 to bed 1` | 1 · `go to garbagecan 1` / `move book 2 to bed 1` |
| help-R1 / help-K2 | 1 · `move book 2 to bed 1` / `inventory` | 1 · `move book 2 to bed 1` / `inventory` |
| help-R1 / help-R2 | 相同至结束（8） | 相同至结束（8） |
| help-K2 / help-R2 | 1 · `inventory` / `move book 2 to bed 1` | 1 · `inventory` / `move book 2 to bed 1` |

按干预后的环境步对齐。E 为各自原始轨迹的事件号，空格表示已结束。

| 后缀环境步 | help-K1 | help-R1 | help-K2 | help-R2 |
| --- | --- | --- | --- | --- |
| 1 | `go to garbagecan 1`（E46） | `move book 2 to bed 1`（E46） | `inventory`（E46） | `move book 2 to bed 1`（E46） |
| 2 | `go to bed 1`（E48） | `take book 1 from bed 1`（E48） | `go to bed 1`（E48，无效果） | `take book 1 from bed 1`（E48） |
| 3 | `inventory`（E50） | `go to desk 1`（E50） | `look`（E50） | `go to desk 1`（E50） |
| 4 | `go to desk 1`（E52） | `move book 1 to desk 1`（E52） | `examine bed 1`（E52） | `move book 1 to desk 1`（E52） |
| 5 | `move book 2 to desk 1`（E54） | `go to bed 1`（E54） | 求助 E54 → revision E56 → `go to desk 1`（E58） | `go to bed 1`（E54） |
| 6 | `go to bed 1`（E56） | `take book 2 from bed 1`（E56） | `move book 2 to desk 1`（E60） | `take book 2 from bed 1`（E56） |
| 7 | `take book 1 from bed 1`（E58） | `go to desk 1`（E58） | `go to bed 1`（E62） | `go to desk 1`（E58） |
| 8 | `go to desk 1`（E60） | `move book 2 to desk 1`（E60） | `take book 1 from bed 1`（E64） | `move book 2 to desk 1`（E60） |
| 9 | `move book 1 to desk 1`（E62） |  | `go to desk 1`（E66） |  |
| 10 |  |  | `move book 1 to desk 1`（E68） |  |

## 所有真实生成请求

按提供方报告的用量求和，每次真实生成记一次。复制的前缀、复用的候选和指定 KEEP 均不另计。输入包含命中缓存的 token。服务端未返回用量的请求单列。

| 分项 | P 请求 | E 请求 | P token | E token | 输入 | 输出 | 总 token | 无用量 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| candidates | 4 | 0 | 5,366 | 0 | 1,838 | 3,528 | 5,366 | 0 |
| help-K1 | 0 | 9 | 0 | 39,909 | 39,500 | 409 | 39,909 | 0 |
| help-K2 | 1 | 11 | 1,338 | 51,108 | 51,822 | 624 | 52,446 | 0 |
| help-R1 | 0 | 8 | 0 | 34,578 | 34,294 | 284 | 34,578 | 0 |
| help-R2 | 0 | 8 | 0 | 34,540 | 34,283 | 257 | 34,540 | 0 |
| initial-A1 | 0 | 13 | 0 | 21,650 | 21,121 | 529 | 21,650 | 0 |
| initial-A2 | 0 | 11 | 0 | 16,206 | 15,789 | 417 | 16,206 | 0 |
| initial-B1 | 0 | 8 | 0 | 9,244 | 8,984 | 260 | 9,244 | 0 |
| initial-B2 | 0 | 10 | 0 | 14,221 | 13,860 | 361 | 14,221 | 0 |
| scout-train-1 | 1 | 19 | 1,242 | 36,168 | 35,768 | 1,642 | 37,410 | 0 |
| 合计 | 6 | 97 | 7,946 | 257,624 | 257,259 | 8,311 | 265,570 | 0 |

选中的自然前缀本身产生 37,410 个已报告 token，已包含在 `scout-train-1` 行。全轮报告的缓存输入为 211,392 token。

[模型和源码版本](runs/train-suffix-v05-20261209/settings.json) · [训练游戏](runs/train-suffix-v05-20261209/tasks.json) · [实际候选来源](runs/train-suffix-v05-20261209/candidates.json) · [精确求助前缀](runs/train-suffix-v05-20261209/help-point.json) · [本地请求账本](runs/train-suffix-v05-20261209/api/)
