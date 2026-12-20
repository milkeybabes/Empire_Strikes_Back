import math,unittest
from game import st_view as st,st_motion,walkers
from game.math3d import Camera
from game.flight_motion import MotionStep
from game.hoth_original import transform60

# Original world camera at phase entry, forward along negative X.
C=((-16384,0,0),(0,-16384,0),(0,0,16384))

class STViewTests(unittest.TestCase):
    def test_camera_half_signed_and_wrap(self):
        self.assertEqual(st.camera67((-6001,301,2048),(0,0,512),C),(3001,-150,768))
        self.assertEqual(st.camera67((32767,0,0),(-32768,0,0),C),(1,0,0))
    def test_strict_visibility_boundaries(self):
        self.assertFalse(st.cone((16,0,0),16,16384))
        self.assertTrue(st.cone((17,-16,16),16,16384))
        self.assertFalse(st.cone((17,-17,0),16,16384))
        self.assertFalse(st.cone((16384,0,0),16,16384))
    def test_head_yaw_independent_of_legs(self):
        self.assertEqual(st.head_basis(0,0x40),st.body_basis(32))
        self.assertEqual(st.head_basis(0,0xc0),st.body_basis(-32))
        self.assertEqual(walkers.st_head_vertices(0),[tuple(p) for p in walkers.MODELS[17]])
        self.assertNotEqual(walkers.st_head_vertices(0x40),walkers.st_head_vertices(0))
        a=list(walkers.geometry('st',0,st_phase=0));b=list(walkers.geometry('st',0,st_phase=0x40))
        self.assertEqual(a[:2],b[:2]);self.assertNotEqual(a[2],b[2])
    def test_head_and_target_flags(self):
        r=st.evaluate((-6000,0,2048),(0,0,512),C,0,0)
        self.assertEqual(r.flags&0x16,0x16)
        self.assertEqual(r.head_sign,0)
        self.assertIsNotNone(r.head)
        # Facing away: base visible but head path skipped.
        r=st.evaluate((-6000,0,2048),(0,0,512),C,128,0)
        self.assertEqual(r.flags&0x16,0x10);self.assertIsNone(r.head)
    def test_retained_palette_latch(self):
        self.assertEqual(st.evaluate((6000,0,2048),(0,0,512),C,0,0,0x90).flags,0x80)
        self.assertEqual(st.evaluate((6000,0,2048),(0,0,512),C,0,0,0x80).flags,0)
    def test_live_steering_uses_previous_view_flags(self):
        w=walkers.Walker('st',6000,0,math.pi);w.slot=0
        cam=Camera();w.update(0,0,MotionStep(0,0),cam=cam)
        # Use a known state and verify the following movement consumes it.
        w.st_steering=st_motion.Steering(0,80,8)
        w.update_st_view(cam,0,(0,0))
        self.assertTrue(w.st_view.flags&0x10)
        expected=st_motion.steer(w.st_steering,w.st_view.flags,w.st_view.head_sign,0)
        w.update(walkers.ST_TICK,0,MotionStep(0,0),cam=cam)
        self.assertEqual(w.st_steering,expected)
    def test_view_uses_world_yaw_adapter(self):
        w=walkers.Walker('st',6000,0,math.pi);w.update(0,0,MotionStep(0,0),cam=Camera());a=w.st_view.anchor
        # Camera/relative coordinates change, but no movement is injected.
        w.update(0,0,MotionStep(0,0,.2),world_yaw=.2,cam=Camera())
        self.assertEqual(w.st_steering.angle,0)
        self.assertNotEqual(w.st_view.anchor,a)
