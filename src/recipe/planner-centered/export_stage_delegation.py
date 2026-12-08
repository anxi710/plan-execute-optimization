"""Export stage-delegation runs as an offline trajectory reader."""

import argparse
from pathlib import Path

from export_alfworld import write_standalone
from toolkit.frameworks.stage_delegation import STAGE_PROTOCOL
from toolkit.utils.files import read_json


def export_stage_delegation(run_dirs, output=None):
    if not run_dirs:
        raise ValueError("Expected at least one stage-delegation run directory")
    output = output or run_dirs[0] / "stage-delegation.html"
    if output.suffix.lower() != ".html":
        raise ValueError("Expected an HTML output filename")
    runs = []
    for run_dir in run_dirs:
        trial = read_json(run_dir / "trial.json")
        manifest = read_json(run_dir / "manifest.json")
        if (not isinstance(trial, dict) or not isinstance(manifest, dict)
                or trial.get("mode") != "stage-delegation"
                or trial.get("protocol_version") != STAGE_PROTOCOL
                or manifest.get("protocol_version") != STAGE_PROTOCOL
                or not isinstance(trial.get("goal"), str) or trial["goal"] != manifest.get("goal")
                or not isinstance(trial.get("outcome"), dict) or trial["outcome"] != manifest.get("outcome")
                or not isinstance(trial.get("events"), list) or not trial["events"]
                or any(not isinstance(event, dict) or type(event.get("event_id")) is not int
                       or not isinstance(event.get("type"), str) for event in trial["events"])):
            raise ValueError(f"Expected a stage-delegation trajectory and its matching manifest in {run_dir}")
        runs.append({"trial": trial, "manifest": manifest})
    write_standalone(output, {"runs": runs}, data_id="stage-delegation-data", title="阶段委派验收")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, action="append", type=Path,
                        help="Run directory with trial.json and manifest.json. Repeat to include more runs.")
    parser.add_argument("--output", type=Path,
                        help="Output HTML filename. Defaults to stage-delegation.html in the first run directory.")
    args = parser.parse_args()
    print(export_stage_delegation(args.run_dir, args.output))


if __name__ == "__main__":
    main()
