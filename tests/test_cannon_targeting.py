import math,unittest
from game import at_motion as at, st_view as st, st_motion, walkers, walker_projectile as wp, probe_projectile as pp, hoth, laser
from game.math3d import Camera
from game.hoth_original import divide,mac

class CannonTargetingTests(unittest.TestCase):
    def test_original_muzzle_side(self):
        self.assertEqual(at.muzzle_point(False),(1500,450,-675))
        self.assertEqual(at.muzzle_point(True),(1500,-450,-675))
        w=walkers.Walker('at',10000,0,math.pi);w.at_head=at.Head(0,0,0,0)
        self.assertAlmostEqual(w.fire_origin(False)[1],-450)
        self.assertAlmostEqual(w.fire_origin(True)[1],450)
        self.assertEqual(w.fire_origin(False)[2],walkers.AT_BASE+at.HEAD_OFFSET[2]-675)
    def test_st_muzzle_not_centroid(self):
        w=walkers.Walker('st',10000,0,math.pi);w.st_steering=st_motion.Steering(0,0,0)
        for a,b in zip(w.fire_origin(),(9780,0,walkers.ST_BASE-105)):self.assertAlmostEqual(a,b)
    def test_gate_uses_original_aim_bit(self):
        for kind in ('at','st'):
            w=walkers.Walker(kind,10000,0,math.pi)
            for flags in range(256):
                w.st_view=st.View(flags,0,(1,0,0));w.at_view=at.View(flags)
                self.assertEqual(wp.eligible(Camera(),w),bool(flags&2))
    def test_failed_launch_does_not_alternate(self):
        f=hoth.Flight();f.enter_walkers();w=walkers.Walker('at',10000,0,math.pi)
        f.projectile_random=lambda:0
        self.assertFalse(f.launch_walker_projectile(w));self.assertFalse(w.cannon_side)
        f.projectile_random=lambda:255
        self.assertTrue(f.launch_walker_projectile(w));self.assertTrue(w.cannon_side)
        self.assertTrue(f.launch_walker_projectile(w));self.assertFalse(w.cannon_side)
        self.assertEqual([p.muzzle_side for p in f.fireballs],[False,True])
        self.assertFalse(f.launch_walker_projectile(w));self.assertFalse(w.cannon_side)
    def test_octagonal_envelope_boundaries(self):
        for depth in (256,512,1024,3000,16000,32512):
            r=pp.hit_radius(depth)
            self.assertEqual(r,mac(((128,divide(512,depth)),))+10)
            for sign in (-1,1):
                self.assertTrue(pp.hit_envelope(sign*r,sign*(r//2),depth))
                self.assertFalse(pp.hit_envelope(sign*r,sign*(r//2+1),depth))
                self.assertFalse(pp.hit_envelope(sign*(r+1),0,depth))
            self.assertFalse(pp.hit_envelope(r,r,depth))
    def test_nearest_projectile_equal_depth_uses_low_slot(self):
        f=hoth.Flight();f.ground.camera=Camera()
        a=pp.ProbeProjectile((3000,0,0),5);b=pp.ProbeProjectile((3000,0,0),0)
        f.fireballs=[a,b]
        bolt=laser.Bolt(-1,(0,-640),(0,round(-104/(laser.Q*laser.SY))))
        f.on_fire(bolt)
        self.assertEqual((a.state,b.state,f.score),('flight','burst',3))
    def test_st_raw_launch_delta(self):
        C=((-16384,0,0),(0,-16384,0),(0,0,16384))
        v=st.evaluate((-6000,0,2048),(0,0,512),C,0,0)
        self.assertEqual(v.launch_delta,(-5560,0,1326))
