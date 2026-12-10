"""Run the eight paired ALFWorld training suffixes through the v0.5 text protocol."""

import argparse
import asyncio
import json
import random
import shutil
from pathlib import Path
from zipfile import ZipFile

import yaml

from run import (
    PacedClient, REPO_ROOT, RETRYABLE_ERRORS, ROLE_OPTIONS, freeze_source, model_call,
    public_goal, runtime_versions, tongji_connection, utc_now,
)
from toolkit.envs.alfworld_env import AlfWorldEnv, alfworld_settings
from toolkit.frameworks.stage_delegation import (
    STAGE_PROTOCOL, _PLAN_STEP, _THINK_BLOCK, _is_keep_reply, run_stage_delegation,
)
from toolkit.models.openai import AsyncChatClient
from toolkit.prompts import extract_plan
from toolkit.tasks.alfworld import AlfWorldRolloutPool, _game_observation, _open_env, _source
from toolkit.utils.config import resolve_config
from toolkit.utils.files import read_json, write_json
from toolkit.utils.runfiles import exclusive_run_lock, save_settings


SEED = 20261209
MODELS = {"planner": "Qwen3.8-27B", "executor": "DeepSeek-V4.1-Flash"}
FAMILY = "pick_two_obj_and_place"
ARCHIVE_URL = "https://github.com/alfworld/alfworld/releases/download/0.4.0/json_2.1.2_tw-pddl.zip"


def prepare(run_dir, archive):
    """Use native train resets to build the task table, without reference solutions."""
    data = run_dir / "data"
    template = REPO_ROOT / "experiments/alfworld-stage-delegation/runs/data/alfworld-test"
    data.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load((template / "base_config.yaml").read_text())
    # The train-only DAgger wrapper adds an expert. DQN requests the same native info as test.
    assert config["dagger"]["training"]["max_nb_steps_per_episode"] == config["rl"]["training"]["max_nb_steps_per_episode"]
    config["general"]["training_method"] = "dqn"
    (data / "base_config.yaml").write_text(yaml.safe_dump(config, sort_keys=False))
    shutil.copytree(template / "logic", data / "logic", dirs_exist_ok=True)
    members = []
    with ZipFile(archive) as z:
        names = sorted(n for n in z.namelist() if n.startswith(f"json_2.1.1/train/{FAMILY}-")
                       and n.endswith("/game.tw-pddl") and "movable" not in n and "Sliced" not in n)
        random.Random(SEED).shuffle(names)
        for name in names:
            raw = z.read(name)
            if not json.loads(raw).get("solvable"):
                continue
            path = data / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            write_json(path.with_name("traj_data.json"), {"task_type": FAMILY})
            members.append(name)
            if len(members) == 9:
                break
    assert len(members) == 9
    rows = []
    source = _source(data.resolve(), "train")
    with _open_env(source) as env:
        for i, name in enumerate(members):
            path = str((data / name).resolve())
            env.batch_env.load([path])
            env.last_commands = [None]
            obs, info = env.batch_env.reset()
            assert info["extra.gamefile"][0] == path and info["admissible_commands"][0]
            assert "extra.expert_plan" not in info
            rows.append({"id": f"train-{i}", "gamefile": name, "task": _game_observation(obs)})
    save_settings(run_dir / "tasks.json", rows)
    save_settings(run_dir / "data-source.json", {"archive": ARCHIVE_URL, "bytes": archive.stat().st_size,
                  "seed": SEED, "family": FAMILY, "split": "train", "members": members,
                  "selection": "sorted archive paths, seeded shuffle, first nine supported solvable games"})


class Requests:
    """Persist each real request once. Local replay has no entry in this ledger."""

    def __init__(self, run_dir, models):
        self.directory = run_dir / "api"
        self.models = models

    async def call(self, role, bucket, key, messages, options=None):
        request = {"role": role, "messages": messages, "options": options or {}}
        for attempt in (1, 2):
            path = self.directory / bucket / f"{key}-{attempt}.json"
            if path.exists():
                previous = read_json(path)
                if previous["request"] != request:
                    raise ValueError(f"Request changed at {path}")
                if previous.get("response") is not None:
                    return previous["response"]
                if previous.get("error") not in RETRYABLE_ERRORS | {None}:
                    raise RuntimeError(f"Provider failure at {path}")
                continue
            entry = {"bucket": bucket, "request": request, "started_at": utc_now(), "response": None}
            write_json(path, entry)
            try:
                entry["response"] = await self.models[role](messages, **request["options"])
            except Exception as exc:
                entry["error"] = type(exc).__name__
                if attempt == 2 or entry["error"] not in RETRYABLE_ERRORS:
                    raise
            finally:
                entry["finished_at"] = utc_now()
                write_json(path, entry)
            if entry["response"] is not None:
                return entry["response"]
            await asyncio.sleep(8)
        raise RuntimeError(f"Retry exhausted for {bucket}/{key}")


