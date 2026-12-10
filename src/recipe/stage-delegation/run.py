"""Evaluate matched ALFWorld games or ScienceWorld test variations."""

import argparse
import asyncio
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import asynccontextmanager, nullcontext
from functools import partial
from pathlib import Path
from time import monotonic

from openai import APIError, AsyncOpenAI

SOURCE_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = SOURCE_ROOT.parent
SINGLE_TRIAL_RECIPE = SOURCE_ROOT / "recipe" / "planner-centered"
sys.path[:0] = [str(SOURCE_ROOT), str(SINGLE_TRIAL_RECIPE), str(Path(__file__).resolve().parent)]

from scoring_rules import FOCUS_PREFIXES, RULE_CONDITIONS, SCIWORLD_OPERATION_HINTS, SCORING_RULES
from stage_delegation import ROLE_OPTIONS, model_call, runtime_versions, tongji_connection, utc_now
from toolkit.envs.alfworld_env import AlfWorldEnv, alfworld_settings
from toolkit.envs.sciworld_env import SciWorldEnv, open_sciworld_backend, sciworld_settings
from toolkit.frameworks.stage_delegation import STAGE_PROTOCOL, run_stage_delegation
from toolkit.models.openai import AsyncChatClient
from toolkit.rollout.batch import sample_jobs
from toolkit.tasks.alfworld import AlfWorldRolloutPool, load_alfworld_rows
from toolkit.tasks.rows import task_rows_by_id
from toolkit.tasks.sciworld import SciWorldTask
from toolkit.utils.config import resolve_config
from toolkit.utils.files import read_json, read_jsonl, read_yaml_mapping, write_json, write_jsonl
from toolkit.utils.runfiles import exclusive_run_lock, save_settings


CONDITIONS = {"stage-delegation": "action", "executor-only": None}
REPLAN_CONDITIONS = {"replan-action": "action", "replan-tool": "tool"}
EXECUTOR_ONLY_CONDITIONS = {"executor-only": None}
REPLAN_ACTION_ONLY_CONDITIONS = {"replan-action": "action"}
MPO_CONDITIONS = {"mpo-initial": None}
TEST_SIZE = 134
RETRYABLE_ERRORS = {"RateLimitError", "APITimeoutError", "APIConnectionError", "InternalServerError"}
FATAL_ERRORS = {"AuthenticationError", "PermissionDeniedError", "NotFoundError"}
RETRY_SECONDS = 8


class PacedClient:
    """Space all model requests in the evaluation at the same rate."""

    def __init__(self, client, requests_per_minute):
        self.client = client
        self.interval = 60 / requests_per_minute
        self.lock = asyncio.Lock()
        self.next_request = 0

    async def complete(self, **options):
        async with self.lock:
            await asyncio.sleep(max(0, self.next_request - monotonic()))
            self.next_request = monotonic() + self.interval
        return await self.client.complete(**options)


def public_goal(row):
    if "subtask_name" in row:
        return row["task"]
    goal = row["task"].partition("\nYour task is to: ")[2].strip()
    if not goal:
        raise ValueError(f"ALFWorld task {row['id']} has no goal line")
    return goal


def full_test_pool(data_dir, gamefiles):
    rows = load_alfworld_rows(data_dir, "test", gamefile_map_path=gamefiles)
    if len(rows) != TEST_SIZE:
        raise ValueError(f"Expected {TEST_SIZE} canonical ALFWorld test tasks, found {len(rows)}")
    pool = AlfWorldRolloutPool(data_dir, "test", rows)
    if len(pool.source.game_files) != len(rows):
        raise ValueError(f"Expected all {len(rows)} native test games, found {len(pool.source.game_files)}")
    return rows, pool


