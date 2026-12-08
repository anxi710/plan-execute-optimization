"""Select and render prompt constants or explicit custom instruction files."""

from importlib import import_module
from pathlib import Path


BENCHMARKS = ("alfworld", "sciworld", "webshop")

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
        plan_instruction="Write KEEP alone inside the plan block to retain the previous plan. "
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


def render_executor_prompt(instruction: str, task: str) -> str:
    return f"{instruction}\n\n{task}"


def render_action_feedback(observation: str, actions: list[str]) -> str:
    """Append the environment's current action candidates to Executor feedback."""
    if not isinstance(actions, list) or any(not isinstance(action, str) for action in actions):
        raise ValueError("Environment actions must be a list of strings")
    return f"{observation}\nAvailable actions: {', '.join(actions)}"
