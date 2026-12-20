import unittest
from game import bolo, transmission as tx, probot, walkers, vg, walker_projectile as wp, hoth
from game.math3d import Camera
from game.flight_motion import MotionStep

class TransmissionKernel(unittest.TestCase):
    def test_history_and_acceleration(self):
        s=tx.Transmission(probot.Probot(4000,0))
        start=s.positions[0]
        for i in range(1,7):
            s.update(tx.PERIOD,0,MotionStep(100,0))
            self.assertEqual(s.positions[0],(start[0],start[1],start[2]+8*i*(i+1)))
            self.assertEqual(s.velocity[2],16*(i+1))
            self.assertEqual(s.positions[-1][2],start[2]+8*max(0,i-4)*(max(0,i-4)+1))
        self.assertEqual(s.depth,4000) # no duplicate forward movement
        self.assertEqual(tx.accelerate(1008),1008)
    def test_slots_and_burst(self):
        s=tx.Transmission(probot.Probot(4000,0));s.update(5*tx.PERIOD,0)
        s.intercept();head=s.positions[0]
        s.update(14*tx.PERIOD,0);self.assertTrue(s.alive);self.assertEqual(s.positions,(head,)*5)
        s.update(tx.PERIOD,0);self.assertFalse(s.alive)
    def test_colours(self):
        s=tx.Transmission(probot.Probot(4000,0));s.update(6*tx.PERIOD,0)
        for field in range(7):
            d=vg.DisplayList();s.draw(d,Camera(),field)
            self.assertEqual(len(d.vecs),30)
            self.assertEqual([d.vecs[j*6][4] for j in range(5)],[vg.PALETTE[c] for c in (1+field,7,6,6,6)])
        s.intercept();d=vg.DisplayList();s.draw(d,Camera(),0)
        self.assertTrue(all(v[4]==vg.PALETTE[5] for v in d.vecs))
    def test_mode_and_delay(self):
        self.assertEqual({tx.launch_mode(x) for x in range(256)},{1,2,3})
        self.assertEqual(tx.launch_cooldown(0,0),67)
        self.assertEqual(tx.launch_cooldown(8,255),7)
    def test_probe_signal_flash(self):
        p=probot.Probot(5000,0)
        for timer,enabled,expected in ((8,True,2),(3,True,7),(3,False,2)):
            p.transmission_cooldown=timer;d=vg.DisplayList();p.draw(d,Camera(),enabled)
            self.assertEqual(any(q[4]==vg.PALETTE[7] for q in d.vecs),expected==7)
    def test_live_signal_visible_and_moves_up(self):
        f=hoth.Flight();seen={};rose=False
        for _ in range(60*20):
            f.advance(1/60,0,-104)
            for s in f.transmissions:
                if s.state=='flight' and list(s.rings(f.ground.camera)):
                    z=s.positions[0][2];rose|=z>seen.setdefault(id(s),z)
            if f.phase!='probes':break
        self.assertTrue(rose);self.assertTrue(f.meter.full)

class BoloAndPalette(unittest.TestCase):
    def test_yaw_uses_horizontal_not_vertical_plane(self):
        f,r=bolo.yaw_axes((1,0,0),(0,1,0),64)
        self.assertEqual(f,(0,-1,0));self.assertEqual(r,(1,0,0))
        b=bolo.Bolo(Camera(),(0,-104));b.center=(4000,0,0);b.a=64;b.b=192
        ends=list(b.endpoints(Camera()))
        self.assertEqual(ends[0][0],(3318,0,0));self.assertEqual(ends[1][0],(3318,0,0))
        self.assertEqual(ends[0][1],(0,-1,0));self.assertEqual(ends[1][1],(0,1,0))
    def test_walker_shot_palette_states(self):
        c=Camera()
        for kind in ('at','st'):
            for state,color in (('flight',4),('burst',5),('impact',7)):
                s=wp.WalkerProjectile((3000,0,0),0,kind)
                if state!='flight':s.explode(c,impact=state=='impact')
                d=vg.DisplayList();s.draw(d,c,0)
                self.assertTrue(d.vecs);self.assertEqual({v[4] for v in d.vecs},{vg.PALETTE[color]})
    def test_st_close_palette_and_cue(self):
        f=walkers.WalkerField();w=walkers.Walker('st',1000,0,0);f.objects=[w];c=Camera()
        self.assertEqual(f.proximity(c,0),1);self.assertTrue(w.proximity_flash)
        for i in range(7):
            d=vg.DisplayList();w.draw(d,c,field=i);self.assertTrue(d.vecs);self.assertEqual({q[4] for q in d.vecs},{vg.PALETTE[i+1]})
        w.depth=-5000;self.assertEqual(f.proximity(c,7),0);self.assertFalse(w.proximity_flash)
