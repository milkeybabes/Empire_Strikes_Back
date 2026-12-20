import unittest
from game import bolo,hoth,vg
from game.math3d import Camera
from game.walkers import Walker,AT_BASE,AT_HEADING,leg_pose,turn,OPS

class BoloTests(unittest.TestCase):
    def test_original_stock(self):
        self.assertEqual([bolo.initial_stock(i) for i in (0,4,5,10,15,20,25,255)],[4,4,5,6,7,8,9,9])
    def test_miss_state(self):
        b=bolo.Bolo(Camera(),(0,-104));b.advance(bolo.UPDATE_PERIOD)
        self.assertEqual((b.ticks,b.a,b.b),(39,223,33))
        b.advance(39*bolo.UPDATE_PERIOD);self.assertFalse(b.active)
    def test_hit_state(self):
        b=bolo.Bolo(Camera(),(0,-104),True);b.advance(bolo.HIT_UPDATE_PERIOD)
        self.assertEqual((b.ticks,b.a,b.b),(9,211,69))
        b.advance(9*bolo.HIT_UPDATE_PERIOD);self.assertFalse(b.active)
    def test_original_white_links(self):
        b=bolo.Bolo(Camera(),(0,-104));d=vg.DisplayList();b.advance(2*bolo.UPDATE_PERIOD);b.draw(d,Camera())
        self.assertEqual(len(d.vecs),38)
        links=[v for v in d.vecs if v[4]==vg.PALETTE[vg.WHITE] and v[5]==112/255]
        self.assertEqual(len(links),2);self.assertEqual(links[0][:2],links[1][:2])
    def test_stock_active_slot_and_exhaustion(self):
        f=hoth.Flight();self.assertFalse(f.launch_cable());f.enter_walkers();f.walker_field.objects=[]
        self.assertEqual(f.cables,4)
        for n in range(3,-1,-1):
            self.assertTrue(f.launch_cable());self.assertEqual(f.cables,n)
            self.assertFalse(f.launch_cable());f.bolo=None
        self.assertFalse(f.launch_cable());self.assertEqual(f.score,0)
        f.enter_walkers();self.assertEqual(f.cables,4);self.assertIsNone(f.bolo)
    def test_at_at_leg_hit_scores_once(self):
        f=hoth.Flight();f.enter_walkers();f.ground.camera=Camera()
        w=Walker('at',10000,0,AT_HEADING);f.walker_field.objects=[w]
        q=next(f.walker_field.knees(w,f.ground.camera))
        x,y=f.ground.camera.world_to_screen(q)
        f.x=round(x/(hoth.Q*hoth.SX));f.y=round(y/(hoth.Q*hoth.SY))
        self.assertTrue(f.launch_cable());self.assertFalse(f.bolo.hit)
        from game.flight_motion import MotionStep
        for _ in range(12):
            f.bolo.advance(bolo.UPDATE_PERIOD,step=MotionStep(0,0));f.check_cable_contact()
            if f.bolo.hit:break
        self.assertTrue(f.bolo.hit)
        self.assertEqual((f.cables,f.score,f.cable_hits,f.walker_field.destroyed),(3,75,1,1))
        self.assertFalse(f.walker_field.objects);self.assertFalse(f.launch_cable())
    def test_at_st_not_cable_target(self):
        f=hoth.Flight();f.enter_walkers();w=Walker('st',10000,0,0);f.walker_field.objects=[w]
        self.assertTrue(f.launch_cable());self.assertFalse(f.bolo.hit);self.assertEqual(f.walker_field.objects,[w])
    def test_held_control_does_not_repeat(self):
        f=hoth.Flight();f.enter_walkers();f.walker_field.objects=[];f.walker_field.next_spawn=float('inf')
        f.advance(.1,0,-104,cable=True);self.assertEqual(f.cables,3)
        f.advance(6,0,-104,cable=True);self.assertIsNone(f.bolo);self.assertEqual(f.cables,3)
        f.advance(.01,0,-104,cable=False);f.advance(.01,0,-104,cable=True);self.assertEqual(f.cables,2)
    def test_live_hud_count(self):
        from game import mission,hud
        h=list(hoth.hud_segments(0,phase='walkers',cables=3))
        self.assertTrue(set(hud.text('3 TOW CABLES',-140,200,7)).issubset(set(map(tuple,h))))

    def test_original_gate_and_height(self):
        self.assertTrue(bolo.axis_contact(682+1536-1,1536))
        self.assertFalse(bolo.axis_contact(682+1536,1536))
        self.assertFalse(bolo.axis_contact(-682-1536,-1536))
        self.assertEqual(bolo.launch_input(-120,36),(1536,-360,108))
        self.assertEqual(bolo.next_height(1246),2150)
        self.assertEqual(bolo.caught_height(8192),4864)
