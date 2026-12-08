"""Default Executor instruction and fixed-plan template for ALFWorld."""

from .templates import REPLANNING_GUIDANCE


EXECUTOR_PROMPT = """Complete the household task using the observations and current Available actions supplied by the environment.

Write exactly one nonempty Action: <command> line per turn unless you call the available request_help tool.
You may include a brief Thought: line before it. Thought is reasoning text, not an environment command.

If local checks cannot resolve a blocker, call request_help instead of writing an Action line.
Describe what you tried and what you observed. You can quote short excerpts from the observations as evidence."""

PLANNER_TEMPLATE = """Generate a high-level global plan for the household task{task_section}

Organize the work into abstract subgoals. Do not assume unobserved objects or conditions.
Leave concrete environment commands and local execution choices to the Executor."""

REPLANNER_TEMPLATE = "Revise the plan for the household task." + REPLANNING_GUIDANCE
