import json
import unittest
from unittest.mock import AsyncMock

from toolkit.envs.base import ActionResult, BaseEnv
from toolkit.frameworks.stage_delegation import run_stage_delegation
from toolkit.prompts import load_executor_instruction, render_planner_prompt, render_replanner_prompt


class Household(BaseEnv):
    """A public action path and a private result that can disagree with the model."""

    def __init__(self, observation="Put the object on the shelf.\n\nObservation: Room with a box and a shelf."):
        self.task = type("Task", (), {"observation": observation})()
        super().__init__(observation=observation,
                         instruction=load_executor_instruction("alfworld"), max_steps=12)
        self.resets = 0
        self.actions = []
        self.holding = False

    def reset(self):
        self.resets += 1
        self.holding = False
        return super().reset()

    def execute_action(self, action):
        self.actions.append(action)
        if action == "inspect box":
            return ActionResult("You see an object in the box.", 0.8321, True)
        if action == "take object":
            self.holding = True
            return ActionResult("You take the object.", 0.8321, True)
        return ActionResult("The simulator ended the episode.", 1.0 if self.holding else 0.5,
                            True, done=True, success=self.holding)

    def get_available_actions(self):
        if self.holding:
            return ["put object on shelf"]
        if self.actions:
            return ["take object"]
        return ["inspect box", "look around"]


