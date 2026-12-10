"""Default Executor instruction and fixed-plan template for ScienceWorld."""

from .templates import EXECUTOR_ACTION_RULES, REPLANNING_GUIDANCE


EXECUTOR_PROMPT = """Complete the scientific task using the observations and current Available actions supplied by the environment.
Choose the next action from the current list. Use experimental observations to adjust local execution while preserving the task requirements.""" + EXECUTOR_ACTION_RULES

PLANNER_TEMPLATE = """Generate a high-level global plan for the scientific task{task_section}

Organize the experiment into abstract subgoals. Keep unverified assumptions separate from known facts.
Leave concrete environment commands and local execution choices to the Executor."""

REPLANNER_TEMPLATE = "Revise the plan for the scientific task." + REPLANNING_GUIDANCE
