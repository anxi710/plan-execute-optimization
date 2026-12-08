"""Run one live stage-delegation episode on ScienceWorld or ALFWorld."""

import argparse
import asyncio
import os
import shlex
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from openai import APIError, AsyncOpenAI

from run import REPO_ROOT, ROLE_OPTIONS, load_context_window, model_call, runtime_versions, source_version, task_goal, utc_now
from toolkit.envs.alfworld_env import AlfWorldEnv, alfworld_settings
from toolkit.envs.sciworld_env import SciWorldEnv, open_sciworld_backend, sciworld_settings
from toolkit.frameworks.stage_delegation import STAGE_PROTOCOL, run_stage_delegation
from toolkit.models.openai import AsyncChatClient
from toolkit.tasks.alfworld import AlfWorldRolloutPool
from toolkit.tasks.rows import task_rows_by_id
from toolkit.tasks.sciworld import SciWorldTask
from toolkit.utils.files import read_jsonl, write_json


def tongji_connection(env_file=REPO_ROOT / ".env"):
    names = ("TONGJI_API_BASE", "TONGJI_API_KEY")
    settings = {name: os.environ[name] for name in names if os.environ.get(name)}
    if len(settings) < len(names) and env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            name, _, value = line.strip().removeprefix("export ").partition("=")
            name = name.strip()
            if name in names and name not in settings:
                try:
                    words = shlex.split(value, comments=True)
                except ValueError:
                    raise ValueError(f"Invalid setting for {name}") from None
                if len(words) != 1 or not words[0]:
                    raise ValueError(f"Invalid setting for {name}")
                settings[name] = words[0]
    if missing := set(names) - settings.keys():
        raise ValueError(f"Set {', '.join(sorted(missing))} in the process environment or .env")
    base_url, api_key = (settings[name] for name in names)
    url = urlsplit(base_url)
    is_loopback = url.hostname in {"127.0.0.1", "::1", "localhost"}
    if (not url.hostname or (url.scheme != "https" and not (url.scheme == "http" and is_loopback))
            or url.username or url.password or url.query or url.fragment):
        raise ValueError("TONGJI_API_BASE must be an HTTPS or loopback HTTP API base without credentials")
    return {"base_url": base_url, "api_key": api_key, "timeout": 60, "max_retries": 0}


@contextmanager
def open_task(args):
    if args.benchmark == "alfworld":
        row = task_rows_by_id(read_jsonl(args.gamefiles))[args.task_id]
        pool = AlfWorldRolloutPool(args.data_dir, "dev", [row])
        with pool.open_slot() as slot:
            settings = {**alfworld_settings(), "max_steps": args.executor_limit}
            yield AlfWorldEnv(slot.load_task(row), **settings), task_goal(row), args.task_id, settings
        return

    settings = {**sciworld_settings(), "max_steps": args.executor_limit}
    with open_sciworld_backend() as backend:
        backend.load(args.sciworld_task, args.variation, simplificationStr=settings["simplification"],
                     generateGoldPath=False)
        if args.variation not in backend.get_variations_dev():
            raise ValueError("Select a ScienceWorld development variation")
        goal = backend.get_task_description().removeprefix("Task Description:").strip()
        task_id = f"{args.sciworld_task}_{args.variation}"
        task = SciWorldTask(task_id, args.sciworld_task, args.variation, goal, Path("."))
        yield SciWorldEnv(task, backend, **settings), goal, task_id, settings


