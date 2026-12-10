"""Compare the two ALFWorld conditions from saved trajectories."""

import argparse
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from toolkit.utils.files import read_json, write_json


CONDITIONS = ("stage-delegation", "executor-only")
REPLAN_CONDITIONS = ("replan-action", "replan-tool")
PLACEHOLDER = re.compile(r"(?:test[0-9]*|placeholder|x)[.!?]?", re.IGNORECASE)
THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)


def _trajectory(path, condition, task_id):
    trial = read_json(path)
    if trial.get("condition") != condition or str(trial.get("task_id")) != task_id:
        raise ValueError(f"Trajectory identity does not match its path: {path}")
    return trial


def _count_cost(trial, totals):
    for event in trial["events"]:
        kind = event["type"]
        if kind in ("tool_event", "tool_error"):
            totals["environment_steps"] += event.get("dispatched") is True
        if kind == "executor_report":
            totals["help_requests"] += event.get("report_kind") == "request_help"
        if kind == "planner_decision":
            totals["keep_decisions"] += event.get("plan_action") == "keep"
        if kind != "model_call":
            continue
        role = totals[event["role"]]
        role["calls"] += 1
        usage = (event.get("response") or {}).get("usage") or {}
        role["calls_with_token_usage"] += type(usage.get("total_tokens")) is int
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if type(usage.get(key)) is int:
                role[key] += usage[key]
        for parent, key in (("prompt_tokens_details", "cached_tokens"),
                            ("completion_tokens_details", "reasoning_tokens")):
            value = (usage.get(parent) or {}).get(key)
            if type(value) is int:
                role[key] += value


def _cost_totals():
    return {"planner": Counter(calls=0, calls_with_token_usage=0),
            "executor": Counter(calls=0, calls_with_token_usage=0),
            "environment_steps": 0, "help_requests": 0, "keep_decisions": 0, "archived_attempts": 0}


def _replan_counts():
    return Counter(executor_trials=0, request_trials=0, requests=0, trials_with_pre_action_request=0,
                   trials_with_first_call_request=0, first_call_literal_placeholder_requests=0,
                   first_call_requests_without_summary=0,
                   requests_before_first_action=0, literal_placeholder_requests=0, requests_without_summary=0,
                   keep_decisions=0, revision_decisions=0, invalid_action_replies=0,
                   missing_replan_with_keep_marker=0)


def _count_replanning(trial, counts, errors, review):
    task_id = str(trial["task_id"])
    acted, requested, early_request = False, False, False
    first_executor_call = None
    last_call = {}
    for event in trial["events"]:
        kind = event["type"]
        if kind == "model_call":
            last_call = event
            if event["role"] == "executor" and first_executor_call is None:
                first_executor_call = event
        if kind in ("tool_event", "tool_error"):
            acted |= event.get("dispatched") is True
            if kind == "tool_event" and event.get("action") is None and event.get("dispatched") is False:
                counts["invalid_action_replies"] += 1
                review["invalid_action_replies"].append({"task_id": task_id, "event_id": event["event_id"],
                                                         "model_event_id": event.get("model_event_id")})
        if kind == "executor_report" and event.get("report_kind") == "request_help":
            requested = True
            early_request |= not acted
            summary = event["summary"]
            provided = event.get("summary_provided", bool(summary.strip()))
            literal_placeholder = provided and PLACEHOLDER.fullmatch(summary.strip()) is not None
            on_first_call = (first_executor_call is not None
                             and first_executor_call.get("event_id") == event["model_event_id"])
            counts["requests"] += 1
            counts["requests_before_first_action"] += not acted
            counts["trials_with_first_call_request"] += on_first_call
            counts["first_call_literal_placeholder_requests"] += on_first_call and literal_placeholder
            counts["first_call_requests_without_summary"] += on_first_call and not provided
            counts["literal_placeholder_requests"] += literal_placeholder
            counts["requests_without_summary"] += not provided
            review["requests"].append({"task_id": task_id, "event_id": event["event_id"],
                                       "model_event_id": event["model_event_id"], "summary": summary,
                                       "before_first_action": not acted, "literal_placeholder": literal_placeholder,
                                       "summary_provided": provided, "on_first_executor_call": on_first_call})
        if kind == "planner_decision" and event.get("report_event_id") is not None:
            counts["keep_decisions"] += event.get("plan_action") == "keep"
            counts["revision_decisions"] += (event.get("plan_update") or {}).get("kind") == "revision"
        if kind == "decision_error":
            role = last_call.get("role")
            phase = ("replanner" if requested else "initial_planner") if role == "planner" else role or "unknown"
            reason = event["error"]
            response = last_call.get("response") or {}
            keep_marker = (phase == "replanner" and reason == "missing_plan"
                           and re.search(r"\bKEEP\b", THINK_BLOCK.sub("", response.get("text") or "")) is not None)
            counts["missing_replan_with_keep_marker"] += keep_marker
            errors[phase][reason] += 1
            review["protocol_errors"].append({"task_id": task_id, "event_id": event["event_id"],
                                              "model_event_id": last_call.get("event_id"), "phase": phase,
                                              "reason": reason, "finish_reason": response.get("finish_reason"),
                                              "keep_marker": keep_marker})
    counts["executor_trials"] += first_executor_call is not None
    counts["request_trials"] += requested
    counts["trials_with_pre_action_request"] += early_request


