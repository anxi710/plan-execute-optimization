"""Run serial stage delegation over a persistent native environment."""

import re

from toolkit.envs.base import BaseEnv
from toolkit.models.context import ContextRecord, ContextWindow, ContextWindowExceeded
from toolkit.prompts import extract_plan, render_planner_prompt, render_replanner_prompt
from toolkit.prompts.templates import REQUEST_HELP_DESCRIPTION, with_replan_action, without_executor_help
from toolkit.rollout.log import EventLog
from toolkit.rollout.session import RolloutSession

from .tools import FunctionTool, ToolProtocolError, invoke_tool, require_text


STAGE_PROTOCOL = "stage-delegation-v0.5"

_PLAN_STEP = re.compile(
    r"^[ \t]*(?:(?:step[ \t]*)?\d+[.):][ \t]*|step[ \t]*\d+[ \t]+)",
    re.IGNORECASE | re.MULTILINE,
)
_THINK_BLOCK = re.compile(r"<think>(.*?)</think>", re.DOTALL | re.IGNORECASE)
_PLAN_TAG = re.compile(r"</?plan>", re.IGNORECASE)
_KEEP_PLAN = re.compile(r"<plan>\s*KEEP\s*</plan>")
_KEEP_PLAN_WITH_EXTRA_CLOSE = re.compile(r"<plan>KEEP</plan>\s*</plan>")
_THOUGHT_LINE = re.compile(r"^Thought:[ \t]*(.*)$", re.MULTILINE)
_TEXT = {"type": "string", "minLength": 1}
_EVIDENCE = {"type": "array", "items": _TEXT, "description": "Exact excerpts from supporting observations."}
_HELP_PARAMETERS = {
    "type": "object",
    "properties": {
        "summary": _TEXT,
        "evidence": _EVIDENCE,
        "state_updates": {"type": "array", "items": {
            "type": "object",
            "properties": {"key": _TEXT, "value": _TEXT, "evidence": _EVIDENCE},
            "required": ["key", "value"],
            "additionalProperties": False,
        }},
    },
    "required": ["summary"],
    "additionalProperties": False,
}


def _user_message(**sections):
    content = "\n".join(f"<{tag}>\n{text}\n</{tag}>" for tag, text in sections.items() if text is not None)
    return {"role": "user", "content": content}


def _is_keep_reply(text):
    outside_thought = [part for part in _THINK_BLOCK.split(text)[::2] if part.strip()]
    if len(outside_thought) == 1 and _KEEP_PLAN_WITH_EXTRA_CLOSE.fullmatch(outside_thought[0].strip()):
        return True
    return (sum(len(_PLAN_TAG.findall(part)) for part in outside_thought) == 2
            and any(_KEEP_PLAN.search(part) for part in outside_thought))


