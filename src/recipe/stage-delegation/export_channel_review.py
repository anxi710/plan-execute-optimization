"""Export a static review of matched ALFWorld or ScienceWorld test runs."""

import argparse
import shutil
import sys
from collections import Counter
from datetime import datetime
from itertools import combinations
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2])]

from missing_score import missing_cause
from report import (CONDITIONS, REPLAN_CONDITIONS, _confidence_interval, _cost_totals,
                    _count_cost, _count_replanning, _replan_counts, _trajectory)
from scoring_rules import FOCUS_PREFIXES, RULE_CONDITIONS, SCIWORLD_OPERATION_HINTS, SCORING_RULES
from toolkit.frameworks.stage_delegation import _is_keep_reply, _user_message
from toolkit.utils.files import read_json, read_jsonl, write_json, write_jsonl


PROTOCOL = "stage-delegation-v0.5"
CHANNEL_ARMS = (*REPLAN_CONDITIONS, "executor-only")
FAMILY = "family-rules"
GUIDED_ARMS = (*RULE_CONDITIONS, FAMILY)
PLANNER_MODES = {"stage-delegation": "action", "executor-only": None}
ARM_MODES = {**PLANNER_MODES, **dict(zip(REPLAN_CONDITIONS, ("action", "tool"))),
             "mpo-initial": None, **dict.fromkeys(GUIDED_ARMS)}
PLANNER_PAIRS = (
    ("deepseek-text", "current-control"), ("qwen-text", "current-control"), ("deepseek-text", "qwen-text"),
)
MODELS = {"planner": "Qwen3.8-27B", "executor": "DeepSeek-V4.1-Flash"}
TEST_IDS = {str(number) for number in range(134)}
ERROR_PHASES = ("initial_planner", "replanner", "executor", "unknown")
KEEP_REVIEW_TASKS = ("14", "29", "36", "40", "132")
KEEP_FOLLOWUP_FORKS = {"14": 37, "40": 35, "132": 61}
DUPLICATE_KEEP = "<plan>KEEP</plan>\n</plan>"
KEEP_FOLLOWUP_INTERVENTION = "accept_one_duplicate_keep_closing_tag"


def _read_run(path, conditions, protocol):
    manifest = read_json(path / "manifest.json")
    if (manifest["status"] != "complete" or manifest["benchmark"] not in ("alfworld", "sciworld")
            or manifest["split"] != "test" or manifest["protocol_version"] != protocol
            or tuple(manifest["conditions"]) != conditions):
        raise ValueError(f"Expected a completed {protocol} test run for {conditions!r}: {path}")
    tasks = read_json(path / "tasks.json")
    ids = [str(task["task_id"]) for task in tasks]
    if manifest["benchmark"] == "sciworld":
        from run import sciworld_test_rows, task_location

        rows = sciworld_test_rows(Path(manifest["data"]["data_dir"]))
        canonical = [{"task_id": row["id"], "task": row["task"], **task_location(row)} for row in rows]
        if ids != manifest["task_ids"] or tasks != canonical:
            raise ValueError(f"ScienceWorld run does not match the released test variations: {path}")
        return manifest, dict(zip(ids, tasks))
    games = {task["gamefile"] for task in tasks}
    if (len(ids) != len(TEST_IDS) or set(ids) != TEST_IDS or ids != manifest["task_ids"]
            or len(games) != len(TEST_IDS)):
        raise ValueError(f"Expected all {len(TEST_IDS)} unique ALFWorld test tasks: {path}")
    for game in games:
        parts = PurePosixPath(game).parts
        if parts[:2] != ("json_2.1.1", "valid_unseen") or parts[-1] != "game.tw-pddl" or ".." in parts:
            raise ValueError(f"Gamefile is outside the ALFWorld test split: {game}")
    return manifest, {task_id: task for task_id, task in zip(ids, tasks)}


def _check_settings(reference, candidate, *, historical_fixture=False):
    for key in ("benchmark", "environment", "context_window", "budgets", "transport", "runtime"):
        if key == "transport" and historical_fixture and key not in candidate:
            continue
        if reference[key] != candidate[key]:
            raise ValueError(f"Source runs differ in {key} settings")
    if reference["models"]["executor"] != candidate["models"]["executor"]:
        raise ValueError("Source runs use different Executor settings")


def _check_budgets(manifest):
    budgets = manifest["budgets"]
    if (budgets["executor_limit"], budgets["executor_call_limit"], budgets["planner_limit"]) != (30, 60, None):
        raise ValueError("Expected the matched 30-environment-step and 60-Executor-call limits")


def _check_qwen_models(manifest):
    if (set(manifest["models"]) != set(MODELS)
            or any(manifest["models"][role]["model"] != expected for role, expected in MODELS.items())):
        raise ValueError("Expected matching DeepSeek Executor settings and the recorded Qwen Planner")


def _check_runs(channels, executor, historical_fixture):
    _check_settings(channels, executor, historical_fixture=historical_fixture)
    _check_budgets(channels)
    _check_qwen_models(channels)
    if channels["replan_modes"] != {arm: ARM_MODES[arm] for arm in REPLAN_CONDITIONS}:
        raise ValueError("The channel run must contain the action and native-tool modes")
    if not historical_fixture:
        if set(executor["models"]) != {"executor"} or executor["replan_modes"] != {"executor-only": None}:
            raise ValueError("Expected an Executor-only run without a configured Planner or help channel")
        if datetime.fromisoformat(executor["started_at"]) < datetime.fromisoformat(channels["finished_at"]):
            raise ValueError("Expected the new Executor-only run after the channel run")


def _guided_initial_messages(control, workflow=None, scoring_rules=None):
    call = next(event for event in control["events"] if event["type"] == "model_call" and event["role"] == "executor")
    system, user = call["messages"]
    before, menu, after = user["content"].partition("<available_actions>")
    sections = [(tag, value) for tag, value in (("scoring_rules", scoring_rules), ("plan", workflow)) if value is not None]
    if (system["role"] != "system" or user["role"] != "user" or not menu or not sections
            or any(not value.strip() for _, value in sections)):
        raise ValueError("Expected the original Executor-only prompt and nonempty initial guidance")
    guidance = "".join(f"<{tag}>\n{value}\n</{tag}>\n" for tag, value in sections)
    return [system, {**user, "content": f"{before}{guidance}{menu}{after}"}]


