"""Tests for the Studio backend that need neither Reflex nor Unreal (R-16 'play it yourself' launcher)."""
import unittest

import pipeline


class PlayCommandTest(unittest.TestCase):
    def test_command_line(self):
        cmd = pipeline.play_command("studio_abc123_play")
        self.assertIsInstance(cmd, list)  # passed to Popen as a list: no shell
        self.assertEqual(cmd[0], str(pipeline.UE))
        self.assertEqual(cmd[1], str(pipeline.PROJECT))
        for arg in ("/Game/SketchWorld/Maps/Demo", "-game", "-windowed", "-ResX=1600", "-ResY=900",
                    "-SketchBaseline=studio_abc123_play.json", "-SketchRevision=studio_abc123_play.json"):
            self.assertIn(arg, cmd)
        self.assertFalse(any(a.startswith("-SketchRLPort") for a in cmd))  # play mode, not an RL run

    def test_fixture_is_a_bare_name(self):
        for bad in ("../baseline", "a/b", r"a\b", "x.json", "x y", "x;calc", "", "-SketchRLPort=1", "a" * 81, None, 3):
            with self.assertRaises(ValueError, msg=repr(bad)):
                pipeline.play_command(bad)


if __name__ == "__main__":
    unittest.main()