def _summary_for(task_id, condition, run_dir, counts, cost):
    path = run_dir / "trials" / condition / f"{task_id}.json"
    archived = run_dir / "attempts" / condition / task_id
    for attempt in sorted(archived.glob("*.json")):
        cost["archived_attempts"] += 1
        _count_cost(_trajectory(attempt, condition, task_id), cost)
    if not path.exists():
        partial = run_dir / "in-progress" / condition / path.name
        if partial.exists():
            _count_cost(_trajectory(partial, condition, task_id), cost)
        counts["unfinished"] += 1
        return None, None, None

    trial = _trajectory(path, condition, task_id)
    _count_cost(trial, cost)
    events = trial["events"]
    if not events or events[-1]["type"] != "stop":
        counts["unfinished"] += 1
        return None, None, None
    outcome = trial["outcome"]
    if outcome["reason"] != events[-1]["reason"]:
        raise ValueError(f"Outcome differs from terminal event: {path}")
    success = outcome["success"]
    counts["terminal"] += 1
    counts["success" if success is True else "failure" if success is False else "unscored"] += 1
    initial = next((event["observation"] for event in events if event["type"] == "initial_observation"), None)
    return (trial["gamefile"], initial), outcome, trial


def _confidence_interval(deltas):
    if not deltas:
        return None
    rng = random.Random(417)
    n = len(deltas)
    means = sorted(sum(rng.choices(deltas, k=n)) / n for _ in range(10000))
    return [means[249], means[9749]]


def compare(run_dir):
    run_dir = Path(run_dir)
    manifest = read_json(run_dir / "manifest.json")
    conditions = tuple(manifest["conditions"])
    if conditions not in (CONDITIONS, REPLAN_CONDITIONS):
        raise ValueError("Expected stage-delegation and executor-only, or replan-action and replan-tool")
    compare_channels = conditions == REPLAN_CONDITIONS
    task_ids = [str(task_id) for task_id in manifest["task_ids"]]
    if not task_ids or len(set(task_ids)) != len(task_ids):
        raise ValueError("Expected unique task IDs in the run manifest")

    results = {condition: Counter(terminal=0, success=0, failure=0, unscored=0, unfinished=0)
               for condition in conditions}
    costs = {condition: _cost_totals() for condition in conditions}
    reasons = {condition: Counter() for condition in conditions}
    paired_costs = {condition: _cost_totals() for condition in conditions}
    replanning = {condition: _replan_counts() for condition in conditions}
    errors = {condition: {phase: Counter() for phase in ("initial_planner", "replanner", "executor", "unknown")}
              for condition in conditions}
    review = {condition: {"requests": [], "protocol_errors": [], "invalid_action_replies": []}
              for condition in conditions}
    tasks, deltas = {}, []
    paired_successes = [0, 0]
    bounds = [0, 0]
    for task_id in task_ids:
        outcomes = {}
        identities, paired_trials = [], []
        for condition in conditions:
            identity, outcome, trial = _summary_for(task_id, condition, run_dir, results[condition], costs[condition])
            outcomes[condition] = outcome
            if outcome is not None:
                reasons[condition][outcome["reason"]] += 1
                identities.append(identity)
                paired_trials.append(trial)
                if compare_channels:
                    _count_replanning(trial, replanning[condition], errors[condition], review[condition])
        if len(identities) == 2:
            left, right = identities
            if left[0] != right[0] or (left[1] is not None and right[1] is not None and left[1] != right[1]):
                raise ValueError(f"Conditions for task {task_id} do not share an initial state")
        tasks[task_id] = outcomes
        first, second = ((outcomes[condition] or {}).get("success") for condition in conditions)
        if type(first) is bool and type(second) is bool:
            paired_successes[0] += first
            paired_successes[1] += second
            deltas.append(int(first) - int(second))
            if compare_channels:
                for condition, trial in zip(conditions, paired_trials):
                    _count_cost(trial, paired_costs[condition])
        bounds[0] += int(first is True) - int(second is not False)
        bounds[1] += int(first is not False) - int(second is True)

    count = len(task_ids)
    paired = len(deltas)
    comparison = {
        "run_status": manifest["status"],
        "task_count": count,
        "terminal_coverage": sum(results[condition]["terminal"] for condition in conditions),
        "conditions": {condition: {"results": results[condition], "stop_reasons": reasons[condition],
                                   "cost": costs[condition]} for condition in conditions},
        "paired": {"scored_pairs": paired, "successes": dict(zip(conditions, paired_successes)),
                   "ties": deltas.count(0), "success_rate_delta": sum(deltas) / paired if paired else None,
                   "task_bootstrap_95_percent_interval": _confidence_interval(deltas),
                   "full_split_missing_outcome_bounds": [bound / count for bound in bounds]},
        "tasks": tasks,
    }
    if compare_channels:
        comparison["paired"].update(wins=dict(zip(conditions, (deltas.count(1), deltas.count(-1)))),
                                    scored_pair_cost=paired_costs)
        for condition in conditions:
            comparison["conditions"][condition]["replanning"] = {**replanning[condition],
                                                                  "protocol_errors": errors[condition]}
        comparison["replanning_events"] = review
    else:
        comparison["paired"].update(planner_wins=deltas.count(1), control_wins=deltas.count(-1))
    return comparison


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    args = parser.parse_args(argv)
    report = compare(args.run_dir)
    write_json(args.run_dir / "comparison.json", report)
    print(json.dumps({key: value for key, value in report.items() if key not in {"tasks", "replanning_events"}},
                     indent=2))


if __name__ == "__main__":
    main()
