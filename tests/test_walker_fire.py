import unittest
from math import exp
from game import hoth, laser, vg, walker_projectile as wp
from game.fireball import WalkerFireball, WALKER_GROWTH
from game.math3d import Camera

class WalkerFireTests(unittest.TestCase):
    def test_normal_launch_and_origin(self):
        events=[];f=hoth.Flight(sound=events.append);f.enter_walkers()
        for _ in range(100):
            f.advance(hoth.DT,0,-104)
            if f.walker_shots_launched:break
        self.assertGreater(f.walker_shots_launched,0)
        shot=f.fireballs[-1]
        self.assertIsInstance(shot,wp.WalkerProjectile)
        self.assertEqual(shot.pos,f.last_walker_shooter.fire_origin(shot.muzzle_side))
        self.assertEqual(events.count(0x41),f.walker_shots_launched)
        self.assertFalse(f.test_fireballs)
        # ROM launch eligibility is not a guarantee that the host aperture
        # contains the muzzle. Test art at a controlled visible position.
        self.assertTrue(wp.eligible(f.ground.camera,f.last_walker_shooter))
        visible=wp.WalkerProjectile((4000,0,0),shot.slot,shot.kind)
        d=vg.DisplayList();visible.draw(d,Camera(),0)
        self.assertEqual(len(d.vecs),18)
    def test_growth_and_projection(self):
        f=WalkerFireball(10666,2000,300);cam=Camera()
        a=f.screen(cam);s=f.scale(cam)
        f.update(3.4417612433828)
        self.assertAlmostEqual(f.scale(cam)/s,exp(WALKER_GROWTH*3.4417612433828))
        for x,y in zip(a,f.screen(cam)):self.assertAlmostEqual(x,y)
        self.assertFalse(f.arrived())
        f.update(1);self.assertTrue(f.arrived())
    def test_interception_in_walker_phase(self):
        f=hoth.Flight();f.enter_walkers();f.ground.camera=Camera()
        f.fireballs=[WalkerFireball(3000,0,0)]
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b)
        self.assertEqual((f.score,f.fireball_hits,f.shields),(3,1,4))
        self.assertFalse(f.fireballs)
    def test_impact_once_and_escape(self):
        f=hoth.Flight();f.enter_walkers();f.next_walker_fire=float('inf')
        f.fireballs=[WalkerFireball(465,0,0),WalkerFireball(465,5000,0)]
        f.advance(.1,0,-104)
        self.assertEqual((f.shields,f.impacts),(3,1))
        self.assertFalse(f.fireballs)
        f.advance(.1,0,-104);self.assertEqual(f.shields,3)
    def test_two_live_projectile_cap(self):
        f=hoth.Flight();f.enter_walkers()
        # Isolate the existing projectile pacing/cap from the changed
        # deployment: a visible eligible muzzle throughout this test.
        from game.walkers import Walker
        f.projectile_random=lambda:255
        f.walker_field.next_spawn=float('inf')
        w=Walker('st',12000,0,1.35);f.walker_field.objects=[w]
        peak=0
        for _ in range(130):
            w.depth=12000;w.lateral=0
            f.advance(.1,0,-104)
            peak=max(peak,len(f.fireballs))
        self.assertEqual(peak,2)
        self.assertGreaterEqual(f.walker_shots_launched,3)
    def test_no_shooters_no_launch(self):
        f=hoth.Flight();f.enter_walkers();f.walker_field.objects.clear();f.walker_field.next_spawn=float('inf')
        f.advance(8,0,-104)
        self.assertFalse(f.fireballs);self.assertEqual(f.walker_shots_launched,0)
    def test_probe_projectiles_cleared_at_handoff(self):
        from game.fireball import Fireball
        f=hoth.Flight();f.fireballs=[Fireball(9000,0)]
        f.enter_walkers();self.assertFalse(f.fireballs)
        self.assertEqual(f.walker_shots_launched,0)
        self.assertEqual(f.next_walker_fire,f.t)
