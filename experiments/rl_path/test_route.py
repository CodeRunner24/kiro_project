import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pilot import extract_route, resample, distance_to_path, PRESETS


class RouteTests(unittest.TestCase):
    def stroke(self, points, extra=None):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path=Path(folder.name)/"route.png"
        image=Image.new("RGB",(1000,750),"white")
        draw=ImageDraw.Draw(image)
        draw.line(points,fill=(225,20,35),width=7)
        if extra: draw.line(extra,fill=(225,20,35),width=7)
        image.save(path)
        return path

    def test_meter_mapping_and_explicit_direction(self):
        path=self.stroke([(200,300),(500,375),(700,400)])
        forward=extract_route(path,"left")
        reverse=extract_route(path,"right")
        np.testing.assert_allclose(forward[0],[20.,30.],atol=.3)
        np.testing.assert_allclose(forward[-1],[70.,40.],atol=.3)
        np.testing.assert_allclose(reverse,forward[::-1])

    def test_disconnected_route_rejected(self):
        with self.assertRaisesRegex(ValueError,"exactly one"):
            extract_route(self.stroke([(200,300),(400,300)],[(600,300),(800,300)]))

    def test_branch_rejected(self):
        with self.assertRaisesRegex(ValueError,"branch"):
            extract_route(self.stroke([(200,300),(800,300)],[(500,300),(500,450)]))

    def test_order_and_spacing_preserved(self):
        points=np.array([[0.,0.],[6.,0.],[6.,6.]])
        result=resample(points,spacing=2.)
        self.assertTrue(np.all(np.linalg.norm(np.diff(result,axis=0),axis=1)<=2.00001))
        np.testing.assert_array_equal(result[-1],points[-1])
        self.assertAlmostEqual(distance_to_path(np.array([3.,2.]),points),2.)

    def test_rewards_do_not_reward_falls_or_waiting(self):
        for weights in PRESETS.values():
            self.assertGreater(weights["fall"],0)
            self.assertGreater(weights["time"],0)
            self.assertGreater(weights["success"],0)


if __name__=="__main__": unittest.main(verbosity=2)
