"""Resume an unanswered Executor request in the two ALFWorld scoring-rule conditions."""

import argparse
import asyncio
from collections import Counter
from contextlib import asynccontextmanager, nullcontext
from pathlib import Path
import sys


def verify_native_scores(directory, manifest, frozen):
    data = manifest["data"]
    rows, pool = frozen.full_test_pool(Path(data["data_dir"]), Path(data["gamefiles"]))
    verified = 0
    with pool.open_slot() as slot:
        for row in rows:
            for arm in manifest["conditions"]:
                path = directory / "trials" / arm / f"{row['id']}.json"
                trial = frozen.read_json(path)
                env = frozen.AlfWorldEnv(slot.load_task(row), **manifest["environment"])
                env.count_dispatched = True
                _, state = env.reset()
                events = {e["event_id"]: e for e in trial["events"]}
                if trial["gamefile"] != row["gamefile"] or events[1]["observation"] != env.initial_observation:
                    raise ValueError(f"Initial game or observation changed: {path}")
                for event in events.values():
                    if event["type"] == "tool_event":
                        reply = events[event["model_event_id"]]["response"]["text"] or ""
                        _, state = env.step(reply)
                        actual = state.action_trace[-1]
                        if any(actual.get(k) != event.get(k) for k in ("action", "dispatched", "observation", "valid", "available_actions")):
                            raise ValueError(f"Native action or feedback changed: {path} E{event['event_id']}")
                outcome = trial["outcome"]
                if (state.success, state.reward, state.steps) != (outcome["success"], outcome["reward"], trial["events"][-1]["real_environment_steps"]):
                    raise ValueError(f"Recorded score or step count differs from native replay: {path}")
                verified += 1
    print(f"Reproduced {verified} native scores, observations and action counts without any model requests.")