def _science_opening(trial, workflow, scoring_rules=None):
    events = trial["events"]
    native = next(event["observation"] for event in events if event["type"] == "initial_observation")
    description, marker, scene = native.partition("\n\nObservation: ")
    if not marker or description.split() != trial["goal"].split():
        raise ValueError(f"Native ScienceWorld description differs for {trial['task_id']}")
    call = next((e for e in events if e["type"] == "model_call" and e["role"] == "executor"), None)
    if call is None:  # An initial Planner failure can stop before the Executor sees an action menu.
        return None, None
    user = call["messages"][1]
    _, marker, tail = user["content"].rpartition("\n<available_actions>\n")
    if not marker or not tail.endswith("\n</available_actions>"):
        raise ValueError("Expected the native ScienceWorld action menu")
    menu = tail.removesuffix("\n</available_actions>")
    if trial["mode"] == "stage-delegation":
        workflow = next(e["instruction"] for e in events if e["type"] == "planner_decision")
    expected = _user_message(task=trial["goal"], observation=scene.strip(), scoring_rules=scoring_rules,
                             plan=workflow, available_actions=menu)
    if user != expected or len(call["messages"]) != 2:
        raise ValueError(f"ScienceWorld first message differs from the recorded reset and plan for {trial['task_id']}")
    if trial["replan_mode"] == "action":
        menu = menu.removesuffix("\nreplan")
    return menu, expected


def _check_trace(trial, arm, manifest, task, goal, *, substituted_event_id=None, expected_initial=None, workflow=None):
    mode = ARM_MODES[arm]
    expected_mode = "stage-delegation" if mode else "executor-only"
    budgets = trial["budgets"]
    location = ("subtask_name", "variation_idx") if manifest["benchmark"] == "sciworld" else ("gamefile",)
    if (trial["protocol_version"] != manifest["protocol_version"] or trial["mode"] != expected_mode
            or trial.get("replan_mode") != mode or any(trial.get(key) != task[key] for key in location)
            or trial["goal"] != goal or (budgets["executor_limit"], budgets["executor_call_limit"],
                                         budgets["planner_limit"]) != (30, 60, None)):
        raise ValueError(f"Trace settings do not match its condition or task: {arm}/{task['task_id']}")
    initial_menu = None
    if manifest["benchmark"] == "sciworld":
        initial_menu, user = _science_opening(trial, workflow, manifest.get("scoring_rules") if arm in GUIDED_ARMS else None)
        if expected_initial and user:
            # Native object descriptions and action aliases can differ across resets of one variation.
            expected_initial = [expected_initial[0], user]
    events = {event["event_id"]: event for event in trial["events"]}
    first_executor = True
    for event in events.values():
        if mode is None and event["type"] in ("executor_report", "planner_decision"):
            raise ValueError("An Executor-only trace contains a planning event")
        if event["type"] == "model_call":
            role = event["role"]
            if role not in manifest["models"] or (mode is None and role == "planner"):
                raise ValueError(f"Unexpected model call in {arm}: {role}")
            response = event.get("response")
            if response and ("model" in response or event["event_id"] != substituted_event_id):
                if response.get("model") != manifest["models"][role]["model"]:
                    raise ValueError(f"Unexpected model response in {arm}: {response.get('model')}")
            if role == "executor":
                tools = (event.get("request_options") or {}).get("tools", [])
                names = [tool["function"]["name"] for tool in tools]
                if names != (["request_help"] if mode == "tool" else []):
                    raise ValueError(f"Unexpected tools in Executor request for {arm}")
                user_turn = next((message["content"] for message in reversed(event["messages"])
                                  if message["role"] == "user"), "")
                menu = user_turn.partition("<available_actions>")[2].partition("</available_actions>")[0]
                if ("replan" in menu.splitlines()) != (mode == "action"):
                    raise ValueError(f"Unexpected replan entry in Executor request for {arm}")
                if mode is None:
                    messages = event["messages"]
                    remaining = messages
                    if arm in ("mpo-initial", *GUIDED_ARMS):
                        if messages[:2] != expected_initial or (first_executor and len(messages) != 2):
                            raise ValueError(f"Initial guidance differs from the matched control: {arm}/{task['task_id']}")
                        remaining = messages[2:]
                    if any(m["role"] == "tool" or (m["role"] == "user" and
                           ("<plan>" in m["content"] or "<scoring_rules>" in m["content"])) for m in remaining):
                        raise ValueError("An Executor-only request contains an unexpected plan, scoring rules or tool message")
                first_executor = False
        if event.get("plan_action") == "keep":
            reply = events[event["model_event_id"]]["response"]["text"]
            if not _is_keep_reply(reply):
                raise ValueError(f"Invalid KEEP recorded in strict {arm} trace")
    return initial_menu


def _add_cost(total, cost):
    for key, value in cost.items():
        if isinstance(value, Counter):
            total[key].update(value)
        else:
            total[key] += value


def _model_error(trial):
    call = next((event for event in reversed(trial["events"]) if event["type"] == "model_call"), None)
    return call if call and call.get("status") == "error" else None


def _recovery_detail(recovery, trial, archived, attempt_path):
    error = _model_error(archived)
    if (archived["outcome"] != {"reason": "runtime_error", "success": None, "reward": None}
            or not error or error["response"] is not None
            or any(error[key] != recovery[key] for key in ("error", "role"))
            or ("event_id" in recovery and error["event_id"] != recovery["event_id"])
            or archived["attempt"] != recovery["previous_attempt"]
            or trial["attempt"] != recovery["next_attempt"]
            or trial["attempt"] <= archived["attempt"]
            or (recovery.get("method") != "restart_variation" and trial["attempt"] != archived["attempt"] + 1)):
        raise ValueError(f"Recovery metadata does not match the recorded attempts: {attempt_path}")
    detail = {key: recovery[key] for key in ("previous_attempt", "next_attempt", "error", "role")}
    detail["archived"] = attempt_path
    if recovery.get("method") == "restart_variation":
        detail.update(method="restart_variation", previous_event_id=error["event_id"])
    if recovery.get("method") == "resume_unanswered_request":
        fork = error["event_id"]
        continued = next((e for e in trial["events"] if e["event_id"] == fork), {})
        # Token receipts are attached only after the provider answers.
        request_context = {k: v for k, v in continued.get("context_window", {}).items()
                           if k not in ("reported_input_tokens", "reported_output_tokens")}
        if (trial.get("api_resume", {}).get("event_id") != fork
                or _recorded_prefix(archived, fork) != _recorded_prefix(trial, fork)
                or any(continued.get(k) != error.get(k) for k in ("type", "role", "messages", "request_options"))
                or request_context != error.get("context_window", {})
                or continued.get("response") is None):
            raise ValueError(f"The resumed request or its executed prefix changed: {attempt_path}")
        detail.update(method=recovery["method"], event_id=fork)
    if final_error := _model_error(trial):
        detail["final_error"] = final_error["error"]
    return detail


