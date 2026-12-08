"""Export stage-delegation runs as an offline trajectory reader."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from toolkit.frameworks.stage_delegation import STAGE_PROTOCOL
from toolkit.utils.files import read_json, write_text_atomic


def write_standalone(output, dataset):
    with TemporaryDirectory() as temporary:
        destination = Path(temporary)
        subprocess.run(["npm", "--prefix", str(ROOT / "web"), "run", "build:alfworld", "--",
                        "--outDir", temporary], check=True)
        page = (destination / "alfworld.html").read_text()
        page = re.sub(r"<title>[^<]*</title>", "<title>阶段委派验收</title>", page, count=1)
        page = re.sub(r'<meta name="description" content="[^"]*"\s*/?>', "", page, count=1)
        patterns = (
            (r'<script type="module" crossorigin src="([^"]+)"></script>', "script", '<script type="module">'),
            (r'<link rel="stylesheet" crossorigin href="([^"]+)">', "style", "<style>"),
        )
        for pattern, tag, opening in patterns:
            match = re.search(pattern, page)
            if not match or not match[1].startswith("./alfworld/assets/"):
                raise ValueError("Unexpected ALFWorld viewer build output")
            source = (destination / match[1]).read_text()
            if re.search(fr"</{tag}", source, re.IGNORECASE):
                raise ValueError(f"Cannot embed a raw closing {tag} tag")
            page = page[:match.start()] + opening + source + f"</{tag}>" + page[match.end():]
        payload = json.dumps(dataset, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        page = page.replace('<div id="root"></div>', '<div id="root"></div>\n'
                            f'<script type="application/json" id="stage-delegation-data">{payload}</script>', 1)
    write_text_atomic(output, page)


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
                or trial.get("protocol_version") not in ("stage-delegation-v0.3", STAGE_PROTOCOL)
                or manifest.get("protocol_version") != trial.get("protocol_version")
                or not isinstance(trial.get("goal"), str) or trial["goal"] != manifest.get("goal")
                or not isinstance(trial.get("outcome"), dict) or trial["outcome"] != manifest.get("outcome")
                or not isinstance(trial.get("events"), list) or not trial["events"]
                or any(not isinstance(event, dict) or type(event.get("event_id")) is not int
                       or not isinstance(event.get("type"), str) for event in trial["events"])):
            raise ValueError(f"Expected a stage-delegation trajectory and its matching manifest in {run_dir}")
        runs.append({"trial": trial, "manifest": manifest})
    write_standalone(output, {"runs": runs})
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
