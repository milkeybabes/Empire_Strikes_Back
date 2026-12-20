import unittest
from game import probe_motion as pm, probe_appendages as pa, probe_view as pv, probe_projectile as pp, probot, hoth, walker_projectile as wp
from game.math3d import Camera


class ProbeRefinementTests(unittest.TestCase):
    def test_original_zero_upper_rate(self):
        for slot,(seed,spin,_,_) in enumerate(pm.INITIAL):
            a=seed;b=r=t=0;descending=False
            for n in range(256):
                a,b,r,t,descending=pm.angular_step(a,spin,b,r,t,descending,123)
                self.assertEqual(a,(seed+(n+1)*spin)&255)
                self.assertEqual((b,r,t,descending),(0,0,0,False))

    def test_rate_reload_and_clamp(self):
        self.assertEqual(pm.angular_step(0,3,0,1,0,False,89),(3,255,255,89,True))
        self.assertEqual(pm.angular_step(0,253,0,255,0,True,44),(253,0,1,44,False))
        self.assertEqual(pm.angular_step(0,3,64,17,0,False,0),(3,68,17,0,False))
        self.assertEqual(pm.angular_step(0,3,64,243,0,False,0),(3,60,243,0,False))
        # Near branch changes the register but does not store it, unless it reverses.
        self.assertEqual(pm.angular_step(0,3,0,4,0,False,0),(3,1,4,0,False))

    def test_retreat_outward(self):
        self.assertEqual(pm.retreat_seed(-20,20),(-36,36))
        self.assertEqual(pm.retreat_seed(0,-1),(16,-17))

    def test_mutable_appendages(self):
        m=(((0,0,-60,4,0),(31,0,-90,3,0),(62,0,-120,0,0),(94,0,-150,0,0)),)
        q=pa.step(m,lambda:self.fail('unexpected random read'))[0]
        self.assertEqual(q[0],(0,0,-60,3,0))
        self.assertEqual(q[1],(32,0,-90,2,0))
        self.assertEqual(q[2][:3],(63,0,-120))
        self.assertEqual(q[3][:3],(95,0,-150))
        # Actual clamp reversal of the selected point.
        m=(((0,0,-60,4,128),(0,0,-90,0,0),(0,0,-120,0,0),(32,0,-150,3,0)),)
        q=pa.step(m,lambda:self.fail('unexpected random read'))[0]
        self.assertEqual(q[3],(32,0,-150,2,8))

    def test_appendage_rng_reload(self):
        m=pa.initialize([probot.MODELS[9]])
        reads=iter(((255,129),(255,255)))
        q=pa.step(m,lambda:next(reads))[0]
        self.assertEqual(q[0][3:],(112,129))
        self.assertEqual(q[3][3],63)
        self.assertEqual(q[1:3],m[0][1:3])

    def test_model_geometry_uses_record_angles(self):
        a=list(probot.geometry(0,lower_angle=64,upper_angle=0,alt_counter=5))
        b=list(probot.geometry(99,lower_angle=64,upper_angle=0,alt_counter=5))
        self.assertEqual(a,b)
        self.assertEqual(a[0][0][1],(0,20,0))
        self.assertEqual(a[0][0][20],(20,0,5))

    def test_probe_launch_view_bounds(self):
        self.assertEqual(pv.flags((255,0,0),0,0),0)
        self.assertEqual(pv.flags((256,0,0),0,0),0x90)
        self.assertEqual(pv.flags((0x3c00,0,0),0,0),0)
        self.assertFalse(pv.cannon((1024,0,0)))
        self.assertTrue(pv.cannon((1025,0,0)))
        self.assertFalse(pv.cannon((1025,0,0),5))
        self.assertFalse(pv.transmission((0x3000,0,0),0,0))
        self.assertTrue(pv.transmission((0x2fff,0,0),0,0))
        self.assertFalse(pv.transmission((4096,3000,0),0,0))
        self.assertTrue(pv.transmission((4096,3000,0),300,0))

    def test_record_cooldown_shared_tick(self):
        p=probot.Probot(0,0);p.begin_entry(0,(-5000,1000),0)
        p.advance_entry(pm.ENTRY_PERIOD,0,-512,0,lambda:(120,0,0,0))
        self.assertEqual((p.cannon_cooldown,p.transmission_cooldown),(7,7))


class ImpactTests(unittest.TestCase):
    def test_shield_gate_boundaries(self):
        g=pp.shield_gate
        self.assertTrue(g(392,-448,-416,-512))
        self.assertTrue(g(392,447,479,512))
        for args in ((393,0,0,512),(392,448,0,512),(392,-449,0,512),
                     (392,0,480,512),(392,0,-417,512),(0,0,0,512),
                     (0x4000,0,0,32767)):
            self.assertFalse(g(*args),args)
        self.assertTrue(g(512,0,0,752))
        self.assertFalse(g(513,0,0,752))

    def test_shield_gate_integration_both_types(self):
        for kind in ('probe','st','at'):
            with self.subTest(kind=kind):
                f=hoth.Flight();f.ground.camera=Camera()
                if kind!='probe':
                    f.enter_walkers();f.ground.camera=Camera();f.next_walker_fire=float('inf')
                shot=pp.ProbeProjectile((750,0,0)) if kind=='probe' else wp.WalkerProjectile((750,0,0),0,kind)
                f.fireballs=[shot];update=f.update_probe_fire if kind=='probe' else f.update_walker_fire
                update();self.assertEqual((shot.state,f.shields),('impact',3))
                self.assertEqual(shot.burst_ticks,15);update();self.assertEqual(f.shields,3)

    def test_outside_gate_is_not_invented_arrival(self):
        f=hoth.Flight();f.ground.camera=Camera();s=pp.ProbeProjectile((350,0,400));f.fireballs=[s]
        f.update_probe_fire();self.assertTrue(s.alive);self.assertEqual((s.state,f.shields),('flight',4))

    def test_protected_impact_keeps_visual(self):
        f=hoth.Flight();f.ground.camera=Camera();f.jedi.timer=0x6000
        s=pp.ProbeProjectile((750,0,0));f.fireballs=[s];f.update_probe_fire()
        self.assertEqual((s.state,f.shields),('impact',4))

if __name__=='__main__':unittest.main()