def _read_recoveries(path, conditions, test_ids):
    recoveries = {}
    for basename in ("api-retry.json", "api-reevaluation.json"):
        journal = path / basename
        if not journal.is_file():
            continue
        for recovery in read_json(journal)["trials"]:
            key = (recovery["condition"], str(recovery["task_id"]))
            if key[0] not in conditions or key[1] not in test_ids:
                raise ValueError(f"Unexpected recovery identity in {journal}: {key}")
            recoveries[key] = recovery
    return recoveries


def _terminal_outcome(trial, source, benchmark="alfworld"):
    outcome = trial["outcome"]
    events = trial["events"]
    if not outcome or not events or events[-1]["type"] != "stop" or outcome["reason"] != events[-1]["reason"]:
        raise ValueError(f"Expected a terminal outcome for {source}")
    if outcome["success"] is not None and type(outcome["success"]) is not bool:
        raise ValueError(f"Invalid native score for {source}")
    reward, success = outcome["reward"], outcome["success"]
    if benchmark == "sciworld" and success is not None:
        valid = type(reward) in (int, float) and -1 <= reward <= 1 and (reward == 1) == success
    else:
        valid = reward == (None if success is None else int(success))
    if not valid:
        raise ValueError(f"Success and native reward disagree for {source}")
    return outcome


def _recorded_prefix(trial, fork):
    return [{key: value for key, value in event.items() if key not in ("timestamp", "seconds")}
            for event in trial["events"] if event["event_id"] < fork]


def _environment_steps(trial, source):
    steps = sum(e.get("dispatched") is True for e in trial["events"] if e["type"] in ("tool_event", "tool_error"))
    if steps != trial["events"][-1]["real_environment_steps"]:
        raise ValueError(f"KEEP review environment steps do not match the stop event: {source}")
    return steps


def _delivered_revisions(trial):
    revisions = []
    pending = None
    for event in trial["events"]:
        if event["type"] == "planner_decision":
            pending = event if ((event.get("plan_update") or {}).get("kind") == "revision"
                                and event.get("plan_action") != "keep") else None
        elif event["type"] == "model_call" and pending is not None:
            messages = event.get("messages") or []
            instruction = pending.get("instruction")
            if event.get("role") == "executor" and event.get("response") is not None and messages and instruction:
                # Only the newest feedback counts. Older plans remain in the Executor history.
                message = messages[-1]
                content = message.get("content")
                plan = f"<plan>\n{instruction}\n</plan>"
                if (message["role"] == "tool" and content == instruction
                        or message["role"] == "user" and isinstance(content, str)
                        and (content == plan or content.startswith(f"{plan}\n<available_actions>\n"))):
                    revisions.append({"decision_event_id": pending["event_id"],
                                      "executor_event_id": event["event_id"]})
            pending = None
    return revisions


def _keep_review_trial(path, primary, manifest, task, goal, assets):
    task_id = str(task["task_id"])
    source = path / "trials" / f"{task_id}.json"
    trial = _trajectory(source, "stage-delegation", task_id)
    fork = trial["fork_event_id"]
    old_call = next((e for e in reversed(primary["events"]) if e["type"] == "model_call"), {})
    new_call = next((e for e in trial["events"] if e["event_id"] == fork), {})
    if (primary["outcome"] != {"reason": "protocol_error", "success": None, "reward": None}
            or primary["events"][-2].get("error") != "missing_plan"
            or old_call.get("event_id") != fork or old_call.get("role") != "planner"
            or (old_call.get("response") or {}).get("text") != DUPLICATE_KEEP
            or new_call.get("type") != "model_call" or new_call.get("role") != "planner"
            or (new_call.get("response") or {}).get("text") != "<plan>KEEP</plan>"
            or new_call.get("messages") != old_call.get("messages")
            or new_call.get("request_options") != old_call.get("request_options")):
        raise ValueError(f"Invalid KEEP replacement at the recorded fork: {source}")

    if _recorded_prefix(primary, fork) != _recorded_prefix(trial, fork):
        raise ValueError(f"KEEP review does not replay the original prefix: {source}")
    if not any(e["type"] == "planner_decision" and e.get("plan_action") == "keep"
               and e.get("model_event_id") == fork for e in trial["events"]):
        raise ValueError(f"KEEP review did not apply the corrected reply: {source}")
    _check_trace(trial, "stage-delegation", manifest, task, goal, substituted_event_id=fork)
    outcome = _terminal_outcome(trial, source)
    steps = _environment_steps(trial, source)
    trace_path = f"data/keep-review/{task_id}.json"
    assets.append((source, trace_path))
    return {"trace": trace_path, "outcome": outcome, "fork_event_id": fork, "environment_steps": steps}, trial


