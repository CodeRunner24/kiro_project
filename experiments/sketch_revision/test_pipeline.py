import unittest
from pipeline import resolve_size, extract_geometry, OUT


class ScaleContract(unittest.TestCase):
    def test_typed_and_paper(self):
        self.assertEqual(resolve_size(None,typed=[50,30]),([50,30],'user_input'))
        self.assertEqual(resolve_size([50,30]),([50,30],'image_dimension_note'))

    def test_conflict_requires_choice(self):
        with self.assertRaises(ValueError):resolve_size([50,30],typed=[100,60])
        self.assertEqual(resolve_size([50,30],'user',[100,60]),([100,60],'user_input'))

    def test_missing_invalid_not_guessed(self):
        for value in [None,[0,30],[50],[-50,30],[float('nan'),30],[True,30]]:
            with self.assertRaises(ValueError):resolve_size(value)

    def test_geometry_comes_from_pixels(self):
        frame,a=extract_geometry(OUT/'drawing_a.png');frame_b,b=extract_geometry(OUT/'drawing_b.png')
        self.assertEqual(frame,[80,120,1080,720]);self.assertEqual(frame,frame_b)
        self.assertEqual(a['house'],b['house']);self.assertEqual(a['bridge'],b['bridge'])
        self.assertEqual(a['river'][2]-a['river'][0],120)
        self.assertEqual(b['river'][2]-b['river'][0],280)


if __name__=='__main__':unittest.main(verbosity=2)
