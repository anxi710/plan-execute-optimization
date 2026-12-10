import json
import os
import sys
import unittest
from contextlib import nullcontext, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import stage_delegation as recipe
from toolkit.envs.base import ActionResult, BaseEnv
from toolkit.prompts import render_planner_prompt


class SingleActionEnv(BaseEnv):
    def execute_action(self, action):
        if action != "place object":
            raise ValueError(f"Unexpected action: {action}")
        return ActionResult("The object is in place.", 1.0, True, done=True, success=True)


def completion(model, text):
    usage = Mock()
    usage.model_dump.return_value = {"prompt_tokens": 20, "completion_tokens": 10, "total_tokens": 30}
    message = SimpleNamespace(content=text, tool_calls=None)
    choice = SimpleNamespace(message=message, finish_reason="stop")
    return SimpleNamespace(choices=[choice], usage=usage, model=model, id=f"response-{model}")


class StageEntrypointTest(unittest.TestCase):
    def test_cli_preserves_requests_and_writes_the_run(self):
        planner, executor = "planner-fixture", "executor-fixture"
        api_key = "fixture-only"
        credentials = {"TONGJI_API_BASE": "https://example.test/v1", "TONGJI_API_KEY": api_key}
        preflight_client = MagicMock()
        preflight_client.__aenter__.return_value.models.list = AsyncMock(
            return_value=SimpleNamespace(data=[SimpleNamespace(id=planner), SimpleNamespace(id=executor)]),
        )
        chat_client = MagicMock()
        chat_client.__aenter__.return_value.complete = complete = AsyncMock(side_effect=[
            completion(planner, "<think>\nThe object is in reach.\n</think>\n<plan>\nStep 1: Place the object.\n</plan>"),
            completion(executor, "Action: place object"),
        ])
        goal = "Place the object."
        env = SingleActionEnv(observation="The object is in reach.", instruction="Use one action.")

        with TemporaryDirectory() as temp:
            directory = Path(temp)
            configuration = directory / "config.yaml"
            configuration.write_text("toolkit:\n  context_window:\n    max_input_tokens: 10000\n", encoding="utf-8")
            output = directory / "trial"
            with (patch.dict(os.environ, credentials), patch.object(recipe, "CONFIG_PATH", configuration),
                  patch.object(recipe, "AsyncOpenAI", return_value=preflight_client),
                  patch.object(recipe, "AsyncChatClient", return_value=chat_client) as client_factory,
                  patch.object(recipe, "open_task", return_value=nullcontext((env, goal, "4", {"max_steps": 2}))),
                  patch.object(recipe, "runtime_versions", return_value={}), redirect_stdout(StringIO())):
                self.assertEqual(recipe.main([
                    "--benchmark", "alfworld", "--run-dir", str(output), "--data-dir", temp, "--gamefiles", temp,
                    "--planner-model", planner, "--executor-model", executor, "--executor-limit", "2",
                ]), 0)
            manifest_text = (output / "manifest.json").read_text(encoding="utf-8")
            manifest = json.loads(manifest_text)
            trial = json.loads((output / "trial.json").read_text(encoding="utf-8"))

        client_factory.assert_called_once_with(base_url=credentials["TONGJI_API_BASE"], api_key=api_key,
                                               timeout=60, max_retries=0)
        preflight_client.__aenter__.return_value.models.list.assert_awaited_once()
        planner_request, executor_request = (call.kwargs for call in complete.await_args_list)
        self.assertEqual(planner_request["messages"], [
            {"role": "system", "content": render_planner_prompt("alfworld")},
            {"role": "user", "content": (
                "<task>\nPlace the object.\n</task>\n"
                "<observation>\nThe object is in reach.\n</observation>"
            )},
        ])
        self.assertEqual(executor_request["messages"][0]["role"], "system")
        self.assertTrue(executor_request["messages"][0]["content"].startswith(env.instruction))
        self.assertIn("Choose Action: replan", executor_request["messages"][0]["content"])
        self.assertEqual({key: value for key, value in planner_request.items() if key != "messages"},
                         {"model": planner, "temperature": 0.2, "max_tokens": 1536, "reasoning_effort": "none"})
        executor_options = {key: value for key, value in executor_request.items() if key != "messages"}
        self.assertEqual(executor_options,
                         {"model": executor, "temperature": 0.6, "max_tokens": 768, "reasoning_effort": "none"})
        self.assertTrue(executor_request["messages"][1]["content"].endswith("replan\n</available_actions>"))
        self.assertEqual(trial["replan_mode"], "action")
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(manifest["models_preflight"], sorted([planner, executor]))
        self.assertEqual(manifest["context_window"], {"max_input_tokens": 10000})
        self.assertIsNone(manifest["budgets"]["planner_limit"])
        self.assertIsNone(trial["budgets"]["planner_limit"])
        self.assertNotIn(api_key, manifest_text)
        self.assertEqual(manifest["outcome"], trial["outcome"])
        self.assertEqual(trial["outcome"], {"reason": "task_finish", "reward": 1.0, "success": True})
        responses = [event["response"] for event in trial["events"] if event["type"] == "model_call"]
        self.assertEqual([response["usage"]["total_tokens"] for response in responses], [30, 30])
        self.assertEqual(responses[1]["text"], "Action: place object")
        self.assertNotIn("tool_calls", responses[1])
        action = next(event for event in trial["events"] if event["type"] == "tool_event")
        self.assertEqual(action["action"], "place object")
        self.assertTrue(action["dispatched"])
