"""Default Executor instruction and fixed-plan template for ALFWorld."""

from .templates import EXECUTOR_ACTION_RULES, REPLANNING_GUIDANCE


EXECUTOR_PROMPT = (
    "Complete the household task using the observations and current Available actions supplied by the environment."
    + EXECUTOR_ACTION_RULES
)

PLANNER_TEMPLATE = """Generate a high-level global plan for the household task{task_section}

Organize the work into abstract subgoals. Do not assume unobserved objects or conditions.
Leave concrete environment commands and local execution choices to the Executor."""

REPLANNER_TEMPLATE = "Revise the plan for the household task." + REPLANNING_GUIDANCE
