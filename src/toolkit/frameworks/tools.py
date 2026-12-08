"""Bind tool declarations to their local execution handlers."""

import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass


class ToolProtocolError(ValueError):
    """A tool decision failed before dispatch."""


@dataclass(frozen=True)
class FunctionTool:
    """Keep the model-visible contract and its async handler together."""

    name: str
    description: str
    parameters: dict
    handler: Callable[[dict, dict, dict], Awaitable]

    @property
    def schema(self):
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": self.parameters,
        }}


async def invoke_tool(event, tools):
    """Validate one tool call and invoke a tool from the current request."""
    response = event["response"]
    if response.get("finish_reason") == "length":
        raise ToolProtocolError("truncated_response")
    calls = response.get("tool_calls")
    if not isinstance(calls, list) or len(calls) != 1:
        raise ToolProtocolError("expected_single_tool_call")
    call = calls[0]
    if not isinstance(call, dict) or call.get("type") != "function" or not isinstance(call.get("function"), dict):
        raise ToolProtocolError("invalid_tool_call")
    available = {tool.name: tool for tool in tools}
    name = call["function"].get("name")
    if not isinstance(name, str) or name not in available:
        raise ToolProtocolError("unavailable_tool")
    if not isinstance(call.get("id"), str) or not call["id"].strip():
        raise ToolProtocolError("missing_tool_call_id")
    try:
        fields = json.loads(call["function"].get("arguments"))
    except (TypeError, json.JSONDecodeError) as error:
        raise ToolProtocolError("invalid_tool_arguments") from error
    if not isinstance(fields, dict):
        raise ToolProtocolError("invalid_tool_arguments")
    return await available[name].handler(event, call, fields)


def parse_planner_json(event):
    response = event["response"]
    if response.get("finish_reason") == "length":
        raise ToolProtocolError("truncated_response")
    if response.get("tool_calls"):
        raise ToolProtocolError("unavailable_tool")
    text = response.get("text")
    if isinstance(text, str):
        fenced = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", text.strip(), re.DOTALL | re.IGNORECASE)
        if fenced:
            text = fenced[1]
    try:
        fields = json.loads(text)
    except (TypeError, json.JSONDecodeError) as error:
        raise ToolProtocolError("invalid_planner_json") from error
    if not isinstance(fields, dict):
        raise ToolProtocolError("invalid_planner_json")
    return fields


def require_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ToolProtocolError(f"missing_{field}")
    return value.strip()


def validate_evidence_refs(fields, visible):
    refs = fields.get("evidence_refs", [])
    if not isinstance(refs, list) or any(type(ref) is not int or ref not in visible for ref in refs):
        raise ToolProtocolError("unknown_evidence_ref")
    return list(dict.fromkeys(refs))


def protocol_error_name(error):
    return str(error) if isinstance(error, ToolProtocolError) else type(error).__name__
