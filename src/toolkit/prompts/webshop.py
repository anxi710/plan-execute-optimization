"""Default Executor instruction and fixed-plan template for WebShop."""

from .templates import REPLANNING_GUIDANCE


EXECUTOR_PROMPT = """Complete the shopping task using the observations and current Available actions supplied by the environment.
Choose an interaction from the current page's list. Replace a keywords placeholder with a task-relevant query.
Verify product requirements before purchasing. An available interaction does not guarantee that the item meets the goal.

Write exactly one nonempty Action: <command> line per turn unless you call the available request_help tool.
You may include a brief Thought: line before it. Thought is reasoning text, not an environment command.

If local checks cannot resolve a blocker, call request_help instead of writing an Action line.
Describe what you tried and what you observed. You can quote short excerpts from the observations as evidence."""

PLANNER_TEMPLATE = """Generate a high-level global plan for the shopping task{task_section}

Organize the work into abstract subgoals.
Do not assume a particular product ID or option before inspecting the page.
Leave concrete page interactions and local execution choices to the Executor."""

REPLANNER_TEMPLATE = "Revise the plan for the shopping task." + REPLANNING_GUIDANCE
