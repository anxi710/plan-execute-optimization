"""Default Executor instruction and fixed-plan template for WebShop."""

from .templates import EXECUTOR_ACTION_RULES, REPLANNING_GUIDANCE


EXECUTOR_PROMPT = """Complete the shopping task using the observations and current Available actions supplied by the environment.
Choose an interaction from the current page's list. Replace a keywords placeholder with a task-relevant query.
Verify product requirements before purchasing. An available interaction does not guarantee that the item meets the goal.""" + EXECUTOR_ACTION_RULES

PLANNER_TEMPLATE = """Generate a high-level global plan for the shopping task{task_section}

Organize the work into abstract subgoals.
Do not assume a particular product ID or option before inspecting the page.
Leave concrete page interactions and local execution choices to the Executor."""

REPLANNER_TEMPLATE = "Revise the plan for the shopping task." + REPLANNING_GUIDANCE
