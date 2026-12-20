import unittest
from game import scoring, run, roster
class ScoringTests(unittest.TestCase):
    def test_timeline(self):
        self.assertEqual(list(scoring.segments(0)),[])
        for q,y,g in ((6,-616,0),(18,-608,0),(102,-552,1),(198,-488,2),(294,-424,3),(390,-360,4),(502,-296,5),(630,-232,6),(1654,280,6)):
            self.assertEqual(scoring.state(q*scoring.QUANTUM),(y,g))
        self.assertEqual(scoring.state(9),(280,6))
    def test_complete_panel(self):
        a=list(scoring.segments(8));self.assertEqual(len(a),734)
        self.assertEqual({v[4] for v in a},{4,6})
        self.assertEqual({v[5] for v in a},{112})
    def test_pages(self):
        t=roster.DURATION+scoring.TITLE_END_GAP+8
        self.assertEqual(run.scene(12,t,False).vecs,run.scene(13,8,False).vecs)