async def run(args):
    connection = tongji_connection()
    models = {"planner": args.planner_model, "executor": args.executor_model}
    model_settings = {role: {**ROLE_OPTIONS[role], "model": model, "stop": None, "reasoning_effort": "none"}
                      for role, model in models.items()}
    context_window = load_context_window()
    packages = (("scienceworld", "py4j") if args.benchmark == "sciworld"
                else ("alfworld", "textworld", "fast-downward-textworld", "jericho"))
    args.run_dir.mkdir(parents=True, exist_ok=False)
    manifest_path = args.run_dir / "manifest.json"
    trial_path = args.run_dir / "trial.json"
    manifest = {"status": "running", "started_at": utc_now(), "protocol_version": STAGE_PROTOCOL,
                "benchmark": args.benchmark, "split": "dev", "model_settings": model_settings,
                "context_window": context_window,
                "budgets": {"executor_limit": args.executor_limit, "planner_limit": args.planner_limit},
                "runtime": runtime_versions((*packages, "openai", "PyYAML")), "source": source_version()}
    write_json(manifest_path, manifest)
    try:
        if args.benchmark == "sciworld":
            manifest["runtime"]["java"] = subprocess.check_output(
                ["java", "-version"], stderr=subprocess.STDOUT, text=True,
            ).splitlines()[0]
        else:
            manifest["data"] = {"data_dir": str(args.data_dir), "gamefiles": str(args.gamefiles)}
        async with AsyncOpenAI(**connection) as client:
            available = {model.id for model in (await client.models.list()).data}
        if missing := set(models.values()) - available:
            raise ValueError(f"Requested models missing from /models: {', '.join(sorted(missing))}")
        manifest["models_preflight"] = sorted(set(models.values()))
        async with AsyncChatClient(**connection) as client:
            with open_task(args) as (env, goal, task_id, settings):
                manifest.update(task_id=task_id, goal=goal, environment=settings)
                write_json(manifest_path, manifest)
                record = await run_stage_delegation(
                    env=env, goal=goal, workspace_id=args.run_dir.name,
                    planner=model_call(client, "planner", model_settings=model_settings),
                    executor=model_call(client, "executor", model_settings=model_settings),
                    executor_limit=args.executor_limit, planner_limit=args.planner_limit,
                    save=lambda payload: write_json(trial_path, payload), context_window=context_window,
                )
        outcome = record["outcome"]
        manifest["outcome"] = outcome
        if outcome["reason"] in ("protocol_error", "runtime_error"):
            manifest.update(status="error", error=outcome["reason"])
            print(f"Stage delegation failed ({outcome['reason']}). See {trial_path}.", file=sys.stderr, flush=True)
            return 1
        manifest["status"] = "complete"
        print(f"{trial_path}: {outcome}", flush=True)
        return 0
    except (asyncio.CancelledError, KeyboardInterrupt):
        manifest["status"] = "interrupted"
        raise
    except Exception as error:
        manifest.update(status="error", error=type(error).__name__)
        if isinstance(error, APIError):
            status = getattr(error, "status_code", None)
            raise RuntimeError(f"Tongji API request failed ({type(error).__name__}, HTTP status {status})") from None
        raise
    finally:
        manifest["finished_at"] = utc_now()
        write_json(manifest_path, manifest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", choices=("sciworld", "alfworld"), default="sciworld")
    parser.add_argument("--run-dir", required=True, type=Path, help="New directory for manifest.json and trial.json")
    parser.add_argument("--planner-model", default="Qwen3.8-27B")
    parser.add_argument("--executor-model", default="DeepSeek-V4.1-Flash")
    parser.add_argument("--executor-limit", type=int, default=35)
    parser.add_argument("--planner-limit", type=int, default=8)
    parser.add_argument("--sciworld-task", default="test-conductivity-of-unknown-substances")
    parser.add_argument("--variation", type=int, default=300)
    parser.add_argument("--data-dir", type=Path, help="ALFWorld data directory")
    parser.add_argument("--gamefiles", type=Path, help="Verified ALFWorld development gamefile map")
    parser.add_argument("--task-id", default="4", help="ALFWorld task ID from the gamefile map")
    args = parser.parse_args(argv)
    if min(args.executor_limit, args.planner_limit) < 1:
        parser.error("Action and Planner call limits must be positive")
    if args.benchmark == "alfworld" and (args.data_dir is None or args.gamefiles is None):
        parser.error("ALFWorld requires --data-dir and --gamefiles")
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
