import importlib.util
import os
import unittest
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from openai import APIConnectionError

spec = importlib.util.spec_from_file_location("paired_alfworld", Path(__file__).resolve().parents[1] / "run.py")
recipe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recipe)

from toolkit.envs.base import ActionResult, BaseEnv
from toolkit.utils.files import read_json, write_json, write_jsonl
from recover_sciworld import backoff_model, inspect
from sciworld_provider import KEY_NAMES, bind_keys


class SingleStepEnv(BaseEnv):
    def __init__(self, observation, *, max_steps=2):
        super().__init__(observation=observation, instruction="Use one action.", max_steps=max_steps)

    def get_available_actions(self):
        return ["place object"]

    def execute_action(self, action):
        if action != "place object":
            raise ValueError(action)
        return ActionResult("Object placed.", 1.0, True, done=True, success=True)


class MpoAlignmentTest(unittest.TestCase):
    def test_sciworld_pairs_by_variation_even_when_two_tasks_share_a_description(self):
        rows = [{"id": key, "task": "Find the plant."} for key in ("14_1", "14_2")]
        source = [{**row, "workflow": f"Plan for {row['id']}."} for row in reversed(rows)]
        with TemporaryDirectory() as temp:
            data = Path(temp)
            path = data / "metaplan/metaplan_test_mpo.jsonl"
            write_jsonl(path, source)
            plans = recipe.sciworld_mpo_plans(data, rows)
            self.assertEqual(plans["14_1"]["workflow"], "Plan for 14_1.")
            write_jsonl(path, [{**source[0], "task": "Find the animal."}, source[1]])
            with self.assertRaisesRegex(ValueError, "14_2"):
                recipe.sciworld_mpo_plans(data, rows)

    def test_reordered_duplicate_source_rows_and_game_wording(self):
        text = "Same room.\nYour task is to: Examine the clock."
        source = [{"id": i, "task": text, "workflow": f"<workflow>\nStep {i}.\n"} for i in (8, 3)]
        rows = [{"id": i, "task": text if i else text.replace("Examine", "Look at"),
                 "gamefile": f"test/game-{i}"} for i in (0, 1)]
        with TemporaryDirectory() as temp:
            data, mpo = Path(temp) / "eval", Path(temp) / "mpo"
            write_jsonl(mpo / "alfworld_test_tasks.jsonl", source)
            write_jsonl(mpo / "metaplan/metaplan_test_mpo.jsonl", source)
            for row in rows:
                game = {"pddl_problem": row["gamefile"], "grammar": '"rhs": "Your task is to: Examine the clock."'}
                write_json(data / row["gamefile"], game)
                write_json(mpo / row["gamefile"], game)
            plans = recipe.load_mpo_plans(mpo, data, rows)
            expected = {"source_task": text, "matching_ids": ["8", "3"], "source_id": "3"}
            self.assertEqual(plans, {str(i): {**expected, "workflow": source[-1]["workflow"]} for i in (0, 1)})
            local = data / "mpo_test_plans.jsonl"
            write_jsonl(local, [{**row, "plan": source[-1]["workflow"], "mpo_source": expected} for row in rows])
            self.assertEqual(recipe.read_aligned_mpo_plans(local, rows), plans)
            with self.assertRaisesRegex(ValueError, "canonical"):
                recipe.read_aligned_mpo_plans(local, [{**row, "gamefile": "wrong"} for row in rows])
            write_json(data / rows[0]["gamefile"], {"pddl_problem": "different game"})
            with self.assertRaisesRegex(ValueError, "different initial states"):
                recipe.load_mpo_plans(mpo, data, rows)


