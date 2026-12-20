import unittest
from game import start_screen as s
from game import run
class StartTests(unittest.TestCase):
    def test_menu(self):
        self.assertEqual(len(list(s.menu_segments(0))),826)
        self.assertEqual(len(list(s.menu_segments(57*s.SUBMISSION))),816)
        for w,x,y,b in s.OPTIONS:self.assertEqual(s.target(x,y),w)
        self.assertEqual(s.target(0,0),None)
    def test_menu_clock(self):
        a=list(s.menu_segments(0)); b=list(s.menu_segments(63*s.SUBMISSION));self.assertEqual(len(a),826);self.assertEqual(len(b),828)
    def test_ship(self):
        a=list(s.intro_segments(0)); b=list(s.intro_segments(s.SUBMISSION));self.assertEqual(len(a),255)
        self.assertEqual(b[195][0]-a[195][0],-2.490234375)
        self.assertEqual(len(list(s.intro_segments(202*s.SUBMISSION))),4)
    def test_fade(self):
        self.assertEqual(list(s.intro_segments(121*s.SUBMISSION))[4][5],109)
        self.assertEqual(list(s.intro_segments(201*s.SUBMISSION))[4][5],9)
    def test_session(self):
        g=s.Session();g.trigger(0);self.assertEqual(g.mode,'attract');g.coin();g.trigger(1);self.assertEqual(g.credits,0);self.assertEqual(g.mode,'select')
        g.trigger(2,0,-300*s.hud.Q);self.assertEqual((g.mode,g.wave,g.bonus),('intro',2,100000));g.update(2+s.INTRO_DURATION+0.01);self.assertEqual(g.mode,'done')
    def test_timeout(self):
        g=s.Session();g.coin();g.trigger(0);g.update(8*s.MENU_PERIOD+0.01);self.assertEqual((g.mode,g.wave),('intro',1))
    def test_pages(self):
        self.assertTrue(run.scene(16,0,False).vecs);self.assertTrue(run.scene(17,1,False).vecs)
if __name__=='__main__':unittest.main()
