"""Compare fixed task-type rules with generic hints and published MPO workflows on matching ScienceWorld variations."""

import argparse
from collections import Counter
from datetime import datetime
from pathlib import Path

from report import _confidence_interval
from toolkit.utils.files import read_json


BASE, FAMILY, MPO = "rules-only", "family-rules", "rules-mpo"
ARMS = BASE, FAMILY, MPO
PAIRS = ((MPO, BASE), (FAMILY, BASE), (MPO, FAMILY))
LABEL = {BASE: "仅提示", FAMILY: "提示＋题型规则", MPO: "提示＋MPO"}
REASONS = {"executor_budget": "环境步用尽", "executor_call_budget": "模型调用用尽",
           "task_finish": "环境终局", "environment_limit": "环境错误步数用尽",
           "protocol_error": "协议错误", "runtime_error": "运行错误"}


def success(row, arm):
    return row["conditions"][arm]["outcome"]["success"]


def effect(rows, left, right):
    scored = [t for t in rows if success(t, left) is not None and success(t, right) is not None]
    diffs = [int(success(t, left)) - int(success(t, right)) for t in scored]
    scores = [round(100 * t["conditions"][left]["outcome"]["reward"]) - round(100 * t["conditions"][right]["outcome"]["reward"]) for t in scored]
    lower = sum(int(success(t, left) is True) - int(success(t, right) is not False) for t in rows)
    upper = sum(int(success(t, left) is not False) - int(success(t, right) is True) for t in rows)
    return {"left": left, "right": right, "n": len(diffs), "wins": diffs.count(1), "losses": diffs.count(-1),
            "net": sum(diffs), "ci": _confidence_interval(diffs), "missing_net_bounds": [lower, upper],
            "native_delta": sum(scores) / len(scores) if scores else None, "native_ci": _confidence_interval(scores)}


def group(rows):
    complete = [t for t in rows if all(success(t, arm) is not None for arm in ARMS)]
    return {"total": len(rows), "n": len(complete), "differences": [effect(complete, left, right) for left, right in PAIRS]}


def compare_three(tasks):
    historical = Counter()
    for row in tasks:
        old, mpo = success(row, BASE), success(row, MPO)
        if old is None or mpo is None:
            continue
        family = success(row, FAMILY)
        status = ("both_success" if old else "both_failure") if old == mpo else ("mpo" if mpo else "baseline")
        historical[(status, "missing" if family is None else "win" if family else "loss")] += 1
    return {
        "common": group(tasks),
        "matched_opening": group([t for t in tasks if t["family_initial_match"] is True]),
        "seen_wording": group([t for t in tasks if t["family_seen_wording"]]),
        "unseen_wording": group([t for t in tasks if not t["family_seen_wording"]]),
        "pairwise": [effect(tasks, left, right) for left, right in PAIRS],
        "original_discordances": {k: {s: historical[k, s] for s in ("win", "loss", "missing")} for k in ("mpo", "baseline", "both_success", "both_failure")},
    }


def score(row, arm):
    reward = row["conditions"][arm]["outcome"]["reward"]
    return "缺评" if reward is None else str(round(100 * reward))


def trace_link(row, event=None, arm=None):
    url = f"/reviews/scienceworld/trajectories.html?task={row['id']}&arms={','.join(ARMS)}"
    return url if event is None else f"{url}#{arm}-event-{event}"


def cell(value, max_length=120):
    value = " ".join(str(value).split()).replace("|", "／").replace("]", "］").replace("[", "［")
    return value if len(value) <= max_length else value[:max_length - 1] + "…"


