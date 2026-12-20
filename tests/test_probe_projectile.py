import unittest
from game import hoth, probe_projectile as pp, probot, laser, vg
from game.math3d import Camera

class ProbeProjectileTests(unittest.TestCase):
    def test_allocator_threshold_and_slot_order(self):
        for difficulty in range(32):
            delay,threshold,highest=pp.TABLE[min(difficulty,15)]
            for mask in range(64):
                occupied={i for i in range(6) if mask>>i&1}
                expected=next((i for i in range(highest,-1,-1) if i not in occupied),None)
                self.assertEqual(pp.launch_gate(difficulty,threshold,occupied),(delay,None))
                self.assertEqual(pp.launch_gate(difficulty,threshold+1,occupied),(delay,expected))
    def test_spread_gate(self):
        self.assertEqual(pp.spread(2,2,lambda:self.fail('unexpected RNG read')),(0,0))
        it=iter((255,128));self.assertEqual(pp.spread(2,1,lambda:next(it)),(-1,-128))
    def test_signed_motion(self):
        self.assertEqual(tuple(pp.contract_word(v) for v in (-2404,-2532,-181)),(-2104,-2216,-159))
        self.assertEqual(pp.contract_word(9),7)
    def test_shapes(self):
        for i in range(112):
            self.assertEqual(len(list(pp.segments(i))),52)
            self.assertEqual(len(list(pp.segments(i,burst=True))),30)
        self.assertEqual(pp.scale_word(8192),0x7600)
        self.assertEqual(pp.scale_word(4096),0x7500)
    def test_normal_game_launches_without_diagnostic(self):
        e=[];f=hoth.Flight(sound=e.append)
        for _ in range(180):f.advance(hoth.DT,0,-104)
        self.assertFalse(f.test_fireballs)
        self.assertGreater(f.probe_shots_launched,0)
        self.assertEqual(e.count(0x3d),f.probe_shots_launched)
        self.assertTrue(all(isinstance(s,pp.ProbeProjectile) for s in f.fireballs))
    def test_reject_full_pool_and_cooldown(self):
        e=[];f=hoth.Flight(sound=e.append);p=probot.Probot(4000,0);p.slot=0;p.cannon_cooldown=0
        f.projectile_random=lambda:255
        f.fireballs=[pp.ProbeProjectile((4000,0,0),i) for i in (0,1)]
        self.assertFalse(f.launch_probe_projectile(p));self.assertEqual(p.cannon_cooldown,32);self.assertEqual(e,[])
    def test_interception_burst_reserves_slot(self):
        e=[];f=hoth.Flight(sound=e.append);f.ground.camera=Camera();s=pp.ProbeProjectile((3000,0,0),1);f.fireballs=[s]
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b)
        self.assertEqual(f.score,3);self.assertEqual(s.state,'burst');self.assertEqual(e,[0x4d,0x3e,0x3b,0x4d]);self.assertIn(s,f.fireballs)
        self.assertFalse(s.hit(f.ground.camera,0,-104));s.update_native(15*pp.PERIOD,f.ground.camera,None);self.assertFalse(s.alive)
    def test_timeout_does_not_hit(self):
        s=pp.ProbeProjectile((900,0,0));s.age=111;s.update_native(pp.PERIOD,Camera(),None)
        self.assertTrue(s.alive);self.assertEqual((s.state,s.burst_ticks),('burst',8));self.assertFalse(s.arrived())
        s.update_native(8*pp.PERIOD,Camera(),None);self.assertFalse(s.alive)
    def test_repeat_impact_warning_once_per_mission(self):
        e=[];f=hoth.Flight(sound=e.append);f.projectile_impact();f.projectile_impact();f.projectile_impact()
        self.assertEqual(e.count(0x19),1);self.assertEqual(f.shields,1)
        f.enter_walkers();self.assertFalse(f.projectile_repeat_warning)
