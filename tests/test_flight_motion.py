import math,unittest
from game import hoth,vg,walkers
from game.flight_motion import *
from game.math3d import Camera

class FlightMotionTests(unittest.TestCase):
    def test_original_integer_kernels(self):
        self.assertEqual(horizontal_delta((-ONE,0,0,-ONE),0),(-512,0))
        self.assertEqual(horizontal_delta((-ONE,0,0,-ONE),112),(-512,-448))
        self.assertEqual(horizontal_delta((-ONE,0,0,-ONE),-112),(-512,444))
        self.assertEqual(horizontal_delta((-16356,-915,915,-16356),-9),(-510,60))
        self.assertEqual(vertical_delta(-510,60,-16),-33)
        self.assertEqual(bank_update(-16,-58),-32)
        self.assertEqual(bank_update(-32,78),-16)
        r,s,c=turn_update(12,-97)
        self.assertEqual((r,s,c),(37,0x100,0x3ffe))
        self.assertEqual(rotate_matrix((-16356,-915,915,-16356),s,c),(-16340,-1170,1170,-16340))
    def test_full_turn_is_progressive_and_recentres_bank(self):
        m=FlightMotion();m.advance(PERIOD,112,0)
        self.assertEqual(m.bank,16);self.assertGreater(m.yaw,0);self.assertGreater(m.side,m.forward*.80)
        for _ in range(40):m.advance(PERIOD,112,0)
        self.assertEqual(m.bank,560)
        c=Camera();m.camera(c);self.assertEqual(c.fr.r[2],-9818/16384)
        for _ in range(40):m.advance(PERIOD,0,0)
        self.assertEqual(m.bank,0);self.assertAlmostEqual(m.side,0,delta=15)
    def test_left_right_change_heading_and_altitude(self):
        a,b=FlightMotion(),FlightMotion()
        for _ in range(10):a.advance(PERIOD,75,60);b.advance(PERIOD,-75,-60)
        self.assertGreater(a.yaw,0);self.assertLess(b.yaw,0);self.assertGreater(a.height,FLOOR);self.assertEqual(b.height,FLOOR)
        for _ in range(100):a.advance(PERIOD,0,120)
        self.assertEqual(a.height,CEILING)
    def test_common_frame_preserves_relative_distances(self):
        step=MotionStep(200,150,.25)
        a=(3000,700);b=(4000,800)
        self.assertAlmostEqual(math.dist(step.point(*a),step.point(*b)),math.dist(a,b))
        w=walkers.Walker('at',*a,math.pi,age=.3)
        old=walkers.turn((100,200,0),w.heading);old=(w.depth+old[0],w.lateral+old[1])
        w.update(0,0,step=step)
        new=walkers.turn((100,200,0),w.heading);new=(w.depth+new[0],w.lateral+new[1])
        self.assertAlmostEqual(math.dist(new,step.point(*old)),0)
    def test_steer_both_sides_into_leg_gap(self):
        for off in (-1800,1800):
            f=hoth.Flight();f.practice_walkers(off)
            for _ in range(150):
                if not f.walker_field.objects:break
                w=f.walker_field.objects[0]
                x=max(-250,min(250,w.lateral*.10)) if w.depth>1000 else max(-100,min(100,w.lateral*.15))
                f.advance(.05,x,-104)
            self.assertEqual((f.trick_count,f.score),(1,5000))
            self.assertFalse(f.walker_field.objects)
        f=hoth.Flight();f.practice_walkers(1800);f.advance(8,0,-104)
        self.assertEqual(f.trick_count,0)
    def test_full_deflection_changes_terrain_and_walker_view(self):
        a,b=hoth.Flight(),hoth.Flight();a.practice_walkers();b.practice_walkers()
        a.advance(1,350,-104);b.advance(1,0,-104)
        self.assertGreater(a.motion.yaw,.1);self.assertLess(a.walker_field.objects[0].lateral,-2000)
        self.assertNotEqual(a.ground.points,b.ground.points)
        self.assertTrue(all(math.isfinite(q) for v in a.display().vecs for q in v[:4]))
    def test_chunked_neutral_step_equivalence(self):
        a,b=hoth.Flight(),hoth.Flight();a.practice_walkers();b.practice_walkers()
        a.advance(2,150,-104)
        for _ in range(200):b.advance(.01,150,-104)
        self.assertEqual(a.motion.bank,b.motion.bank);self.assertEqual(a.motion.matrix,b.motion.matrix)
        self.assertEqual(a.display().vecs,b.display().vecs)