class StageDelegationRun:
    """Keep one Executor session with on-demand plan updates."""

    def __init__(self, env, planner, executor, goal, benchmark, workspace_id, executor_limit, planner_limit, save,
                 context_window, replan_mode):
        self.goal = goal
        self.planning_enabled = planner is not None
        self.replan_mode = replan_mode if self.planning_enabled else None
        if self.planning_enabled:
            self.planner_prompt = render_planner_prompt(benchmark)
            self.replanner_prompt = render_replanner_prompt(benchmark)
        self.executor_limit = executor_limit
        self.planner_limit = planner_limit
        self.executor_call_limit = 2 * executor_limit + (planner_limit or 0)
        self.stage_id = 0
        self.stage = {"stage_objective": goal, "completion_condition": "The environment confirms task completion."}
        self.previous_plan = ""
        self.latest_replan_id = None
        self.environment_state = {}
        self.observations = {}
        self.visible_observations = set()
        self.executor_context = {}
        self.windows = {role: ContextWindow(**(context_window or {})) for role in ("planner", "executor")}
        self.stop_reason = None
        self.record = {
            "mode": "stage-delegation" if self.planning_enabled else "executor-only",
            "protocol_version": STAGE_PROTOCOL, "workspace_id": workspace_id,
            "replan_mode": self.replan_mode,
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
            FunctionTool(
                "request_help",
                REQUEST_HELP_DESCRIPTION,
                _HELP_PARAMETERS,
                self._request_help,
            ),
        ] if self.replan_mode == "tool" else []

    def _executor_message(self, actions, *, task=None, observation=None, scoring_rules=None, plan=None):
        candidates = list(actions or ())
        if self.replan_mode == "action":
            candidates.append("replan")
        return _user_message(task=task, observation=observation, scoring_rules=scoring_rules, plan=plan,
                             available_actions="\n".join(candidates))

    def _remaining(self):
        return self.executor_limit - self.session.state.steps

    def _initial_scene(self):
        observation = self.observations[1]["observation"].removeprefix(f"{self.goal}\n\n")
        scene = observation.removeprefix("Observation: ").strip()
        return "" if scene == self.goal else scene

    def _observation(self, event):
        identifier = len(self.observations) + 1
        self.observations[identifier] = {"observation_id": identifier, "observation": event["observation"]}
        if event.get("action") is not None:
            self.observations[identifier]["action"] = event["action"]
        return self.observations[identifier]

    def _observation_text(self, ref):
        if ref == 1:
            return self._initial_scene()
        return self.observations[ref]["observation"].removeprefix("Observation: ")

    def _match_evidence(self, fields):
        evidence = fields.get("evidence", [])
        if not isinstance(evidence, list):
            raise ToolProtocolError("invalid_evidence")
        excerpts = [require_text(item, "evidence_excerpt") for item in evidence]
        return {ref for ref in self.visible_observations
                if any(excerpt in self._observation_text(ref) for excerpt in excerpts)}

    def _render_evidence(self, refs):
        entries = []
        for ref in sorted(refs):
            observation = self._observation_text(ref)
            action = self.observations[ref].get("action")
            if action is None:
                entries.append(f"#{ref} Observation: {observation}")
            else:
                entries.append(f"#{ref} Action: {action}\nObservation: {observation}")
        return "\n\n".join(entries)

    @staticmethod
    def _state_observation_refs(entries):
        return {ref for item in entries.values() for ref in item["evidence_refs"]}

    def _commit_report(self, fields):
        summary = require_text(fields.get("summary"), "summary")
        refs = self._match_evidence(fields) or self.visible_observations
        updates = fields.get("state_updates", [])
        if not isinstance(updates, list) or any(not isinstance(item, dict) for item in updates):
            raise ToolProtocolError("invalid_state_updates")
        changes = {}
        for item in updates:
            key = require_text(item.get("key"), "state_key")
            if key in changes:
                raise ToolProtocolError("duplicate_state_key")
            value = require_text(item.get("value"), "state_value")
            sources = sorted(self._match_evidence(item))
            previous = self.environment_state.get(key)
            if not sources and previous and previous["status"] == "evidence_linked":
                changes[key] = {**previous, "pending_claim": value}
            else:
                changes[key] = {"value": value, "status": "evidence_linked" if sources else "pending",
                                "evidence_refs": sources}
        if changes:
            self.environment_state.update(changes)
            self.log.emit("environment_state_updated", updates=changes)
        refs = refs | self._state_observation_refs(changes)
        return {"summary": summary, "evidence_refs": sorted(refs), "state_updates": changes}

    async def _plan(self, trigger, report=None, *, report_event_id=None):
        if self.planner_limit is not None and self.session.attempts["planner"] >= self.planner_limit:
            self.stop_reason = "planner_budget"
            return None
        if trigger == "initial":
            prompt = self.planner_prompt
            user = _user_message(task=self.goal, observation=self._initial_scene())
        else:
            refs = self._state_observation_refs(self.environment_state) | set(report["evidence_refs"])
            help_request = report["summary"]
            if report["state_updates"]:
                claims = "\n".join(f"- {key}: {item.get('pending_claim', item['value'])}"
                                   for key, item in report["state_updates"].items())
                help_request += f"\n\nReported state:\n{claims}"
            prompt = self.replanner_prompt
            user = _user_message(task=self.goal, help_request=help_request,
                                 evidence=self._render_evidence(refs), previous_plan=self.previous_plan)
        messages = [{"role": "system", "content": prompt}, user]
        event = await self._call("planner", lambda _: messages)
        response = event["response"]
        if response.get("finish_reason") == "length":
            raise ToolProtocolError("truncated_response")
        if response.get("tool_calls"):
            raise ToolProtocolError("unavailable_tool")
        text = require_text(response.get("text"), "plan")
        candidate = _THINK_BLOCK.sub("", extract_plan(text))
        first_step = _PLAN_STEP.search(candidate)
        keep_plan = trigger == "request_help" and _is_keep_reply(text)
        if keep_plan:
            instruction = self.previous_plan
        else:
            instruction = require_text(candidate[first_step.start():] if first_step else "", "plan")
        decision = "continue" if trigger == "request_help" else "dispatch"
        selected = self.environment_state
        entry = {"decision": decision, "instruction": instruction, "state_refs": list(selected),
                 "model_event_id": event["event_id"]}
        if report_event_id is not None:
            entry["report_event_id"] = report_event_id
        if keep_plan:
            entry["plan_action"] = "keep"
        if instruction != self.previous_plan:
            steps = [part.strip() for part in _PLAN_STEP.split(instruction) if part.strip()]
            update = {"kind": "initial" if trigger == "initial" else "revision", "steps": steps or [instruction]}
            thinking = _THINK_BLOCK.search(text)
            if trigger != "initial" and thinking and thinking[1].strip():
                update["reason"] = thinking[1].strip()
            entry["plan_update"] = update
            self.previous_plan = instruction
        if decision == "dispatch":
            self.log.emit("planner_decision", **entry, next_stage_id=self.stage_id + 1, stage=self.stage)
            self._start_stage(instruction)
            return None
        self.log.emit("planner_decision", **entry)
        if keep_plan:
            return ("Keep the current plan. Choose the next action using the latest observation and available actions."
                    f"\n\n{instruction}")
        return instruction

    def _start_stage(self, instruction, scoring_rules=None):
        self.stage_id += 1
        current = len(self.observations)
        observation = self._initial_scene() or None
        system_prompt = self.session.env.instruction
        if not self.planning_enabled:
            system_prompt = without_executor_help(system_prompt)
        elif self.replan_mode == "action":
            system_prompt = with_replan_action(system_prompt)
        messages = [
            {"role": "system", "content": system_prompt},
            self._executor_message(self.session.env.get_available_actions(), task=self.goal,
                                   observation=observation, scoring_rules=scoring_rules, plan=instruction),
        ]
        refs = (current,) if observation else ()
        self.executor_context = {0: (ContextRecord(0, "", refs), messages)}
        self.log.emit("stage_started", stage=self.stage, state_refs=list(self.environment_state),
                      remaining_environment_steps=self._remaining(), observation_id=current)

    def _record_feedback(self, event, feedback, refs=(), *, tool=None):
        response = event["response"]
        identifier = event["event_id"]
        assistant = {"role": "assistant", "content": response.get("text")}
        if tool is None:
            assistant["content"] = assistant["content"] or ""
        else:
            assistant["tool_calls"] = response["tool_calls"]
            feedback = {"role": "tool", "content": feedback, "tool_call_id": tool["id"]}
        self.executor_context[identifier] = (ContextRecord(identifier, "", tuple(refs)), [assistant, feedback])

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
        records = [record for record, _ in self.executor_context.values()]
        latest = len(self.observations)
        protected = {0, records[-1].record_id, next(
            (record.record_id for record in reversed(records) if latest in record.observation_ids), 0,
        )}
        if self.latest_replan_id is not None:
            protected.add(self.latest_replan_id)

        def render(selected):
            return [message for record in selected for message in self.executor_context[record.record_id][1]]

        options = {"tools": [tool.schema for tool in self.tools]} if self.tools else {}
        return await self._call("executor", render, records, protected, **options)

    async def _act(self, event):
        if self.replan_mode == "action" and await self._try_replan_action(event):
            return
        result = await self.session.step(call=event)
        observation = result["observation"]
        refs = ()
        if result["dispatched"]:
            identifier = self._observation(result)["observation_id"]
            result["observation_id"] = identifier
            self.log.flush()
            refs = (identifier,)
        feedback = self._executor_message(result.get("available_actions"),
                                          observation=observation.removeprefix("Observation: "))
        self._record_feedback(event, feedback, refs)

    async def _try_replan_action(self, event):
        text = event["response"].get("text")
        if not isinstance(text, str):
            return False
        try:
            action = BaseEnv.parse_action(text)
        except ValueError:
            return False
        if action != "replan":
            return False
        thought = _THOUGHT_LINE.search(text)
        summary = thought[1].strip() if thought else ""
        await self._request_help(event, None, {"summary": summary or "The Executor did not describe a blocker."},
                                 summary_provided=bool(summary))
        return True

    async def _request_help(self, event, tool, fields, *, summary_provided=True):
        report = self._commit_report(fields)
        report_event = self.log.emit("executor_report", report_kind="request_help", model_event_id=event["event_id"],
                                     replan_mode=self.replan_mode, summary_provided=summary_provided,
                                     environment_steps=self.session.state.steps, **report)
        self.stop_reason = self._termination()
        if self.stop_reason is not None:
            return
        plan = await self._plan("request_help", report, report_event_id=report_event["event_id"])
        if plan is not None:
            feedback = plan if tool else self._executor_message(self.session.env.get_available_actions(), plan=plan)
            self.latest_replan_id = event["event_id"]
            self._record_feedback(event, feedback, tool=tool)

    def _termination(self):
        state = self.session.state
        if state.finished and state.terminate_reason != "max_steps":
            return "environment_limit" if state.terminate_reason == "max_error_steps" else "task_finish"
        if self._remaining() <= 0 or state.finished:
            return "executor_budget"
        if self.session.attempts["executor"] >= self.executor_call_limit:
            return "executor_call_budget"
        return None

    async def run(self, initial_plan=None, scoring_rules=None):
        try:
            self.session.reset()
            initial = self.log.emit("initial_observation", observation=self.session.env.initial_observation,
                                    observation_id=1)
            self._observation(initial)
            self.stop_reason = self._termination()
            if self.stop_reason is None:
                if self.planning_enabled:
                    await self._plan("initial")
                else:
                    self._start_stage(initial_plan, scoring_rules)
            while self.stop_reason is None:
                call = await self._executor_call()
                response = call["response"]
                if response.get("finish_reason") == "length":
                    raise ToolProtocolError("truncated_response")
                if response.get("tool_calls"):
                    if re.search(r"^Action:", (response.get("text") or "").strip(), flags=re.MULTILINE):
                        raise ToolProtocolError("action_and_help")
                    await invoke_tool(call, self.tools)
                else:
                    await self._act(call)
                self.stop_reason = self.stop_reason or self._termination()
        except Exception as error:
            is_protocol_error = isinstance(error, ToolProtocolError)
            self.stop_reason = "protocol_error" if is_protocol_error else "runtime_error"
            self.log.emit("decision_error" if is_protocol_error else "runtime_error",
                          error=str(error) if is_protocol_error else type(error).__name__)
        state = self.session.state
        steps = state.steps + sum(event.get("dispatched") is True for event in self.log.events
                                  if event["type"] == "tool_error")
        scored = self.stop_reason not in ("protocol_error", "runtime_error")
        self.record["outcome"] = {"reason": self.stop_reason, "success": state.success if scored else None,
                                  "reward": state.reward if scored else None}
        self.log.emit("stop", reason=self.stop_reason, real_environment_steps=steps,
                      attempts=self.session.attempts.copy())
        return self.record


