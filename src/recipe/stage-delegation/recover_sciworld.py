"""Audit unscored ScienceWorld trials and repeat only unanswered API failures."""

import argparse
import asyncio
import os
import sys
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path

from missing_score import missing_cause


def inspect(directory, manifest, frozen):
    counts, targets = Counter(), []
    for arm in manifest["conditions"]:
        for path in sorted((directory / "trials" / arm).glob("*.json")):
            trial = frozen.read_json(path)
            cause = missing_cause(trial, manifest["models"])
            if cause is None:
                continue
            counts[cause["kind"], cause.get("phase", ""), cause["error"]] += 1
            if cause["kind"] != "api" or cause["error"] not in frozen.RETRYABLE_ERRORS:
                continue
            attempt = trial["attempt"]
            targets.append({"condition": arm, "task_id": path.stem, "role": cause["role"], "error": cause["error"],
                            "event_id": cause["model_event_id"], "previous_attempt": attempt, "next_attempt": attempt + 1,
                            "archived": f"attempts/{arm}/{path.stem}/{attempt}-api-reevaluation.json",
                            "method": "restart_variation"})
    print(directory.name, {"/".join(k): v for k, v in sorted(counts.items())}, flush=True)
    return targets


def backoff_model(frozen, call, role, partial, retry_path):
    # Each physical Executor request must consume one of the frozen runner's 60 calls.
    if role == "executor":
        return call
    async def complete(messages, **options):
        for delay in (8, 16, 32, 60, 60, None):
            try:
                return await call(messages, **options)
            except Exception as exc:
                name = type(exc).__name__
                if name in frozen.FATAL_ERRORS or name not in frozen.RETRYABLE_ERRORS or delay is None:
                    raise
                trial = frozen.read_json(partial)
                event = trial["events"][-1]
                if event["type"] != "model_call" or event["role"] != role or event["status"] != "pending":
                    raise ValueError("Transport retry does not match the pending model call") from exc
                retries = frozen.read_json(retry_path) if retry_path.exists() else []
                retries.append({"attempt": trial["attempt"], "event_id": event["event_id"], "role": role,
                                "error": name, "http_status": getattr(exc, "status_code", None), "at": frozen.utc_now()})
                frozen.write_json(retry_path, retries)
                await asyncio.sleep(delay)
    return complete


