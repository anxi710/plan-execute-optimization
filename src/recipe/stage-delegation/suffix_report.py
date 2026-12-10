"""Compare the eight v0.5 train suffixes and reconcile their provider requests."""

import argparse
import json
import os
from collections import Counter, defaultdict
from itertools import combinations, zip_longest
from pathlib import Path


GROUPS = [
    ("同一初态换计划", ["initial-A1", "initial-B1", "initial-A2", "initial-B2"]),
    ("同一自然求助点换答复", ["help-K1", "help-R1", "help-K2", "help-R2"]),
]


def read(path):
    return json.loads(path.read_text())


def table(lines, headers, rows):
    lines.extend(["", "| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"])
    for row in rows:
        lines.append("| " + " | ".join(str(cell).replace("|", "\\|").replace("\n", " ") for cell in row) + " |")
    lines.append("")


def amounts(entries):
    cost = Counter()
    for e in entries:
        role = e["request"]["role"]
        cost[role + "_calls"] += 1
        usage = (e.get("response") or {}).get("usage") or {}
        if "total_tokens" not in usage:
            cost["missing"] += 1
            continue
        cost[role] += usage["total_tokens"]
        cost["input"] += usage["prompt_tokens"]
        cost["output"] += usage["completion_tokens"]
        cost["total"] += usage["total_tokens"]
        cost["cached"] += (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    assert cost["input"] + cost["output"] == cost["planner"] + cost["executor"] == cost["total"]
    return cost


def result(trial):
    return {True: "成功", False: "环境失败", None: "缺评"}[trial["outcome"]["success"]]


def choices(events):
    for e in events:
        if e["type"] == "executor_report":
            yield e, "replan"
        elif e["type"] == "tool_event":
            yield e, e["action"] if e["dispatched"] else "未派发"


def first_difference(left, right):
    for i, (a, b) in enumerate(zip_longest(left, right, fillvalue="〈结束〉"), 1):
        if a != b:
            return f"{i} · `{a}` / `{b}`"
    return f"相同至结束（{len(left)}）"


def render(run_dir, output):
    def link(file):
        return os.path.relpath(run_dir / file, output.parent)

    assert read(run_dir / "manifest.json")["status"] == "complete"
    trials = {n: read(run_dir / "trials" / f"{n}.json") for _, group in GROUPS for n in group}
    ledger = defaultdict(list)
    for p in sorted((run_dir / "api").glob("*/*.json")):
        e = read(p)
        ledger[e["bucket"]].append((p, e))
    point = read(run_dir / "help-point.json")
    candidates = read(run_dir / "candidates.json")
    tasks = {r["id"]: r for r in read(run_dir / "tasks.json")}
    lines = ["# 训练集八条后缀逐步对照", "",
             "所有轨迹使用 v0.5 文本 `Action: replan`。A、B 是两份初始计划，K 保留原计划，R 下发完整修订。"
             "同一字母的两条轨迹独立调用固定 Executor。原始请求、响应、回执与动作菜单保存在各轨迹 JSON。"]
    for title, names in GROUPS:
        lines.extend(["", f"## {title}", ""])
        sample = trials[names[0]]
        row = tasks[sample["task_id"]]
        goal = row["task"].split("Your task is to: ")[-1]
        lines.append(f"训练游戏 `{row['id']}`，目标为 `{goal}`。")
        if names[0].startswith("help"):
            report = next(e for e in reversed(point["events"]) if e["type"] == "executor_report")
            lines.extend(["", f"取自 `{point['source']}` 的 E{point['event_id']}。"
                          f"此前已派发 {point['environment_steps']} 步，已用 {point['executor_calls']} 次 Executor 请求。"
                          f"四条续跑都还剩 {30-point['environment_steps']} 步和 {60-point['executor_calls']} 次请求。",
                          "", "Executor 实际求助原文", "", "> " + report["summary"].replace("\n", " ")])
            plans = [("K 所保留的计划", "keep"), ("R 的修订", "revision")]
        else:
            plans = [("计划 A", "initial-A"), ("计划 B", "initial-B")]
        for caption, key in plans:
            lines.extend(["", caption, "", "```text", candidates[key]["plan"], "```"])

        attempts = {}
        actions = {}
        cells = {}
        results = []
        for n in names:
            t = trials[n]
            fork = t["fork_event_id"]
            assert t["split"] == "train" and t["replan_mode"] == "action"
            decision = t["events"][fork]
            assert decision["type"] == "planner_decision"
            key = ("keep" if "-K" in n else "revision") if n.startswith("help") else n[:-1]
            assert decision["instruction"] == candidates[key]["plan"]
            assert (decision.get("plan_action") == "keep") == (key == "keep")
            suffix = t["events"][fork:]
            calls = [e for e in suffix if e["type"] == "model_call"]
            assert calls and calls[0]["role"] == "executor" and decision["instruction"] in calls[0]["messages"][-1]["content"]
            successful = {p.name.rsplit("-", 1)[0]: req for p, req in ledger[n] if req.get("response") is not None}
            assert len(successful) == len(calls)
            for e in calls:
                req = successful[f"e{e['event_id']:03}"]
                assert req["request"]["messages"] == e["messages"] and req["response"] == e["response"]
            stream = list(choices(suffix))
            attempts[n] = [action for _, action in stream]
            actions[n] = [action for e, action in stream if e.get("dispatched")]
            cells[n] = []
            pending = []
            for e in suffix:
                if e["type"] == "executor_report":
                    pending.append(f"求助 E{e['event_id']}")
                elif e["type"] == "planner_decision" and e["event_id"] != decision["event_id"]:
                    change = e.get("plan_action") or e.get("plan_update", {}).get("kind", "同文重发")
                    pending.append(f"{change} E{e['event_id']}")
                elif e["type"] == "tool_event" and not e["dispatched"]:
                    pending.append(f"未派发 E{e['event_id']}")
                elif e["type"] == "tool_event":
                    invalid = "，无效果" if not e["valid"] else ""
                    cells[n].append(" → ".join([*pending, f"`{e['action']}`（E{e['event_id']}{invalid}）"]))
                    pending.clear()
            if pending:
                lines.append(f"{n} 最后一次派发后还有 " + " → ".join(pending) + "。")
            cost = amounts([e for _, e in ledger[n]])
            results.append([f"[{n}]({link(f'trials/{n}.json')})", result(t), len(actions[n]), attempts[n].count("replan"),
                            f"{cost['planner_calls']} / {cost['executor_calls']}", f"{cost['total']:,}"])
        table(lines, ["轨迹", "整题终局", "后缀环境步", "后缀求助", "真实 Planner / Executor 请求", "后缀报告 token"], results)
        lines.append("下面列出所有两两比较。序号从干预后的 1 开始，首个行为比较含求助和未派发回复。")
        table(lines, ["轨迹对", "首个不同的 Executor 行为", "首个不同的环境动作"],
              [[f"{a} / {b}", first_difference(attempts[a], attempts[b]), first_difference(actions[a], actions[b])]
               for a, b in combinations(names, 2)])
        lines.append("按干预后的环境步对齐。E 为各自原始轨迹的事件号，空格表示已结束。")
        table(lines, ["后缀环境步", *names], [[i, *cells_at_step] for i, cells_at_step in
              enumerate(zip_longest(*(cells[n] for n in names), fillvalue=""), 1)])
        for a, b in ((names[0], names[2]), (names[1], names[3])):
            def first_input(n):
                t = trials[n]
                return next(e["messages"] for e in t["events"][t["fork_event_id"]:] if e["type"] == "model_call")
            assert first_input(a) == first_input(b)

    lines.extend(["## 所有真实生成请求", "",
                  "按提供方报告的用量求和，每次真实生成记一次。复制的前缀、复用的候选和指定 KEEP 均不另计。"
                  "输入包含命中缓存的 token。服务端未返回用量的请求单列。"])
    items = []
    for label, entries in sorted(ledger.items()):
        items.append((label, amounts([e for _,e in entries])))
    all_cost = sum((c for _,c in items), Counter())
    columns = ["planner_calls", "executor_calls", "planner", "executor", "input", "output", "total", "missing"]
    table(lines, ["分项", "P 请求", "E 请求", "P token", "E token", "输入", "输出", "总 token", "无用量"],
          [[label, *[f"{cost[k]:,}" for k in columns]] for label,cost in [*items, ("合计", all_cost)]])
    parent = point["source"]
    entries = [e for p,e in ledger[parent] if int(p.name.split("-")[0][1:]) < point["event_id"]]
    pcost = amounts(entries)
    lines.extend([f"选中的自然前缀本身产生 {pcost['total']:,} 个已报告 token，已包含在 `{parent}` 行。"
                  f"全轮报告的缓存输入为 {all_cost['cached']:,} token。",
                  "", f"[模型和源码版本]({link('settings.json')}) · [训练游戏]({link('tasks.json')}) · "
                  f"[实际候选来源]({link('candidates.json')}) · [精确求助前缀]({link('help-point.json')}) · "
                  f"[本地请求账本]({link('api')}/)"])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.run_dir, args.output), encoding="utf-8")