async def run_stage_delegation(*, env, planner, executor, goal, benchmark, workspace_id, executor_limit,
                               save, planner_limit=None, context_window=None, replan_mode="action", initial_plan=None,
                               scoring_rules=None):
    """Run one Executor session with optional offline guidance in its first user turn."""
    if type(executor_limit) is not int or executor_limit < 1:
        raise ValueError("Environment action limit must be a positive integer")
    if planner_limit is not None and (type(planner_limit) is not int or planner_limit < 1):
        raise ValueError("Configured Planner call limit must be a positive integer")
    if planner is None and planner_limit is not None:
        raise ValueError("The unassisted control cannot have a Planner call limit")
    if initial_plan is not None and (planner is not None or not isinstance(initial_plan, str) or not initial_plan.strip()):
        raise ValueError("A fixed initial plan requires nonempty text and planner=None")
    if scoring_rules is not None and (planner is not None or not isinstance(scoring_rules, str) or not scoring_rules.strip()):
        raise ValueError("Initial scoring rules require nonempty text and planner=None")
    if planner is not None and replan_mode not in ("action", "tool"):
        raise ValueError("Replan mode must be 'action' or 'tool'")
    if getattr(env, "max_steps", executor_limit) < executor_limit:
        raise ValueError("Environment limits must permit the requested Executor budget")
    return await StageDelegationRun(
        env, planner, executor, goal, benchmark, workspace_id, executor_limit, planner_limit, save, context_window,
        replan_mode,
    ).run(initial_plan, scoring_rules)