def sciworld_test_rows(data_dir):
    tasks = task_rows_by_id(read_jsonl(data_dir / "sciworld_test_tasks.jsonl"))
    names = read_json(data_dir / "taskname2id.json")
    variations = read_json(data_dir / "test_indices.json")
    if len(tasks) != 211 or len(variations) != len(tasks):
        raise ValueError("Expected the complete 211-variation MPO ScienceWorld test split")
    rows = []
    for name, variation in variations:
        key = f"{names[name]}_{variation}"
        row = tasks.pop(key)
        if row["subtask_name"] != name:
            raise ValueError(f"ScienceWorld test identity differs for {key}")
        rows.append({**row, "variation_idx": variation})
    return rows


def sciworld_mpo_plans(mpo_dir, rows):
    source = task_rows_by_id(read_jsonl(mpo_dir / "metaplan/metaplan_test_mpo.jsonl"))
    if set(source) != {row["id"] for row in rows}:
        raise ValueError("Released MPO workflows do not cover the ScienceWorld test split")
    plans = {}
    for row in rows:
        key = row["id"]
        item = source[key]
        if item["task"] != row["task"] or not isinstance(item["workflow"], str) or not item["workflow"].strip():
            raise ValueError(f"Invalid released MPO test workflow {key}")
        plans[key] = {"source_id": key, "source_task": item["task"], "workflow": item["workflow"]}
    return plans


def family_rule_plan(rulebook, task_type):
    rules = rulebook["by_task_type"].get(task_type)
    if not isinstance(rules, list) or not 1 <= len(rules) <= 4 or any(
        not isinstance(rule, str) or not rule.strip() or len(rule.splitlines()) != 1 for rule in rules
    ):
        raise ValueError(f"Expected one to four fixed rules for {task_type}")
    return "\n".join(f"Step {number}: {rule}" for number, rule in enumerate(rules, start=1))


def verify_family_comparator(run_dir, settings, native_config):
    comparator = run_dir.parent / "operation-hints"
    baseline = read_json(comparator / "manifest.json")
    if baseline["status"] != "complete" or baseline["conditions"] != ["rules-only", "rules-mpo"]:
        raise ValueError(f"Expected completed operation-hint comparator at {comparator}")
    for field in ("protocol_version", "benchmark", "split", "task_ids", "models", "environment",
                  "context_window", "budgets", "runtime", "scoring_rules"):
        if settings[field] != baseline[field]:
            raise ValueError(f"Comparator differs on {field}")
    if native_config != read_json(comparator / "environment-config.json"):
        raise ValueError("Comparator differs on native simulator configuration")
    # Only this orchestration file changes. Verify the Executor, messages, models,
    # environment and other dependencies against the bytes used by the comparator.
    if settings["source"]["files"] != baseline["source"]["files"]:
        raise ValueError("Comparator differs on frozen source file list")
    for path in baseline["source"]["files"]:
        if path != "src/recipe/stage-delegation/run.py" and (
            (run_dir / "source" / path).read_bytes() != (comparator / "source" / path).read_bytes()
        ):
            raise ValueError(f"Comparator differs on frozen source {path}")


def task_location(row):
    if "subtask_name" in row:
        return {"subtask_name": row["subtask_name"], "variation_idx": row["variation_idx"]}
    return {"gamefile": row["gamefile"]}


