import unittest
from game import hoth, walker_projectile as wp, probe_projectile as pp, laser, vg
from game.walkers import Walker
from game.math3d import Camera

class WalkerProjectileTests(unittest.TestCase):
    def test_table_and_all_slot_masks(self):
        for i in range(256):
            delay,threshold,highest=wp.TABLE[min(i,16)]
            for mask in range(64):
                occupied={k for k in range(6) if mask>>k&1}
                expected=next((k for k in range(highest,-1,-1) if k not in occupied),None)
                self.assertEqual(wp.allocate(i,occupied,lambda:threshold),(delay,None))
                self.assertEqual(wp.allocate(i,occupied,lambda:threshold+1),(delay,expected))
    def test_alternate_bypass(self):
        self.assertEqual(wp.allocate(0,{5},lambda:self.fail('unexpected random read'),alternate=True,cooldown=0),(0,4))
        self.assertEqual(wp.allocate(0,set(range(6)),lambda:self.fail('unexpected random read'),alternate=True,cooldown=3),(3,None))
    def test_initial_cooldown_and_difficulty(self):
        for kind in ('st','at'):
            w=Walker(kind,12000,0,0);self.assertEqual(w.cannon_cooldown,8)
            for i in range(8):w.cannon_cooldown=wp.decrement(w.cannon_cooldown);self.assertEqual(w.cannon_cooldown,7-i)
            self.assertEqual(wp.decrement(w.cannon_cooldown),0)
        self.assertEqual([wp.initial_difficulty(i) for i in (0,1,2,14,15,16,31)],[2,4,6,30,16,18,16])
    def test_shared_pool_and_failed_launch(self):
        e=[];f=hoth.Flight(sound=e.append);f.enter_walkers();f.projectile_random=lambda:255
        st=Walker('st',12000,0,0);at=Walker('at',12000,0,0)
        self.assertTrue(f.launch_walker_projectile(st));self.assertTrue(f.launch_walker_projectile(at))
        self.assertEqual([(s.slot,s.object_type) for s in f.fireballs],[(1,3),(0,2)])
        self.assertFalse(f.launch_walker_projectile(st));self.assertEqual(st.cannon_cooldown,15);self.assertEqual(e,[0x41,0x41])
        f.walker_difficulty=16
        for _ in range(4):self.assertTrue(f.launch_walker_projectile(st))
        self.assertEqual({s.slot for s in f.fireballs},set(range(6)));self.assertFalse(f.launch_walker_projectile(at))
        self.assertEqual(e.count(0x41),6)
    def test_random_rejection_and_independent_cooldown(self):
        f=hoth.Flight();f.enter_walkers();f.projectile_random=lambda:128
        a,b=Walker('st',12000,0,0),Walker('at',12000,0,0)
        self.assertFalse(f.launch_walker_projectile(a));self.assertEqual((a.cannon_cooldown,b.cannon_cooldown),(15,8));self.assertFalse(f.fireballs)
    def test_integer_movement(self):
        for kind in ('at','st'):
            s=wp.WalkerProjectile((2404,2532,-181),1,kind);s.update_native(wp.PERIOD,Camera(),None)
            self.assertEqual(s.pos,(2104.,2216.,-159.));self.assertEqual(s.age,1)
    def test_intercept_retains_slot_and_sound(self):
        e=[];f=hoth.Flight(sound=e.append);f.enter_walkers();f.ground.camera=Camera();f.projectile_random=lambda:255
        s=wp.WalkerProjectile((3000,0,0),1,'st');f.fireballs=[s]
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b)
        self.assertEqual((f.score,s.state,s.burst_ticks),(3,'burst',15));self.assertEqual(e,[0x4d,0x3e,0x3b,0x4d])
        self.assertIn(s,f.fireballs);self.assertFalse(s.hit(Camera(),0,-104))
        w=Walker('at',12000,0,0);self.assertTrue(f.launch_walker_projectile(w));self.assertEqual(f.fireballs[-1].slot,0)
        self.assertFalse(f.launch_walker_projectile(w))
        s.update_native(14*wp.PERIOD,Camera(),None);self.assertTrue(s.alive)
        s.update_native(wp.PERIOD,Camera(),None);self.assertFalse(s.alive);self.assertTrue(f.launch_walker_projectile(w))
    def test_lifetime_burst(self):
        s=wp.WalkerProjectile((900,0,0),0,'at');s.age=111;s.update_native(wp.PERIOD,Camera(),None)
        self.assertEqual((s.state,s.burst_ticks),('burst',8));self.assertFalse(s.arrived())
        s.update_native(8*wp.PERIOD,Camera(),None);self.assertFalse(s.alive)
    def test_original_burst_art_and_clipping(self):
        self.assertEqual(len(wp.BURST['shapes']),4)
        for row in wp.BURST['shapes']:
            self.assertEqual(len(row),4)
            for shape in row:self.assertEqual(len(shape),108)
        s=wp.WalkerProjectile((3000,0,0),0,'st');s.explode(Camera());d=vg.DisplayList();s.draw(d,Camera(),0)
        self.assertTrue(d.vecs);self.assertTrue(all(-560<=q[k]<=560 and -640<=q[k+1]<=640 for q in d.vecs for k in (0,2)))

    def test_burst_strokes_keep_fixed_origin(self):
        # User's 02AL F12 capture: type 2, slot 0, ten ticks remaining.
        # Replay its position and camera, and test every root/inner phase.
        from game.math3d import Frame
        cam=Camera();cam.pos=(0.,0.,2547.4129200001903)
        cam.fr=Frame((1,0,0),(0.,.9977381629149066,-.06722022212985833),
                     (0.,.06722022212985833,.9977381629149066))
        for kind,vertical_scale in (('at',1.),('st',None)):
            for state in ('burst','impact'):
                shot=wp.WalkerProjectile((1924.,140.,2665.),0,kind,vertical_scale=vertical_scale)
                shot.explode(cam,impact=(state=='impact'));shot.burst_ticks=10
                p=shot.screen(cam)
                if state=='burst':
                    # Source $9413: exponent 3 + 1, mantissa unchanged.
                    sc=pp.avg_scale(0x7470);color=5;inten=87
                else:
                    sc=pp.avg_scale(0x70a0);color=7;inten=160
                for field in range(4):
                    d=vg.DisplayList();shot.draw(d,cam,field)
                    expected=vg.DisplayList()
                    for a,b,c,e,z in wp.BURST['shapes'][field][(-field)%4]:
                        seg=vg.clip_line(p[0]+a*sc*laser.SX,p[1]+b*sc*laser.SY,
                                         p[0]+c*sc*laser.SX,p[1]+e*sc*laser.SY,*cam.bounds)
                        if seg:expected.line(*seg,color,(z*inten//8)/255)
                    self.assertEqual(len(d.vecs),len(expected.vecs))
                    if state=='burst':self.assertEqual(len(d.vecs),108)
                    for got,want in zip(d.vecs,expected.vecs):
                        for x,y in zip(got[:4],want[:4]):self.assertAlmostEqual(x,y,places=9)
                        self.assertEqual(got[4:],want[4:])
