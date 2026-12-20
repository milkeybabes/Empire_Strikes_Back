import math,unittest
from game import at_motion as at,walkers,vg,bolo
from game.flight_motion import MotionStep
from game.math3d import Camera

class AtMotionTests(unittest.TestCase):
    def test_original_longitudinal_step_wrap(self):
        self.assertEqual(at.position(32760,-17),(-32725,-17))
        self.assertEqual(at.position(-32000,123),(-31949,123))
    def test_capture_head_transition(self):
        self.assertEqual(at.steer(at.Head(0xe1,3,0xa1,0xfe),0x50,0xad,0x21,0,0),at.Head(0xe4,3,0x9f,0xfe))
    def test_head_turn_towards_aim(self):
        h=at.Head(0,3,0xc0,2)
        self.assertEqual(at.steer(h,4,128,0,0,0),at.Head(253,253,190,253))
    def test_signed_overflow_preserves_yaw_and_changes_rate(self):
        h=at.Head(127,3,255,2)
        self.assertEqual(at.steer(h,0,0,0,128,128),at.Head(127,255,255,255))
        self.assertEqual(at.steer(h,0,0,0,0,0),at.Head(127,1,255,1))
    def test_head_basis_original_quarter_turns(self):
        self.assertEqual(at.head_basis(at.Head(0,0,0,0)),((16384,0,0),(0,16384,0),(0,0,16384)))
        self.assertEqual(at.head_vertices([(0,0,0)],at.Head(0,0,0,0)),[at.HEAD_OFFSET])
        self.assertNotEqual(at.head_basis(at.Head(64,0,192,0)),at.head_basis(at.Head(0,0,0,0)))
    def test_world_axis_travel_not_body_heading(self):
        w=walkers.Walker('at',10000,0,math.pi/2)
        w.update(walkers.AT_TICK/2,0,MotionStep(0,0))
        self.assertEqual(w.depth,10000)
        w.update(walkers.AT_TICK/2,0,MotionStep(0,0),world_yaw=math.pi/2)
        self.assertAlmostEqual(w.depth,10000);self.assertAlmostEqual(w.lateral,51)
        self.assertEqual(w.at_pose(),1)
    def test_live_head_draw_and_eye_change_and_freeze(self):
        w=walkers.Walker('at',15000,0,math.pi);cam=Camera()
        p=w.eye_polygon(cam);origin=w.fire_origin()
        w.update(walkers.AT_TICK*3,0,MotionStep(0,0),cam=cam)
        self.assertNotEqual(w.eye_polygon(cam),p);self.assertNotEqual(w.fire_origin(),origin)
        h=w.at_state();pose=w.at_pose();effect=walkers.WalkerHit(w)
        effect.update(bolo.HIT_UPDATE_PERIOD,0,MotionStep(0,0))
        self.assertEqual((w.at_state(),w.at_pose()),(h,pose))
        dl=vg.DisplayList();w.draw(dl,cam);self.assertTrue(dl.vecs)