def dispatched_evidence(row, arm, site):
    condition = row["conditions"][arm]
    trial = read_json(site / condition["trace"])
    if trial["outcome"] != condition["outcome"]:
        raise ValueError(f"{arm}/{row['id']}: raw outcome differs from the review index")
    actions = [e for e in trial["events"] if e.get("dispatched") and e["type"] in ("tool_event", "tool_error")]
    focuses = [e["observation"].removeprefix("Observation: You focus on the ").rstrip(".") for e in actions
               if e.get("observation", "").startswith("Observation: You focus on the ")]
    stop = trial["events"][-1]
    if len(actions) != stop["real_environment_steps"]:
        raise ValueError(f"{arm}/{row['id']}: action count differs from the stop event")
    if actions:
        action = actions[-1]
        reply = (action.get("observation") or action.get("error") or "").removeprefix("Observation: ")
        observed = f"[E{action['event_id']} {cell(action['action'], 74)}]({trace_link(row, action['event_id'], arm)}) → {cell(reply, 94)}"
    else:
        observed = "尚未派发动作"
    reason = REASONS.get(stop["reason"], stop["reason"])
    focus = " → ".join(focuses) if focuses else "无"
    return f"{score(row, arm)} 分，{len(actions)} 步，{reason}。已确认关注对象依次为 {cell(focus, 150)}。末步 {observed}"


def paired_row(label, e):
    n = e["n"]
    interval = "无" if not n else " 至 ".join(f"{100*x:+.2f}" for x in e["ci"])
    rate = f"{100*e['net']/n:+.2f}" if n else "无"
    native = "无" if not n else f"{e['native_delta']:+.2f} [{e['native_ci'][0]:+.2f}, {e['native_ci'][1]:+.2f}]"
    return (f"| {label} | {LABEL[e['left']]} 对 {LABEL[e['right']]} | {n} | {e['wins']} / {e['losses']} "
            f"| {e['net']:+d} | {rate} | {interval} | {native} |")


