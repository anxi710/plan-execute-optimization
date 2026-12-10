import importlib.util
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "channel_review_export", Path(__file__).resolve().parents[1] / "export_channel_review.py",
)
exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)

from toolkit.utils.files import read_json, read_jsonl, write_json


def trial(arm, task, success):
    mode = exporter.ARM_MODES[arm]
    reason = "protocol_error" if success is None else "task_finish" if success else "environment_limit"
    actions = "look\nreplan" if mode == "action" else "look"
    response = {"model": exporter.MODELS["executor"], "usage": {"total_tokens": 100}}
    call = {"type": "model_call", "event_id": 2, "role": "executor", "response": response,
            "messages": [{"role": "user", "content": f"<available_actions>\n{actions}\n</available_actions>"}]}
    events = [{"type": "initial_observation", "event_id": 1, "observation": "Same room."}, call]
    if mode == "tool":
        call["request_options"] = {"tools": [{"function": {"name": "request_help"}}]}
        events.append({"type": "executor_report", "event_id": 3, "summary": "test2", "summary_provided": True,
                       "report_kind": "request_help", "model_event_id": 2})
    events.append({"type": "stop", "event_id": 4, "real_environment_steps": 0, "reason": reason})
    return {"condition": arm, "mode": "stage-delegation" if mode else "executor-only", "replan_mode": mode,
            "protocol_version": exporter.PROTOCOL, "task_id": task["task_id"], "gamefile": task["gamefile"],
            "goal": "Pick up the object.", "events": events,
            "budgets": {"executor_limit": 30, "executor_call_limit": 60, "planner_limit": None},
            "outcome": {"success": success, "reward": None if success is None else int(success), "reason": reason}}


def build_run(root, results, tasks, second_run):
    models = {role: {"model": name} for role, name in exporter.MODELS.items() if not second_run or role == "executor"}
    manifest = {"status": "complete", "benchmark": "alfworld", "split": "test", "protocol_version": exporter.PROTOCOL,
                "task_ids": [task["task_id"] for task in tasks], "conditions": list(results),
                "replan_modes": {arm: exporter.ARM_MODES[arm] for arm in results}, "models": models,
                "environment": {}, "context_window": {}, "transport": {}, "runtime": {},
                "started_at": f"2026-01-01T0{3 if second_run else 1}:00:00+00:00",
                "finished_at": f"2026-01-01T0{4 if second_run else 2}:00:00+00:00",
                "budgets": {"executor_limit": 30, "executor_call_limit": 60, "planner_limit": None},
                "progress": {arm: {"finished": len(scores), "scored": sum(score is not None for score in scores)}
                             for arm, scores in results.items()}}
    write_json(root / "manifest.json", manifest)
    write_json(root / "tasks.json", tasks)
    write_json(root / "environment-config.json", {"seed": 417})
    for arm, scores in results.items():
        for task, success in zip(tasks, scores):
            write_json(root / "trials" / arm / f"{task['task_id']}.json", trial(arm, task, success))


