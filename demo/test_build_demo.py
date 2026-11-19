"""R-27: the recorded demo is built only from tracked, recorded artifacts and labels them honestly.

    cd demo; python -m unittest discover -p "test_*.py"
"""
import json
import pathlib
import re
import subprocess
import tempfile
import unittest

import build_demo as B

NUMBER_RESULT = (re.compile(r"\b\d+/\d+\b"), re.compile(r"\b\d+(\.\d+)?\s?(m|s)\b"))


class ManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = B.load_manifest()
        cls.cache = {}

    def test_every_path_is_tracked(self):
        files = B.manifest_files(self.m)
        tracked = set(subprocess.run(["git", "ls-files", "--", *files], cwd=B.ROOT, capture_output=True, text=True, encoding="utf-8").stdout.split())
        self.assertEqual([f for f in files if f not in tracked], [])

    def test_nine_steps_of_the_loop(self):
        self.assertEqual([s["id"] for s in self.m["steps"]],
                         ["draw", "interpret", "confirm", "world", "playtest", "revise", "fall", "fix", "retest"])

    def test_every_fact_resolves_and_formats(self):
        for s in self.m["steps"]:
            for f in s["facts"]:
                with self.subTest(step=s["id"], fact=f["label"]):
                    raw = B.resolve(B.read_doc(f["file"], self.cache), f["pointer"], f["label"])
                    self.assertTrue(B.fmt(raw, f["format"], f["label"]))

    def test_every_item_has_run_id_and_recorded_date(self):
        for s in self.m["steps"]:
            self.assertTrue(s["artifacts"], f"step {s['id']} has no artifact")
            for item in s["artifacts"] + s["facts"]:
                path = item.get("path") or item["file"]
                with self.subTest(step=s["id"], item=item["label"]):
                    self.assertTrue(B.ident(item, self.cache, item["label"])["text"].strip())
                    rec = B.recorded(item["recorded"], path, self.cache, item["label"])
                    self.assertRegex(rec["date"], r"^\d{4}-\d{2}-\d{2}$")
                    self.assertEqual(rec["kind"], "commit" if item["recorded"] == "commit" else "artifact")

    def test_run_ids_are_read_from_artifacts(self):  # a typed string is a 'source', never a run ID
        for s in self.m["steps"]:
            for item in s["artifacts"] + s["facts"]:
                with self.subTest(step=s["id"], item=item["label"]):
                    if "run_id" in item:
                        self.assertIsInstance(item["run_id"], dict)
                        self.assertNotIn("source", item)
                    else:
                        self.assertIsInstance(item["source"], str)
        with self.assertRaises(B.BuildError):
            B.ident({"run_id": "typed id"}, self.cache, "x")

    def test_job_run_id_comes_from_the_job_folder(self):
        f = "experiments/playtest_report_v2/artifacts/drawing_rev_b_r2/db7f9b5deb644d6290c5066ee3e1e69c/result.json"
        self.assertEqual(B.run_id({"file": f, "template": "job {dir} · {/metadata/world} r{/metadata/world_revision}"}, self.cache, "x"),
                         "job db7f9b5deb644d6290c5066ee3e1e69c · drawing_rev_b r2")

    def test_step_text_and_notes_carry_no_result_numbers(self):
        for s in self.m["steps"]:
            for t in [s["text"], *s["notes"]]:
                for rx in NUMBER_RESULT:
                    with self.subTest(step=s["id"], text=t[:40]):
                        self.assertIsNone(rx.search(t), f"typed result number in step {s['id']}: {t!r}")

    def test_reference_controllers_are_never_called_rl(self):
        for s in self.m["steps"]:
            texts = [s["text"], *s["notes"], *(a["label"] for a in s["artifacts"]), *(f["label"] for f in s["facts"])]
            for t in texts:
                if re.search(r"\breactive", t):
                    with self.subTest(step=s["id"], text=t[:50]):
                        self.assertIn("not RL", t)

    def test_drawings_are_labelled_synthetic(self):
        for s in self.m["steps"]:
            for a in s["artifacts"]:
                if re.search(r"drawing(_b)?\.png$", a["path"]) or "/validation/" in a["path"]:
                    with self.subTest(path=a["path"]):
                        self.assertIn("synthetic", a["label"])

    def test_text_never_claims_a_hand_drawing(self):
        for s in self.m["steps"]:
            for t in [s["text"], *s["notes"], *(a["label"] for a in s["artifacts"])]:
                if "hand drawing" in t:
                    self.assertRegex(t, r"not a hand drawing|No real hand drawing")

    def test_missing_pointer_fails_with_file_and_pointer(self):
        with self.assertRaises(B.BuildError) as cm:
            B.resolve({"a": [1]}, "/a/3", "x.json")
        self.assertIn("/a/3", str(cm.exception))


class BuildTest(unittest.TestCase):
    def test_build_into_a_temporary_folder(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "kiro_project"
            data = B.build(out)
            for name in ("index.html", "demo.css", "demo.js", "data.json", ".nojekyll", "fonts/GrenzeGotisch-wght.ttf", "fonts/OFL-GrenzeGotisch.txt"):
                self.assertTrue((out / name).is_file(), name)
            self.assertTrue(data["banner"].startswith("Recorded demo"))
            if data["commit_dates"]:  # commit dates are upper bounds and the banner says so
                self.assertIn("on or before", data["banner"])
            disk = json.loads((out / "data.json").read_text(encoding="utf-8"))
            self.assertEqual(len(disk["steps"]), 9)
            pinned = disk["repo_url"] + "/blob/" + disk["generated_from_commit"] + "/"
            for s in disk["steps"]:
                for a in s["artifacts"]:
                    self.assertTrue((out / a["url"]).is_file(), a["url"])
                    self.assertEqual(B.sha256(out / a["url"]), a["sha256"])
                    self.assertTrue(a["github"].startswith(pinned), a["github"])
                for f in s["facts"]:
                    self.assertTrue(f["run_id"] and f["recorded"]["date"])
                    self.assertIn(f["id_kind"], ("run", "source"))
                    self.assertTrue(f["github"].startswith(pinned), f["github"])
            html = (out / "index.html").read_text(encoding="utf-8") + (out / "demo.js").read_text(encoding="utf-8") + (out / "demo.css").read_text(encoding="utf-8")
            self.assertNotRegex(html, r"(src|href)=\"/|url\(\"?/|https?://(?!github\.com/CodeRunner24)", "only relative URLs and the repo link")


if __name__ == "__main__":
    unittest.main()
