import unittest,math
from collections import Counter
from game import hoth, probot, vg
from game.math3d import Camera
class ProbotTests(unittest.TestCase):
    def test_rom_coordinates(self):
        self.assertEqual(probot.MODELS[4][:3],[[20,0,0],[10,20,0],[-10,20,0]])
        self.assertEqual(probot.MODELS[9][-1],[-20,0,-225])
        self.assertEqual(len(probot.MODELS[6]),20)
        self.assertEqual(sum(len(probot.MODELS[i]) for i in range(9,17)),32)
    def test_draw_counts(self):
        self.assertEqual([sum(m!='move' for _,_,m in probot.OPS[k]) for k in ('lower','upper','detail','appendage')],[36,27,4,3])
        for age in (0,.1,1.5,7):
            for near in (False,True):
                for points,ops,col in probot.geometry(age,near):
                    for i,j,m in ops:self.assertLess(max(i,j),len(points))
    def test_perspective(self):
        def width(depth):
            d=vg.DisplayList();probot.Probot(depth,0,.7).draw(d,Camera());x=[q[k] for q in d.vecs for k in (0,2)];return max(x)-min(x)
        self.assertGreater(width(1800),width(12000)*4)
    def test_field(self):
        f=hoth.Flight();self.assertFalse(f.probe_field.objects)
        for _ in range(180):f.advance(1/60,0,-104)
        self.assertEqual(len(f.probe_field.objects),5);self.assertEqual(len({p.slot for p in f.probe_field.objects}),5)
        for _ in range(1800):f.advance(1/60,0,-104)
        self.assertLessEqual(len(f.probe_field.objects),5);self.assertGreater(f.probe_field.count,4)
        self.assertEqual((f.score,f.probots),(0,6));self.assertEqual(f.shields,max(0,4-f.impacts));self.assertEqual(f.game_over,f.impacts>=5);self.assertTrue(all(math.isfinite(v) for line in f.display().vecs for v in line[:4]))
    def test_reset_determinism(self):
        a,b=hoth.Flight(),hoth.Flight()
        for _ in range(500):
            a.advance(1/60,100,-104);b.advance(1/60,100,-104)
        self.assertEqual(a.display().vecs,b.display().vecs)
if __name__=='__main__':unittest.main()
