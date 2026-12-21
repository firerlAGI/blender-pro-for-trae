import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'.trae/skills/blender-pro-for-trae/scripts'))
from fit_masks import mask, compare


class Masks(unittest.TestCase):
    def test_shift(self):
        a, b = [Image.new('L', (8, 8)) for _ in range(2)]
        a.paste(255, (0,1,4,5))
        b.paste(255, (1,1,5,5))
        self.assertEqual(compare(a,b)['drift_relative'], [0.25,0])
        self.assertAlmostEqual(compare(a,b)['iou'], 3/5)
        self.assertEqual(compare(a,a)['iou'], 1)
        with self.assertRaises(ValueError):
            compare(a,b.crop((0,0,6,6)))

    def test_invalid(self):
        with TemporaryDirectory() as d:
            f = Path(d)/'test.png'
            for mode, c in [('RGB','white'),('RGBA','white'),('RGBA',(0,0,0,0))]:
                Image.new(mode, (4,4), c).save(f)
                with self.assertRaises(ValueError):
                    mask(f)


if __name__ == '__main__':
    unittest.main()
