import unittest
from game import at_articulation as at, walkers, bolo, vg
from game.math3d import Camera

class AtArticulationTests(unittest.TestCase):
    def test_source_selectors_and_phase_period(self):
        self.assertEqual([[leg[0] for leg in s] for s in at.DATA['slots']],[[4,7,10,13],[16,19,22,25],[28,31,34,37]])
        self.assertEqual(len(at.DATA['keyframes']),36)
        for selector in range(4,40):
            self.assertEqual(sum(k[2] for k in at.DATA['keyframes'][str(selector)]),80)
            for p in range(80):self.assertEqual(at.interpolate(selector,p),at.interpolate(selector,p+80))
    def test_known_front_and_rear_writer_words(self):
        self.assertEqual(at.leg_vertices(0,0,0),[(988,497,183),(1500,625,375),(1500,369,375),(1417,497,-1656),(1929,625,-1656),(1929,369,-1656),(1665,497,-3712),(2177,625,-3712),(2177,369,-3712),(1409,497,-4096),(2433,753,-4096),(2433,241,-4096)])
        self.assertEqual(at.leg_vertices(0,2,0)[9:], [(-2556,-497,-3646),(-1532,-241,-3646),(-1532,-753,-3646)])
    def test_interpolation_uses_separate_truncation(self):
        # selector $05, phase 1, 429 -> 488 and 8 -> 25 over 10 updates.
        self.assertEqual(at.interpolate(5,1),(434,0,9))
    def test_collapse_keeps_feet_world_height_and_xy(self):
        for slot in range(3):
            for leg in range(4):
                for p in (0,19,41,79):
                    normal=at.leg_vertices(slot,leg,p)
                    for h in range(0,8193,1024):
                        drop=(8192-h)//2
                        down=at.leg_vertices(slot,leg,p,h)
                        self.assertEqual([q[:2] for q in normal],[q[:2] for q in down])
                        self.assertEqual([q[2]-n[2]-drop for n,q in zip(normal,down)],[-drop]*3+[-drop//2]*3+[0]*6)
    def test_live_slots_and_knee_point(self):
        age=19*walkers.AT_TICK
        for slot in range(3):
            w=walkers.Walker('at',16000,0,0,age);w.slot=slot
            g=list(walkers.geometry('at',age,0,slot))
            for leg in range(4):self.assertEqual(g[leg+1][0],at.leg_vertices(slot,leg,19))
            expected=[(w.depth+x,w.lateral+y,walkers.AT_BASE+z) for x,y,z in (at.knee_point(slot,i,19) for i in range(4))]
            self.assertEqual(list(walkers.WalkerField.knees(w,Camera())),expected)
            dl=vg.DisplayList();w.draw(dl,Camera());self.assertTrue(dl.vecs)
    def test_caught_animation_freezes_original_phase(self):
        w=walkers.Walker('at',16000,0,0,37*walkers.AT_TICK);w.slot=2;e=walkers.WalkerHit(w)
        for _ in range(8):
            e.update(bolo.HIT_UPDATE_PERIOD,0)
            self.assertEqual(walkers.at_phase(w.age),37)
            self.assertEqual(list(walkers.geometry('at',w.age,w.body_drop,w.slot))[1][0],at.leg_vertices(2,0,37,e.raw_height))