async def recover(directory, frozen):
    manifest_path = directory / "manifest.json"
    manifest = frozen.read_json(manifest_path)
    frozen.freeze_source(directory)
    journal_path = directory / "api-reevaluation.json"
    if journal_path.exists():
        journal = frozen.read_json(journal_path)
    else:
        targets = inspect(directory, manifest, frozen)
        if not targets:
            return
        frozen.save_settings(directory / "manifest-before-api-reevaluation.json", manifest)
        journal = {"prepared_at": frozen.utc_now(), "concurrency": 2, "requests_per_minute": 60, "trials": targets}
        frozen.write_json(journal_path, journal)
    if journal.get("completed_at") and manifest["status"] == "complete":
        return
    manifest["status"] = "recovering_api"
    frozen.write_json(manifest_path, manifest)
    data = Path(manifest["data"]["data_dir"])
    rows = {row["id"]: row for row in frozen.sciworld_test_rows(data)}
    plan_file = directory / "mpo-plans.json"
    plans = frozen.read_json(plan_file) if plan_file.is_file() else {}
    rulebook = frozen.read_json(directory / "rulebook.json") if "family-rules" in manifest["conditions"] else None
    native = frozen.read_json(directory / "environment-config.json")
    connection = frozen.tongji_connection(Path(__file__).resolve().parents[3] / ".env")
    if {k: v for k, v in connection.items() if k != "api_key"} != manifest["transport"]:
        raise ValueError("Provider settings differ from the initial evaluation")

    unanswered = []
    async with frozen.AsyncChatClient(**connection) as client:
        paced = frozen.PacedClient(client, journal["requests_per_minute"])
        models = {role: frozen.model_call(paced, spec) for role, spec in manifest["models"].items()}

        @asynccontextmanager
        async def worker():
            with frozen.open_sciworld_backend(native["jar_path"], server_step_limit=native["server_step_limit"]) as slot:
                async def handle(target):
                    arm, task = target["condition"], target["task_id"]
                    relative = Path(arm, task + ".json")
                    path = directory / "trials" / relative
                    identity = frozen.trial_identity(rows[task], arm, manifest["replan_modes"][arm])
                    saved = frozen.read_trial(path, identity)
                    archive = directory / target["archived"]
                    if not archive.exists():
                        if saved["attempt"] != target["previous_attempt"] or frozen.request_error(saved) != target["error"]:
                            raise ValueError(f"Original API failure differs at {path}")
                        archive.parent.mkdir(parents=True, exist_ok=True)
                        archive.hardlink_to(path)  # The frozen runner replaces canonical trial files atomically.
                    if saved["attempt"] > target["previous_attempt"]:
                        cause = missing_cause(saved, manifest["models"])
                        if not cause or cause["kind"] == "model_output":
                            target["next_attempt"] = saved["attempt"]
                            return
                        if cause["kind"] != "api" or cause["error"] not in frozen.RETRYABLE_ERRORS:
                            raise RuntimeError(f"Inspect unresolved {cause['error']} at {path}")
                        retry_archive = archive.with_name(f"{saved['attempt']}-api-retry.json")
                        if not retry_archive.exists():
                            retry_archive.hardlink_to(path)
                    partial = directory / "in-progress" / relative
                    retry_path = directory / "transport-retries" / relative
                    calls = {role: backoff_model(frozen, model, role, partial, retry_path) for role, model in models.items()}
                    if arm == "family-rules":
                        plan = frozen.family_rule_plan(rulebook, rows[task]["subtask_name"])
                    else:
                        plan = plans[task]["workflow"] if arm in ("mpo-initial", "rules-mpo") else None
                    await frozen.evaluate_trial(directory, slot, rows[task], arm, manifest["environment"],
                                                manifest, calls, initial_plan=plan)
                    result = frozen.read_trial(path, identity)
                    target["next_attempt"] = result["attempt"]
                    frozen.write_json(journal_path, journal)
                    cause = missing_cause(result, manifest["models"])
                    print(f"{arm}/{task} attempt {result['attempt']}: {result['outcome']}", flush=True)
                    if cause and cause["kind"] == "api" and cause["error"] in frozen.RETRYABLE_ERRORS:
                        unanswered.append(path)
                    elif cause and cause["kind"] != "model_output":
                        raise RuntimeError(f"Inspect unresolved {cause['error']} at {path}")
                yield handle

        await frozen.sample_jobs(journal["trials"], open_worker=worker, concurrency=journal["concurrency"])
    if unanswered:
        raise RuntimeError(f"{len(unanswered)} API failures remain in {directory}. First: {unanswered[0]}")
    for arm in manifest["conditions"]:
        outcomes = [frozen.read_json(directory / "trials" / arm / f"{task}.json")["outcome"] for task in manifest["task_ids"]]
        manifest["progress"][arm] = {"finished": len(outcomes), "scored": sum(o["success"] is not None for o in outcomes)}
    finished = frozen.utc_now()
    journal["completed_at"] = finished
    frozen.write_json(journal_path, journal)
    manifest.update(status="complete", first_pass_finished_at=manifest.get("first_pass_finished_at", manifest["finished_at"]),
                    finished_at=finished)
    frozen.write_json(manifest_path, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_root", type=Path)
    parser.add_argument("--check", action="store_true", help="Inspect existing terminal traces offline, including a partial run")
    arms = parser.add_mutually_exclusive_group()
    arms.add_argument("--compare-scoring-rules", action="store_true", help="Use the separate operation-hint batch and its snapshot.")
    arms.add_argument("--family-rules", action="store_true", help="Use the frozen per-type rule batch and its snapshot.")
    args = parser.parse_args()
    root = args.run_root.resolve()
    if args.family_rules:
        names = ("family-rules",)
    else:
        names = ("operation-hints",) if args.compare_scoring_rules else ("deepseek-control", "qwen", "mpo")
    batches = [root / name for name in names]
    sys.path.insert(0, str(batches[0] / "source/src/recipe/stage-delegation"))
    import run as frozen

    for directory in batches:
        path = directory / "manifest.json"
        if args.check and not path.exists():
            continue
        manifest = frozen.read_json(path)
        if manifest["benchmark"] != "sciworld":
            raise ValueError(f"Expected ScienceWorld at {directory}")
        if args.check:
            inspect(directory, manifest, frozen)
        elif manifest["status"] not in ("complete", "recovering_api"):
            raise ValueError("Wait for the selected conditions to finish before API recovery")
    if not args.check:
        from sciworld_provider import bind_keys

        os.environ.setdefault("JAVA_TOOL_OPTIONS", "-Xmx256m -XX:+UseSerialGC -XX:ActiveProcessorCount=2")
        with frozen.exclusive_run_lock(root / ".matrix.lock"):
            bind_keys(frozen, root)
            for directory in batches:
                with frozen.exclusive_run_lock(directory / ".lock"):
                    asyncio.run(recover(directory, frozen))


if __name__ == "__main__":
    main()
