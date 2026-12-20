import unittest
from game import logo, vg, run
class LogoTests(unittest.TestCase):
    def test_states(self):
        self.assertEqual(logo.state(0),(32,5));self.assertEqual(logo.state(30),(32,155));self.assertEqual(logo.state(102),(248,11));self.assertIsNone(logo.state(103))
    def test_geometry(self):
        for i in range(103):
            d=vg.DisplayList();logo.draw(d,i);self.assertEqual(len(d.vecs),436)
            self.assertEqual(logo.step_at(logo.step_time(i)+1e-8),i)
        self.assertEqual(sum(s[-1]==1 for s in logo.DATA['strokes']),128)
        self.assertEqual(sum(s[-1]==3 for s in logo.DATA['strokes']),308)
    def test_pages(self):
        for page in range(1,8):self.assertGreater(len(run.scene(page).vecs),0)
if __name__=='__main__':unittest.main()
