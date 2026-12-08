"""Run serial stage delegation over a persistent native environment."""

import json
import re
from functools import partial

from toolkit.models.context import ContextRecord, ContextWindow, ContextWindowExceeded
from toolkit.prompts.plans import extract_plan
from toolkit.prompts.stage_delegation import (
    ACTION_PARAMETERS, EXECUTOR_PROMPT, EXECUTOR_TOOL_DESCRIPTIONS, PLANNER_PROMPT, REPORT_PARAMETERS,
)
from toolkit.rollout.log import EventLog
from toolkit.rollout.session import RolloutSession

from .tools import (
    FunctionTool, ToolProtocolError, invoke_tool, protocol_error_name, require_text, validate_evidence_refs,
)


STAGE_PROTOCOL = "stage-delegation-v0.3"


def _message(role, payload):
    return {"role": role, "content": json.dumps(payload, ensure_ascii=False)}


class StageDelegationRun:
    """Persist evidence and environment state while replacing only Executor context."""

    def __init__(self, env, planner, executor, goal, workspace_id, executor_limit, planner_limit, save, context_window):
        self.goal = goal
        self.executor_limit = executor_limit
        self.planner_limit = planner_limit
        self.executor_call_limit = 2 * executor_limit + planner_limit
        self.stage = None
        self.stage_id = 0
        self.remaining_plan = ""
        self.environment_state = {}
        self.observations = {}
        self.visible_observations = set()
        self.executor_context = {}
        self.windows = {role: ContextWindow(**(context_window or {})) for role in ("planner", "executor")}
        self.stage_history = []
        self.stop_reason = None
        self.record = {
            "mode": "stage-delegation", "protocol_version": STAGE_PROTOCOL, "workspace_id": workspace_id,
            "goal": goal, "environment_state": self.environment_state, "events": [], "outcome": None,
            "context_window": {"max_input_tokens": self.windows["executor"].max_input_tokens},
            "budgets": {"executor_limit": executor_limit, "planner_limit": planner_limit,
                        "executor_call_limit": self.executor_call_limit},
        }
        self.log = EventLog(self.record["events"], context=lambda: {"stage_id": self.stage_id},
                            save=lambda: save(self.record))
        self.session = RolloutSession(env, {"planner": planner, "executor": executor}, log=self.log,
                                      count_dispatched=True)
        self.tools = [
            FunctionTool("act", EXECUTOR_TOOL_DESCRIPTIONS["act"], ACTION_PARAMETERS, self._act),
            FunctionTool("complete_stage", EXECUTOR_TOOL_DESCRIPTIONS["complete_stage"],
                         REPORT_PARAMETERS, partial(self._report, kind="complete_stage")),
            FunctionTool("request_help", EXECUTOR_TOOL_DESCRIPTIONS["request_help"],
                         REPORT_PARAMETERS, partial(self._report, kind="request_help")),
        ]

    def _remaining(self):
        return self.executor_limit - self.session.state.steps

    def _observation(self, event):
        identifier = len(self.observations) + 1
        self.observations[identifier] = {"observation_id": identifier, "observation": event["observation"]}
        if event.get("action") is not None:
            self.observations[identifier]["action"] = event["action"]
        return self.observations[identifier]

    def _evidence(self, refs):
        return [self.observations[ref] for ref in sorted(set(refs))]

    @staticmethod
    def _state_observation_refs(entries):
        return {ref for item in entries.values() for ref in item["evidence_refs"]}

    def _commit_report(self, fields):
        summary = require_text(fields.get("summary"), "summary")
        refs = validate_evidence_refs(fields, self.visible_observations)
        updates = fields.get("state_updates", [])
        if not isinstance(updates, list) or any(not isinstance(item, dict) for item in updates):
            raise ToolProtocolError("invalid_state_updates")
        changes = {}
        for item in updates:
            key = require_text(item.get("key"), "state_key")
            if key in changes:
                raise ToolProtocolError("duplicate_state_key")
            value = require_text(item.get("value"), "state_value")
            sources = validate_evidence_refs(item, self.visible_observations)
            previous = self.environment_state.get(key)
            if not sources and previous and previous["status"] == "evidence_linked":
                changes[key] = {**previous, "pending_claim": value}
            else:
                changes[key] = {"value": value, "status": "evidence_linked" if sources else "pending",
                                "evidence_refs": sources}
        if changes:
            self.environment_state.update(changes)
            self.log.emit("environment_state_updated", updates=changes)
        return {"summary": summary, "evidence_refs": refs, "state_updates": changes}

    async def _plan(self, trigger, report=None, *, report_event_id=None):
        if self.session.attempts["planner"] >= self.planner_limit:
            self.stop_reason = "planner_budget"
            return None
        refs = self._state_observation_refs(self.environment_state) | {1}
        if report:
            refs.update(report["evidence_refs"])
        payload = {
            "task_goal": self.goal, "trigger": trigger, "active_stage": self.stage,
            "remaining_plan": self.remaining_plan,
            "remaining_environment_steps": self._remaining(), "environment_state": self.environment_state,
            "report": report, "evidence": self._evidence(refs), "stage_history": self.stage_history,
        }
        messages = [
            {"role": "system", "content": PLANNER_PROMPT},
            _message("user", payload),
        ]
        event = await self._call("planner", lambda _: messages)
        response = event["response"]
        if response.get("finish_reason") == "length":
            raise ToolProtocolError("truncated_response")
        if response.get("tool_calls"):
            raise ToolProtocolError("unavailable_tool")
        text = require_text(response.get("text"), "plan")
        instruction = require_text(extract_plan(text, require_tags=True), "plan")
        decision = "continue" if trigger == "request_help" else "dispatch"
        selected = self.environment_state
        entry = {"decision": decision, "instruction": instruction, "state_refs": list(selected),
                 "model_event_id": event["event_id"]}
        if report_event_id is not None:
            entry["report_event_id"] = report_event_id
        if instruction != self.remaining_plan:
            parts = re.split(r"^[ \t]*(?:step[ \t]+)?\d+[.):][ \t]*", instruction,
                             flags=re.IGNORECASE | re.MULTILINE)
            steps = [part.strip() for part in parts if part.strip()]
            update = {"kind": "initial" if trigger == "initial" else "revision", "steps": steps or [instruction]}
            thinking = re.search(r"<thinking>(.*?)</thinking>", text, flags=re.DOTALL | re.IGNORECASE)
            if trigger != "initial" and thinking and thinking[1].strip():
                update["reason"] = thinking[1].strip()
            entry["plan_update"] = update
            self.remaining_plan = instruction
        if decision == "dispatch":
            stage = {"stage_objective": self.goal, "completion_condition": "The environment confirms task completion."}
            self.log.emit("planner_decision", **entry, next_stage_id=self.stage_id + 1, stage=stage)
            self._start_stage(stage, instruction, selected)
            return None
        self.log.emit("planner_decision", **entry)
        refs = set(report["evidence_refs"]) | self._state_observation_refs(selected)
        return {"planner_decision": decision, "instruction": instruction,
                "environment_state": selected, "evidence": self._evidence(refs)}

    def _start_stage(self, stage, instruction, selected):
        self.stage = stage
        self.stage_id += 1
        current = len(self.observations)
        refs = self._state_observation_refs(selected) | {current}
        messages = [
            {"role": "system", "content": EXECUTOR_PROMPT},
            _message("user", {"task_goal": self.goal, "stage_id": self.stage_id, "stage": stage,
                               "instruction": instruction, "environment_state": selected,
                               "current_observation": self.observations[current],
                               "evidence": self._evidence(refs - {current})}),
        ]
        self.executor_context = {0: (ContextRecord(0, "", tuple(sorted(refs))), messages)}
        self.log.emit("stage_started", stage=stage, state_refs=list(selected),
                      remaining_environment_steps=self._remaining(), observation_id=current)

    def _tool_result(self, event, tool, result, refs=()):
        response = event["response"]
        messages = [
            {"role": "assistant", "content": response.get("text"), "tool_calls": response["tool_calls"]},
            {**_message("tool", result), "tool_call_id": tool["id"]},
        ]
        identifier = event["event_id"]
        self.executor_context[identifier] = (ContextRecord(identifier, "", tuple(refs)), messages)

    async def _call(self, role, render, records=(), protected=(), **options):
        window = self.windows[role]
        try:
            messages, metadata, visible = window.prepare(records, render, protected=protected,
                                                         model_options=options)
        except ContextWindowExceeded as error:
            self.log.emit("context_window_error", role=role, context_window=error.metadata,
                          messages=error.messages, dispatched=False)
            raise
        if role == "executor":
            self.visible_observations = visible
        event = await self.session.call(role, messages, context_metadata=metadata, **options)
        window.observe(event["context_window"], event["response"].get("usage"))
        self.log.flush()
        return event

    async def _executor_call(self):
        options = {"remaining_environment_steps": self._remaining()}
        available = self.session.env.get_available_actions()
        if available is not None:
            options["available_actions"] = available
        records = [record for record, _ in self.executor_context.values()]
        latest = len(self.observations)
        protected = {0, records[-1].record_id, next(
            record.record_id for record in reversed(records) if latest in record.observation_ids
        )}

        def render(selected):
            messages = [message for record in selected for message in self.executor_context[record.record_id][1]]
            return [*messages, _message("user", options)]

        return await self._call("executor", render, records, protected, tools=[tool.schema for tool in self.tools])

    async def _act(self, event, tool, fields):
        action = require_text(fields.get("action"), "action")
        if len(action.splitlines()) != 1:
            raise ToolProtocolError("invalid_action")
        result = await self.session.step(call={"event_id": event["event_id"],
                                               "response": {"text": f"Action: {action}"}})
        if result["dispatched"]:
            observation = self._observation(result)
            result["observation_id"] = observation["observation_id"]
            self.log.flush()
        else:
            observation = {"observation": result["observation"]}
        refs = (observation["observation_id"],) if result["dispatched"] else ()
        self._tool_result(event, tool, {**observation, "valid": result["valid"]}, refs)

    async def _report(self, event, tool, fields, *, kind):
        report = self._commit_report(fields)
        report_event = self.log.emit("executor_report", report_kind=kind, model_event_id=event["event_id"], **report)
        if kind == "complete_stage":
            self.stage_history.append({"stage_id": self.stage_id, "stage": self.stage,
                                       "status": "reported_complete", "summary": report["summary"]})
        self.stop_reason = self._termination()
        if self.stop_reason is not None:
            return
        guidance = await self._plan(kind, report, report_event_id=report_event["event_id"])
        if guidance is not None:
            self._tool_result(event, tool, guidance, (item["observation_id"] for item in guidance["evidence"]))

    def _termination(self):
        state = self.session.state
        if state.finished and state.terminate_reason != "max_steps":
            return "environment_limit" if state.terminate_reason == "max_error_steps" else "task_finish"
        if self._remaining() <= 0 or state.finished:
            return "executor_budget"
        if self.session.attempts["executor"] >= self.executor_call_limit:
            return "executor_call_budget"
        return None

    async def run(self):
        try:
            self.session.reset()
            initial = self.log.emit("initial_observation", observation=self.session.env.initial_observation,
                                    observation_id=1)
            self._observation(initial)
            self.stop_reason = self._termination()
            if self.stop_reason is None:
                await self._plan("initial")
            while self.stop_reason is None:
                call = await self._executor_call()
                await invoke_tool(call, self.tools)
                self.stop_reason = self.stop_reason or self._termination()
        except Exception as error:
            self.stop_reason = "protocol_error" if isinstance(error, ToolProtocolError) else "runtime_error"
            self.log.emit("decision_error" if self.stop_reason == "protocol_error" else "runtime_error",
                          error=protocol_error_name(error))
        state = self.session.state
        steps = state.steps + sum(event.get("dispatched") is True for event in self.log.events
                                  if event["type"] == "tool_error")
        scored = self.stop_reason not in ("protocol_error", "runtime_error")
        self.record["outcome"] = {"reason": self.stop_reason, "success": state.success if scored else None,
                                  "reward": state.reward if scored else None}
        self.log.emit("stop", reason=self.stop_reason, real_environment_steps=steps,
                      attempts=self.session.attempts.copy())
        return self.record


async def run_stage_delegation(*, env, planner, executor, goal, workspace_id, executor_limit, planner_limit, save,
                               context_window=None):
    """Run the v0.3 protocol with one Planner and one fixed Executor."""
    for limit in (executor_limit, planner_limit):
        if type(limit) is not int or limit < 1:
            raise ValueError("Stage delegation budgets must be positive integers")
    if getattr(env, "max_steps", executor_limit) < executor_limit:
        raise ValueError("Environment limits must permit the requested Executor budget")
    return await StageDelegationRun(
        env, planner, executor, goal, workspace_id, executor_limit, planner_limit, save, context_window,
    ).run()
