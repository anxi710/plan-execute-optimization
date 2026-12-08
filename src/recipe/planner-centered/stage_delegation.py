"""Run one live stage-delegation episode on ScienceWorld or ALFWorld."""

import argparse
import asyncio
import os
import platform
import shlex
import subprocess
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from openai import APIError, AsyncOpenAI

SOURCE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SOURCE_ROOT.parent
sys.path.insert(0, str(SOURCE_ROOT))

from toolkit.envs.alfworld_env import AlfWorldEnv, alfworld_settings
from toolkit.envs.sciworld_env import SciWorldEnv, open_sciworld_backend, sciworld_settings
from toolkit.frameworks.stage_delegation import STAGE_PROTOCOL, run_stage_delegation
from toolkit.models.openai import AsyncChatClient
from toolkit.tasks.alfworld import AlfWorldRolloutPool
from toolkit.tasks.rows import task_rows_by_id
from toolkit.tasks.sciworld import SciWorldTask
from toolkit.utils.config import resolve_config
from toolkit.utils.files import read_jsonl, read_yaml_mapping, write_json


CONFIG_PATH = Path(__file__).with_name("config.yaml")
ROLE_OPTIONS = {
    "planner": {"temperature": 0.2, "max_tokens": 1536, "stop": None},
    "executor": {"temperature": 0.6, "max_tokens": 768, "stop": None},
}


def model_call(client, settings):
    options = {field: settings[field] for field in ("model", "temperature", "max_tokens", "reasoning_effort")}

    async def complete(messages, **tool_options):
        started = perf_counter()
        response = await client.complete(messages=messages, **options, **tool_options)
        choice = next(iter(response.choices or ()), None)
        message = choice.message if choice else None
        tool_calls = getattr(message, "tool_calls", None)
        return {
            "text": message.content if message and message.content is not None else "",
            **({"tool_calls": [call.model_dump(mode="json", exclude_none=True) for call in tool_calls]}
               if tool_calls else {}),
            **{name: getattr(message, name) for name in ("reasoning", "reasoning_content")
               if getattr(message, name, None) is not None},
            "usage": response.usage.model_dump(exclude_none=True) if response.usage else None,
            "model": response.model, "id": response.id,
            "finish_reason": choice.finish_reason if choice else None,
            "seconds": round(perf_counter() - started, 6),
        }

    return complete


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def source_version():
    paths = ["src/toolkit", "src/recipe/planner-centered"]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    changes = subprocess.check_output(
        ["git", "status", "--porcelain", "--", *paths], cwd=REPO_ROOT, text=True,
    )
    return {"baseline_commit": commit, "version": "working_tree" if changes else "committed", "paths": paths}


def runtime_versions(packages):
    return {
        "python": platform.python_version(), "platform": platform.platform(),
        "dependencies": {package: version(package) for package in packages},
    }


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
            env = AlfWorldEnv(slot.load_task(row), **settings)
            goal = row["task"].partition("\nYour task is to: ")[2].strip()
            if not goal:
                raise ValueError(f"ALFWorld task {row['id']} has no goal line")
            yield env, goal, args.task_id, settings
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
    model_settings = {role: {**ROLE_OPTIONS[role], "model": model, "reasoning_effort": "none"}
                      for role, model in models.items()}
    context_window = resolve_config(read_yaml_mapping(CONFIG_PATH).get("toolkit", {}))["context_window"]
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
                    env=env, goal=goal, benchmark=args.benchmark, workspace_id=args.run_dir.name,
                    planner=model_call(client, model_settings["planner"]),
                    executor=model_call(client, model_settings["executor"]),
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
    parser.add_argument("--planner-limit", type=int, help="Optional Planner call limit")
    parser.add_argument("--sciworld-task", default="test-conductivity-of-unknown-substances")
    parser.add_argument("--variation", type=int, default=300)
    parser.add_argument("--data-dir", type=Path, help="ALFWorld data directory")
    parser.add_argument("--gamefiles", type=Path, help="Verified ALFWorld development gamefile map")
    parser.add_argument("--task-id", default="4", help="ALFWorld task ID from the gamefile map")
    args = parser.parse_args(argv)
    if args.executor_limit < 1 or (args.planner_limit is not None and args.planner_limit < 1):
        parser.error("Action and configured Planner call limits must be positive")
    if args.benchmark == "alfworld" and (args.data_dir is None or args.gamefiles is None):
        parser.error("ALFWorld requires --data-dir and --gamefiles")
    return asyncio.run(run(args))


if __name__ == "__main__":
    raise SystemExit(main())
