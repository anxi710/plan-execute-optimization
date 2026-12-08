"""Parse plans from Planner replies."""

import re


def extract_plan(text, *, require_tags=False):
    match = re.search(r"<plan>(.*?)</plan>", text, flags=re.DOTALL | re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return "" if require_tags else text.strip()
