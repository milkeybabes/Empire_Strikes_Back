import unittest
from collections import Counter
from game import fragment_motion as f, hoth, jedi, fragments, walkers, probot, explosion, vg
from game.math3d import Camera

class HothRefinementTests(unittest.TestCase):
    def test_captured_tick(self):
        a=f.Record(4077,-793,901,-909,-470,816,0,32)
        self.assertEqual(a.tick(),f.Record(3168,-1263,1717,-881,-456,616,0,31))
    def test_gravity_bounce_and_overflow(self):
        self.assertEqual(f.Record(32760,-32760,10,32,-32,-30,3,1).tick(),
                         f.Record(-32744,32744,10,31,-31,-185,3,0))
        a=f.Record(0,0,32760,0,0,100,3,2).tick()
        self.assertEqual((a.z,a.vz),(32760,-100))
        self.assertEqual(len(f.trajectory(a)),2)
    def test_launch_probe(self):
        expected=(f.Record(4077,-793,901,-909,-470,816,0,32),f.Record(4077,-793,645,-867,297,688,2,32))
        v=iter(n for q in expected for n in (q.vx&255,q.vy&255,q.vz//4&255))
        self.assertEqual(tuple(f.launch('probe',(7825,-740,1230),(4077,-793,645),lambda:next(v))),expected)
    def test_launch_at(self):
        expected=(f.Record(-20960,-27676,675,929,3,2056,7,32),f.Record(-21472,-28188,675,1002,-302,2552,6,32),f.Record(-21472,-27164,675,959,643,2056,8,32))
        v=iter(n for q in expected for n in (q.vx&255,q.vy&255,q.vz//4&255))
        self.assertEqual(tuple(f.launch('at',(-25029,-22454,512),(-21472,-27676,675),lambda:next(v))),expected)
    def test_dispatch_and_palette(self):
        for kind,ids in [('probe',[6,6]),('st',[21,20,22]),('at',[29,28,30])]:
            rs=list(f.launch(kind,(0,0,0),(-3000,0,600),lambda:0))
            self.assertEqual([f.MODEL[r.kind] for r in rs],ids)
            self.assertTrue(all(r.stat(3)==(3,255) for r in rs))
            self.assertTrue(all(f.trajectory(r)[9].stat(3)==(2,160) for r in rs))
    def test_pool_overwrites_round_robin(self):
        g=hoth.Flight()
        for _ in range(4):g.add_destruction(walkers.Walker('at',6500,0,0))
        slots=[i for b in g.bursts for i,p in b.fragments]
        self.assertEqual(len(slots),8);self.assertEqual(sorted(slots),list(range(8)))
        self.assertEqual(g.fragment_slot,4)
        self.assertEqual([len(b.fragments) for b in g.bursts],[0,2,3,3])
        g.enter_walkers();self.assertEqual(g.fragment_slot,0);self.assertFalse(g.bursts)
    def test_debris_after_primary_burst(self):
        b=explosion.DestructionBurst(walkers.Walker('at',12000,0,0))
        b.age=b.delay+1.5
        d=vg.DisplayList();b.draw(d,Camera());self.assertTrue(d.vecs)
    def test_wave_suppressed_while_letters_active(self):
        for phase in ('probes','walkers','hideout','falcon'):
            a=Counter(tuple(q) for q in hoth.hud_segments(0,phase=phase))
            b=Counter(tuple(q) for q in hoth.hud_segments(0,phase=phase,jedi_display=True))
            expected=Counter(tuple(q) for q in hoth.A['hud_static'][69:84]+hoth.A['wave1'])
            self.assertEqual(a-b,expected);self.assertFalse(b-a)
        j=jedi.Jedi();self.assertFalse(j.display_active);j.award(0);self.assertTrue(j.display_active)
        j.mask=0;self.assertFalse(j.display_active)
    def test_jedi_rays_only_during_award(self):
        j=jedi.Jedi();j.award(0)
        self.assertEqual(len(list(j.segments())),38) # 18 outline + 4*5 rays
        j.stage=2;self.assertEqual(len(list(j.segments())),18)
    def test_completed_display_returns_wave(self):
        j=jedi.Jedi()
        for i in range(4):j.award(i)
        for _ in range(49):j.display_tick()
        self.assertFalse(j.display_active);self.assertTrue(j.protected)

if __name__=='__main__':unittest.main()
