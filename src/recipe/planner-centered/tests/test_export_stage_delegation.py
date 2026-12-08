import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from export_stage_delegation import STAGE_PROTOCOL, export_stage_delegation
from toolkit.utils.files import write_json


def build_viewer(command, *, check):
    destination = Path(command[-1])
    assets = destination / "alfworld/assets"
    assets.mkdir(parents=True)
    (assets / "viewer.js").write_text("export const viewer = 1;")
    (assets / "viewer.css").write_text("body{margin:0}")
    (destination / "alfworld.html").write_text(
        '<title>ALFWorld</title><meta name="description" content="ALFWorld">'
        '<script type="module" crossorigin src="./alfworld/assets/viewer.js"></script>'
        '<link rel="stylesheet" crossorigin href="./alfworld/assets/viewer.css">'
        '<div id="root"></div>'
    )


class StageDelegationExportTest(unittest.TestCase):
    def test_inlines_assets_and_preserves_escaped_trajectory(self):
        manifest = {"protocol_version": STAGE_PROTOCOL, "goal": "</script><tag>", "outcome": {"reward": 0}}
        trial = {**manifest, "mode": "stage-delegation", "events": [{"event_id": 1, "type": "stop"}]}

        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            write_json(run / "trial.json", trial)
            write_json(run / "manifest.json", manifest)
            with patch("export_stage_delegation.subprocess.run", side_effect=build_viewer):
                output = export_stage_delegation([run])
            self.assertEqual(output, run / "stage-delegation.html")
            page = output.read_text()

        self.assertIn("<title>阶段委派验收</title>", page)
        self.assertIn('<script type="module">export const viewer = 1;</script>', page)
        self.assertIn("<style>body{margin:0}</style>", page)
        self.assertNotIn("./alfworld/assets/", page)
        payload = re.search(r'<script type="application/json" id="stage-delegation-data">(.*?)</script>', page)
        self.assertIsNotNone(payload)
        self.assertIn("\\u003c/script>", payload[1])
        self.assertEqual(json.loads(payload[1]), {"runs": [{"trial": trial, "manifest": manifest}]})

    def test_exports_legacy_and_current_runs_with_matching_versions(self):
        with tempfile.TemporaryDirectory() as directory:
            runs = []
            paths = []
            for protocol in ("stage-delegation-v0.3", STAGE_PROTOCOL):
                run = Path(directory) / protocol
                run.mkdir()
                manifest = {"protocol_version": protocol, "goal": "Find the object", "outcome": {"reward": 0}}
                trial = {**manifest, "mode": "stage-delegation", "events": [{"event_id": 1, "type": "stop"}]}
                write_json(run / "trial.json", trial)
                write_json(run / "manifest.json", manifest)
                paths.append(run)
                runs.append({"trial": trial, "manifest": manifest})

            with patch("export_stage_delegation.write_standalone") as write_page:
                output = export_stage_delegation(paths)
                write_page.assert_called_once_with(output, {"runs": runs})
                write_page.reset_mock()

                write_json(paths[0] / "manifest.json", runs[1]["manifest"])
                with self.assertRaisesRegex(ValueError, "matching manifest"):
                    export_stage_delegation(paths)
                write_page.assert_not_called()
