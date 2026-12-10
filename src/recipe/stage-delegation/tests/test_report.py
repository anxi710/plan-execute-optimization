import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("paired_report", Path(__file__).resolve().parents[1] / "report.py")
reporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reporter)

from toolkit.utils.files import write_json


def trace(condition, task_id, success):
    reason = "protocol_error" if success is None else "task_finish"
    return {
        "condition": condition, "task_id": task_id, "gamefile": f"game-{task_id}",
        "outcome": {"reason": reason, "success": success},
        "events": [{"type": "initial_observation", "observation": "Same initial scene."},
                   {"type": "model_call", "role": "executor", "response": {"usage": {"total_tokens": 100}}},
                   {"type": "stop", "reason": reason}],
    }


class ReportTest(unittest.TestCase):
    def test_paired_effect_retains_missing_outcomes_and_retry_cost(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            planner, control = "stage-delegation", "executor-only"
            write_json(run / "manifest.json", {"conditions": [planner, control], "status": "complete",
                                               "task_ids": ["0", "1"]})
            for condition, task, success in ((planner, "0", True), (control, "0", False),
                                             (planner, "1", None), (control, "1", True)):
                write_json(run / "trials" / condition / f"{task}.json", trace(condition, task, success))
            write_json(run / "attempts" / planner / "0" / "1-retry.json", trace(planner, "0", None))

            report = reporter.compare(run)

        self.assertEqual(report["terminal_coverage"], 4)
        self.assertEqual(report["paired"]["scored_pairs"], 1)
        self.assertEqual(report["paired"]["success_rate_delta"], 1)
        self.assertEqual(report["paired"]["full_split_missing_outcome_bounds"], [0, 0.5])
        self.assertEqual(report["conditions"][planner]["results"]["unscored"], 1)
        self.assertEqual(report["conditions"][planner]["cost"]["executor"]["total_tokens"], 300)
        self.assertEqual(report["conditions"][planner]["cost"]["archived_attempts"], 1)

    def test_channel_comparison_tracks_request_timing_and_error_phase(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            action, tool = reporter.REPLAN_CONDITIONS
            write_json(run / "manifest.json", {"conditions": [action, tool], "status": "complete",
                                               "task_ids": ["0", "1"]})
            action_trial = trace(action, "0", None)
            action_trial["events"][1:-1] = [
                {"type": "model_call", "role": "executor", "event_id": 2},
                {"type": "tool_event", "event_id": 3, "model_event_id": 2, "action": None, "dispatched": False},
                {"type": "model_call", "role": "executor", "event_id": 4},
                {"type": "executor_report", "event_id": 5, "report_kind": "request_help", "model_event_id": 4,
                 "summary": "Executor requested a new plan.", "summary_provided": False},
                {"type": "model_call", "role": "planner", "event_id": 6, "response": {"finish_reason": "length"}},
                {"type": "decision_error", "event_id": 7, "error": "truncated_response"},
            ]
            tool_trial = trace(tool, "0", None)
            tool_trial["events"][1:-1] = [
                {"type": "model_call", "role": "executor", "event_id": 2},
                {"type": "tool_event", "event_id": 3, "action": "go to fridge", "dispatched": True},
                {"type": "model_call", "role": "executor", "event_id": 4},
                {"type": "executor_report", "event_id": 5, "report_kind": "request_help", "model_event_id": 4,
                 "summary": "Test2.", "summary_provided": True},
                {"type": "model_call", "role": "planner", "event_id": 6,
                 "response": {"text": "The plan is fine.\nKEEP", "finish_reason": "stop"}},
                {"type": "decision_error", "event_id": 7, "error": "missing_plan"},
            ]
            for condition, first in ((action, action_trial), (tool, tool_trial)):
                write_json(run / "trials" / condition / "0.json", first)
                second = trace(condition, "1", condition == action)
                second["events"][1]["event_id"] = 2
                second["events"][-1:-1] = [
                    {"type": "executor_report", "event_id": 3, "report_kind": "request_help", "model_event_id": 2,
                     "summary": "Executor requested a new plan." if condition == action else "placeholder",
                     "summary_provided": condition == tool},
                    {"type": "model_call", "role": "planner", "event_id": 4},
                    {"type": "planner_decision", "event_id": 5, "report_event_id": 3, "plan_action": "keep"},
                ]
                write_json(run / "trials" / condition / "1.json", second)
            write_json(run / "attempts" / action / "0" / "1-retry.json", action_trial)

            report = reporter.compare(run)

        action_counts = report["conditions"][action]["replanning"]
        tool_counts = report["conditions"][tool]["replanning"]
        self.assertEqual(action_counts["requests"], 2)
        self.assertEqual(action_counts["trials_with_pre_action_request"], 2)
        self.assertEqual(action_counts["trials_with_first_call_request"], 1)
        self.assertEqual(action_counts["first_call_requests_without_summary"], 1)
        self.assertEqual(action_counts["requests_without_summary"], 2)
        self.assertEqual(action_counts["invalid_action_replies"], 1)
        self.assertEqual(action_counts["protocol_errors"]["replanner"]["truncated_response"], 1)
        self.assertEqual(tool_counts["requests_before_first_action"], 1)
        self.assertEqual(tool_counts["trials_with_first_call_request"], 1)
        self.assertEqual(tool_counts["first_call_literal_placeholder_requests"], 1)
        self.assertEqual(tool_counts["literal_placeholder_requests"], 2)
        self.assertEqual(tool_counts["missing_replan_with_keep_marker"], 1)
        self.assertEqual(report["replanning_events"][tool]["requests"][0]["model_event_id"], 4)
        self.assertFalse(report["replanning_events"][action]["requests"][0]["on_first_executor_call"])
        self.assertTrue(report["replanning_events"][action]["requests"][1]["on_first_executor_call"])
        self.assertEqual(report["paired"]["wins"], {action: 1, tool: 0})
        self.assertEqual(report["paired"]["scored_pair_cost"][action]["executor"]["total_tokens"], 100)
