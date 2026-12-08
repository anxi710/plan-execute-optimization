import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from toolkit.prompts import extract_plan, load_executor_instruction, render_planner_prompt, render_replanner_prompt


PLAN_FORMAT = "<think>\nreasoning process here.\n</think>\n<plan>\nplan here.\n</plan>"


class PlannerPromptTest(unittest.TestCase):
    def test_unknown_benchmark_is_rejected(self):
        with self.assertRaises(KeyError):
            load_executor_instruction("unknown-benchmark")
        with self.assertRaises(KeyError):
            render_planner_prompt("unknown-benchmark", "A task")
        with self.assertRaises(KeyError):
            render_replanner_prompt("unknown-benchmark")

    def test_explicit_executor_instruction_file_overrides_the_default(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "executor.txt"
            path.write_text("Custom {obj} instruction.\n", encoding="utf-8")
            self.assertEqual(load_executor_instruction("alfworld", path), "Custom {obj} instruction.\n")

    def test_planners_request_abstract_subgoals_without_command_catalogs(self):
        task = "Find the object and complete the goal."
        for benchmark in ("alfworld", "sciworld", "webshop"):
            with self.subTest(benchmark=benchmark):
                prompt = render_planner_prompt(benchmark, task)
                self.assertIn(f"{task}\n</task>", prompt)
                self.assertIn("high-level global plan", prompt)
                self.assertIn("abstract subgoals", prompt)
                self.assertIn("Executor", prompt)
                self.assertTrue(prompt.endswith(PLAN_FORMAT))
                for command in ("go to {recep}", "take {obj}", "toggle {obj}", "open OBJ", "teleport to LOC",
                                "search[keywords]", "click[label]", "Action:"):
                    self.assertNotIn(command, prompt)
                self.assertNotIn("The available actions are:", prompt)
                system = render_planner_prompt(benchmark)
                self.assertNotIn("<task>", system)
                self.assertNotIn(task, system)
                self.assertTrue(system.endswith(PLAN_FORMAT))
                self.assertNotIn("KEEP", system)

    def test_replanners_request_remaining_work_from_executor_feedback(self):
        task = "Find the object and complete the goal."
        for benchmark in ("alfworld", "sciworld", "webshop"):
            with self.subTest(benchmark=benchmark):
                initial = render_planner_prompt(benchmark, task)
                replan = render_replanner_prompt(benchmark)
                self.assertNotEqual(initial, replan)
                self.assertNotIn("<task>", replan)
                self.assertNotIn(task, replan)
                self.assertIn("remaining", replan)
                self.assertIn("Executor", replan)
                self.assertIn("Write KEEP alone inside the plan block", replan)
                self.assertIn("local exploration can resolve the issue", replan)
                self.assertIn("Leave concrete commands and local search choices to the Executor.", replan)
                self.assertTrue(replan.endswith(PLAN_FORMAT))

    def test_executors_use_current_environment_actions(self):
        for benchmark in ("alfworld", "sciworld", "webshop"):
            with self.subTest(benchmark=benchmark):
                prompt = load_executor_instruction(benchmark)
                self.assertIn("current Available actions supplied by the environment", prompt)
                self.assertIn("Action: <command>", prompt)
                self.assertIn("Thought is reasoning text, not an environment command", prompt)
                for command in ("go to {recep}", "toggle {obj}", "open OBJ", "teleport to LOC",
                                "search[keywords]", "click[label]"):
                    self.assertNotIn(command, prompt)

    def test_benchmark_executors_use_help_only_when_available(self):
        for benchmark in ("alfworld", "sciworld", "webshop"):
            with self.subTest(benchmark=benchmark):
                prompt = load_executor_instruction(benchmark)
                self.assertIn("unless you call the available request_help tool", prompt)
                self.assertIn("local checks cannot resolve a blocker", prompt)
                self.assertIn("excerpts from the observations", prompt)
                self.assertNotIn("evidence_refs", prompt)

    def test_plan_tag_and_untagged_text_are_parsed(self):
        self.assertEqual(extract_plan("<PLAN>\nStep 1: Find the object.\n</PLAN>"),
                         "Step 1: Find the object.")
        self.assertEqual(extract_plan("  Step 1: Find the object.  "), "Step 1: Find the object.")