def _keep_followup_trial(path, followup, previous, previous_steps, manifest, task, goal, assets):
    task_id = str(task["task_id"])
    source = path / "trials" / f"{task_id}.json"
    trial = _trajectory(source, "stage-delegation", task_id)
    fork = followup["forks"][task_id]
    old_events = previous["events"]
    old_call = old_events[-3]
    reply = old_call.get("response") or {}
    if (not previous["fork_event_id"] < fork or trial["fork_event_id"] != fork
            or trial["intervention"] != KEEP_FOLLOWUP_INTERVENTION
            or PurePosixPath(trial["source"]).parts[-3:] != (followup["source_run"], "trials", source.name)
            or previous["outcome"] != {"reason": "protocol_error", "success": None, "reward": None}
            or old_events[-2].get("error") != "missing_plan"
            or old_call["type"] != "model_call" or old_call.get("role") != "planner" or old_call["event_id"] != fork
            or reply.get("text") != DUPLICATE_KEEP or reply.get("finish_reason") != "stop"):
        raise ValueError(f"Invalid KEEP follow-up at the recorded second fork: {source}")
    # Compare the original Planner response too, since this time the saved text stays intact.
    if _recorded_prefix(previous, fork + 1) != _recorded_prefix(trial, fork + 1):
        raise ValueError(f"KEEP follow-up does not replay the second prefix and raw reply: {source}")
    if not any(e["type"] == "planner_decision" and e.get("plan_action") == "keep"
               and e.get("model_event_id") == fork and e["event_id"] == fork + 1 for e in trial["events"]):
        raise ValueError(f"KEEP follow-up did not apply the raw reply: {source}")
    _check_trace(trial, "stage-delegation", manifest, task, goal, substituted_event_id=previous["fork_event_id"])
    outcome = _terminal_outcome(trial, source)
    steps = _environment_steps(trial, source)
    if (outcome != followup["outcomes"][task_id] or outcome["success"] is None
            or trial["prefix_environment_steps"] != previous_steps or steps < previous_steps):
        raise ValueError(f"KEEP follow-up scores or steps do not match its recorded run: {source}")
    trace_path = f"data/keep-followup/{task_id}.json"
    assets.append((source, trace_path))
    return {"trace": trace_path, "outcome": outcome, "fork_event_id": fork,
            "prefix_environment_steps": previous_steps, "environment_steps": steps}, trial


def _read_task_trial(arm_source, arm, task_id, task, goal, assets, recovery, keep_dir, followup_source,
                     expected_initial=None, workflow=None):
    path, manifest, source_arm = arm_source
    source = path / "trials" / source_arm / f"{task_id}.json"
    trial = _trajectory(source, source_arm, task_id)
    initial_menu = _check_trace(trial, source_arm, manifest, task, goal, expected_initial=expected_initial, workflow=workflow)
    outcome = _terminal_outcome(trial, source, manifest["benchmark"])
    events = trial["events"]
    scene = next(event["observation"] for event in events if event["type"] == "initial_observation")
    trace_path = f"data/traces/{arm}/{task_id}.json"
    assets.append((source, trace_path))
    traces = [(trace_path, trial)]
    totals = _cost_totals()
    _count_cost(trial, totals)
    if totals["environment_steps"] != events[-1]["real_environment_steps"]:
        raise ValueError(f"Trace environment steps do not match the stop event: {source}")

    attempts, recovery_detail = [], None
    for archived in sorted((path / "attempts" / source_arm / task_id).glob("*.json")):
        previous_attempt = _trajectory(archived, source_arm, task_id)
        _check_trace(previous_attempt, source_arm, manifest, task, goal, expected_initial=expected_initial, workflow=workflow)
        totals["archived_attempts"] += 1
        attempt_path = f"data/attempts/{arm}/{task_id}/{archived.name}"
        attempts.append({"kind": archived.stem, "path": attempt_path})
        assets.append((archived, attempt_path))
        traces.append((attempt_path, previous_attempt))
        if recovery and archived.relative_to(path).as_posix() == recovery["archived"]:
            recovery_detail = _recovery_detail(recovery, trial, previous_attempt, attempt_path)
            if manifest["benchmark"] == "sciworld":
                previous_cause = missing_cause(previous_attempt, manifest["models"])
                if not previous_cause or previous_cause["kind"] != "api":
                    raise ValueError(f"Recovery does not originate at an unanswered API failure: {archived}")
                recovery_detail["previous_cause"] = previous_cause
            if recovery_detail.get("method") == "resume_unanswered_request":
                from run import RETRYABLE_ERRORS

                # The complete trial already counts each answered prefix request and each dispatched action once.
                _count_cost({"events": [e for e in previous_attempt["events"] if e["event_id"] >= recovery_detail["event_id"]]}, totals)
                retries = trial["api_resume"]["transport_retries"]
                calls = {e["event_id"] for e in events if e["type"] == "model_call" and e["role"] == "executor"
                         and e["event_id"] >= recovery_detail["event_id"]}
                if any(e["event_id"] not in calls or e["error"] not in RETRYABLE_ERRORS for e in retries):
                    raise ValueError(f"Unexpected transport retry at {source}")
                totals["executor"]["calls"] += len(retries)
                continue
        _count_cost(previous_attempt, totals)
    if recovery and recovery_detail is None:
        raise ValueError(f"Recovery archive was not found for {source}")
    if "api_resume" in trial and (recovery_detail or {}).get("method") != "resume_unanswered_request":
        raise ValueError(f"Missing recovery journal for {source}")

    result = {"outcome": outcome, "cost": totals, "trace": trace_path, "attempts": attempts}
    if manifest["benchmark"] == "sciworld":
        if cause := missing_cause(trial, manifest["models"]):
            result["missing_cause"] = cause
        if recovery_detail:
            recorded = {item["attempt"] for _, item in traces}
            if not set(range(recovery["previous_attempt"], trial["attempt"] + 1)) <= recorded:
                raise ValueError(f"A ScienceWorld API recovery attempt is missing: {source}")
        retry_file = path / "transport-retries" / source_arm / f"{task_id}.json"
        if retry_file.exists():
            from run import RETRYABLE_ERRORS

            requests = {(item["attempt"], e["event_id"], e["role"]) for _, item in traces
                        for e in item["events"] if e["type"] == "model_call"}
            retries = read_json(retry_file)
            for retry in retries:
                if ((retry["attempt"], retry["event_id"], retry["role"]) not in requests
                        or retry["error"] not in RETRYABLE_ERRORS):
                    raise ValueError(f"Transport retry does not match a recorded model call: {retry_file}")
                totals[retry["role"]]["calls"] += 1
            result["transport_retries"] = {"count": len(retries), "path": f"data/transport-retries/{arm}/{task_id}.json"}
            assets.append((retry_file, result["transport_retries"]["path"]))
    if arm != source_arm:
        result["source_condition"] = source_arm
    if recovery_detail:
        result["recovery"] = recovery_detail
    scored_trial = trial
    if keep_dir is not None:
        summary, reviewed_trial = _keep_review_trial(keep_dir, trial, manifest, task, goal, assets)
        result["keep_review"] = summary
        continuations = [("keep-suffix", summary, reviewed_trial)]
        if followup_source is not None:
            followup, continued_trial = _keep_followup_trial(*followup_source, reviewed_trial,
                                                             summary["environment_steps"], manifest, task, goal, assets)
            result["keep_followup"] = followup
            continuations.append(("keep-followup", followup, continued_trial))
        for attempt, continuation, trace in continuations:
            traces.append((continuation["trace"], trace))
            # Replayed events and the saved Planner response at the fork incur no new cost.
            _count_cost({"events": [event for event in trace["events"]
                                    if event["event_id"] > continuation["fork_event_id"]]}, totals)
            if continuation["outcome"]["success"] is not None:
                result.update(outcome=continuation["outcome"], original_outcome=outcome, scored_attempt=attempt)
                scored_trial = trace

    process = _replan_counts()
    errors = {phase: Counter() for phase in ERROR_PHASES}
    review = {"requests": [], "protocol_errors": [], "invalid_action_replies": []}
    _count_replanning(scored_trial, process, errors, review)
    result["replanning"] = {**process, "protocol_errors": errors}
    if revisions := {path: updates for path, trace in traces if (updates := _delivered_revisions(trace))}:
        result["delivered_revisions"] = revisions
    return scene, initial_menu, result