class ChannelReviewExportTest(unittest.TestCase):
    def test_family_rules_decompose_gain_on_the_same_variations(self):
        from family_rules_report import ARMS, compare_three

        native_scores = [(0, 100, 100), (0, 0, 100), (100, 0, 0), (100, 100, None),
                         (100, None, 0), (100, 100, 100), (0, 100, 0)]
        rows = []
        for i, scores in enumerate(native_scores):
            conditions = {arm: {"outcome": {"success": value == 100 if value is not None else None,
                                            "reward": value / 100 if value is not None else None}}
                          for arm, value in zip(ARMS, scores)}
            rows.append({"id": str(i), "conditions": conditions,
                         "family_initial_match": i % 2 == 0, "family_seen_wording": i < 4})
        analysis = compare_three(rows)
        self.assertEqual(analysis["common"]["n"], 5)
        self.assertEqual([e["net"] for e in analysis["common"]["differences"]], [1, 1, 0])
        self.assertEqual([e["n"] for e in analysis["pairwise"]], [6, 6, 5])
        self.assertEqual(analysis["pairwise"][0]["missing_net_bounds"], [-1, 0])
        self.assertEqual(analysis["original_discordances"]["baseline"], {"win": 0, "loss": 1, "missing": 1})
        self.assertEqual(analysis["seen_wording"]["n"] + analysis["unseen_wording"]["n"], 5)

    def test_scienceworld_validates_mpo_using_that_attempts_native_observation(self):
        goal, scene, plan = "Find the cups.", "Blue cup, red cup.", "Step 1: Look."
        user = {"role": "user", "content": f"<task>\n{goal}\n</task>\n<observation>\n{scene}\n</observation>\n"
                f"<plan>\n{plan}\n</plan>\n<available_actions>\nlook\n</available_actions>"}
        trace = {"task_id": "0_27", "goal": goal, "mode": "executor-only", "replan_mode": None, "events": [
            {"type": "initial_observation", "observation": f"{goal}\n\nObservation: {scene}"},
            {"type": "model_call", "role": "executor", "messages": [{"role": "system", "content": "Act."}, user]},
        ]}
        self.assertEqual(exporter._science_opening(trace, plan), ("look", user))
        with self.assertRaisesRegex(ValueError, "first message"):
            exporter._science_opening(trace, "A different plan")
        original = user["content"]
        hints = exporter.SCIWORLD_OPERATION_HINTS
        for workflow in (None, plan):
            guidance = f"<scoring_rules>\n{hints}\n</scoring_rules>\n"
            if workflow:
                guidance += f"<plan>\n{workflow}\n</plan>\n"
            user["content"] = original.replace(f"<plan>\n{plan}\n</plan>\n", guidance)
            self.assertEqual(exporter._science_opening(trace, workflow, hints), ("look", user))
            with self.assertRaisesRegex(ValueError, "first message"):
                exporter._science_opening(trace, plan if workflow is None else None, hints)
            with self.assertRaisesRegex(ValueError, "first message"):
                exporter._science_opening(trace, workflow, exporter.SCORING_RULES)
        user["content"] = original
        trace["events"][0]["observation"] = f"{goal}\n\nObservation: Red cup, blue cup."
        with self.assertRaisesRegex(ValueError, "first message"):
            exporter._science_opening(trace, plan)

    def test_scienceworld_keeps_partial_and_negative_native_scores(self):
        for reward, success in ((0.52, False), (-1, False), (1, True), (None, None)):
            outcome = {"reason": "stop", "reward": reward, "success": success}
            trace = {"outcome": outcome, "events": [{"type": "stop", "reason": "stop"}]}
            self.assertEqual(exporter._terminal_outcome(trace, "test", "sciworld"), outcome)
        trace["outcome"] = {"reason": "stop", "reward": 0.52, "success": True}
        with self.assertRaisesRegex(ValueError, "native reward"):
            exporter._terminal_outcome(trace, "test", "sciworld")

    def test_mpo_fourth_arm_pairs_existing_scores_and_audits_each_request(self):
        task = {"task_id": "0", "gamefile": "json_2.1.1/valid_unseen/task-0/game.tw-pddl",
                "task": "Same room.\nYour task is to: Pick up the object."}
        with TemporaryDirectory() as temp, patch.object(exporter, "TEST_IDS", {"0"}):
            planner, qwen, mpo, site = (Path(temp) / name for name in ("planner", "qwen", "mpo", "site"))
            build_run(planner, {"stage-delegation": [True], "executor-only": [False]}, [task], second_run=False)
            manifest = read_json(planner / "manifest.json")
            manifest["models"]["planner"] = manifest["models"]["executor"]
            write_json(planner / "manifest.json", manifest)
            build_run(qwen, {"replan-action": [None]}, [task], second_run=False)
            build_run(mpo, {"mpo-initial": [True]}, [task], second_run=True)
            workflow = "<workflow>\nStep 1: Find the object.\n"
            write_json(mpo / "mpo-plans.json", {"0": {"workflow": workflow}})
            control_path = planner / "trials/executor-only/0.json"
            control = read_json(control_path)
            control["events"][1]["messages"].insert(0, {"role": "system", "content": "Use one action."})
            write_json(control_path, control)
            trace_path = mpo / "trials/mpo-initial/0.json"
            trace = read_json(trace_path)
            trace["events"][1]["messages"] = exporter._guided_initial_messages(control, workflow)
            write_json(trace_path, trace)
            kwargs = {"planner_dir": planner, "qwen_dir": qwen, "mpo_dir": mpo}
            report = exporter.export_review(None, None, site, **kwargs)
            self.assertEqual(report["terminal_coverage"], 4)
            self.assertEqual(report["pairwise"][0]["wins"], {"mpo-initial": 1, "current-control": 0})
            results = read_jsonl(site / "baseline_results.jsonl")
            self.assertEqual(len(results), 4)
            self.assertEqual([(row["condition"], row["success"]) for row in results if row["success"] is None],
                             [("qwen-text", None)])
            self.assertTrue(all((site / row["trace"]).is_file() for row in results))
            call = trace["events"][1]
            trace["events"].insert(2, {**call, "event_id": 3,
                                       "messages": [*call["messages"], {"role": "user", "content": f"<plan>{workflow}</plan>"}]})
            write_json(trace_path, trace)
            with self.assertRaisesRegex(ValueError, "unexpected plan"):
                exporter.build_review(None, None, **kwargs)

    def test_scoring_rules_are_shared_and_only_the_mpo_arm_gets_the_plan(self):
        task = {"task_id": "2", "gamefile": "json_2.1.1/valid_unseen/test/game.tw-pddl"}
        control = trial("executor-only", task, True)
        user = control["events"][1]["messages"][0]
        system = {"role": "system", "content": "Use one action."}
        control["events"][1]["messages"].insert(0, system)
        manifest = {"models": {"executor": {"model": exporter.MODELS["executor"]}},
                    "protocol_version": exporter.PROTOCOL, "benchmark": "alfworld"}
        for arm in exporter.RULE_CONDITIONS:
            workflow = "Wash it." if arm == "rules-mpo" else None
            prompt = f"<scoring_rules>\n{exporter.SCORING_RULES}\n</scoring_rules>\n"
            if workflow:
                prompt += "<plan>\nWash it.\n</plan>\n"
            messages = [system, {"role": "user", "content": prompt + user["content"]}]
            expected = exporter._guided_initial_messages(control, workflow, exporter.SCORING_RULES)
            self.assertEqual(expected, messages)
            trace = trial(arm, task, True)
            trace["events"][1]["messages"] = messages
            exporter._check_trace(trace, arm, manifest, task, trace["goal"], expected_initial=expected)
            trace["events"].insert(2, {**trace["events"][1], "event_id": 3,
                                       "messages": [*messages, {"role": "user", "content": prompt}]})
            with self.assertRaisesRegex(ValueError, "unexpected plan, scoring rules or tool"):
                exporter._check_trace(trace, arm, manifest, task, trace["goal"], expected_initial=expected)

    def test_api_continuation_requires_the_same_unanswered_request_and_prefix(self):
        prefix = {"event_id": 1, "type": "initial_observation", "observation": "same room"}
        failed = {"event_id": 2, "type": "model_call", "role": "executor", "messages": [{"role": "user", "content": "look"}],
                  "status": "error", "error": "RateLimitError", "response": None, "context_window": {"kept_record_ids": [0]}}
        source = {"attempt": 2, "events": [prefix, failed],
                  "outcome": {"reason": "runtime_error", "success": None, "reward": None}}
        completed = {**failed, "status": "ok", "response": {"text": "Action: look"}, "error": None,
                     "context_window": {**failed["context_window"], "reported_input_tokens": 100, "reported_output_tokens": 4}}
        result = {"attempt": 3, "events": [prefix, completed], "api_resume": {"event_id": 2}}
        recovery = {"previous_attempt": 2, "next_attempt": 3, "event_id": 2, "method": "resume_unanswered_request",
                    "error": "RateLimitError", "role": "executor"}
        detail = exporter._recovery_detail(recovery, result, source, "interrupted.json")
        self.assertEqual(detail["event_id"], 2)
        for events in ([{**prefix, "observation": "other room"}, completed], [prefix, {**completed, "messages": []}]):
            with self.assertRaisesRegex(ValueError, "executed prefix changed"):
                exporter._recovery_detail(recovery, {**result, "events": events}, source, "interrupted.json")

    def test_delivered_revision_requires_exact_feedback_in_the_first_executor_request(self):
        instruction = "1. Go to the safe."
        revision = {"type": "planner_decision", "event_id": 6, "instruction": instruction,
                    "plan_update": {"kind": "revision"}}
        plan = f"<plan>\n{instruction}\n</plan>"
        wrapped = {"role": "user", "content": f"{plan}\n<available_actions>\nlook\n</available_actions>"}
        native = {"role": "tool", "content": instruction, "tool_call_id": "help-1"}
        later = {"role": "user", "content": "<observation>\nThe safe is open.\n</observation>"}
        call = {"type": "model_call", "event_id": 7, "role": "executor",
                "response": {"text": "Action: go to safe 1"}, "messages": [wrapped]}
        expected = [{"decision_event_id": 6, "executor_event_id": 7}]
        for feedback in (wrapped, native):
            with self.subTest(feedback=feedback["role"]):
                trace = {"events": [revision, {**call, "messages": [feedback]}]}
                self.assertEqual(exporter._delivered_revisions(trace), expected)

        cases = {
            "initial": [{**revision, "plan_update": {"kind": "initial"}}, call],
            "keep": [{**revision, "plan_action": "keep"}, call],
            "no Executor request": [revision, {"type": "stop", "event_id": 7}],
            "failed Executor request": [revision, {**call, "response": None}],
            "older prompt history": [revision, {**call, "messages": [wrapped, later]}, {**call, "event_id": 8}],
            "another plan decision": [revision, {**revision, "event_id": 7, "plan_update": None},
                                      {**call, "event_id": 8}],
        }
        for case, events in cases.items():
            with self.subTest(case=case):
                self.assertEqual(exporter._delivered_revisions({"events": events}), [])

    def test_preserves_raw_traces_and_costs_and_keeps_unknown_outcomes(self):
        tasks = [{"task_id": task_id, "gamefile": f"json_2.1.1/valid_unseen/task-{task_id}/game.tw-pddl",
                  "task": "Same room.\nYour task is to: Pick up the object."} for task_id in ("0", "1")]
        with TemporaryDirectory() as temporary, patch.object(exporter, "TEST_IDS", {"0", "1"}):
            channels, executor, site = (Path(temporary) / name for name in ("channels", "executor", "site"))
            build_run(channels, {"replan-action": [True, False], "replan-tool": [False, True]}, tasks, second_run=False)
            build_run(executor, {"executor-only": [True, None]}, tasks, second_run=True)
            archive = channels / "attempts/replan-action/0/1-retry.json"
            write_json(archive, trial("replan-action", tasks[0], None))
            report = exporter.export_review(channels, executor, site)
            self.assertEqual(read_json(site / "data/index.json"), report)
            self.assertEqual(report["terminal_coverage"], 6)
            self.assertEqual(len(report["pairwise"]), 3)
            self.assertEqual(report["pairwise"][0]["first_call_requests"]["replan-tool"], 2)
            self.assertEqual(report["pairwise"][1]["full_split_missing_outcome_bounds"], [-0.5, 0])
            self.assertEqual(report["conditions"]["executor-only"]["results"]["unscored"], 1)
            self.assertEqual(report["conditions"]["replan-action"]["cost"]["executor"]["total_tokens"], 300)
            action = report["tasks"][0]["conditions"]["replan-action"]
            self.assertEqual((site / action["trace"]).read_bytes(), (channels / "trials/replan-action/0.json").read_bytes())
            self.assertEqual((site / action["attempts"][0]["path"]).read_bytes(), archive.read_bytes())

            path = executor / "trials/executor-only/0.json"
            bad_trace = read_json(path)
            bad_trace["events"][1]["role"] = "planner"
            write_json(path, bad_trace)
            with self.assertRaisesRegex(ValueError, "Unexpected model call"):
                exporter.export_review(channels, executor, site)
            self.assertEqual(read_json(site / "data/index.json"), report)

    def test_planner_model_review_keeps_source_conditions_and_links_exact_recovery(self):
        tasks = [{"task_id": task_id, "gamefile": f"json_2.1.1/valid_unseen/task-{task_id}/game.tw-pddl",
                  "task": "Same room.\nYour task is to: Pick up the object."} for task_id in ("0", "1")]
        with TemporaryDirectory() as temporary, patch.object(exporter, "TEST_IDS", {"0", "1"}):
            qwen, planner, site = (Path(temporary) / name for name in ("qwen-fixture", "planner", "site"))
            build_run(qwen, {"replan-action": [False, True]}, tasks, second_run=True)
            qwen_manifest = read_json(qwen / "manifest.json")
            qwen_manifest["models"]["planner"] = {"model": exporter.MODELS["planner"]}
            qwen_manifest["fixture"] = True
            write_json(qwen / "manifest.json", qwen_manifest)
            build_run(planner, {"stage-delegation": [None, True], "executor-only": [False, True]}, tasks,
                      second_run=False)
            manifest_path = planner / "manifest.json"
            manifest = read_json(manifest_path)
            manifest["models"]["planner"]["model"] = exporter.MODELS["executor"]
            write_json(manifest_path, manifest)

            guided_path = planner / "trials/stage-delegation/0.json"
            guided = read_json(guided_path)
            guided["attempt"] = 3
            guided["outcome"]["reason"] = guided["events"][-1]["reason"] = "runtime_error"
            failed_call = guided["events"][1]
            failed_call.update(role="planner", status="error", error="APITimeoutError", response=None)
            write_json(guided_path, guided)
            archive = planner / "attempts/stage-delegation/0/2-api-missing.json"
            guided["attempt"] = 2
            failed_call["error"] = "APIConnectionError"
            write_json(archive, guided)
            write_json(planner / "api-retry.json", {"trials": [
                {"condition": "stage-delegation", "task_id": "0", "previous_attempt": 2, "next_attempt": 3,
                 "error": "APIConnectionError", "role": "planner", "event_id": 2,
                 "archived": "attempts/stage-delegation/0/2-api-missing.json"},
            ]})

            report = exporter.export_review(None, None, site, planner_dir=planner, qwen_dir=qwen)
            self.assertEqual(report["schema_version"], 1)
            self.assertEqual(report["review_kind"], "planner-model")
            self.assertTrue(report["fixture"])
            self.assertEqual(report["condition_order"], ["deepseek-text", "qwen-text", "current-control"])
            self.assertEqual(report["terminal_coverage"], 6)
            self.assertEqual([(pair["left"], pair["right"]) for pair in report["pairwise"]],
                             [("deepseek-text", "current-control"), ("qwen-text", "current-control"),
                              ("deepseek-text", "qwen-text")])
            conditions = report["tasks"][0]["conditions"]
            self.assertEqual([conditions[arm]["source_condition"] for arm in report["condition_order"]],
                             ["stage-delegation", "replan-action", "executor-only"])
            self.assertEqual(conditions["deepseek-text"]["recovery"], {
                "previous_attempt": 2, "next_attempt": 3, "error": "APIConnectionError", "role": "planner",
                "archived": "data/attempts/deepseek-text/0/2-api-missing.json", "final_error": "APITimeoutError",
            })
            self.assertEqual((site / conditions["deepseek-text"]["recovery"]["archived"]).read_bytes(),
                             archive.read_bytes())
            self.assertEqual((site / conditions["current-control"]["trace"]).read_bytes(),
                             (planner / "trials/executor-only/0.json").read_bytes())
            self.assertEqual((site / conditions["qwen-text"]["trace"]).read_bytes(),
                             (qwen / "trials/replan-action/0.json").read_bytes())

            failed_call["error"] = "APITimeoutError"
            write_json(archive, guided)
            with self.assertRaisesRegex(ValueError, "Recovery"):
                exporter.export_review(None, None, site, planner_dir=planner, qwen_dir=qwen)
            self.assertEqual(read_json(site / "data/index.json"), report)

            failed_call["error"] = "APIConnectionError"
            write_json(archive, guided)
            failed_call["error"] = "APITimeoutError"
            guided["attempt"] = 3
            latest_archive = planner / "attempts/stage-delegation/0/3-api-unscored.json"
            write_json(latest_archive, guided)
            guided["attempt"] = 4
            write_json(guided_path, guided)
            write_json(planner / "api-reevaluation.json", {"trials": [
                {"condition": "stage-delegation", "task_id": "0", "previous_attempt": 3, "next_attempt": 4,
                 "error": "APITimeoutError", "role": "planner",
                 "archived": "attempts/stage-delegation/0/3-api-unscored.json"},
            ]})
            qwen_path = qwen / "trials/replan-action/0.json"
            qwen_trace = read_json(qwen_path)
            qwen_trace["attempt"] = 2
            write_json(qwen_path, qwen_trace)
            qwen_trace["attempt"] = 1
            qwen_trace["outcome"] = {"success": None, "reward": None, "reason": "runtime_error"}
            qwen_trace["events"][-1]["reason"] = "runtime_error"
            qwen_trace["events"][1].update(status="error", error="APIConnectionError", response=None)
            write_json(qwen / "attempts/replan-action/0/1-api-unscored.json", qwen_trace)
            write_json(qwen / "api-reevaluation.json", {"trials": [
                {"condition": "replan-action", "task_id": "0", "previous_attempt": 1, "next_attempt": 2,
                 "error": "APIConnectionError", "role": "executor",
                 "archived": "attempts/replan-action/0/1-api-unscored.json"},
            ]})

            updated = exporter.export_review(None, None, site, planner_dir=planner, qwen_dir=qwen)
            updated_conditions = updated["tasks"][0]["conditions"]
            self.assertEqual(updated_conditions["deepseek-text"]["recovery"]["archived"],
                             "data/attempts/deepseek-text/0/3-api-unscored.json")
            self.assertEqual(len(updated_conditions["deepseek-text"]["attempts"]), 2)
            self.assertEqual((site / conditions["deepseek-text"]["recovery"]["archived"]).read_bytes(),
                             archive.read_bytes())
            self.assertEqual(updated_conditions["qwen-text"]["recovery"], {
                "previous_attempt": 1, "next_attempt": 2, "error": "APIConnectionError", "role": "executor",
                "archived": "data/attempts/qwen-text/0/1-api-unscored.json",
            })
            self.assertIs(updated_conditions["qwen-text"]["outcome"]["success"], False)

    def test_keep_review_uses_verified_scores_and_only_counts_new_events(self):
        task = {"task_id": "14", "gamefile": "json_2.1.1/valid_unseen/task-14/game.tw-pddl",
                "task": "Same room.\nYour task is to: Pick up the object."}
        with (TemporaryDirectory() as temporary, patch.object(exporter, "TEST_IDS", {"14"}),
              patch.object(exporter, "KEEP_REVIEW_TASKS", ("14",)),
              patch.object(exporter, "KEEP_FOLLOWUP_FORKS", {"14": 9})):
            qwen, planner, keep, followup, site = (Path(temporary) / name for name in
                                                   ("qwen", "planner", "keep", "followup", "site"))
            build_run(qwen, {"replan-action": [True]}, [task], second_run=False)
            build_run(planner, {"stage-delegation": [None], "executor-only": [True]}, [task], second_run=False)
            manifest_path = planner / "manifest.json"
            manifest = read_json(manifest_path)
            manifest["models"]["planner"]["model"] = exporter.MODELS["executor"]
            write_json(manifest_path, manifest)

            primary_path = planner / "trials/stage-delegation/14.json"
            primary = read_json(primary_path)
            primary["events"][1]["response"]["text"] = "Action: replan"
            primary["events"][2:] = [
                {"type": "executor_report", "event_id": 3, "model_event_id": 2, "summary": "Blocked",
                 "report_kind": "request_help"},
                {"type": "model_call", "event_id": 4, "role": "planner", "status": "complete",
                 "messages": [{"role": "user", "content": "Keep the plan?"}],
                 "response": {"model": exporter.MODELS["executor"], "text": "<plan>KEEP</plan>\n</plan>",
                              "usage": {"total_tokens": 7}}},
                {"type": "decision_error", "event_id": 5, "error": "missing_plan"},
                {"type": "stop", "event_id": 6, "reason": "protocol_error", "real_environment_steps": 0},
            ]
            write_json(primary_path, primary)

            replay = read_json(primary_path)
            replay["fork_event_id"] = 4
            replay["events"][3]["response"] = {"text": "<plan>KEEP</plan>", "usage": None}
            replay["events"][1]["timestamp"] = "2026-12-10T00:00:00Z"
            replay["events"][4:] = [
                {"type": "planner_decision", "event_id": 5, "model_event_id": 4,
                 "report_event_id": 3, "plan_action": "keep"},
                {"type": "tool_event", "event_id": 6, "dispatched": True},
                {"type": "stop", "event_id": 7, "reason": "task_finish", "real_environment_steps": 1},
            ]
            replay["outcome"] = {"success": True, "reward": 1, "reason": "task_finish"}
            replay_path = keep / "trials/14.json"
            write_json(replay_path, replay)
            write_json(keep / "manifest.json", {
                "status": "complete", "source_run": planner.name, "task_ids": ["14"],
            })

            primary_report, _ = exporter.build_review(None, None, planner_dir=planner, qwen_dir=qwen)
            report = exporter.export_review(None, None, site, planner_dir=planner, qwen_dir=qwen, keep_dir=keep)
            condition = report["tasks"][0]["conditions"]["deepseek-text"]
            detail = condition["keep_review"]
            self.assertEqual(detail, {
                "trace": "data/keep-review/14.json", "fork_event_id": 4,
                "outcome": replay["outcome"], "environment_steps": 1,
            })
            self.assertEqual(condition["outcome"], replay["outcome"])
            self.assertEqual(condition["original_outcome"], primary["outcome"])
            self.assertEqual(condition["scored_attempt"], "keep-suffix")
            self.assertEqual(primary_report["conditions"]["deepseek-text"]["results"]["unscored"], 1)
            self.assertEqual(report["conditions"]["deepseek-text"]["results"], {
                "terminal": 1, "success": 1, "failure": 0, "unscored": 0,
            })
            self.assertEqual(report["pairwise"][0]["scored_pairs"], 1)
            self.assertEqual(report["pairwise"][0]["success_rate_delta"], 0)
            self.assertEqual(condition["cost"]["executor"]["total_tokens"], 100)
            self.assertEqual(condition["cost"]["planner"]["total_tokens"], 7)
            self.assertEqual((site / detail["trace"]).read_bytes(), replay_path.read_bytes())
            self.assertEqual((site / "data/traces/deepseek-text/14.json").read_bytes(), primary_path.read_bytes())

            replay["events"][-1:] = [
                {**replay["events"][1], "event_id": 7},
                {**replay["events"][2], "event_id": 8, "model_event_id": 7},
                {**primary["events"][3], "event_id": 9, "response": {
                    **primary["events"][3]["response"], "finish_reason": "stop",
                }},
                {**primary["events"][4], "event_id": 10},
                {**primary["events"][5], "event_id": 11, "real_environment_steps": 1},
            ]
            replay["outcome"] = primary["outcome"]
            write_json(replay_path, replay)
            unscored_report, _ = exporter.build_review(None, None, planner_dir=planner, qwen_dir=qwen, keep_dir=keep)
            unscored = unscored_report["tasks"][0]["conditions"]["deepseek-text"]
            self.assertEqual(unscored["outcome"], primary["outcome"])
            self.assertNotIn("scored_attempt", unscored)
            continued = read_json(replay_path)
            continued.update(fork_event_id=9, prefix_environment_steps=1,
                             intervention="accept_one_duplicate_keep_closing_tag", source="runs/keep/trials/14.json")
            continued["events"][9:] = [
                {**continued["events"][4], "event_id": 10, "model_event_id": 9, "report_event_id": 8},
                {**continued["events"][1], "event_id": 11},
                {"type": "tool_event", "event_id": 12, "dispatched": True},
                {"type": "stop", "event_id": 13, "reason": "executor_budget", "real_environment_steps": 2},
            ]
            continued["outcome"] = {"success": False, "reward": 0.0, "reason": "executor_budget"}
            followup_path = followup / "trials/14.json"
            write_json(followup_path, continued)
            write_json(followup / "manifest.json", {
                **{key: manifest[key] for key in ("protocol_version", "models", "budgets", "runtime")},
                "status": "complete", "source_run": keep.name, "configuration_run": planner.name,
                "task_ids": ["14"], "forks": {"14": 9}, "intervention": continued["intervention"],
                "outcomes": {"14": continued["outcome"]},
            })

            def export_followup():
                return exporter.export_review(None, None, site, planner_dir=planner, qwen_dir=qwen,
                                              keep_dir=keep, followup_dir=followup)

            updated = export_followup()
            condition = updated["tasks"][0]["conditions"]["deepseek-text"]
            self.assertEqual(updated["conditions"]["deepseek-text"]["results"], {
                "terminal": 1, "success": 0, "failure": 1, "unscored": 0,
            })
            self.assertEqual(updated["conditions"]["deepseek-text"]["stop_reasons"], {"executor_budget": 1})
            self.assertEqual(updated["pairwise"][0]["scored_pairs"], 1)
            self.assertEqual(updated["pairwise"][0]["success_rate_delta"], -1)
            self.assertEqual(condition["scored_attempt"], "keep-followup")
            self.assertEqual(condition["outcome"], continued["outcome"])
            self.assertEqual(condition["original_outcome"], primary["outcome"])
            self.assertEqual(condition["replanning"]["keep_decisions"], 2)
            self.assertEqual(condition["cost"]["executor"]["calls"], 3)
            self.assertEqual(condition["cost"]["executor"]["total_tokens"], 300)
            self.assertEqual(condition["cost"]["planner"]["calls"], 2)
            self.assertEqual(condition["cost"]["planner"]["total_tokens"], 14)
            self.assertEqual(condition["cost"]["environment_steps"], 2)
            self.assertIsNone(condition["keep_review"]["outcome"]["reward"])
            self.assertEqual(condition["keep_followup"], {
                "trace": "data/keep-followup/14.json", "fork_event_id": 9,
                "outcome": continued["outcome"], "prefix_environment_steps": 1, "environment_steps": 2,
            })
            self.assertEqual((site / condition["keep_followup"]["trace"]).read_bytes(), followup_path.read_bytes())

            original_text = continued["events"][8]["response"]["text"]
            continued["events"][8]["response"]["text"] = "<plan>KEEP</plan>"
            write_json(followup_path, continued)
            with self.assertRaisesRegex(ValueError, "KEEP follow-up.*raw reply"):
                export_followup()
            continued["events"][8]["response"]["text"] = original_text
            continued["events"][9]["model_event_id"] = 4
            write_json(followup_path, continued)
            with self.assertRaisesRegex(ValueError, "KEEP follow-up did not apply"):
                export_followup()
            self.assertEqual(read_json(site / "data/index.json"), updated)

            replay["events"][1]["response"]["text"] = "Action: look"
            write_json(replay_path, replay)
            with self.assertRaisesRegex(ValueError, "KEEP.*prefix"):
                exporter.export_review(None, None, site, planner_dir=planner, qwen_dir=qwen, keep_dir=keep)