def decision_prefix(trial, event, name, row):
    history = trial["events"][:event["event_id"] - 1]
    return {"source": name, "task_id": row["id"], "gamefile": row["gamefile"],
            "events": history, "event_id": event["event_id"], "request": event["messages"],
            "environment_steps": sum(e.get("dispatched") is True for e in history if e["type"] == "tool_event"),
            "executor_calls": sum(e["type"] == "model_call" and e["role"] == "executor" for e in history)}


def semantic_event(event):
    # Timestamps and local latency change during replay. Every observation, menu and message must match.
    return {k: v for k, v in event.items() if k not in {"timestamp", "seconds"}}


def candidate_body(response):
    if response.get("finish_reason") == "length" or response.get("tool_calls"):
        return ""
    text = response.get("text") or ""
    if _is_keep_reply(text):
        return ""
    candidate = _THINK_BLOCK.sub("", extract_plan(text))
    first = _PLAN_STEP.search(candidate)
    return candidate[first.start():].strip() if first else ""


class AtDecision(Exception):
    """The preparation run ends at the pending Planner request."""


async def episode(run_dir, pool, row, name, api, context, *, capture=None, prefix=None, answer=None):
    trial_path = run_dir / "trials" / f"{name}.json"
    point_path = run_dir / "prefixes" / f"{name}.json"
    if capture and point_path.exists():
        return None, read_json(point_path)
    if trial_path.exists():
        saved = read_json(trial_path)
        if saved["outcome"]["reason"] != "runtime_error":
            return saved, None
    record = {}
    point = None
    switched = False
    errors = []

    def on_save(payload):
        nonlocal record
        record = payload

    def policy(role):
        async def respond(messages, **options):
            nonlocal point, switched
            event = record["events"][-1]
            index = event["event_id"]
            if prefix and index <= prefix["event_id"]:
                try:
                    if index < prefix["event_id"]:
                        old = prefix["events"][index - 1]
                        assert old["type"] == "model_call" and old["role"] == role
                        assert old["messages"] == messages and old.get("request_options", {}) == options
                        return old["response"]
                    assert role == "planner" and messages == prefix["request"]
                    assert [semantic_event(e) for e in record["events"][:-1]] == [
                        semantic_event(e) for e in prefix["events"]]
                    switched = True
                    return {"text": answer["text"], "finish_reason": "stop", "usage": None,
                            "calibration_candidate": answer["source"]}
                except (AssertionError, KeyError) as exc:
                    errors.append(f"Replay mismatch at {name} E{index}")
                    raise ValueError(errors[-1]) from exc
            if role == "planner" and (capture == "initial" or (
                    capture == "help" and record["events"][-2].get("report_kind") == "request_help"
                    and record["events"][-2]["environment_steps"] > 0)):
                point = decision_prefix(record, event, name, row)
                raise AtDecision()
            return await api.call(role, name, f"e{index:03}", messages, options)
        return respond

    with pool.open_slot() as slot:
        env = AlfWorldEnv(slot.load_task(row), **{**alfworld_settings(), "max_steps": 30})
        trial = await run_stage_delegation(
            env=env, goal=public_goal(row), benchmark="alfworld", workspace_id=name, executor_limit=30,
            planner=policy("planner"), executor=policy("executor"), replan_mode="action",
            context_window=context, save=on_save)
    if errors:
        raise RuntimeError(errors[0])
    if point:
        write_json(point_path, point)
        return None, point
    trial.update(task_id=row["id"], gamefile=row["gamefile"], split="train", fork_source=(prefix or {}).get("source"),
                 fork_event_id=(prefix or {}).get("event_id"), candidate=(answer or {}).get("source"))
    if prefix and not switched:
        raise RuntimeError(f"Fork not reached: {name}")
    write_json(trial_path, trial)
    print(name, trial["outcome"], flush=True)
    if trial["outcome"]["reason"] == "runtime_error":
        raise RuntimeError(f"Runtime failure: {trial_path}")
    return trial, None


async def sample_candidate(api, prefix, label, *, instruction=None, previous=""):
    messages = list(prefix["request"])
    if instruction:
        messages.append({"role": "user", "content": instruction})
    for attempt in (1, 2):
        key = f"{label}-{attempt}"
        reply = await api.call("planner", "candidates", key, messages)
        body = candidate_body(reply)
        if body and body != previous:
            return {"text": reply["text"], "plan": body, "source": f"candidates/{key}",
                    "conditioned": bool(instruction)}
    return None