def _paired_effect(tasks, left, right):
    successes, wins = Counter({left: 0, right: 0}), Counter({left: 0, right: 0})
    first_call_requests = Counter({left: 0, right: 0})
    deltas = []
    lower, upper, matched_executor_trials = 0, 0, 0
    for task in tasks:
        first_arm, second_arm = (task["conditions"][arm] for arm in (left, right))
        first, second = first_arm["outcome"]["success"], second_arm["outcome"]["success"]
        first_process, second_process = first_arm["replanning"], second_arm["replanning"]
        if first_process["executor_trials"] and second_process["executor_trials"]:
            matched_executor_trials += 1
            first_call_requests[left] += first_process["trials_with_first_call_request"]
            first_call_requests[right] += second_process["trials_with_first_call_request"]
        lower += int(first is True) - int(second is not False)
        upper += int(first is not False) - int(second is True)
        if first is None or second is None:
            continue
        delta = int(first) - int(second)
        deltas.append(delta)
        successes[left] += first
        successes[right] += second
        wins[left] += delta == 1
        wins[right] += delta == -1
    return {"left": left, "right": right, "scored_pairs": len(deltas), "successes": successes, "wins": wins,
            "ties": deltas.count(0), "success_rate_delta": sum(deltas) / len(deltas) if deltas else None,
            "task_bootstrap_95_percent_interval": _confidence_interval(deltas),
            "full_split_missing_outcome_bounds": [lower / len(tasks), upper / len(tasks)],
            "matched_executor_trials": matched_executor_trials, "first_call_requests": first_call_requests}


def _arm_summary(arm_source, arm, tasks):
    path, manifest, source_arm = arm_source
    results = Counter(terminal=0, success=0, failure=0, unscored=0)
    reasons = Counter()
    totals, process = _cost_totals(), _replan_counts()
    errors = {phase: Counter() for phase in ERROR_PHASES}
    original_scored = 0
    for task in tasks:
        result = task["conditions"][arm]
        outcome = result["outcome"]
        success = outcome["success"]
        original_scored += result.get("original_outcome", outcome)["success"] is not None
        results["terminal"] += 1
        results["success" if success is True else "failure" if success is False else "unscored"] += 1
        reasons[outcome["reason"]] += 1
        _add_cost(totals, result["cost"])
        counts = result["replanning"]
        process.update({key: value for key, value in counts.items() if key != "protocol_errors"})
        for phase, values in counts["protocol_errors"].items():
            errors[phase].update(values)
    keys = ("protocol_version", "started_at", "first_pass_finished_at", "finished_at", "environment", "context_window",
            "budgets", "runtime", "transport", "source")
    provenance = {"run": path.name, **{key: manifest[key] for key in keys if key in manifest}}
    provenance["models"] = {role: settings for role, settings in manifest["models"].items()
                            if role == "executor" or ARM_MODES[source_arm] is not None}
    progress = manifest["progress"][source_arm]
    if progress["finished"] != results["terminal"] or progress["scored"] != original_scored:
        raise ValueError(f"Recorded progress does not match trial outcomes for {arm}")
    if manifest["benchmark"] == "sciworld":
        rewards = [task["conditions"][arm]["outcome"]["reward"] for task in tasks
                   if task["conditions"][arm]["outcome"]["reward"] is not None]
        results["mean_native_score"] = 100 * sum(rewards) / len(rewards) if rewards else None
    return {"results": results, "stop_reasons": reasons, "cost": totals,
            "replanning": {**process, "protocol_errors": errors}, "provenance": provenance}