def reply(text):
    return {"text": text, "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            "model": "test-stub", "id": "test-1", "finish_reason": "stop", "seconds": 0.01}


def events(record, event_type, **fields):
    return [event for event in record["events"] if event["type"] == event_type
            and all(event.get(key) == value for key, value in fields.items())]


def planner_reply(*steps, thinking="Assess the current observation."):
    plan = "\n".join(f"step {i}. {step}" for i, step in enumerate(steps, 1))
    return reply(f"<think>\n{thinking}\n</think>\n<plan>\n{plan}\n</plan>")


def tool_reply(name, **arguments):
    return {
        **reply(""),
        "finish_reason": "tool_calls",
        "tool_calls": [{"type": "function", "id": f"test-{name}", "function": {
            "name": name, "arguments": json.dumps(arguments),
        }}],
    }


def initial_plan():
    return planner_reply("Collect the object", "Put the object on the shelf")


def action_reply(action):
    return reply(f"Action: {action}")


def request_text(mock, index):
    arguments = mock.await_args_list[index]
    messages = arguments.args[0] if arguments.args else arguments.kwargs["messages"]
    return json.dumps(messages)


class StageDelegationTests(unittest.IsolatedAsyncioTestCase):
    async def trial(self, plans, turns, *, executor_limit=8, planner_limit=5, context_window=None, env=None):
        if env is None:
            env = Household()
        planner = AsyncMock(side_effect=plans)
        executor = AsyncMock(side_effect=turns)
        snapshots = []
        record = await run_stage_delegation(
            env=env, benchmark="alfworld", planner=planner, executor=executor, goal="Put the object on the shelf.",
            workspace_id="stage-test", executor_limit=executor_limit, planner_limit=planner_limit,
            save=lambda value: snapshots.append(json.loads(json.dumps(value))), context_window=context_window,
        )
        self.assertEqual(snapshots[-1], record)
        self.assertEqual(env.resets, 1)
        return record, env, planner, executor

    async def test_text_action_keeps_assistant_reply_and_environment_observation(self):
        first_action = "Thought: Check the box.\nAction: inspect box"
        record, env, planner, executor = await self.trial(
            [initial_plan(), initial_plan()],
            [reply(first_action),
             tool_reply("request_help", summary="LOCAL_HELP_MARKER",
                        evidence=["You see an object in the box.", "Room with a box and a shelf."],
                        state_updates=[{"key": "artifact", "value": "COLLECTION_PENDING_MARKER"}]),
             action_reply("take object"),
             action_reply("put object on shelf")],
        )
        self.assertEqual(env.actions, ["inspect box", "take object", "put object on shelf"])
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(record["outcome"]["reason"], "task_finish")
        self.assertEqual(planner.await_count, 2)
        stages = events(record, "stage_started")
        self.assertEqual([event["stage"]["stage_objective"] for event in stages], [record["goal"]])
        self.assertEqual(stages[0]["remaining_environment_steps"], 8)
        executor_calls = events(record, "model_call", role="executor")
        for call in executor_calls:
            tools = [tool["function"] for tool in call["request_options"]["tools"]]
            self.assertEqual([tool["name"] for tool in tools], ["request_help"])
            self.assertIn("Choose concrete actions and search locations yourself", tools[0]["description"])
            self.assertNotIn("evidence_refs", json.dumps(tools))
            self.assertEqual(call["messages"][0], {"role": "system", "content": load_executor_instruction("alfworld")})
            self.assertFalse(any("remaining_environment_steps" in (message["content"] or "")
                                 for message in call["messages"]))
        self.assertEqual(executor_calls[0]["messages"][1:], [{"role": "user", "content": (
            "<task>\nPut the object on the shelf.\n</task>\n"
            "<observation>\nRoom with a box and a shelf.\n</observation>\n"
            "<plan>\nstep 1. Collect the object\nstep 2. Put the object on the shelf\n</plan>\n"
            "<available_actions>\ninspect box\nlook around\n</available_actions>"
        )}])
        planner_calls = events(record, "model_call", role="planner")
        self.assertEqual([call["messages"][0] for call in planner_calls], [
            {"role": "system", "content": render_planner_prompt("alfworld")},
            {"role": "system", "content": render_replanner_prompt("alfworld")},
        ])
        self.assertEqual(planner_calls[0]["messages"][1:], [{"role": "user", "content": (
            "<task>\nPut the object on the shelf.\n</task>\n"
            "<observation>\nRoom with a box and a shelf.\n</observation>"
        )}])
        first_observation = events(record, "tool_event")[0]
        self.assertEqual(first_observation["model_event_id"], executor_calls[0]["event_id"])
        self.assertEqual(first_observation["observation_id"], 2)
        request = json.loads(request_text(executor, 1))
        assistant = request.index({"role": "assistant", "content": first_action})
        self.assertEqual(request[assistant + 1:], [{"role": "user", "content": (
            "<observation>\nYou see an object in the box.\n</observation>\n"
            "<available_actions>\ntake object\n</available_actions>"
        )}])
        self.assertFalse(any(message["role"] == "tool" for message in request))
        self.assertEqual(planner_calls[1]["messages"][1:], [{"role": "user", "content": (
            "<task>\nPut the object on the shelf.\n</task>\n"
            "<help_request>\nLOCAL_HELP_MARKER\n\nReported state:\n- artifact: COLLECTION_PENDING_MARKER\n"
            "</help_request>\n"
            "<evidence>\n#1 Observation: Room with a box and a shelf.\n\n"
            "#2 Action: inspect box\nObservation: You see an object in the box.\n</evidence>\n"
            "<previous_plan>\nstep 1. Collect the object\nstep 2. Put the object on the shelf\n</previous_plan>"
        )}])
        self.assertEqual(events(record, "executor_report")[0]["evidence_refs"], [1, 2])
        initial, continued = events(record, "planner_decision")
        self.assertEqual(initial["plan_update"], {
            "kind": "initial", "steps": ["Collect the object", "Put the object on the shelf"],
        })
        self.assertEqual(continued["decision"], "continue")
        self.assertNotIn("plan_update", continued)
        self.assertEqual(record["environment_state"]["artifact"], {
            "value": "COLLECTION_PENDING_MARKER", "status": "pending", "evidence_refs": [],
        })
        self.assertIn("LOCAL_HELP_MARKER", request_text(executor, 2))
        self.assertIn("COLLECTION_PENDING_MARKER", request_text(executor, 3))

    async def test_revision_and_keep_use_the_same_session_and_retain_the_latest_plan(self):
        reason = "Observation 2 shows that the object is already held."
        record, env, planner, executor = await self.trial(
            [initial_plan(), planner_reply("UPDATED_ROUTE", thinking=reason),
             reply("<think>The latest plan still applies.</think><plan>KEEP</plan>")],
            [action_reply("take object"),
             tool_reply("request_help", summary="REVISION_REPORT_MARKER", evidence=["You take the object."],
                        state_updates=[{"key": "artifact", "value": "HELD_STATE_MARKER",
                                        "evidence": ["You take the object."]}]),
             tool_reply("request_help", summary="SECOND_REPORT_MARKER"),
             action_reply("put object on shelf")],
        )
        self.assertEqual(env.actions, ["take object", "put object on shelf"])
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(len(events(record, "stage_started")), 1)
        self.assertIn("HELD_STATE_MARKER", request_text(planner, 1))
        self.assertEqual(record["environment_state"]["artifact"]["evidence_refs"], [2])
        self.assertIn("<previous_plan>\nstep 1. UPDATED_ROUTE\n</previous_plan>",
                      planner.await_args_list[2].args[0][-1]["content"])
        self.assertEqual(events(record, "executor_report")[1]["evidence_refs"], [1, 2])
        executor_request = json.loads(request_text(executor, 2))
        guidance = next(msg for msg in executor_request if msg.get("tool_call_id") == "test-request_help")
        self.assertEqual(guidance, {
            "role": "tool", "tool_call_id": "test-request_help", "content": "step 1. UPDATED_ROUTE",
        })
        self.assertEqual(executor_request[-1], guidance)
        self.assertTrue(executor_request[-3]["content"].endswith(
            "<available_actions>\nput object on shelf\n</available_actions>"
        ))
        self.assertIn("REVISION_REPORT_MARKER", request_text(executor, 2))
        self.assertIn("HELD_STATE_MARKER", request_text(executor, 2))
        self.assertNotIn(reason, request_text(executor, 2))
        self.assertNotIn("<think>", request_text(executor, 2))
        retained_reply = json.loads(request_text(executor, 3))[-1]
        self.assertEqual(retained_reply, {
            "role": "tool", "tool_call_id": "test-request_help",
            "content": "Keep the current plan. Choose the next action using the latest observation and available actions."
                       "\n\nstep 1. UPDATED_ROUTE",
        })
        initial, revision, retained = events(record, "planner_decision")
        self.assertEqual(initial["plan_update"]["kind"], "initial")
        self.assertEqual(revision["plan_update"], {"kind": "revision", "steps": ["UPDATED_ROUTE"], "reason": reason})
        self.assertEqual(revision["report_event_id"], events(record, "executor_report")[0]["event_id"])
        self.assertEqual(retained["decision"], "continue")
        self.assertEqual(retained["plan_action"], "keep")
        self.assertEqual(retained["instruction"], "step 1. UPDATED_ROUTE")
        self.assertNotIn("plan_update", retained)

    async def test_keep_with_missing_plan_opening_tag_retains_the_plan(self):
        record, env, _, executor = await self.trial(
            [initial_plan(), reply("The previous plan is still feasible. No changes are needed.\n\nKEEP\n</plan>")],
            [tool_reply("request_help", summary="Executing the next action now."),
             action_reply("take object"), action_reply("put object on shelf")],
        )
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(env.actions, ["take object", "put object on shelf"])
        initial, retained = events(record, "planner_decision")
        self.assertEqual(retained["plan_action"], "keep")
        self.assertEqual(retained["instruction"], initial["instruction"])
        self.assertNotIn("plan_update", retained)
        tool_message = json.loads(request_text(executor, 1))[-1]
        self.assertEqual(tool_message["role"], "tool")
        self.assertTrue(tool_message["content"].endswith("\n\n" + initial["instruction"]))

    async def test_latest_plan_tool_result_survives_context_trimming(self):
        def count_tokens(payload):
            return 10 + sum(message["role"] in {"assistant", "tool"} for message in payload["messages"])

        help_reply = tool_reply("request_help", summary="How should I proceed?", evidence=["You see an object"])
        record, env, _, executor = await self.trial(
            [initial_plan(), planner_reply("UPDATED_ROUTE")],
            [action_reply("inspect box"), help_reply, action_reply("take object"),
             action_reply("inspect box"), action_reply("put object on shelf")],
            context_window={"max_input_tokens": 13, "count_tokens": count_tokens},
        )
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(env.actions, ["inspect box", "take object", "inspect box", "put object on shelf"])
        request = json.loads(request_text(executor, 4))
        index = request.index({
            "role": "tool", "tool_call_id": "test-request_help", "content": "step 1. UPDATED_ROUTE",
        })
        self.assertEqual(request[index - 1]["tool_calls"], help_reply["tool_calls"])
        self.assertEqual(events(record, "model_call", role="executor")[-1]["context_window"]["kept_observation_ids"],
                         [1, 4])

    async def test_planner_limit_stops_help_before_another_request(self):
        record, env, planner, executor = await self.trial(
            [initial_plan()],
            [tool_reply("request_help", summary="No relevant observation yet.")], planner_limit=1,
            env=Household("Put the object on the shelf."),
        )
        self.assertFalse(record["outcome"]["success"])
        self.assertEqual(record["outcome"]["reason"], "planner_budget")
        planner.assert_awaited_once()
        executor.assert_awaited_once()
        self.assertEqual(env.actions, [])
        self.assertTrue(planner.await_args.args[0][-1]["content"].endswith("<observation>\n\n</observation>"))
        self.assertNotIn("<observation>", request_text(executor, 0))
        self.assertEqual(events(record, "model_call", role="executor")[0]["context_window"]["kept_observation_ids"], [])

    async def test_planner_has_no_default_call_limit(self):
        help_turns = [tool_reply("request_help", summary="Need guidance.")] * 8
        record, env, planner, _ = await self.trial(
            [initial_plan()] * 9,
            [*help_turns, action_reply("take object"), action_reply("put object on shelf")],
            planner_limit=None,
        )
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(env.actions, ["take object", "put object on shelf"])
        self.assertEqual(planner.await_count, 9)
        self.assertIsNone(record["budgets"]["planner_limit"])

    async def test_evidence_quotes_only_link_visible_observations(self):
        def count_tokens(payload):
            return 10 + sum(message["role"] == "assistant" and not message.get("tool_calls")
                            for message in payload["messages"])

        record, env, planner, _ = await self.trial(
            [initial_plan(), planner_reply("Put the object on the shelf.")],
            [action_reply("inspect box"), action_reply("take object"),
             tool_reply("request_help", summary="A new problem.", evidence=["You see an object in the box."],
                        state_updates=[
                            {"key": "artifact", "value": "held", "evidence": ["You take the object."]},
                            {"key": "location", "value": "in the box", "evidence": ["You see an object in the box."]},
                        ]),
             action_reply("put object on shelf")],
            context_window={"max_input_tokens": 11, "count_tokens": count_tokens},
        )
        self.assertEqual(env.actions, ["inspect box", "take object", "put object on shelf"])
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(events(record, "executor_report")[0]["evidence_refs"], [1, 3])
        self.assertEqual(record["environment_state"]["artifact"]["evidence_refs"], [3])
        self.assertEqual(record["environment_state"]["location"]["status"], "pending")
        self.assertNotIn("#2 Action:", request_text(planner, 1))
        self.assertIn("#3 Action: take object", request_text(planner, 1))

    async def test_context_window_drops_a_complete_turn_and_its_evidence_reference(self):
        def count_tokens(payload):
            return 10 + sum(message["role"] in {"assistant", "tool"} for message in payload["messages"])

        record, env, _, executor = await self.trial(
            [initial_plan()],
            [action_reply("inspect box"), action_reply("take object"), action_reply("put object on shelf")],
            context_window={"max_input_tokens": 11, "count_tokens": count_tokens},
        )
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(env.actions, ["inspect box", "take object", "put object on shelf"])
        metadata = events(record, "model_call", role="executor")[-1]["context_window"]
        self.assertEqual(metadata["kept_observation_ids"], [1, 3])
        self.assertEqual(metadata["dropped_observation_ids"], [2])
        self.assertNotIn({"role": "assistant", "content": "Action: inspect box"},
                         json.loads(request_text(executor, 2)))
        self.assertNotIn("You see an object in the box.", request_text(executor, 2))
        self.assertIn("take object", request_text(executor, 2))

    async def test_invalid_action_does_not_consume_environment_budget(self):
        record, env, planner, executor = await self.trial(
            [initial_plan()],
            [reply("Thought: I need to inspect the box."), action_reply("take object"),
             action_reply("put object on shelf")],
            executor_limit=2,
        )
        self.assertEqual(env.actions, ["take object", "put object on shelf"])
        self.assertTrue(record["outcome"]["success"])
        planner.assert_awaited_once()
        self.assertIn("Invalid format.", request_text(executor, 1))
        rejected = events(record, "tool_event")[0]
        self.assertFalse(rejected["dispatched"])
        self.assertNotIn("observation_id", rejected)
        self.assertEqual(events(record, "stop")[0]["real_environment_steps"], 2)

    async def test_rejects_mixed_turns_and_removed_tools_before_dispatch(self):
        invalid_turns = [
            ({**tool_reply("request_help", summary="A blocker"), "text": "Action: inspect box"}, "action_and_help"),
            (tool_reply("act", action="inspect box"), "unavailable_tool"),
            (tool_reply("complete_stage", summary="Done"), "unavailable_tool"),
            ({**action_reply("inspect box"), "finish_reason": "length"}, "truncated_response"),
        ]
        for turn, error in invalid_turns:
            with self.subTest(error=error):
                record, env, planner, _ = await self.trial([initial_plan()], [turn])
                self.assertEqual(record["outcome"]["reason"], "protocol_error")
                self.assertEqual(events(record, "decision_error")[0]["error"], error)
                self.assertEqual(events(record, "executor_report"), [])
                self.assertEqual(env.actions, [])
                planner.assert_awaited_once()

    async def test_missing_or_empty_plan_does_not_dispatch_executor(self):
        for text in ("<think>Only notes.</think>", "<plan>  </plan>", "<plan>step 1. Collect the object",
                     "<plan>KEEP</plan>"):
            with self.subTest(text=text):
                record, env, _, executor = await self.trial([reply(text)], [])
                self.assertEqual(record["outcome"]["reason"], "protocol_error")
                self.assertEqual(events(record, "decision_error")[0]["error"], "missing_plan")
                self.assertEqual(events(record, "stage_started"), [])
                self.assertEqual(env.actions, [])
                executor.assert_not_awaited()

    async def test_accepts_numbered_plan_without_tags(self):
        record, _, _, _ = await self.trial(
            [reply("Plan:\n1. Collect the object\nStep2: Place it on the shelf")],
            [action_reply("take object"), action_reply("put object on shelf")],
        )
        self.assertTrue(record["outcome"]["success"])
        decision = events(record, "planner_decision")[0]
        self.assertEqual(decision["instruction"], "1. Collect the object\nStep2: Place it on the shelf")
        self.assertEqual(decision["plan_update"]["steps"], ["Collect the object", "Place it on the shelf"])