def result_markdown(index, site):
    section = index["family_rule_comparison"]
    tasks = index["tasks"]
    common = section["common"]
    original, gain, residual = (e["net"] for e in common["differences"])
    if original != gain + residual:
        raise ValueError("The three-arm net changes do not add up on the common denominator")
    pair = section["pairwise"][-1]
    original_pair = section["pairwise"][0]
    pct = f"相当于同分母原差额的 {gain/original:.1%}。" if original > 0 else ""
    out = [
        "# ScienceWorld 题型规则能解释多少 MPO 增益？", "",
        f"在三组均有原生评分的 {common['n']} 题上，MPO 相对仅提示净增 {original:+d} 题。换成测试前冻结的题型规则，"
        f"相对仅提示的净差为 {gain:+d} 题。{pct}MPO 相对题型规则的剩余净差为 {residual:+d} 题。两组单独配对有 "
        f"{pair['n']} 题，其中仅 MPO 满分 {pair['wins']} 题，仅题型规则满分 {pair['losses']} 题。", "",
        f"此前的 {original_pair['net']:+d} 题取自仅提示与 MPO 均获评的 {original_pair['n']} 题。"
        "有了第三组，解释比例取三个条件均有评分的同题。它衡量这份冻结规则补回的净差，抽样波动也会改变比值。"
        "不同系统的满分可能来自不同题。", "",
        "新增组按原生类型标签从测试前冻结的表中取规则，每个类型只用一份文本。该组可使用类型标签。"
        "预先复用的通用提示曾参考旧测试轨迹。独立归纳约束仅适用于新增的题型规则。", "",
        "[评分与逐题轨迹](/reviews/scienceworld/analysis.html#family-rules) · "
        "[冻结规则原文](/reviews/scienceworld/data/family-rulebook.json) · [规则归纳依据](rule-sources.md) · [测试前协议](protocol.md) · [剩余差异的逐题规划与动作解读](residual-cases.md)", "",
        "## 同题配对", "",
        "| 题集 | 比较 | 共同获评 | 左独胜 / 右独胜 | 净差题数 | 满分率差（百分点） | 95% 配对区间（百分点） | 配对原生均分差 [95% 区间] |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for label, pairs in (
        ("三组共同获评", common["differences"]), ("各对单独获评", section["pairwise"]),
        ("三组首轮场景和菜单逐字相同", section["matched_opening"]["differences"]),
        ("训练或开发集中出现过相同公开题面", section["seen_wording"]["differences"]),
        ("训练和开发集中均未出现相同公开题面", section["unseen_wording"]["differences"]),
    ):
        out.extend(paired_row(label, e) for e in pairs)
    out.extend(["", "成功指得到环境原生 100 分，部分分与负分均计未满分。区间按题有放回重采样 10,000 次，种子 417。"
                "各条件独立重置，每条件每题只有一次计分执行。两项附加分析使用三组完整获评的题。"
                "公开题面逐字匹配，题型在训练和开发资料均有覆盖。", "",
                "给每个缺评分别代入其可能的成败，全部 211 题上净差的取值界限为 " +
                "，".join(f"{LABEL[e['left']]} 对 {LABEL[e['right']]} [{e['missing_net_bounds'][0]:+d}, {e['missing_net_bounds'][1]:+d}] 题" for e in section["pairwise"]) + "。", "",
                "## 原先结果不同的题去了哪里", "",
                "| 原先获满分的条件 | 题数 | 题型规则也满分 | 题型规则未满分 | 题型规则缺评 |",
                "| --- | ---: | ---: | ---: | ---: |"])
    for key, label in (("mpo", "仅 MPO"), ("baseline", "仅通用提示"), ("both_success", "两组均满分"), ("both_failure", "两组均未满分")):
        counts = section["original_discordances"][key]
        out.append(f"| {label} | {sum(counts.values())} | {counts['win']} | {counts['loss']} | {counts['missing']} |")
    out.extend(["", "原先两组结果不同的每道题可按去向查看。", "",
                "| 原先获满分的条件 | 题型规则结果 | 题号与原始三组轨迹 |",
                "| --- | --- | --- |"])
    for old in (True, False):
        for family, result_label in ((True, "满分"), (False, "未满分"), (None, "缺评")):
            links = [f"[{t['id']}]({trace_link(t)})" for t in tasks
                     if success(t, MPO) is old and success(t, BASE) is (not old) and success(t, FAMILY) is family]
            out.append(f"| {'仅 MPO' if old else '仅通用提示'} | {result_label} | {'、'.join(links) or '无'} |")
    out.extend(["", "## 各原生题型的满分与净差", "",
                "按原生类型列出三组均获评分的题。不同题型在重复题面组和新题面组中的占比可能不同。"
                "这张表用于查找两组文字覆盖的差异，未把题型内的小样本差值当作稳定效果。", "",
                "| 原生类型 | 共同获评 | 其中题面见过 / 未见过 | 仅提示满分 | 题型规则满分 | MPO 满分 | 规则对仅提示净差 | MPO 对规则净差 |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for native_type in sorted({t["subtask_name"] for t in tasks}):
        rows = [t for t in tasks if t["subtask_name"] == native_type and all(success(t, a) is not None for a in ARMS)]
        seen = sum(t["family_seen_wording"] for t in rows)
        b, f, m = (sum(success(t, a) for t in rows) for a in ARMS)
        out.append(f"| {native_type} | {len(rows)} | {seen} / {len(rows)-seen} | {b} | {f} | {m} | {f-b:+d} | {m-f:+d} |")
    out.extend(["", "## 剩余差异逐题核查", "",
                "下面列出题型规则和 MPO 均获评、只有一方满分的每道题。点击题号可对照三组实际收到的指令、"
                "所有派发动作与环境反馈。末步链接定位到原事件。所列关注对象来自环境明确确认的反馈。"
                "遇到预算终止或末步选择不同，只能定位这次执行的分叉。", ""])
    for win_arm, lose_arm in ((MPO, FAMILY), (FAMILY, MPO)):
        selected = [t for t in tasks if success(t, win_arm) is True and success(t, lose_arm) is False]
        out.extend([f"### 只有{LABEL[win_arm]}成功的 {len(selected)} 题", ""])
        if not selected:
            continue
        out.extend(["| 题号及三组原文 | 原生任务类型 | 仅提示原生分 | 题型规则的执行证据 | MPO 的执行证据 |",
                    "| --- | --- | ---: | --- | --- |"])
        for row in selected:
            out.append(f"| [{row['id']}]({trace_link(row)}) | {row['subtask_name']} | {score(row, BASE)} "
                       f"| {dispatched_evidence(row, FAMILY, site)} | {dispatched_evidence(row, MPO, site)} |")
        out.append("")
    out.extend(["## 缺评与实际用量", "",
                "| 组别 | 满分 / 全部 | 缺评 | 全尝试环境步 | Executor 请求 | 已报告 token | 缺用量请求 | 归档尝试 |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"])
    for arm in ARMS:
        summary = index["conditions"][arm]
        cost, results = summary["cost"], summary["results"]
        usage = cost["executor"]
        out.append(f"| {LABEL[arm]} | {results['success']} / {results['terminal']} | {results['unscored']} "
                   f"| {cost['environment_steps']:,} | {usage['calls']:,} | {usage.get('total_tokens', 0):,} "
                   f"| {usage['calls']-usage['calls_with_token_usage']} | {cost['archived_attempts']} |")
    family = index["conditions"][FAMILY]
    provenance = family["provenance"]
    elapsed = datetime.fromisoformat(provenance["finished_at"]) - datetime.fromisoformat(provenance["started_at"])
    out.extend(["", f"题型规则组从首次启动到最终结束相隔 {elapsed.total_seconds()/3600:.2f} 小时。"
                "用量含归档与接口重发，接口未报告 token 的请求单列。MPO 的离线准备成本未知。", ""])
    recovered = [(t, t["conditions"][FAMILY]["recovery"]) for t in tasks if t["conditions"][FAMILY].get("recovery")]
    if recovered:
        out.extend(["题型规则组的接口补跑从同一 variation 的起点重置。以下链接定位到当时未获回复的请求，"
                    "最后一列给出补跑的原生终局分。", "",
                    "| 题号 | 首轮接口错误、角色及事件 | 是否收到回复 | 补跑终局原生分 |",
                    "| --- | --- | --- | ---: |"])
        for row, recovery in recovered:
            cause = recovery["previous_cause"]
            source = row["conditions"][FAMILY]
            archived = next(a["kind"] for a in source["attempts"] if a["path"] == recovery["archived"])
            event = cause.get("model_event_id", cause["event_id"])
            url = f"/reviews/scienceworld/trajectories.html?task={row['id']}&arms={FAMILY}&attempt={archived}#{FAMILY}-event-{event}"
            out.append(f"| {row['id']} | [{recovery['error']} · {recovery['role']} · E{event}]({url}) "
                       f"| {'是' if cause['response_received'] else '否'} | [{score(row, FAMILY)}]({trace_link(row)}) |")
        out.append("")
    missing = [(t, arm) for t in tasks for arm in ARMS if success(t, arm) is None]
    if missing:
        out.extend(["| 题号 | 条件 | 最终失败事件 | 是否收到模型回复 | 停止标记及输出 token |",
                    "| --- | --- | --- | --- | --- |"])
        for row, arm in missing:
            cause = row["conditions"][arm]["missing_cause"]
            received = {True: "是", False: "否", None: "无对应请求"}.get(cause.get("response_received"))
            out.append(f"| [{row['id']}]({trace_link(row, cause.get('model_event_id', cause['event_id']), arm)}) | {LABEL[arm]} "
                       f"| {cause['kind']} · {cause['error']} | {received} | {cause.get('finish_reason') or '无'}"
                       f" / {cause['completion_tokens'] if cause.get('completion_tokens') is not None else '无'} |")
    return "\n".join(out).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    review = read_json(args.site / "data/index.json")
    if (review.get("benchmark") != "sciworld" or review.get("task_count") != 211
            or not all(review["conditions"][arm]["results"]["terminal"] == 211 for arm in ARMS)):
        raise ValueError("The report requires all three completed 211-variation arms")
    args.output.write_text(result_markdown(review, args.site))


if __name__ == "__main__":
    main()