def build_review(channels_dir, executor_dir, *, historical_fixture=False, planner_dir=None, qwen_dir=None,
                 keep_dir=None, followup_dir=None, mpo_dir=None, rules_dir=None, family_dir=None):
    planner_review = planner_dir is not None or qwen_dir is not None
    if family_dir is not None and rules_dir is None:
        raise ValueError("Family rules require the original operation-hints comparison")
    if rules_dir is not None and mpo_dir is None:
        raise ValueError("The scoring-rule comparison requires the original MPO run")
    if mpo_dir is not None and not planner_review:
        raise ValueError("The MPO fourth condition requires the Planner-model comparison")
    if keep_dir is not None and not planner_review:
        raise ValueError("A KEEP review requires a Planner-model review")
    if followup_dir is not None and keep_dir is None:
        raise ValueError("A KEEP follow-up requires the first KEEP review")
    followup_manifest = None
    recoveries = {}
    if not planner_review:
        if channels_dir is None or executor_dir is None:
            raise ValueError("A channel review requires the channels and Executor runs")
        channels, reference_tasks = _read_run(channels_dir, REPLAN_CONDITIONS, PROTOCOL)
        executor_arms = CONDITIONS if historical_fixture else ("executor-only",)
        executor_protocol = "stage-delegation-v0.4" if historical_fixture else PROTOCOL
        executor, other_tasks = _read_run(executor_dir, executor_arms, executor_protocol)
        _check_runs(channels, executor, historical_fixture)
        reference_dir, other_dir = channels_dir, executor_dir
        fixture = historical_fixture
        arm_sources = {arm: (channels_dir, channels, arm) if ARM_MODES[arm] else (executor_dir, executor, arm)
                       for arm in CHANNEL_ARMS}
        pairs = combinations(arm_sources, 2)
    else:
        if planner_dir is None or qwen_dir is None or channels_dir is not None or executor_dir is not None or historical_fixture:
            raise ValueError("A Planner-model review requires only the DeepSeek and single-condition Qwen runs")
        planner, reference_tasks = _read_run(planner_dir, CONDITIONS, PROTOCOL)
        qwen, other_tasks = _read_run(qwen_dir, ("replan-action",), PROTOCOL)
        _check_settings(qwen, planner)
        _check_budgets(planner)
        _check_qwen_models(qwen)
        if qwen["replan_modes"] != {"replan-action": "action"}:
            raise ValueError("Expected a single text replan condition for the Qwen Planner")
        expected_planner = {**qwen["models"]["planner"], "model": MODELS["executor"]}
        if (set(planner["models"]) != set(MODELS) or planner["models"]["planner"] != expected_planner
                or planner["replan_modes"] != PLANNER_MODES):
            raise ValueError("Expected matched settings for the DeepSeek Planner and the concurrent control")
        reference_dir, other_dir = planner_dir, qwen_dir
        fixture = qwen.get("fixture") is True
        arm_sources = {
            "deepseek-text": (planner_dir, planner, "stage-delegation"),
            "qwen-text": (qwen_dir, qwen, "replan-action"),
            "current-control": (planner_dir, planner, "executor-only"),
        }
        pairs = PLANNER_PAIRS
        recoveries = {planner_dir: _read_recoveries(planner_dir, CONDITIONS, reference_tasks),
                      qwen_dir: _read_recoveries(qwen_dir, ("replan-action",), reference_tasks)}
        if mpo_dir is not None:
            mpo, mpo_tasks = _read_run(mpo_dir, ("mpo-initial",), PROTOCOL)
            _check_settings(planner, mpo)
            if (set(mpo["models"]) != {"executor"} or mpo["replan_modes"] != {"mpo-initial": None}
                    or mpo_tasks != reference_tasks
                    or read_json(mpo_dir / "environment-config.json") != read_json(planner_dir / "environment-config.json")):
                raise ValueError("MPO must use the same test games, environment and Executor-only mode")
            mpo_plans = read_json(mpo_dir / "mpo-plans.json")
            if set(mpo_plans) != set(reference_tasks):
                raise ValueError("Missing per-game MPO workflow provenance")
            if mpo["benchmark"] == "sciworld":
                from run import sciworld_mpo_plans

                rows = [{"id": key, "task": task["task"]} for key, task in reference_tasks.items()]
                if mpo_plans != sciworld_mpo_plans(Path(mpo["data"]["data_dir"]), rows):
                    raise ValueError("Saved workflows differ from the released ScienceWorld MPO plans")
            arm_sources["mpo-initial"] = (mpo_dir, mpo, "mpo-initial")
            pairs = (("mpo-initial", "current-control"), *PLANNER_PAIRS,
                     ("mpo-initial", "deepseek-text"), ("mpo-initial", "qwen-text"))
            recoveries[mpo_dir] = _read_recoveries(mpo_dir, ("mpo-initial",), reference_tasks)
        if rules_dir is not None:
            rules, rule_tasks = _read_run(rules_dir, RULE_CONDITIONS, PROTOCOL)
            _check_settings(planner, rules)
            expected_rules = SCIWORLD_OPERATION_HINTS if planner["benchmark"] == "sciworld" else SCORING_RULES
            if (rules["benchmark"] != planner["benchmark"] or rule_tasks != reference_tasks
                    or set(rules["models"]) != {"executor"} or rules["replan_modes"] != dict.fromkeys(RULE_CONDITIONS)
                    or rules["scoring_rules"] != expected_rules
                    or read_json(rules_dir / "mpo-plans.json") != mpo_plans
                    or read_json(rules_dir / "environment-config.json") != read_json(planner_dir / "environment-config.json")):
                raise ValueError("Expected matched tasks, fixed guidance, MPO workflows and Executor-only settings")
            pairs = (("rules-mpo", "rules-only"), *pairs, *((arm, original) for arm in RULE_CONDITIONS for original in arm_sources))
            arm_sources.update({arm: (rules_dir, rules, arm) for arm in RULE_CONDITIONS})
            recoveries[rules_dir] = _read_recoveries(rules_dir, RULE_CONDITIONS, reference_tasks)
        if family_dir is not None:
            family, family_tasks = _read_run(family_dir, (FAMILY,), PROTOCOL)
            _check_settings(rules, family)
            if (family["benchmark"] != "sciworld" or family_tasks != reference_tasks
                    or family.get("scoring_rules") != rules["scoring_rules"]
                    or family["models"] != rules["models"] or family["replan_modes"] != {FAMILY: None}
                    or read_json(family_dir / "environment-config.json") != read_json(rules_dir / "environment-config.json")):
                raise ValueError("Expected the same ScienceWorld variations, operation hints, and Executor settings")
            rulebook = read_json(family_dir / "rulebook.json")
            frozen_book = Path(__file__).resolve().parents[3] / "experiments/sciworld-stage-delegation/family-rules-v1/rulebook.json"
            if (read_json(frozen_book) != rulebook or set(rulebook["by_task_type"]) != {r["subtask_name"] for r in family_tasks.values()}):
                raise ValueError("The saved rulebook differs from the frozen release or the native task types")
            split_dir = Path(family["data"]["data_dir"])
            seen_wording = {row["task"] for split in ("train", "dev")
                            for row in read_jsonl(split_dir / f"sciworld_{split}_tasks.jsonl")}
            arm_sources[FAMILY] = (family_dir, family, FAMILY)
            pairs = ((FAMILY, "rules-only"), ("rules-mpo", FAMILY), *pairs)
            recoveries[family_dir] = _read_recoveries(family_dir, (FAMILY,), reference_tasks)
        if keep_dir is not None:
            keep_manifest = read_json(keep_dir / "manifest.json")
            if (keep_manifest["status"] != "complete" or keep_manifest["source_run"] != planner_dir.name
                    or tuple(keep_manifest["task_ids"]) != KEEP_REVIEW_TASKS
                    or {p.stem for p in (keep_dir / "trials").glob("*.json")} != set(KEEP_REVIEW_TASKS)):
                raise ValueError("Expected a completed KEEP review for the five designated DeepSeek tasks")
        if followup_dir is not None:
            followup_manifest = read_json(followup_dir / "manifest.json")
            followup_ids = set(KEEP_FOLLOWUP_FORKS)
            if (followup_manifest["status"] != "complete" or followup_manifest["source_run"] != keep_dir.name
                    or followup_manifest["configuration_run"] != planner_dir.name
                    or followup_manifest["intervention"] != KEEP_FOLLOWUP_INTERVENTION
                    or followup_manifest["forks"] != KEEP_FOLLOWUP_FORKS
                    or tuple(followup_manifest["task_ids"]) != tuple(KEEP_FOLLOWUP_FORKS)
                    or set(followup_manifest["outcomes"]) != followup_ids
                    or {p.stem for p in (followup_dir / "trials").glob("*.json")} != followup_ids
                    or any(followup_manifest[key] != planner[key]
                           for key in ("protocol_version", "models", "budgets", "runtime"))):
                raise ValueError("Expected the completed second KEEP review for the three designated DeepSeek tasks")
    if reference_tasks != other_tasks:
        raise ValueError("Source runs differ in task descriptions or native task identities")
    if read_json(reference_dir / "environment-config.json") != read_json(other_dir / "environment-config.json"):
        raise ValueError("Source runs use different environment configurations")
    for arm, (path, _, source_arm) in arm_sources.items():
        if {p.stem for p in (path / "trials" / source_arm).glob("*.json")} != set(reference_tasks):
            raise ValueError(f"Expected a terminal trace for every test task in {arm}: {path}")

    tasks, assets = [], []
    if mpo_dir is not None:
        assets.append((mpo_dir / "mpo-plans.json", "data/mpo-plans.json"))
    if family_dir is not None:
        assets.append((family_dir / "rulebook.json", "data/family-rulebook.json"))
    benchmark = next(iter(arm_sources.values()))[1]["benchmark"]
    for task_id, task in reference_tasks.items():
        if benchmark == "sciworld":
            initial, goal = None, task["task"]
        else:
            initial, _, goal = task["task"].partition("\nYour task is to: ")
            goal = goal.strip()
        if not goal:
            raise ValueError(f"Missing public goal for task {task_id}")
        results, openings = {}, {}
        control = read_json(planner_dir / "trials" / "executor-only" / f"{task_id}.json") if mpo_dir is not None else None
        for arm, arm_source in arm_sources.items():
            path, _, source_arm = arm_source
            recovery = recoveries.get(path, {}).get((source_arm, task_id))
            supplemental = keep_dir if arm == "deepseek-text" and task_id in KEEP_REVIEW_TASKS else None
            followup = ((followup_dir, followup_manifest) if supplemental and followup_manifest
                        and task_id in KEEP_FOLLOWUP_FORKS else None)
            expected_initial = workflow = None
            if arm in ("mpo-initial", *GUIDED_ARMS):
                if arm == FAMILY:
                    from run import family_rule_plan
                    workflow = family_rule_plan(rulebook, task["subtask_name"])
                elif arm != "rules-only":
                    workflow = mpo_plans[task_id]["workflow"]
                expected_initial = _guided_initial_messages(control, workflow, rules["scoring_rules"] if arm in GUIDED_ARMS else None)
            scene, menu, result = _read_task_trial(arm_source, arm, task_id, task, goal, assets, recovery,
                                                   supplemental, followup, expected_initial, workflow)
            if benchmark == "sciworld":
                openings[arm] = (scene, menu)
            elif scene != initial:
                raise ValueError(f"The initial scene does not match the canonical task {task_id}: {arm}")
            results[arm] = result
        location = {key: task[key] for key in ("gamefile", "subtask_name", "variation_idx") if key in task}
        if "current-control" in openings:
            control_opening = openings["current-control"]
            location["initial_match_to_control"] = {
                arm: opening == control_opening if opening[1] is not None and control_opening[1] is not None else None
                for arm, opening in openings.items()
            }
            if "rules-only" in openings:
                left, right = openings["rules-mpo"], openings["rules-only"]
                location["operation_hint_initial_match"] = left == right if left[1] is not None and right[1] is not None else None
            if FAMILY in openings:
                location["family_seen_wording"] = goal in seen_wording
                group = [openings[arm] for arm in ("rules-only", FAMILY, "rules-mpo")]
                location["family_initial_match"] = len(set(group)) == 1 if all(menu is not None for _, menu in group) else None
        tasks.append({"id": task_id, "goal": goal, **location, "conditions": results})

    conditions = {arm: _arm_summary(arm_source, arm, tasks) for arm, arm_source in arm_sources.items()}
    extra = {}
    if benchmark == "sciworld" and mpo_dir is not None:
        matched = [task for task in tasks if task["initial_match_to_control"]["mpo-initial"] is True]
        extra["mpo_matched_initial"] = {"task_count": len(matched),
            "pair": _paired_effect(matched, "mpo-initial", "current-control") if matched else None}
        switch_file = planner_dir.parent / "provider-key-switches.json"
        if switch_file.exists():
            from sciworld_provider import KEY_NAMES

            switches = read_json(switch_file)
            if any(s["from"] not in KEY_NAMES or s["to"] not in (*KEY_NAMES, None) for s in switches):
                raise ValueError("Unexpected credential label in the provider quota record")
            extra["provider_quota_switches"] = [
                {key: s[key] for key in ("at", "from", "to", "reason", "http_status", "model", "evidence")}
                for s in switches]
            checks = planner_dir.parent / "provider-checks.jsonl"
            if checks.exists():
                assets.append((checks, "data/provider-checks.jsonl"))
    if rules_dir is not None:
        groups = {"all": tasks}
        if benchmark == "sciworld":
            matched = [task for task in tasks if task["operation_hint_initial_match"] is True]
            if matched:
                groups["matched_initial"] = matched
        else:
            focus = [task for task in tasks if task["goal"].startswith(FOCUS_PREFIXES)]
            if len(focus) != 23 or [task["id"] for task in focus] != rules["focus_task_ids"]:
                raise ValueError("Scoring-rule subgroup differs from the 23 games specified before execution")
            groups.update(focus=focus, clean=[t for t in focus if t["goal"].startswith(FOCUS_PREFIXES[0])],
                          cool=[t for t in focus if t["goal"].startswith(FOCUS_PREFIXES[1])],
                          other=[t for t in tasks if not t["goal"].startswith(FOCUS_PREFIXES)])
        extra["scoring_rule_comparison"] = {
            "rules": rules["scoring_rules"],
            **({"focus_task_ids": rules["focus_task_ids"]} if "focus_task_ids" in rules else {}),
            "groups": {name: {"size": len(rows), "with_rules": _paired_effect(rows, "rules-mpo", "rules-only"),
                              "original": _paired_effect(rows, "mpo-initial", "current-control")} for name, rows in groups.items()},
        }
    if family_dir is not None:
        from family_rules_report import compare_three
        extra["family_rule_comparison"] = compare_three(tasks)
    return {"schema_version": 1, "benchmark": benchmark, "split": "test", "task_count": len(tasks),
            "terminal_coverage": sum(outcome["results"]["terminal"] for outcome in conditions.values()),
            "fixture": fixture, "condition_order": list(arm_sources), "conditions": conditions, **extra,
            **({"review_kind": "planner-model"} if planner_review else {}),
            "pairwise": [_paired_effect(tasks, left, right) for left, right in pairs],
            "tasks": tasks}, assets


