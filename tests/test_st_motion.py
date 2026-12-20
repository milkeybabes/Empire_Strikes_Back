import math, unittest
from game import st_motion as st, walkers
from game.flight_motion import MotionStep

class STMotionTests(unittest.TestCase):
    def test_cardinal_displacement_and_signed_wrap(self):
        self.assertEqual([st.displacement(a) for a in (0,64,128,192)],[(180,0),(0,-180),(-180,0),(0,180)])
        self.assertEqual(st.position6(32760,0,0),(-32596,0))
        self.assertEqual(st.position6(100,20,0,absolute=False,player=(500,-100)),(780,-80))
    def test_steering_flags(self):
        s=st.Steering(20,80,8)
        self.assertEqual(st.steer(s,0,0,0),st.Steering(24,88,10))
        self.assertEqual(st.steer(s,4,0,0),st.Steering(21,88,6))
        self.assertEqual(st.steer(s,0x10,0,0),st.Steering(20,72,244))
        self.assertEqual(st.steer(s,0x12,0,0),st.Steering(24,88,2))
    def test_overflow_preserves_phase_and_random_sign(self):
        s=st.Steering(254,120,16)
        self.assertEqual(st.steer(s,0,0,0),st.Steering(2,120,8))
        self.assertEqual(st.steer(s,0,0,128),st.Steering(2,120,248))
    def test_live_clock_displacement_and_pose(self):
        w=walkers.Walker('st',5000,500,math.pi);w.slot=0
        calls=[]
        def rng():calls.append(1);return 0,0,0,0
        w.update(walkers.ST_TICK/2,0,MotionStep(0,0),random_pair=rng)
        self.assertEqual((w.depth,w.lateral,w.st_counter),(5000,500,0))
        w.update(walkers.ST_TICK/2,0,MotionStep(0,0),random_pair=rng)
        self.assertEqual((w.depth,w.lateral,w.st_counter),(4820,500,1))
        self.assertEqual(len(calls),1)
        self.assertEqual(w.st_steering,st.Steering(0,64,12))
    def test_camera_turn_does_not_change_world_heading(self):
        w=walkers.Walker('st',5000,0,math.pi);w.slot=0
        w.update(0,0,MotionStep(0,0,.3),world_yaw=.3)
        self.assertEqual(w.st_steering.angle,0)
        w.update(walkers.ST_TICK,0,MotionStep(0,0),world_yaw=.3)
        self.assertAlmostEqual(w.heading+.3,math.pi)
        self.assertAlmostEqual(w.depth,4820*math.cos(.3))
        self.assertAlmostEqual(w.lateral,-4820*math.sin(.3))
    def test_counter_wraps_as_byte(self):
        w=walkers.Walker('st',5000,0,math.pi);w.update(0,0,MotionStep(0,0));w.st_counter=255
        w.update(walkers.ST_TICK,0,MotionStep(0,0));self.assertEqual(w.st_counter,0)
