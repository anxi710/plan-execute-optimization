"""Select and render prompt constants or explicit custom instruction files."""

from importlib import import_module
from pathlib import Path


BENCHMARKS = ("alfworld", "sciworld", "webshop")

_HELP_EXCEPTION = " unless you call the available request_help tool"
_HELP_GUIDANCE = (
    "\n\nIf local checks cannot resolve a blocker, call request_help instead of writing an Action line.\n"
    "Describe what you tried and what you observed. You can quote short excerpts from the observations as evidence."
)
_HELP_BLOCKER = "after local attempts reveal a blocker that needs a high-level plan change. "
_HELP_DETAILS = (
    "Choose concrete actions and search locations yourself using the latest observation and available actions. "
    "If an object or a later action is absent from the current view, explore or check its prerequisites first. "
    "Report what you tried, what happened, and which part of the plan is blocked."
)
REQUEST_HELP_DESCRIPTION = f"Call {_HELP_BLOCKER}{_HELP_DETAILS}"
EXECUTOR_ACTION_RULES = (
    f"\n\nWrite exactly one nonempty Action: <command> line per turn{_HELP_EXCEPTION}.\n"
    "You may include a brief Thought: line before it. Thought is reasoning text, not an environment command."
    + _HELP_GUIDANCE
)

REPLANNING_GUIDANCE = """

Use the task, the previous plan, Executor's help request, and execution evidence.
Keep the plan when it is still feasible, when local exploration can resolve the issue, or when the evidence for a blocker is insufficient.
Revise the plan when the evidence shows that a high-level goal, prerequisite, or route needs to change.
Preserve work supported by observations and change only the remaining parts affected by the blocker.
Give high-level goals and strategy. Leave concrete commands and local search choices to the Executor."""

_FIXED_PLAN_RESPONSE_FORMAT = """

Format your response as follows:
<think>
reasoning process here.
</think>
<plan>
plan here.
</plan>"""

_STAGE_PLAN_RESPONSE_FORMAT = """

Use exactly these two blocks. {plan_instruction}
<think>
reasoning process here.
</think>
<plan>
plan here.
</plan>"""


def _benchmark_prompts(benchmark: str):
    if benchmark not in BENCHMARKS:
        raise KeyError(benchmark)
    return import_module(f".{benchmark}", package=__package__)


def render_planner_prompt(benchmark: str, task: str | None = None) -> str:
    task_section = "." if task is None else f":\n<task>\n{task}\n</task>"
    response_format = (_STAGE_PLAN_RESPONSE_FORMAT.format(plan_instruction="Write numbered steps inside the plan block.")
                       if task is None else _FIXED_PLAN_RESPONSE_FORMAT)
    return _benchmark_prompts(benchmark).PLANNER_TEMPLATE.format(task_section=task_section) + response_format


def render_replanner_prompt(benchmark: str) -> str:
    response_format = _STAGE_PLAN_RESPONSE_FORMAT.format(
        plan_instruction="Write KEEP alone inside the plan block as <plan>KEEP</plan> to retain the previous plan. "
                         "For a revision, write the complete remaining plan as numbered steps.",
    )
    return _benchmark_prompts(benchmark).REPLANNER_TEMPLATE + response_format


def resolve_executor_instruction_path(benchmark: str, config=None) -> str | None:
    """Resolve an explicit file override; None selects the built-in template."""
    if config is None:
        from ..utils.config import DEFAULT_CONFIG
        config = DEFAULT_CONFIG
    path = config["environments"][benchmark]["instruction_path"]
    if path is None:
        return None
    return str((Path(__file__).resolve().parents[2] / path).resolve())


def load_executor_instruction(benchmark: str, instruction_path: str | Path | None = None) -> str:
    if instruction_path is not None:
        return Path(instruction_path).read_text(encoding="utf-8")
    return _benchmark_prompts(benchmark).EXECUTOR_PROMPT


def without_executor_help(instruction: str) -> str:
    return instruction.replace(_HELP_EXCEPTION, "").replace(_HELP_GUIDANCE, "")


def with_replan_action(instruction: str) -> str:
    return (without_executor_help(instruction)
            + f"\n\nChoose Action: replan {_HELP_BLOCKER}{_HELP_DETAILS} Use the Thought: line for this report.")


def render_executor_prompt(instruction: str, task: str) -> str:
    return f"{instruction}\n\n{task}"


def render_action_feedback(observation: str, actions: list[str]) -> str:
    """Append the environment's current action candidates to Executor feedback."""
    if not isinstance(actions, list) or any(not isinstance(action, str) for action in actions):
        raise ValueError("Environment actions must be a list of strings")
    return f"{observation}\nAvailable actions: {', '.join(actions)}"