def baseline_rows(tasks):
    """One scored outcome and its all-attempt cost per canonical game and condition."""
    for task in tasks:
        for arm, trial in task["conditions"].items():
            scored = {"keep-followup": "keep_followup", "keep-suffix": "keep_review"}.get(trial.get("scored_attempt"))
            cost = trial["cost"]
            planner, executor = cost["planner"], cost["executor"]
            reported = sum(role.get("total_tokens", 0) for role in (planner, executor))
            unreported = sum(role["calls"] - role["calls_with_token_usage"] for role in (planner, executor))
            location = {key: task[key] for key in ("gamefile", "subtask_name", "variation_idx") if key in task}
            if "initial_match_to_control" in task:
                location["initial_match_to_control"] = task["initial_match_to_control"][arm]
                if arm in RULE_CONDITIONS:
                    location["operation_hint_initial_match"] = task["operation_hint_initial_match"]
                if "missing_cause" in trial:
                    location["missing_cause"] = trial["missing_cause"]
            yield {"id": task["id"], **location, "condition": arm, **trial["outcome"],
                   "trace": (trial[scored] if scored else trial)["trace"],
                   "environment_steps": cost["environment_steps"], "planner_calls": planner["calls"],
                   "executor_calls": executor["calls"], "reported_tokens": reported, "calls_without_usage": unreported}


