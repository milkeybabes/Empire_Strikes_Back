import unittest
from game import roster, run, hud
class RosterTests(unittest.TestCase):
    def test_strokes(self):
        a=list(roster.segments());self.assertEqual(len(a),944)
        self.assertEqual(roster.brightness(0),112)
        self.assertEqual(roster.brightness(roster.FADE_START),111)
        self.assertEqual(roster.brightness(roster.DURATION-.04),42)
        b=list(roster.segments(t=roster.DURATION-.04))
        self.assertEqual([v[:5] for v in a],[v[:5] for v in b])
        self.assertEqual(sum(v[-1]!=w[-1] for v,w in zip(a,b)),411)
    def test_pages(self):
        self.assertEqual(run.scene(12,0,False).vecs,run.scene(11,0,False).vecs)
        self.assertEqual(run.scene(12,roster.DURATION+3,False).vecs,run.scene(10,3,False).vecs)
        self.assertEqual(len(run.scene(11,0,False).vecs),944+len(list(hud.segments(roster.hud_tick(0)))))
    def test_dynamic_data(self):
        self.assertNotEqual(list(roster.segments()),list(roster.segments((('ABC',123456),))))