def load_mpo_plans(mpo_dir, data_dir, rows):
    """Match the released workflows by public task text, as in MPO's ALFWorld loader."""
    source = task_rows_by_id(read_jsonl(mpo_dir / "metaplan/metaplan_test_mpo.jsonl"))
    tasks = task_rows_by_id(read_jsonl(mpo_dir / "alfworld_test_tasks.jsonl"))
    if source.keys() != tasks.keys():
        raise ValueError("MPO workflows do not cover its test split")
    matches = defaultdict(list)
    for key, item in source.items():
        if item["task"] != tasks[key]["task"] or not isinstance(item["workflow"], str) or not item["workflow"].strip():
            raise ValueError(f"Invalid released MPO test workflow {key}")
        matches[item["task"]].append(key)

    plans = {}
    for row in rows:
        game = row["gamefile"]
        original = read_json(mpo_dir / game)
        if original["pddl_problem"] != read_json(data_dir / game)["pddl_problem"]:
            raise ValueError(f"MPO and evaluation games have different initial states or goals: {game}")
        # The two releases use different goal wording for the same alarm-clock game.
        goals = re.findall(r'"rhs":\s*"(Your task is to: [^"\n]+)"', original["grammar"])
        if len(goals) != 1:
            raise ValueError(f"Expected one public goal in the MPO game: {game}")
        scene = row["task"].split("\nYour task is to: ")[0]
        source_task = f"{scene}\n{goals[0]}"
        candidates = matches.get(source_task)
        if not candidates:
            raise ValueError(f"No MPO test workflow matches {game}")
        selected = candidates[-1]  # MPO overwrites earlier workflows with the same public task text.
        plans[str(row["id"])] = {"source_task": source_task, "matching_ids": candidates, "source_id": selected,
                                 "workflow": source[selected]["workflow"]}
    if Counter(value["source_task"] for value in plans.values()) != Counter(row["task"] for row in tasks.values()):
        raise ValueError("Aligned games do not cover the same public task distribution as the MPO test split")
    return plans


def read_aligned_mpo_plans(path, rows):
    aligned = task_rows_by_id(read_jsonl(path))
    if set(aligned) != {str(row["id"]) for row in rows}:
        raise ValueError("Aligned MPO plans must cover every canonical game")
    plans = {}
    for row in rows:
        key = str(row["id"])
        item = aligned[key]
        if (item["task"] != row["task"] or any(item.get(k) != v for k, v in task_location(row).items())
                or not isinstance(item["plan"], str) or not item["plan"].strip()):
            raise ValueError(f"Aligned MPO plan differs from canonical test game {key}")
        plans[key] = {**item["mpo_source"], "workflow": item["plan"]}
    return plans


def check_reset(rows, pool, environment):
    with pool.open_slot() as slot:
        for row in rows:
            public_goal(row)
            env = AlfWorldEnv(slot.load_task(row), **environment)
            env.reset()
            if not env.get_available_actions():
                raise ValueError(f"ALFWorld task {row['id']} has no initial actions")


def science_env(backend, row, data_dir, environment):
    task = SciWorldTask(row["id"], row["subtask_name"], row["variation_idx"], row["task"], data_dir)
    return SciWorldEnv(task, backend, **environment)


def freeze_source(run_dir):
    source_paths = [
        Path(__file__), Path(__file__).with_name("scoring_rules.py"), SINGLE_TRIAL_RECIPE / "stage_delegation.py",
        SOURCE_ROOT / "toolkit" / "config.yaml",
        *(path for path in sorted((SOURCE_ROOT / "toolkit").rglob("*.py")) if "tests" not in path.parts),
    ]
    snapshot = run_dir / "source"
    paths = [str(path.relative_to(REPO_ROOT)) for path in source_paths]
    source = run_dir / "source.json"
    if not source.exists():
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
        changes = subprocess.check_output(
            ["git", "status", "--porcelain", "--untracked-files=all", "--", *paths],
            cwd=REPO_ROOT, text=True,
        ).splitlines()
        for path, relative in zip(source_paths, paths):
            target = snapshot / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        write_json(source, {"baseline_commit": commit, "working_tree_changes": changes, "files": paths})
    saved = read_json(source)
    if saved["files"] != paths or any(
        path.read_bytes() != (snapshot / relative).read_bytes() for path, relative in zip(source_paths, paths)
    ):
        raise ValueError(f"Evaluation source differs from {snapshot}")
    return saved


def read_trial(path, identity):
    record = read_json(path)
    if any(key not in record or record[key] != value for key, value in identity.items()):
        raise ValueError(f"Trial identity differs at {path}")
    return record


def trial_identity(row, condition, replan_mode):
    return {"task_id": str(row["id"]), "condition": condition, **task_location(row),
            "replan_mode": replan_mode}


def finished(record):
    events = record["events"]
    return bool(record["outcome"] is not None and events and events[-1]["type"] == "stop")