async def calibrate(run_dir, api, context):
    rows = read_json(run_dir / "tasks.json")
    pool = AlfWorldRolloutPool(run_dir / "data", "train", rows)
    row = rows[0]
    with pool.reuse_slots():
        _, initial = await episode(run_dir, pool, row, "initial-point", api, context, capture="initial")
        first = await sample_candidate(api, initial, "initial-A")
        if not first:
            raise RuntimeError("No deliverable initial A")
        alternative = (
            "For this calibration propose a different high-level ordering of search and delivery. "
            "If the other plan gathers both objects before delivery, instead deliver the first before searching "
            "for the second. If the other plan already delivers the first immediately, locate both objects "
            "before the first delivery, then transport them individually. Use only the public task and scene. "
            "Return one complete plan in the usual format. The other candidate was:\n" + first["plan"])
        second = await sample_candidate(api, initial, "initial-B", instruction=alternative, previous=first["plan"])
        if not second:
            raise RuntimeError("No distinct deliverable initial B")
        outputs = {"initial-A": first, "initial-B": second}
        write_json(run_dir / "candidates.json", outputs)
        jobs = [(f"initial-{label}{rep}", ans) for rep in (1, 2) for label, ans in (("A", first), ("B", second))]
        traces = await asyncio.gather(*(episode(run_dir, pool, row, name, api, context, prefix=initial, answer=ans)
                                        for name, ans in jobs))

        point = None
        revision = None
        for (name, _), (trial, _) in zip(jobs, traces):
            events = trial["events"]
            for pos, report in enumerate(events[:-1]):
                if report.get("report_kind") != "request_help" or report["environment_steps"] == 0:
                    continue
                request = events[pos + 1]
                if request["type"] != "model_call" or request["role"] != "planner":
                    continue
                point = decision_prefix(trial, request, name, row)
                decision = events[pos + 2]
                if decision.get("plan_update", {}).get("kind") == "revision":
                    revision = {"text": request["response"]["text"], "plan": decision["instruction"],
                                "source": f"{name}/e{request['event_id']:03}", "conditioned": False}
                break
            if point:
                break
        if not point:
            for row in rows[1:]:
                _, point = await episode(run_dir, pool, row, f"scout-{row['id']}", api, context, capture="help")
                if point:
                    break
        if not point:
            raise RuntimeError("No eligible natural help within the eight prefix searches")
        write_json(run_dir / "help-point.json", point)
        previous = next(e["instruction"] for e in reversed(point["events"]) if e["type"] == "planner_decision")
        if not revision:
            revision = await sample_candidate(api, point, "revision", previous=previous)
        if not revision:
            revision = await sample_candidate(api, point, "revision-conditioned", previous=previous, instruction=(
                "For the revision arm of this calibration, give a revised complete remaining plan instead of KEEP. "
                "Ground the change in the supplied help request and observations. Keep useful existing steps."))
        if not revision:
            raise RuntimeError("No deliverable revision after bounded candidate collection")
        keep = {"text": "<plan>KEEP</plan>", "source": "specified-KEEP", "plan": previous, "conditioned": False}
        outputs.update(keep=keep, revision=revision)
        write_json(run_dir / "candidates.json", outputs)
        await asyncio.gather(*(episode(run_dir, pool, row, f"help-{label}{rep}", api, context, prefix=point, answer=ans)
                              for rep in (1, 2) for label, ans in (("K", keep), ("R", revision))))


async def run(run_dir):
    source = freeze_source(run_dir)
    recipe = Path(__file__)
    snapshot = run_dir / "source" / recipe.resolve().relative_to(REPO_ROOT)
    if not snapshot.exists():
        shutil.copyfile(recipe, snapshot)
    if snapshot.read_bytes() != recipe.read_bytes():
        raise ValueError("Calibration recipe differs from the run snapshot")
    context = resolve_config({})["context_window"]
    settings = {role: {**ROLE_OPTIONS[role], "model": model, "reasoning_effort": "none"} for role, model in MODELS.items()}
    save_settings(run_dir / "settings.json", {"protocol": STAGE_PROTOCOL, "channel": "action", "split": "train",
                  "models": settings, "model_seed": None, "context_window": context, "selection_seed": SEED,
                  "executor_limits": {"steps": 30, "calls": 60}, "planner_limit": None, "requests_per_minute": 100,
                  "concurrency": 4, "source": source, "calibration_source": str(snapshot.relative_to(run_dir)),
                  "runtime": runtime_versions(("alfworld", "textworld", "fast-downward-textworld", "openai", "PyYAML"))})
    manifest = {"status": "running", "started_at": utc_now()}
    write_json(run_dir / "manifest.json", manifest)
    try:
        async with AsyncChatClient(**tongji_connection()) as client:
            paced = PacedClient(client, 100)
            api = Requests(run_dir, {role: model_call(paced, s) for role, s in settings.items()})
            await calibrate(run_dir, api, context)
        manifest["status"] = "complete"
    except BaseException as exc:
        manifest.update(status="interrupted" if isinstance(exc, (KeyboardInterrupt, asyncio.CancelledError)) else "error",
                        error=type(exc).__name__)
        raise
    finally:
        manifest["finished_at"] = utc_now()
        write_json(run_dir / "manifest.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--prepare-from", type=Path, help="Prepare the train subset offline using the official zip")
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    with exclusive_run_lock(run_dir / ".lock"):
        if args.prepare_from:
            prepare(run_dir, args.prepare_from)
        else:
            asyncio.run(run(run_dir))