class TrialStorageTest(unittest.IsolatedAsyncioTestCase):
    async def test_family_rules_and_mpo_change_only_the_plan_in_the_executor_request(self):
        rulebook = {"by_task_type": {"sample-type": ["Inspect the next object.", "Choose the action."]}}
        family_plan = recipe.family_rule_plan(rulebook, "sample-type")
        self.assertEqual(family_plan, "Step 1: Inspect the next object.\nStep 2: Choose the action.")
        with self.assertRaisesRegex(ValueError, "missing-type"):
            recipe.family_rule_plan(rulebook, "missing-type")
        row = {"id": "synthetic", "subtask_name": "sample-type", "variation_idx": 0, "task": "Place the object."}
        executor = AsyncMock(return_value={"text": "Action: place object"})
        conditions = {"rules-mpo": "Step 1: Substitute workflow.", "family-rules": family_plan}
        settings = {"data": {"data_dir": "unused"}, "scoring_rules": recipe.SCIWORLD_OPERATION_HINTS,
                    "budgets": {"executor_limit": 30}, "context_window": {}, "replan_modes": dict.fromkeys(conditions)}
        with TemporaryDirectory() as temp, patch.object(
            recipe, "science_env", side_effect=lambda *_: SingleStepEnv("Same observation.", max_steps=30)
        ):
            for arm, plan in conditions.items():
                result = await recipe.evaluate_trial(Path(temp), None, row, arm, {}, settings,
                                                     {"executor": executor}, initial_plan=plan)
                self.assertTrue(result["outcome"]["success"])
        mpo, family = executor.await_args_list
        self.assertEqual(mpo.kwargs, family.kwargs)
        original, changed = mpo.args[0], family.args[0]
        self.assertEqual(original[:-1], changed[:-1])
        self.assertIn("<scoring_rules>\n" + recipe.SCIWORLD_OPERATION_HINTS + "\n</scoring_rules>", changed[-1]["content"])
        self.assertEqual(
            original[-1]["content"].replace("<plan>\n" + conditions["rules-mpo"] + "\n</plan>",
                                            "<plan>\n" + family_plan + "\n</plan>"),
            changed[-1]["content"],
        )

    async def test_school_keys_change_only_on_provider_quota_and_keep_the_failed_call(self):
        class Refusal(Exception):
            status_code = 429

            def __init__(self, message):
                self.body = {"message": message}

        attempts = []
        replies = [Refusal("Too many requests per minute"), Refusal("套餐额度已用尽"), "ok",
                   Refusal("套餐额度已用尽"), "ok", Refusal("套餐额度已用尽"), "ok"]

        class Client:
            def __init__(self, api_key, **kwargs):
                self.key = api_key

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                pass

            async def complete(self, **options):
                attempts.append(self.key)
                result = replies.pop(0)
                if isinstance(result, Refusal):
                    raise result
                return result

        with (TemporaryDirectory() as temp, patch.dict(os.environ, dict(zip(KEY_NAMES, ("first", "second", "third", "fourth")))),
              patch("builtins.print")):
            root = Path(temp)
            write_json(root / "provider-key-order.json", KEY_NAMES[:3])
            frozen = SimpleNamespace(tongji_connection=lambda _: {"base_url": "https://example.invalid", "api_key": "first"},
                                     read_json=read_json, write_json=write_json, utc_now=lambda: "test", APIError=Refusal,
                                     AsyncChatClient=Client, FATAL_ERRORS=set())
            bind_keys(frozen, root)
            async with frozen.AsyncChatClient() as transport:
                with self.assertRaises(Refusal):
                    await transport.complete(model="model")
                self.assertFalse((root / "provider-key-switches.json").exists())
                with self.assertRaises(Refusal):
                    await transport.complete(model="model")
                self.assertEqual(await transport.complete(model="model"), "ok")
                with self.assertRaises(Refusal):
                    await transport.complete(model="model")
                self.assertEqual(await transport.complete(model="model"), "ok")
                with self.assertRaises(Refusal):
                    await transport.complete(model="model")
            journal = root / "provider-key-switches.json"
            self.assertEqual([s["to"] for s in read_json(journal)], [*KEY_NAMES[1:3], None])
            write_json(root / "provider-key-order.json", KEY_NAMES)
            frozen.AsyncChatClient, frozen.FATAL_ERRORS = Client, set()
            bind_keys(frozen, root)
            async with frozen.AsyncChatClient() as transport:
                self.assertEqual(await transport.complete(model="model"), "ok")
            self.assertEqual(attempts, ["first", "first", "second", "second", "third", "third", "fourth"])
            self.assertEqual([s["to"] for s in read_json(journal)], [*KEY_NAMES[1:3], None, KEY_NAMES[3]])

    async def test_science_recovery_selects_only_unanswered_requests(self):
        arm, role = "replan-action", "planner"
        manifest = {"conditions": [arm], "models": {role: {"max_tokens": 1536}}}
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for task, reason, error, response in [
                ("0_1", "runtime_error", "APIConnectionError", None),
                ("0_2", "protocol_error", "truncated_response", {"text": "partial", "finish_reason": "length",
                                                                "usage": {"completion_tokens": 1536}}),
            ]:
                call = {"type": "model_call", "event_id": 2, "role": role, "response": response,
                        "status": "error" if response is None else "complete", "error": error if response is None else None}
                record = {"attempt": 2, "outcome": {"reason": reason, "success": None, "reward": None},
                          "events": [call, {"type": "runtime_error" if response is None else "decision_error",
                                            "event_id": 3, "error": error},
                                     {"type": "stop", "reason": reason, "event_id": 4, "real_environment_steps": 0}]}
                write_json(root / "trials" / arm / (task + ".json"), record)
            targets = inspect(root, manifest, recipe)
            self.assertEqual([(row["task_id"], row["error"], row["event_id"]) for row in targets],
                             [("0_1", "APIConnectionError", 2)])

            partial, retries = root / "pending.json", root / "transport.json"
            write_json(partial, {"attempt": 3, "events": [{"type": "model_call", "event_id": 6, "role": role, "status": "pending"}]})
            call = AsyncMock(side_effect=[APIConnectionError(request=Mock()), {"text": "response"}])
            with patch("recover_sciworld.asyncio.sleep", new_callable=AsyncMock):
                reply = await backoff_model(recipe, call, role, partial, retries)([{"role": "user", "content": "Plan."}])
            self.assertEqual(reply["text"], "response")
            first, second = call.await_args_list
            self.assertEqual(first, second)
            self.assertEqual([(r["role"], r["attempt"], r["event_id"], r["error"]) for r in read_json(retries)],
                             [(role, 3, 6, "APIConnectionError")])

    async def test_transient_retry_and_paired_native_results(self):
        row = {"id": 7, "task": "An object is here.\nYour task is to: Place the object.", "gamefile": "test/game"}
        slot = Mock()
        slot.load_task.return_value = "An object is here."
        planner = AsyncMock(side_effect=[APIConnectionError(request=Mock()), {"text": "1. Place the object."}])
        executor = AsyncMock(return_value={"text": "Action: place object"})
        settings = {"budgets": {"executor_limit": 2}, "context_window": {}, "replan_modes": recipe.CONDITIONS}
        models = {"planner": planner, "executor": executor}

        with TemporaryDirectory() as temp, patch.object(recipe, "AlfWorldEnv", SingleStepEnv):
            run_dir = Path(temp)
            with patch.object(recipe, "RETRY_SECONDS", 0):
                for condition in recipe.CONDITIONS:
                    await recipe.evaluate_trial(run_dir, slot, row, condition, {}, settings, models)

            retry = read_json(run_dir / "attempts/stage-delegation/7/1-retry.json")
            guided = read_json(run_dir / "trials/stage-delegation/7.json")
            control = read_json(run_dir / "trials/executor-only/7.json")
            self.assertEqual(retry["outcome"]["reason"], "runtime_error")
            self.assertEqual(guided["outcome"], control["outcome"])
            self.assertTrue(control["outcome"]["success"])
            self.assertEqual((guided["attempt"], control["attempt"]), (2, 1))
            self.assertEqual(guided["replan_mode"], "action")
            self.assertIsNone(control["replan_mode"])
            self.assertEqual(control["events"][-1]["attempts"]["planner"], 0)
            self.assertEqual(slot.load_task.call_count, 3)
            self.assertEqual(planner.await_count, 2)

    async def test_resume_promotes_a_terminal_second_failure_without_third_attempt(self):
        row = {"id": 7, "gamefile": "test/game"}
        record = {"task_id": "7", "condition": "stage-delegation", "gamefile": row["gamefile"], "attempt": 2,
                  "replan_mode": "action",
                  "events": [{"type": "model_call", "error": "APITimeoutError", "status": "error"},
                             {"type": "stop"}], "outcome": {"reason": "runtime_error"}}
        with TemporaryDirectory() as temp:
            root = Path(temp)
            partial = root / "in-progress/stage-delegation/7.json"
            write_json(partial, record)
            write_json(root / "attempts/stage-delegation/7/1-retry.json", {**record, "attempt": 1})
            slot = Mock()
            settings = {"replan_modes": recipe.CONDITIONS}
            await recipe.evaluate_trial(root, slot, row, "stage-delegation", {}, settings, {})
            self.assertFalse(partial.exists())
            self.assertEqual(read_json(root / "trials/stage-delegation/7.json"), record)
            slot.load_task.assert_not_called()

    async def test_replan_comparison_activates_both_channels(self):
        row = {"id": 7, "task": "An object is here.\nYour task is to: Place the object.", "gamefile": "test/game"}
        slot = Mock()
        slot.load_task.return_value = "An object is here."
        planner = AsyncMock(return_value={"text": "1. Place the object."})
        executor = AsyncMock(return_value={"text": "Action: place object"})
        settings = {"budgets": {"executor_limit": 2}, "context_window": {}, "replan_modes": recipe.REPLAN_CONDITIONS}
        models = {"planner": planner, "executor": executor}
        with TemporaryDirectory() as temp, patch.object(recipe, "AlfWorldEnv", SingleStepEnv):
            run_dir = Path(temp)
            for condition in recipe.REPLAN_CONDITIONS:
                record = await recipe.evaluate_trial(run_dir, slot, row, condition, {}, settings, models)
                saved = read_json(run_dir / "trials" / condition / "7.json")
                self.assertEqual(saved["replan_mode"], recipe.REPLAN_CONDITIONS[condition])
                self.assertTrue(record["outcome"]["success"])
                self.assertEqual(record["events"][-1]["attempts"]["planner"], 1)
            self.assertNotIn("tools", executor.await_args_list[0].kwargs)
            tools = executor.await_args_list[1].kwargs["tools"]
            self.assertEqual([tool["function"]["name"] for tool in tools], ["request_help"])

    async def test_executor_only_batch_schedules_each_task_once_without_planner(self):
        rows = [{"id": index, "task": "An object is here.\nYour task is to: Place the object.",
                 "gamefile": f"test/game-{index}"} for index in range(134)]
        slot = Mock()
        slot.load_task.return_value = "An object is here."
        pool = Mock()
        pool.open_slot.side_effect = lambda: nullcontext(slot)
        executor = AsyncMock(return_value={"text": "Action: place object"})
        provider = AsyncMock()
        provider.__aenter__.return_value.models.list.return_value = SimpleNamespace(
            data=[SimpleNamespace(id="DeepSeek-V4.1-Flash")],
        )

        with (TemporaryDirectory() as temp, patch.object(recipe, "AlfWorldEnv", SingleStepEnv),
              patch.object(recipe, "freeze_source", return_value={}),
              patch.object(recipe, "runtime_versions", return_value={}),
              patch.object(recipe, "tongji_connection", return_value={"api_key": "offline"}),
              patch.object(recipe, "AsyncOpenAI", return_value=provider),
              patch.object(recipe, "AsyncChatClient", return_value=AsyncMock()),
              patch.object(recipe, "model_call", return_value=executor) as make_call, patch("builtins.print")):
            root = Path(temp)
            (root / "base_config.yaml").write_text("{}\n", encoding="utf-8")
            args = SimpleNamespace(
                run_dir=root / "run", data_dir=root, gamefiles=root / "gamefiles.jsonl",
                compare_replan_channels=False, executor_only=True, planner_model="unavailable-planner",
                executor_model="DeepSeek-V4.1-Flash", executor_limit=30, requests_per_minute=100, concurrency=4,
            )
            for _ in range(2):
                self.assertEqual(await recipe.run(args, rows, pool, {"max_steps": 30}, {"context_window": {}}), 0)

            manifest = read_json(args.run_dir / "manifest.json")
            self.assertEqual(manifest["conditions"], ["executor-only"])
            self.assertEqual(manifest["replan_modes"], {"executor-only": None})
            self.assertEqual(set(manifest["models"]), {"executor"})
            self.assertEqual(manifest["status"], "complete")
            self.assertEqual(manifest["progress"], {"executor-only": {"finished": 134, "scored": 134}})
            traces = sorted((args.run_dir / "trials" / "executor-only").glob("*.json"))
            self.assertEqual({path.stem for path in traces}, {str(row["id"]) for row in rows})
            for path in traces:
                record = read_json(path)
                self.assertEqual(record["events"][-1]["attempts"], {"executor": 1, "planner": 0})
            make_call.assert_called_once()
            self.assertEqual(make_call.call_args.args[1]["model"], "DeepSeek-V4.1-Flash")
            self.assertEqual(executor.await_count, 134)
            for call in executor.await_args_list:
                self.assertNotIn("tools", call.kwargs)
                self.assertNotIn("replan", call.args[0][-1]["content"])

    async def test_text_only_batch_schedules_no_control_or_native_tool(self):
        row = {"id": 7, "task": "An object is here.\nYour task is to: Place the object.", "gamefile": "test/game"}
        slot = Mock()
        slot.load_task.return_value = "An object is here."
        pool = Mock()
        pool.open_slot.side_effect = lambda: nullcontext(slot)
        planner = AsyncMock(return_value={"text": "<plan>1. Place the object.</plan>"})
        executor = AsyncMock(return_value={"text": "Action: place object"})
        provider = AsyncMock()
        provider.__aenter__.return_value.models.list.return_value = SimpleNamespace(
            data=[SimpleNamespace(id="Qwen3.8-27B"), SimpleNamespace(id="DeepSeek-V4.1-Flash")],
        )
        with (TemporaryDirectory() as temp, patch.object(recipe, "AlfWorldEnv", SingleStepEnv),
              patch.object(recipe, "freeze_source", return_value={}), patch.object(recipe, "runtime_versions", return_value={}),
              patch.object(recipe, "tongji_connection", return_value={"api_key": "offline"}),
              patch.object(recipe, "AsyncOpenAI", return_value=provider),
              patch.object(recipe, "AsyncChatClient", return_value=AsyncMock()),
              patch.object(recipe, "model_call", side_effect=[planner, executor]), patch("builtins.print")):
            root = Path(temp)
            (root / "base_config.yaml").write_text("{}\n", encoding="utf-8")
            args = SimpleNamespace(
                run_dir=root / "run", data_dir=root, gamefiles=root / "gamefiles.jsonl",
                compare_replan_channels=False, executor_only=False, replan_action_only=True,
                planner_model="Qwen3.8-27B", executor_model="DeepSeek-V4.1-Flash",
                executor_limit=30, requests_per_minute=100, concurrency=4,
            )
            self.assertEqual(await recipe.run(args, [row], pool, {"max_steps": 30}, {"context_window": {}}), 0)
            manifest = read_json(args.run_dir / "manifest.json")
            self.assertEqual(manifest["replan_modes"], {"replan-action": "action"})
            self.assertEqual(manifest["progress"], {"replan-action": {"finished": 1, "scored": 1}})
            planner.assert_awaited_once()
            executor.assert_awaited_once()
            self.assertNotIn("tools", executor.await_args.kwargs)
            self.assertIn("\nreplan\n", executor.await_args.args[0][-1]["content"])


if __name__ == "__main__":
    unittest.main()
