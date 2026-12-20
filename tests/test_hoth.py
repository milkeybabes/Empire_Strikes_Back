import unittest, math
from collections import Counter
from game import hoth, run
class HothTests(unittest.TestCase):
    def test_original_models(self):
        a=list(hoth.cursor_segments(26,-240));b=list(hoth.cockpit_segments(2,-664))
        self.assertEqual(len(a),16); self.assertEqual(len(b),54)
        self.assertEqual(a[0][:4],tuple(v*hoth.Q for v in (36,-225,46,-195)))
        self.assertEqual(Counter(q[4] for q in b),{1:34,4:20})
    def test_initial_hud(self):
        a=list(hoth.hud_segments(0));self.assertEqual(len(a),348)
        self.assertEqual(len(list(hoth.hud_segments(1,3,250000))),len(a)-len(hoth.A['wave1'])-len(hoth.A['score0'])+len(list(hoth.hud.text('3',312,492,2,2*hoth.Q)))+len(list(hoth.hud.text('250,000',-216,432,2,hoth.hud.SMALL))))
    def test_ground(self):
        f=hoth.Flight()
        for i in range(600):f.advance(1/60,0,-104)
        self.assertEqual(len(f.ground.points),50)
        self.assertTrue(all(math.isfinite(a) for p in f.ground.points for a in p))
        self.assertGreater(f.x,-10); self.assertLess(f.x,10)
        self.assertGreater(len(f.display().vecs),350)
    def test_controls(self):
        f=hoth.Flight(2,100000)
        for i in range(120):f.advance(1/60,400,350)
        self.assertGreater(f.x,350);self.assertGreater(f.y,300)
        self.assertGreater(f.cx,0);self.assertEqual(f.wave,2);self.assertEqual(f.score,100000)
    def test_page(self):self.assertTrue(run.scene(18,2).vecs)
if __name__=='__main__':unittest.main()
