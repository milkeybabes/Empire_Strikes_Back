import unittest
from game import instructions as ins, roster, scoring, run
class AttractTests(unittest.TestCase):
    def test_reveal(self):
        self.assertEqual(len(list(ins.segments(0))),0)
        for t,n in ((.5,59),(1.,155),(2.,426),(5.,1003)):
            self.assertEqual(len(list(ins.segments(t))),n)
    def test_fade(self):
        self.assertEqual({x[5] for x in ins.segments(10)},{112})
        self.assertEqual({x[5] for x in ins.credits(5)},{112})
        self.assertLess(max(x[5] for x in ins.credits(14)),15)
        self.assertLess(max(x[5] for x in scoring.segments(27)),15)
    def test_credits(self):
        self.assertEqual(len(list(ins.credits(5))),804)
        self.assertEqual({x[4] for x in ins.credits(5)},{1,2,7})
    def test_loop(self):
        a=roster.DURATION+scoring.TITLE_END_GAP+scoring.OBSERVED_DURATION
        b=a+ins.DURATION
        for t,p in ((a+5,14),(b+5,15)):
            self.assertEqual(run.scene(12,t,False).vecs,run.scene(p,5,False).vecs)
        self.assertTrue(run.scene(12,b+ins.CREDITS_DURATION+5,False).vecs)
