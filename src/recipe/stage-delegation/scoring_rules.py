"""Fixed first-message guidance for matched Executor-only conditions."""

RULE_CONDITIONS = ("rules-only", "rules-mpo")
FOCUS_PREFIXES = ("put a clean ", "put a cool ")
SCORING_RULES = (
    "For a goal that asks for a clean or cool object, the score checks the state of the same object that is placed. "
    "Cleaning the object with a sinkbasin sets its clean state. Cooling the object with a fridge sets its cool state. "
    'Placing the object alone does not set either state. An examine response that describes an object as "normal" '
    "does not certify either state."
)

SCIWORLD_OPERATION_HINTS = (
    'When the task says to focus on an object, use the matching "focus on ..." action at the stated stage '
    'and in the stated order. Looking at, picking up, or using the object is a separate action. '
    'Distinguish the requested substance or object from its container. Focusing on another object or at the '
    'wrong stage can end the task. If "teleport to ..." appears in Available actions, it moves you directly '
    'to the named location. For decisions that depend on a measurement or observation, use the observed '
    "result and the condition given in the task."
)
