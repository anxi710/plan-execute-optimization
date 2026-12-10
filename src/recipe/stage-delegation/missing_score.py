"""Identify the event that stopped a ScienceWorld trial without a native score."""


API_ERRORS = {"RateLimitError", "APITimeoutError", "APIConnectionError", "InternalServerError",
              "BadRequestError", "APIStatusError", "AuthenticationError", "PermissionDeniedError",
              "NotFoundError", "UnprocessableEntityError", "ConflictError"}


def missing_cause(trial, models):
    outcome, events = trial["outcome"], trial["events"]
    if outcome["success"] is not None:
        return None
    stop = events[-1]
    if stop["type"] != "stop" or stop["reason"] != outcome["reason"]:
        raise ValueError("Expected a terminal unscored trial")
    failure = events[-2]
    evidence = {"kind": "runtime", "error": failure.get("error", failure["type"]),
                "event_id": failure["event_id"], "environment_steps": stop["real_environment_steps"]}
    call = events[-3] if len(events) >= 3 else {}
    if call.get("type") != "model_call":
        return evidence
    response, role = call.get("response"), call["role"]
    if (outcome["reason"] == "runtime_error" and failure["type"] == "runtime_error"
            and call.get("status") == "error" and response is None and call["error"] == evidence["error"]):
        if call["error"] in API_ERRORS:
            evidence["kind"] = "api"
    elif (outcome["reason"] == "protocol_error" and failure["type"] == "decision_error"
          and call.get("status") == "complete" and isinstance(response, dict)):
        evidence["kind"] = "model_output"
    else:
        return evidence
    phase = role
    if role == "planner":
        phase = "replanner" if any(e["type"] == "executor_report" for e in events[:-3]) else "initial_planner"
    return {**evidence, "model_event_id": call["event_id"], "role": role, "phase": phase,
            "response_received": response is not None, "finish_reason": (response or {}).get("finish_reason"),
            "completion_tokens": ((response or {}).get("usage") or {}).get("completion_tokens"),
            "output_limit": models[role]["max_tokens"]}
