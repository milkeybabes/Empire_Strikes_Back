import unittest, math
from collections import Counter
from game import explosion, hoth, laser, probot, vg
from game.math3d import Camera

class ExplosionTests(unittest.TestCase):
    def test_all_rom_patterns(self):
        self.assertEqual(len(explosion.PATTERNS),4)
        for outer in range(4):
            self.assertEqual(len(explosion.PATTERNS[outer]),4)
            for inner in range(4):
                q=list(explosion.segments(outer,inner,6))
                self.assertEqual(len(q),52)
                self.assertEqual(Counter(x[4] for x in q),{4:16,6:36})
                self.assertTrue(all(x[5]==223 for x in q))
    def test_original_cadence(self):
        self.assertEqual([explosion.animation_state(i) for i in range(989,994)],[(0,1,3),(0,2,4),(0,3,5),(0,0,6),(1,1,7)])
        self.assertEqual(explosion.animation_state(989),explosion.animation_state(989+112))
    def test_hit_adds_one_burst(self):
        f=hoth.Flight();f.probe_field.objects=[probot.Probot(4000,0)]
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b)
        self.assertEqual((len(f.bursts),f.score,f.probots,f.hits),(1,25,5,1))
        self.assertFalse(f.probe_field.objects)
        self.assertEqual(len(hoth.Flight().bursts),0)
    def test_expand_and_expire(self):
        b=explosion.ProbeBurst(probot.Probot(5000,0));cam=Camera();d=vg.DisplayList();b.draw(d,cam,989)
        self.assertEqual(len(d.vecs),52)
        def width(d):
            xs=[q[k] for q in d.vecs for k in (0,2)];return max(xs)-min(xs)
        b.advance(.4,0);e=vg.DisplayList();b.draw(e,cam,989)
        self.assertGreater(width(e),width(d));self.assertTrue(all(math.isfinite(x) for q in e.vecs for x in q[:4]))
        b.advance(explosion.LIFE,0);self.assertFalse(b.alive);e=vg.DisplayList();b.draw(e,cam);self.assertFalse(e.vecs)
    def test_multiple_bursts_cleanup(self):
        f=hoth.Flight();f.probe_field.next_spawn=999
        for depth in (4000,5000):
            f.probe_field.objects=[probot.Probot(depth,0)]
            f.on_fire(laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY)))))
        self.assertEqual(len(f.bursts),2);self.assertEqual(f.score,50)
        f.advance(.2,0,-104);self.assertEqual(len(f.bursts),2)
        from game import fragments
        f.advance(explosion.LIFE,0,-104);self.assertTrue(f.bursts)
        f.advance(fragments.LIFE,0,-104);self.assertFalse(f.bursts)
        self.assertEqual(f.score,50)
if __name__=='__main__':unittest.main()
