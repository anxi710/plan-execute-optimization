import json
import unittest
from unittest.mock import AsyncMock

from toolkit.frameworks.stage_delegation import run_stage_delegation

from test_frameworks import Household, events, reply


def planner_reply(*steps, thinking="Assess the task and current situation."):
    plan = "\n".join(f"step {i}. {step}" for i, step in enumerate(steps, 1))
    return reply(f"<thinking>\n{thinking}\n</thinking>\n<plan>\n{plan}\n</plan>")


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


def request_text(mock, index):
    arguments = mock.await_args_list[index]
    messages = arguments.args[0] if arguments.args else arguments.kwargs["messages"]
    return json.dumps(messages)


class StageDelegationTests(unittest.IsolatedAsyncioTestCase):
    async def trial(self, plans, turns, *, planner_limit=5, context_window=None):
        env = Household()
        planner = AsyncMock(side_effect=plans)
        executor = AsyncMock(side_effect=turns)
        snapshots = []
        record = await run_stage_delegation(
            env=env, planner=planner, executor=executor, goal="Put the object on the shelf.",
            workspace_id="stage-test", executor_limit=8, planner_limit=planner_limit,
            save=lambda value: snapshots.append(json.loads(json.dumps(value))), context_window=context_window,
        )
        self.assertEqual(snapshots[-1], record)
        self.assertEqual(env.resets, 1)
        return record, env, planner, executor

    async def test_help_keeps_the_session_and_delivery_starts_a_fresh_stage(self):
        record, env, planner, executor = await self.trial(
            [initial_plan(), initial_plan(), planner_reply("Place the object", thinking="The object is already held.")],
            [tool_reply("act", action="inspect box"),
             tool_reply("request_help", summary="LOCAL_HELP_MARKER", evidence_refs=[2],
                        state_updates=[{"key": "artifact", "value": "COLLECTION_PENDING_MARKER"}]),
             tool_reply("act", action="take object"),
             tool_reply("complete_stage", summary="Collected it.", evidence_refs=[3],
                        state_updates=[{"key": "artifact", "value": "HELD_ARTIFACT_MARKER", "evidence_refs": [3]}]),
             tool_reply("act", action="put object on shelf")],
        )
        self.assertEqual(env.actions, ["inspect box", "take object", "put object on shelf"])
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(planner.await_count, 3)
        stages = events(record, "stage_started")
        self.assertEqual([event["stage"]["stage_objective"] for event in stages], [record["goal"]] * 2)
        self.assertEqual([item["role"] for item in events(record, "model_call")],
                         ["planner", "executor", "executor", "planner", "executor", "executor", "planner", "executor"])
        initial_packet = json.loads(planner.await_args_list[0].args[0][-1]["content"])
        self.assertEqual(initial_packet["remaining_plan"], "")
        help_packet = json.loads(planner.await_args_list[1].args[0][-1]["content"])
        self.assertEqual(help_packet["environment_state"]["artifact"]["status"], "pending")
        self.assertEqual(help_packet["remaining_plan"], "step 1. Collect the object\nstep 2. Put the object on the shelf")
        initial, continued, next_stage = events(record, "planner_decision")
        self.assertEqual(initial["plan_update"], {
            "kind": "initial", "steps": ["Collect the object", "Put the object on the shelf"],
        })
        self.assertEqual(continued["decision"], "continue")
        self.assertNotIn("plan_update", continued)
        self.assertEqual(next_stage["decision"], "dispatch")
        self.assertEqual(next_stage["plan_update"]["steps"], ["Place the object"])
        self.assertEqual(record["environment_state"]["artifact"], {
            "value": "HELD_ARTIFACT_MARKER", "status": "evidence_linked", "evidence_refs": [3],
        })
        self.assertIn("LOCAL_HELP_MARKER", request_text(executor, 2))
        self.assertNotIn("LOCAL_HELP_MARKER", request_text(executor, 4))
        self.assertNotIn("COLLECTION_PENDING_MARKER", request_text(executor, 4))
        self.assertIn("HELD_ARTIFACT_MARKER", request_text(executor, 4))
        fresh_request = json.loads(request_text(executor, 4))
        fresh_packet = json.loads(fresh_request[1]["content"])
        self.assertEqual(fresh_packet["instruction"], "step 1. Place the object")

    async def test_revision_keeps_the_session_and_sends_only_the_plan(self):
        reason = "Observation 2 shows that the object is already held."
        record, env, planner, executor = await self.trial(
            [initial_plan(), planner_reply("UPDATED_ROUTE", thinking=reason)],
            [tool_reply("act", action="take object"),
             tool_reply("request_help", summary="REVISION_REPORT_MARKER", evidence_refs=[2],
                        state_updates=[{"key": "artifact", "value": "HELD_STATE_MARKER", "evidence_refs": [2]}]),
             tool_reply("act", action="put object on shelf")],
        )
        self.assertEqual(env.actions, ["take object", "put object on shelf"])
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(len(events(record, "stage_started")), 1)
        self.assertIn("HELD_STATE_MARKER", request_text(planner, 1))
        executor_request = json.loads(request_text(executor, 2))
        guidance = next(msg for msg in executor_request if msg.get("tool_call_id") == "test-request_help")
        self.assertEqual(json.loads(guidance["content"])["instruction"], "step 1. UPDATED_ROUTE")
        self.assertIn("REVISION_REPORT_MARKER", request_text(executor, 2))
        self.assertIn("HELD_STATE_MARKER", request_text(executor, 2))
        self.assertNotIn(reason, request_text(executor, 2))
        self.assertNotIn("<thinking>", request_text(executor, 2))
        initial, revision = events(record, "planner_decision")
        self.assertEqual(initial["plan_update"]["kind"], "initial")
        self.assertEqual(revision["plan_update"], {"kind": "revision", "steps": ["UPDATED_ROUTE"], "reason": reason})
        self.assertEqual(revision["report_event_id"], events(record, "executor_report")[0]["event_id"])

    async def test_planner_limit_stops_help_before_another_request(self):
        record, env, planner, executor = await self.trial(
            [initial_plan()],
            [tool_reply("request_help", summary="No relevant observation yet.")], planner_limit=1,
        )
        self.assertFalse(record["outcome"]["success"])
        self.assertEqual(record["outcome"]["reason"], "planner_budget")
        planner.assert_awaited_once()
        executor.assert_awaited_once()
        self.assertEqual(env.actions, [])

    async def test_report_with_invisible_evidence_is_rejected_before_writing_any_state(self):
        record, env, planner, _ = await self.trial(
            [initial_plan(), planner_reply("Place the object")],
            [tool_reply("act", action="take object"),
             tool_reply("complete_stage", summary="Collected it.", evidence_refs=[2]),
             tool_reply("request_help", summary="A new problem.", state_updates=[
                 {"key": "artifact", "value": "A visible observation.", "evidence_refs": [2]},
                 {"key": "location", "value": "An observation from the old session.", "evidence_refs": [1]},
             ])],
        )
        self.assertEqual(env.actions, ["take object"])
        self.assertEqual(planner.await_count, 2)
        self.assertEqual(record["outcome"]["reason"], "protocol_error")
        self.assertEqual(events(record, "decision_error")[0]["error"], "unknown_evidence_ref")
        self.assertEqual(record["environment_state"], {})

    async def test_context_window_drops_a_complete_turn_and_its_evidence_reference(self):
        def count_tokens(payload):
            return 10 + sum(message["role"] in {"assistant", "tool"} for message in payload["messages"])

        record, env, _, executor = await self.trial(
            [initial_plan()],
            [tool_reply("act", action="inspect box"), tool_reply("act", action="take object"),
             tool_reply("act", action="put object on shelf")],
            context_window={"max_input_tokens": 12, "count_tokens": count_tokens},
        )
        self.assertTrue(record["outcome"]["success"])
        self.assertEqual(env.actions, ["inspect box", "take object", "put object on shelf"])
        metadata = events(record, "model_call", role="executor")[-1]["context_window"]
        self.assertEqual(metadata["kept_observation_ids"], [1, 3])
        self.assertEqual(metadata["dropped_observation_ids"], [2])
        self.assertNotIn("inspect box", request_text(executor, 2))
        self.assertIn("take object", request_text(executor, 2))

    async def test_missing_or_empty_plan_does_not_dispatch_executor(self):
        for text in ("<thinking>Only notes.</thinking>", "<plan>  </plan>", "<plan>step 1. Collect the object"):
            with self.subTest(text=text):
                record, env, _, executor = await self.trial([reply(text)], [])
                self.assertEqual(record["outcome"]["reason"], "protocol_error")
                self.assertEqual(events(record, "decision_error")[0]["error"], "missing_plan")
                self.assertEqual(events(record, "stage_started"), [])
                self.assertEqual(env.actions, [])
                executor.assert_not_awaited()
