import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from playtest import Playtests
from playtest_bundle import comparison, export_playtest, read_json, validate_bundle
from world_store import ToolError, fixture_path, scene_sha256, write_json


class PlaytestBundleTest(unittest.TestCase):
    def test_export_uses_tested_snapshot_and_comparison_rejects_a_different_seed(self):
        with tempfile.TemporaryDirectory() as folder:
            jobs = Playtests(folder)
            scene = read_json(fixture_path("drawing_report_2"))
            job = jobs.start("bundle_test", scene["scene_revision"], scene, scene["route_m"], "both_jump",
                             launch=False, runs=10, seed=3)
            path = Path(jobs.path(job))
            request = read_json(path / "request.json")
            write_json(path / "status.json", {"phase": "completed"})
            write_json(path / "result.json", {
                "metadata": {"scene_sha256": scene_sha256(scene), "policy_sha256": "plo", "jump_policy_sha256": "jmp"},
                "results": [], "summary": [{"controller": "ppo_jump", "successes": 6, "runs": 10}],
            })
            scene["entities"].clear()
            bundle = export_playtest(jobs, job)
            self.assertEqual(bundle["scene"], request["scene"])
            self.assertEqual(bundle["run_plan"], request["run_plan"])
            self.assertEqual(comparison(bundle, bundle)[0]["before"], 6)
            with self.assertRaisesRegex(ToolError, "same route"):
                comparison(bundle, dict(bundle, seed=4))
            edited = copy.deepcopy(bundle)
            edited["scene"]["entities"][0]["description"] = "changed"
            with self.assertRaisesRegex(ToolError, "hash and revision"):
                validate_bundle(edited)

    def test_unfinished_job_cannot_be_exported(self):
        jobs = Mock()
        jobs.status.return_value = {"phase": "running"}
        with self.assertRaisesRegex(ToolError, "Only completed"):
            export_playtest(jobs, "ignored")
        jobs.path.assert_not_called()
