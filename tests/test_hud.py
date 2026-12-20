import unittest
from game import hud, run, starfield
class HUDTests(unittest.TestCase):
    def test_message_clock(self):
        self.assertEqual(len(list(hud.segments(0)))-len(list(hud.segments(13))),7)
        self.assertEqual(list(hud.segments(29))[:44],list(hud.segments(0))[:44])
        for n,t in enumerate(hud.TIMES[:-1]):self.assertEqual(hud.tick_at(t+1e-8),n)
    def test_star_preview(self):
        self.assertEqual(len(starfield.points(0)),50)
        self.assertNotEqual(starfield.points(0),starfield.points(1))
        self.assertEqual(starfield.points(100),starfield.points(100))
    def test_combined(self):
        t=6
        self.assertEqual(len(run.scene(10,t,False).vecs),len(run.scene(8,t).vecs)+len(list(hud.segments(hud.tick_at(t)))))
        self.assertEqual(len(run.scene(10,t,True).vecs),len(run.scene(10,t,False).vecs)+len(starfield.points_at(t,"title")))