async def resume(directory, check, verify_scores=False):
    # Load the evaluated Executor, model adapter and environment from the run itself.
    sys.path.insert(0, str(directory / "source/src/recipe/stage-delegation"))
    import run as frozen
    from calibrate import semantic_event
    from toolkit.utils.files import read_json, write_json

    manifest_path = directory / "manifest.json"
    manifest = read_json(manifest_path)
    if (tuple(manifest["conditions"]) != frozen.RULE_CONDITIONS or manifest["benchmark"] != "alfworld"
            or manifest["scoring_rules"] != frozen.SCORING_RULES):
        raise ValueError("Expected the two matched ALFWorld scoring-rule conditions")
    if not check and manifest["status"] not in ("complete", "recovering_api"):
        raise ValueError("Wait for the original evaluation to finish before resuming requests")
    if verify_scores:
        if manifest["status"] != "complete":
            raise ValueError("Native score verification requires a complete run")
        verify_native_scores(directory, manifest, frozen)
        return
    journal = directory / "api-reevaluation.json"
    if journal.exists():
        targets = read_json(journal)["trials"]
    else:
        targets = []
        for arm in manifest["conditions"]:
            for path in sorted((directory / "trials" / arm).glob("*.json"), key=lambda p: int(p.stem)):
                trial = read_json(path)
                if trial["outcome"]["success"] is not None:
                    continue
                failure = next((e for e in reversed(trial["events"]) if e["type"] == "model_call"), {})
                error = frozen.request_error(trial)
                if (trial["outcome"]["reason"] != "runtime_error" or error not in frozen.RETRYABLE_ERRORS
                        or failure.get("response") is not None or failure.get("role") != "executor"):
                    print(f"Missing native score requires separate inspection: {path} ({trial['outcome']}, {error})")
                    continue
                attempt = trial["attempt"]
                targets.append({"condition": arm, "task_id": path.stem, "role": "executor", "error": error,
                                "event_id": failure["event_id"], "previous_attempt": attempt, "next_attempt": attempt + 1,
                                "archived": f"attempts/{arm}/{path.stem}/{attempt}-api-reevaluation.json",
                                "method": "resume_unanswered_request"})
        if targets and not check:
            write_json(directory / "manifest-before-api-reevaluation.json", manifest)
            write_json(journal, {"prepared_at": frozen.utc_now(), "trials": targets})
    print("Unanswered Executor requests:", dict(Counter(t["error"] for t in targets)), flush=True)
    if not targets:
        return

    data = manifest["data"]
    rows, pool = frozen.full_test_pool(Path(data["data_dir"]), Path(data["gamefiles"]))
    tasks = {str(row["id"]): row for row in rows}
    plans = read_json(directory / "mpo-plans.json")
    if not check:
        manifest["status"] = "recovering_api"
        write_json(manifest_path, manifest)

    async def execute(call):
        @asynccontextmanager
        async def worker():
            with pool.open_slot() as slot:
                async def handle(target):
                    arm, task_id, fork = target["condition"], target["task_id"], target["event_id"]
                    path = directory / "trials" / arm / f"{task_id}.json"
                    archive = directory / target["archived"]
                    saved = read_json(path)
                    if not check and saved.get("api_resume", {}).get("event_id") == fork:
                        return
                    old = read_json(archive) if archive.exists() else saved
                    if old["attempt"] != target["previous_attempt"] or frozen.request_error(old) != target["error"]:
                        raise ValueError(f"Unexpected interrupted trial: {path}")
                    if not check and not archive.exists():
                        write_json(archive, old)
                    original = {e["event_id"]: e for e in old["events"]}
                    prefix = [semantic_event(e) for e in old["events"] if e["event_id"] < fork]
                    row, current, reached, retries = tasks[task_id], {}, False, []

                    def save(record):
                        nonlocal current
                        current = record

                    async def executor(messages, **options):
                        nonlocal reached
                        event_id = current["events"][-1]["event_id"]
                        if event_id <= fork:
                            previous = original[event_id]
                            if (previous["type"] != "model_call" or previous["role"] != "executor"
                                    or previous["messages"] != messages or previous.get("request_options", {}) != options):
                                raise ValueError(f"Executor input changed at {arm}/{task_id} E{event_id}")
                            if event_id < fork:
                                return previous["response"]
                            if prefix != [semantic_event(e) for e in current["events"][:-1]]:
                                raise ValueError(f"Environment or model prefix changed at {arm}/{task_id} E{fork}")
                            reached = True
                            if check:
                                raise StopAsyncIteration
                        # Cache answered suffix requests so a provider outage cannot force another sample.
                        cache = directory / "api-resume" / arm / task_id / f"{event_id}.json"
                        entry = read_json(cache) if cache.exists() else {"messages": messages, "options": options, "errors": []}
                        if entry["messages"] != messages or entry["options"] != options:
                            raise ValueError(f"Cached request differs at {cache}")
                        for delay in (8, 16, 32, 60, 60):
                            if "response" in entry:
                                break
                            try:
                                entry["response"] = await call(messages, **options)
                            except Exception as exc:
                                error = type(exc).__name__
                                if error not in frozen.RETRYABLE_ERRORS:
                                    raise
                                entry["errors"].append({"event_id": event_id, "error": error, "at": frozen.utc_now()})
                                write_json(cache, entry)
                                await asyncio.sleep(delay)
                        if "response" not in entry:
                            raise RuntimeError(f"Provider still unavailable at {cache}")
                        write_json(cache, entry)
                        retries.extend(entry["errors"])
                        return entry["response"]

                    result = await frozen.run_stage_delegation(
                        env=frozen.AlfWorldEnv(slot.load_task(row), **manifest["environment"]),
                        goal=frozen.public_goal(row), benchmark="alfworld", workspace_id=old["workspace_id"],
                        planner=None, executor=executor, executor_limit=manifest["budgets"]["executor_limit"],
                        context_window=manifest["context_window"], save=save, scoring_rules=manifest["scoring_rules"],
                        initial_plan=plans[task_id]["workflow"] if arm == "rules-mpo" else None)
                    if not reached or (check and frozen.request_error(result) != "StopAsyncIteration"):
                        raise ValueError(f"Could not reproduce the failed request at {arm}/{task_id} E{fork}")
                    if check:
                        return
                    if result["outcome"]["reason"] == "runtime_error":
                        raise RuntimeError(f"Inspect the unanswered request at {arm}/{task_id}: {frozen.request_error(result)}")
                    result.update(frozen.trial_identity(row, arm, None), attempt=target["next_attempt"],
                                  api_resume={"event_id": fork, "transport_retries": retries})
                    write_json(path, result)
                    print(f"{arm}/{task_id} E{fork}: {result['outcome']}", flush=True)
                yield handle
        with pool.reuse_slots():
            await frozen.sample_jobs(targets, open_worker=worker, concurrency=manifest["budgets"]["concurrency"])

    if check:
        await execute(None)
        print(f"Reproduced all {len(targets)} inputs and environment prefixes offline.")
        return
    connection = frozen.tongji_connection(Path(__file__).resolve().parents[3] / ".env")
    if {k: v for k, v in connection.items() if k != "api_key"} != manifest["transport"]:
        raise ValueError("Provider settings differ from the original evaluation")
    async with frozen.AsyncChatClient(**connection) as client:
        paced = frozen.PacedClient(client, manifest["budgets"]["requests_per_minute"])
        await execute(frozen.model_call(paced, manifest["models"]["executor"]))
    for arm in manifest["conditions"]:
        outcomes = [read_json(directory / "trials" / arm / f"{task_id}.json")["outcome"] for task_id in manifest["task_ids"]]
        manifest["progress"][arm] = {"finished": len(outcomes), "scored": sum(o["success"] is not None for o in outcomes)}
    manifest.update(status="complete", finished_at=frozen.utc_now())
    write_json(manifest_path, manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Replay interrupted prefixes locally, without calling a model")
    modes.add_argument("--verify-scores", action="store_true", help="Replay all final actions and verify native scores offline")
    args = parser.parse_args()
    directory = args.run_dir.resolve()
    sys.path.insert(0, str(directory / "source/src"))
    from toolkit.utils.runfiles import exclusive_run_lock
    with nullcontext() if args.check or args.verify_scores else exclusive_run_lock(directory / ".lock"):
        asyncio.run(resume(directory, args.check, args.verify_scores))
