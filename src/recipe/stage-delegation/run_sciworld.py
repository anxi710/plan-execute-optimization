"""Run a frozen ScienceWorld batch with the original Executor and resource limits."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from run import REPO_ROOT, exclusive_run_lock, freeze_source, read_json, save_settings, tongji_connection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_root", type=Path)
    arms = parser.add_mutually_exclusive_group()
    arms.add_argument("--compare-scoring-rules", action="store_true", help="Run only the two operation-hint arms.")
    arms.add_argument("--family-rules", type=Path, help="Run a single arm using the frozen per-type rulebook.")
    parser.add_argument("--prepare-only", action="store_true", help="Verify and freeze the per-type arm offline.")
    args = parser.parse_args()
    if args.prepare_only and not args.family_rules:
        parser.error("--prepare-only requires --family-rules")
    root = args.run_root.resolve()
    recipe = Path(__file__).with_name("run.py").relative_to(REPO_ROOT)
    data = REPO_ROOT / "data/sciworld"
    plans = ["--mpo-plans", str(data / "mpo_test_plans.jsonl")]
    batches = [(root / "operation-hints", [*plans, "--compare-scoring-rules"])] if args.compare_scoring_rules else [
        (root / "deepseek-control", ["--planner-model", "DeepSeek-V4.1-Flash"]),
        (root / "qwen", ["--replan-action-only"]),
        (root / "mpo", plans),
    ]
    reference = batches[0][0]
    if args.family_rules:
        reference = root / "family-rules"
        batches = [(reference, ["--family-rules", str(reference / "rulebook.json")])]
    with exclusive_run_lock(root / ".matrix.lock"):
        if args.family_rules:
            save_settings(reference / "rulebook.json", read_json(args.family_rules))
        source = reference / "source"
        if not (reference / "source.json").exists():
            freeze_source(reference)
        version = read_json(reference / "source.json")
        config = root / "recipe-config.yaml"
        if not config.exists():
            shutil.copyfile(Path(__file__).with_name("config.yaml"), config)
        env = os.environ.copy()
        env.setdefault("JAVA_TOOL_OPTIONS", "-Xmx256m -XX:+UseSerialGC -XX:ActiveProcessorCount=2")
        if not args.prepare_only:
            connection = tongji_connection(REPO_ROOT / ".env")
            env.update(TONGJI_API_BASE=connection["base_url"], TONGJI_API_KEY=connection["api_key"])
        for batch, options in batches:
            if not (batch / "source.json").exists():
                shutil.copytree(source, batch / "source", dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            save_settings(batch / "source.json", version)
            launcher = ([sys.executable, str(source / recipe), "--prepare-only"] if args.prepare_only else
                        [sys.executable, str(Path(__file__).with_name("sciworld_provider.py")), str(root), str(source / recipe)])
            subprocess.run([*launcher, "--config", str(config),
                            "--benchmark", "sciworld", "--data-dir", str(data),
                            "--run-dir", str(batch), *options], check=True, env=env, cwd=REPO_ROOT)


if __name__ == "__main__":
    main()
