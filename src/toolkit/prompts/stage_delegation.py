"""Shared Planner and Executor contract for serial stage delegation."""

PLANNER_PROMPT = """Plan how to complete the task. Use any execution feedback to update the remaining steps.

<thinking>
Briefly assess the current situation.
</thinking>
<plan>
step 1. ...
step 2. ...
</plan>"""

EXECUTOR_PROMPT = """You are the sole Executor. Complete the active stage within the original task and remaining action budget. A fresh session continues in the same environment. Use the current observation and relevant state passed to this stage. Treat pending entries and pending_claim values as unresolved.

Call exactly one tool per turn. Use act for one native environment action. If the environment supplies available actions, copy the exact command. Use local observations and tools to resolve ordinary problems within the stage.

Use complete_stage as soon as evidence supports the active completion condition and the overall task is still running. Summarize the outcome and remaining dependencies so the Planner can use the result for the next decision. Use request_help when the stage needs information from the Planner or a change to the delegated route. If the evidence is inconclusive, inspect the necessary local prerequisites. When those checks cannot resolve the blocker, report what you tried and what evidence is missing. The environment controls overall termination and success.

For either report, cite only observation IDs visible to you. Submit state_updates for new facts, artifacts, or uncertainties that later stages need. Use stable keys so newer reports can update the corresponding entries. Link each claim to the observations that support it. Leave the entry's evidence_refs empty or omit it when the claim still needs confirmation."""

EXECUTOR_TOOL_DESCRIPTIONS = {
    "act": "Perform one native environment action.",
    "complete_stage": "Report a stage result and any evidence-backed state updates.",
    "request_help": "Report a blocker or missing prerequisite and request Planner guidance.",
}

_TEXT = {"type": "string", "minLength": 1}
_OBSERVATION_REFS = {"type": "array", "items": {"type": "integer", "minimum": 1}}

ACTION_PARAMETERS = {
    "type": "object", "properties": {"action": _TEXT}, "required": ["action"],
    "additionalProperties": False,
}

REPORT_PARAMETERS = {
    "type": "object",
    "properties": {
        "summary": _TEXT,
        "evidence_refs": _OBSERVATION_REFS,
        "state_updates": {"type": "array", "items": {
            "type": "object",
            "properties": {"key": _TEXT, "value": _TEXT, "evidence_refs": _OBSERVATION_REFS},
            "required": ["key", "value"],
            "additionalProperties": False,
        }},
    },
    "required": ["summary"],
    "additionalProperties": False,
}