def export_review(channels_dir, executor_dir, output_dir, *, historical_fixture=False, planner_dir=None, qwen_dir=None,
                  keep_dir=None, followup_dir=None, mpo_dir=None, rules_dir=None, family_dir=None):
    report, assets = build_review(channels_dir, executor_dir, historical_fixture=historical_fixture,
                                  planner_dir=planner_dir, qwen_dir=qwen_dir, keep_dir=keep_dir,
                                  followup_dir=followup_dir, mpo_dir=mpo_dir, rules_dir=rules_dir, family_dir=family_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Validate source runs and stage the original trace bytes before publishing the index.
    with TemporaryDirectory(dir=output_dir) as temporary:
        staging = Path(temporary)
        for source, relative in assets:
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        write_json(staging / "data/index.json", report)
        if mpo_dir is not None:
            write_jsonl(staging / "baseline_results.jsonl", baseline_rows(report["tasks"]))
        for _, relative in assets:
            target = output_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            (staging / relative).replace(target)
        if mpo_dir is not None:
            (staging / "baseline_results.jsonl").replace(output_dir / "baseline_results.jsonl")
        (staging / "data/index.json").replace(output_dir / "data/index.json")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channels-run", type=Path)
    parser.add_argument("--executor-run", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--historical-fixture", action="store_true", help="Use v0.4 Executor traces for a labeled preview")
    parser.add_argument("--planner-run", type=Path, help="DeepSeek Planner and its concurrent Executor-only run")
    parser.add_argument("--qwen-run", type=Path, help="Single-condition Qwen text replan run")
    parser.add_argument("--mpo-run", type=Path, help="Add the fixed MPO workflow condition to the Planner-model review")
    parser.add_argument("--rules-run", type=Path, help="Add the two matched conditions with benchmark-specific guidance")
    parser.add_argument("--family-run", type=Path, help="Add the frozen ScienceWorld task-type rules condition")
    parser.add_argument("--keep-review", type=Path, help="Supplementary same-prefix DeepSeek KEEP continuations")
    parser.add_argument("--keep-followup", type=Path, help="DeepSeek continuations from the second KEEP format failure")
    args = parser.parse_args(argv)
    if args.rules_run and not args.mpo_run:
        parser.error("--rules-run requires --mpo-run")
    if args.keep_followup and not args.keep_review:
        parser.error("--keep-followup requires --keep-review")
    if args.planner_run or args.qwen_run:
        if not (args.planner_run and args.qwen_run) or args.channels_run or args.executor_run or args.historical_fixture:
            parser.error("Use --planner-run and --qwen-run together for a Planner-model review")
    elif args.keep_review:
        parser.error("--keep-review requires --planner-run and --qwen-run")
    elif not (args.channels_run and args.executor_run):
        parser.error("Use --channels-run and --executor-run together for a channel review")
    report = export_review(args.channels_run, args.executor_run, args.output_dir,
                           historical_fixture=args.historical_fixture, planner_dir=args.planner_run,
                           qwen_dir=args.qwen_run, keep_dir=args.keep_review, followup_dir=args.keep_followup,
                           mpo_dir=args.mpo_run, rules_dir=args.rules_run, family_dir=args.family_run)
    print(f"Published {report['terminal_coverage']} terminal trajectories to {args.output_dir / 'data/index.json'}")


if __name__ == "__main__":
    main()