def request_error(record):
    for event in reversed(record["events"]):
        if event["type"] == "model_call":
            return event["error"] if event["status"] == "error" else None
    return None


async def evaluate_trial(run_dir, slot, row, condition, environment, settings, models, *, initial_plan=None):
    replan_mode = settings["replan_modes"][condition]
    identity = trial_identity(row, condition, replan_mode)
    task_id = identity["task_id"]
    trial = run_dir / "trials" / condition / f"{task_id}.json"
    partial = run_dir / "in-progress" / condition / f"{task_id}.json"
    history = run_dir / "attempts" / condition / task_id
    if partial.exists():
        previous = read_trial(partial, identity)
        attempt = previous["attempt"]
        error = request_error(previous)
        can_retry = error in RETRYABLE_ERRORS and not any(history.glob("*-retry.json"))
        if finished(previous) and not (can_retry or error in FATAL_ERRORS):
            trial.parent.mkdir(parents=True, exist_ok=True)
            partial.replace(trial)
            return previous
        history.mkdir(parents=True, exist_ok=True)
        suffix = "blocked" if error in FATAL_ERRORS else "retry" if can_retry else "interrupted"
        partial.replace(history / f"{attempt}-{suffix}.json")

    while True:
        attempt = len(list(history.glob("*.json"))) + 1
        science = "subtask_name" in row
        env = (science_env(slot, row, Path(settings["data"]["data_dir"]), environment)
               if science else AlfWorldEnv(slot.load_task(row), **environment))
        record = await run_stage_delegation(
            env=env, goal=public_goal(row), benchmark="sciworld" if science else "alfworld",
            workspace_id=f"{run_dir.name}/{condition}/{task_id}/attempt-{attempt}",
            planner=models["planner"] if replan_mode is not None else None,
            replan_mode=replan_mode or "action",
            initial_plan=initial_plan, scoring_rules=settings.get("scoring_rules"),
            executor=models["executor"], executor_limit=settings["budgets"]["executor_limit"],
            context_window=settings["context_window"],
            save=lambda payload: write_json(partial, {**payload, **identity, "attempt": attempt}),
        )
        error = request_error(record)
        if error in FATAL_ERRORS:
            raise RuntimeError(f"Model provider rejected requests ({error}). See {partial}.")
        if error in RETRYABLE_ERRORS and not any(history.glob("*-retry.json")):
            history.mkdir(parents=True, exist_ok=True)
            partial.replace(history / f"{attempt}-retry.json")
            await asyncio.sleep(RETRY_SECONDS)
            continue
        trial.parent.mkdir(parents=True, exist_ok=True)
        partial.replace(trial)
        return record


async def run(args, rows, pool, environment, config, mpo_plans=None, *, science_backend=None,
              compare_scoring_rules=False, family_rulebook=None, prepare_only=False):
    run_dir = args.run_dir.resolve()
    conditions = CONDITIONS
    if family_rulebook is not None:
        conditions = {"family-rules": None}
    elif compare_scoring_rules:
        conditions = dict.fromkeys(RULE_CONDITIONS)
    elif mpo_plans is not None:
        conditions = MPO_CONDITIONS
    elif args.compare_replan_channels:
        conditions = REPLAN_CONDITIONS
    elif args.executor_only:
        conditions = EXECUTOR_ONLY_CONDITIONS
    elif args.replan_action_only:
        conditions = REPLAN_ACTION_ONLY_CONDITIONS
    with exclusive_run_lock(run_dir / ".lock"):
        manifest_path = run_dir / "manifest.json"
        previous = read_json(manifest_path) if manifest_path.exists() else {}
        model_settings = {
            role: {**ROLE_OPTIONS[role], "model": model, "reasoning_effort": "none", "seed": None}
            for role, model in (("planner", args.planner_model), ("executor", args.executor_model))
            if role == "executor" or any(mode is not None for mode in conditions.values())
        }
        packages = ("scienceworld", "py4j") if science_backend else ("alfworld", "textworld", "fast-downward-textworld", "jericho")
        settings = {
            "protocol_version": STAGE_PROTOCOL, "benchmark": "sciworld" if science_backend else "alfworld", "split": "test",
            "task_ids": [str(row["id"]) for row in rows], "conditions": list(conditions),
            "replan_modes": conditions,
            "models": model_settings, "environment": environment, "context_window": config["context_window"],
            "budgets": {"executor_limit": args.executor_limit, "executor_call_limit": 2 * args.executor_limit,
                        "planner_limit": None, "requests_per_minute": args.requests_per_minute,
                        "concurrency": args.concurrency, "max_transient_retries_per_trial": 1},
            "data": {"data_dir": str(args.data_dir.resolve())},
            "runtime": runtime_versions((*packages, "openai", "PyYAML")),
            "source": freeze_source(run_dir),
        }
        if science_backend:
            settings["runtime"]["java"] = subprocess.check_output(
                ["java", "-version"], stderr=subprocess.STDOUT, text=True,
            ).split('version "', 1)[1].split('"', 1)[0]
        else:
            settings["data"]["gamefiles"] = str(args.gamefiles.resolve())
        if compare_scoring_rules or family_rulebook is not None:
            settings["scoring_rules"] = SCIWORLD_OPERATION_HINTS if science_backend else SCORING_RULES
            if not science_backend:
                settings["focus_task_ids"] = [str(row["id"]) for row in rows if public_goal(row).startswith(FOCUS_PREFIXES)]
                if len(settings["focus_task_ids"]) != 23:
                    raise ValueError("Expected the 23 prespecified clean/cool adjective goals")
        if family_rulebook is not None:
            settings["data"]["family_rulebook"] = "rulebook.json"
            save_settings(run_dir / "rulebook.json", family_rulebook)
        elif mpo_plans is not None:
            plan_file = args.mpo_plans or args.mpo_data_dir / "metaplan/metaplan_test_mpo.jsonl"
            settings["data"]["mpo_file"] = str(plan_file.resolve())
            save_settings(run_dir / "mpo-plans.json", mpo_plans)
        native_config = (config["environments"]["sciworld"] if science_backend
                         else read_yaml_mapping(args.data_dir / "base_config.yaml"))
        if family_rulebook is not None:
            verify_family_comparator(run_dir, settings, native_config)
        save_settings(run_dir / "settings.json", settings)
        save_settings(run_dir / "tasks.json", [
            {"task_id": str(row["id"]), **task_location(row), "task": row["task"]} for row in rows
        ])
        save_settings(run_dir / "environment-config.json", native_config)
        if prepare_only:
            print(f"Prepared {len(rows)} {next(iter(conditions))} trials. No model requests.", flush=True)
            return 0

        pending = []
        progress = {condition: {"finished": 0, "scored": 0} for condition in conditions}

        def count(condition, record):
            progress[condition]["finished"] += 1
            progress[condition]["scored"] += record["outcome"]["success"] is not None

        for index, row in enumerate(rows):
            task_id = str(row["id"])
            for condition in conditions if index % 2 == 0 else reversed(conditions):
                path = run_dir / "trials" / condition / f"{task_id}.json"
                if path.exists():
                    record = read_trial(path, trial_identity(row, condition, conditions[condition]))
                    if not finished(record):
                        raise ValueError(f"Canonical trial is not terminal: {path}")
                    count(condition, record)
                else:
                    pending.append((row, condition))

        if not pending and previous.get("status") == "complete":
            return 0
        manifest = {**settings, "status": "running", "started_at": previous.get("started_at", utc_now()),
                    "progress": progress}
        transport_path = run_dir / "transport.json"
        if transport_path.exists():
            manifest["transport"] = read_json(transport_path)
        write_json(manifest_path, manifest)

        def on_result(job, record):
            row, condition = job
            count(condition, record)
            write_json(manifest_path, manifest)
            print(f"{condition} {row['id']}: {record['outcome']} ({progress})", flush=True)

        try:
            if pending:
                connection = tongji_connection()
                transport_settings = {key: value for key, value in connection.items() if key != "api_key"}
                if family_rulebook is not None and transport_settings != read_json(run_dir.parent / "operation-hints/transport.json"):
                    raise ValueError("Comparator differs on provider transport")
                save_settings(transport_path, transport_settings)
                manifest["transport"] = transport_settings
                write_json(manifest_path, manifest)
                async with AsyncOpenAI(**connection) as client:
                    model_ids = {model.id for model in (await client.models.list()).data}
                if missing := {role["model"] for role in model_settings.values()} - model_ids:
                    raise ValueError(f"Requested models missing from /models: {', '.join(sorted(missing))}")
                async with AsyncChatClient(**connection) as transport:
                    paced = PacedClient(transport, args.requests_per_minute)
                    models = {role: model_call(paced, options) for role, options in model_settings.items()}

                    @asynccontextmanager
                    async def open_worker():
                        with (science_backend or pool.open_slot)() as slot:
                            async def run_one(job):
                                row, condition = job
                                if condition == "family-rules":
                                    plan = family_rule_plan(family_rulebook, row["subtask_name"])
                                else:
                                    plan = mpo_plans[str(row["id"])]["workflow"] if condition in ("mpo-initial", "rules-mpo") else None
                                record = await evaluate_trial(run_dir, slot, *job, environment, settings, models,
                                                              initial_plan=plan)
                                # The scheduler retains its return values. Full transcripts already live on disk.
                                return {"outcome": record["outcome"]}

                            yield run_one

                    await sample_jobs(pending, open_worker=open_worker, concurrency=args.concurrency, on_result=on_result)
            manifest["status"] = "complete"
        except (asyncio.CancelledError, KeyboardInterrupt):
            manifest["status"] = "interrupted"
            raise
        except Exception as error:
            manifest.update(status="error", error=type(error).__name__)
            if isinstance(error, APIError):
                status = getattr(error, "status_code", None)
                raise RuntimeError(f"Model preflight failed ({type(error).__name__}, HTTP status {status})") from None
            raise
        finally:
            manifest["finished_at"] = utc_now()
            write_json(manifest_path, manifest)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", choices=("alfworld", "sciworld"), default="alfworld")
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--gamefiles", type=Path, help="Required for the ALFWorld test split")
    parser.add_argument("--run-dir", type=Path, help="Run directory. Repeat the same command to continue.")
    parser.add_argument("--check-data", action="store_true", help="Reload every test game without calling a model.")
    experiment = parser.add_mutually_exclusive_group()
    experiment.add_argument("--compare-replan-channels", action="store_true",
                            help="Compare the two replan channels.")
    experiment.add_argument("--executor-only", action="store_true",
                            help="Run only the unassisted Executor on the full test split.")
    experiment.add_argument("--replan-action-only", action="store_true",
                            help="Run only textual replan on the full test split.")
    experiment.add_argument("--mpo-data-dir", type=Path,
                            help="Run the Executor with the released MPO test workflow in its first user message.")
    experiment.add_argument("--mpo-plans", type=Path, help="Use the locally aligned MPO test plan JSONL.")
    experiment.add_argument("--family-rules", type=Path, help="Use one frozen rule list per native ScienceWorld task type.")
    parser.add_argument("--prepare-only", action="store_true", help="Freeze and validate the family-rules run without making model calls.")
    parser.add_argument("--compare-scoring-rules", action="store_true",
                        help="Give both Executor-only arms the benchmark's fixed guidance and add the MPO plan to one.")
    parser.add_argument("--export-mpo-plans", action="store_true",
                        help="Write mpo_test_plans.jsonl to the evaluation data directory during an offline data check.")
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.yaml"))
    parser.add_argument("--planner-model", default="Qwen3.8-27B")
    parser.add_argument("--executor-model", default="DeepSeek-V4.1-Flash")
    parser.add_argument("--executor-limit", type=int, default=30)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--requests-per-minute", type=int, default=100)
    args = parser.parse_args(argv)
    if min(args.executor_limit, args.concurrency, args.requests_per_minute) < 1:
        parser.error("Action and request limits and concurrency must be positive")
    if not args.check_data and args.run_dir is None:
        parser.error("Supply --run-dir for a model evaluation")
    if args.family_rules and args.benchmark != "sciworld":
        parser.error("--family-rules is specific to ScienceWorld")
    if args.prepare_only and (not args.family_rules or args.check_data):
        parser.error("--prepare-only requires --family-rules and --run-dir")
    if args.export_mpo_plans and not (args.check_data and args.mpo_data_dir):
        parser.error("--export-mpo-plans requires --check-data and --mpo-data-dir")
    if args.compare_scoring_rules and not (args.mpo_plans or args.mpo_data_dir):
        parser.error("--compare-scoring-rules requires --mpo-plans or --mpo-data-dir")
    config = resolve_config(read_yaml_mapping(args.config).get("toolkit", {}))
    science_backend = pool = mpo_plans = family_rulebook = None
    if args.benchmark == "sciworld":
        if args.gamefiles:
            parser.error("--gamefiles is only used by ALFWorld")
        native = config["environments"]["sciworld"]
        science_backend = partial(open_sciworld_backend, native["jar_path"], server_step_limit=native["server_step_limit"])
        environment = {**sciworld_settings(config), "max_steps": args.executor_limit}
        rows = sciworld_test_rows(args.data_dir)
        if args.family_rules:
            family_rulebook = read_json(args.family_rules)
            for task_type in {row["subtask_name"] for row in rows}:
                family_rule_plan(family_rulebook, task_type)
        if args.mpo_data_dir:
            mpo_plans = sciworld_mpo_plans(args.mpo_data_dir, rows)
    else:
        if not args.gamefiles:
            parser.error("ALFWorld requires --gamefiles")
        environment = {**alfworld_settings(config), "max_steps": args.executor_limit}
        rows, pool = full_test_pool(args.data_dir, args.gamefiles)
        if args.mpo_data_dir:
            mpo_plans = load_mpo_plans(args.mpo_data_dir, args.data_dir, rows)
    if args.mpo_plans:
        mpo_plans = read_aligned_mpo_plans(args.mpo_plans, rows)
        if science_backend and mpo_plans != sciworld_mpo_plans(args.data_dir, rows):
            raise ValueError("Aligned ScienceWorld plans differ from the local MPO release")
    with pool.reuse_slots() if pool else nullcontext():
        if science_backend:
            with science_backend() as backend:
                for row in rows:
                    env = science_env(backend, row, args.data_dir, environment)
                    env.reset()
                    if row["variation_idx"] not in backend.get_variations_test() or not env.get_available_actions():
                        raise ValueError(f"Invalid native ScienceWorld test variation: {row['id']}")
        else:
            check_reset(rows, pool, environment)
        print(f"Verified {len(rows)} native {args.benchmark} test tasks.", flush=True)
        if mpo_plans is not None:
            print(f"Matched {len(mpo_plans)} games to released MPO test workflows.", flush=True)
        if args.check_data:
            if args.export_mpo_plans:
                aligned = []
                for row in rows:
                    match = mpo_plans[str(row["id"])]
                    aligned.append({**row, "plan": match["workflow"],
                                    "mpo_source": {k: v for k, v in match.items() if k != "workflow"}})
                write_jsonl(args.data_dir / "mpo_test_plans.jsonl", aligned)
            return 0
        return asyncio.run(run(args, rows, pool, environment, config, mpo_plans, science_backend=science_backend,
                               compare_scoring_rules=args.compare_scoring_rules, family_rulebook=family_rulebook,
                               prepare_only=args.prepare_only))


if __name__ == "__main__":
    raise SystemExit(main())
