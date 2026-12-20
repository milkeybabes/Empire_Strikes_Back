import math,unittest
from game import targeting as t, hoth, laser, walkers, probot, transmission, probe_projectile as pp, audio
from game.math3d import Camera

class TargetTests(unittest.TestCase):
    def test_radius_floor_and_depth_bias(self):
        for size,bias,floor in [(45,20,20),(30,20,20),(110,110,110),(625,500,500),(750,750,750)]:
            self.assertEqual(t.radius(bias+floor-1,size,bias,floor),t.radius(bias+floor,size,bias,floor))
            self.assertGreater(t.radius(bias+floor,size,bias,floor),t.radius(4096,size,bias,floor))
    def test_strict_radial_edges(self):
        for d in (256,512,4096,16384):
            r=t.radius(d,45,20,20)
            if r>0:
                self.assertTrue(t.probe_accept((0,0),(r+9,0),d))
                self.assertFalse(t.probe_accept((0,0),(r+10,0),d))
        self.assertTrue(t.radial_accept((0,0),(12,12),5))
        self.assertFalse(t.radial_accept((0,0),(16,16),5))
    def test_signal_separate_axes_and_velocity(self):
        d=512;rx=t.radius(d,60);ry=t.radius(d,80)
        self.assertTrue(t.signal_accept((0,0),(rx+10,ry+10),d,160))
        self.assertFalse(t.signal_accept((0,0),(rx+11,0),d,160))
        self.assertFalse(t.signal_accept((0,0),(0,ry+11),d,160))
        self.assertFalse(t.signal_accept((0,0),(0,11),d,0))
    def test_st_ordered_face(self):
        pts=((-10,20),(10,18),(-6,0),(6,2))
        self.assertTrue(t.st_face_accept(pts,(-10,20)))
        self.assertFalse(t.st_face_accept(pts,(-11,20)))
        self.assertFalse(t.st_face_accept(pts,(0,21)))
    def test_arbitration_and_blocker(self):
        a=t.Candidate(100,'AT',False);b=t.Candidate(200,'ST');p=t.Candidate(300,'shot')
        self.assertIs(t.resolve(a,b,p),a)
        self.assertIs(t.resolve(a,b,t.Candidate(100,'shot')),a)
        self.assertEqual(t.resolve(a,b,t.Candidate(99,'shot')).obj,'shot')
        self.assertIs(t.resolve(t.Candidate(200,'AT'),b,p),b)
        self.assertIs(t.resolve(None,None,p),p)
        self.assertIsNone(t.resolve(None,None,None))
        self.assertIs(t.latch(a,t.Candidate(100,'new')),a)
        self.assertEqual(t.latch(a,t.Candidate(100,'new'),True).obj,'new')
    def test_st_rear_surface_blocks_without_kill(self):
        f=hoth.Flight();f.enter_walkers();cam=Camera();f.ground.camera=cam
        w=walkers.Walker('st',5000,0,0);f.walker_field.objects=[w]
        a,b,c=walkers.MODELS[17][16];x,y=cam.world_to_screen((w.depth+a,w.lateral+b,walkers.ST_BASE+c))
        bolt=laser.Bolt(-1,(0,-640),t.raw_screen((x,y)))
        candidate=f.walker_field.candidates(cam,x,y)[1]
        self.assertIs(candidate.obj,w);self.assertFalse(candidate.kill)
        f.on_fire(bolt);self.assertIn(w,f.walker_field.objects);self.assertEqual(f.score,0)
    def test_probe_occludes_projectile(self):
        f=hoth.Flight();f.ground.camera=Camera();p=probot.Probot(2000,0);f.probe_field.objects=[p]
        shot=pp.ProbeProjectile((4000,0,0),0);f.fireballs=[shot]
        bolt=laser.Bolt(-1,(0,-640),t.raw_screen((0,-104)))
        f.on_fire(bolt);self.assertEqual(f.score,25);self.assertEqual(shot.state,'flight');self.assertFalse(f.probe_field.objects)
    def test_projectile_occludes_probe(self):
        f=hoth.Flight();f.ground.camera=Camera();p=probot.Probot(4000,0);f.probe_field.objects=[p]
        shot=pp.ProbeProjectile((2000,0,0),0);f.fireballs=[shot]
        bolt=laser.Bolt(-1,(0,-640),t.raw_screen((0,-104)))
        f.on_fire(bolt);self.assertEqual(f.score,3);self.assertEqual(shot.state,'burst');self.assertIn(p,f.probe_field.objects)
    def test_walker_body_occludes_projectile(self):
        f=hoth.Flight();f.enter_walkers();cam=Camera();f.ground.camera=cam
        w=walkers.Walker('st',5000,0,0);f.walker_field.objects=[w]
        x,y=cam.world_to_screen((5010,0,walkers.ST_BASE+150));f.fireballs=[pp.ProbeProjectile((10000,0,(y+104)*10000/(640*1.5)),0)]
        b=laser.Bolt(-1,(0,-640),t.raw_screen((x,y)))
        self.assertTrue(f.fireballs[0].hit(cam,x,y));f.on_fire(b)
        self.assertEqual(f.score,0);self.assertEqual(f.fireballs[0].state,'flight');self.assertIn(w,f.walker_field.objects)
    def test_original_latch_lifetime(self):
        trigger=laser.Trigger();shots=[];dt=laser.FIELD*laser.UPDATE_FIELDS
        trigger.advance(dt,True,(0,-640),(0,-104),shots.append)
        self.assertEqual((trigger.timer,trigger.active),(7,8));self.assertEqual(len(shots),1)
        for i in range(7):
            trigger.advance(dt,False,(0,-640),(0,-104),shots.append)
            self.assertEqual((trigger.timer,trigger.active),(6-i,7-i))
        self.assertEqual((trigger.timer,trigger.active),(0,1))
        trigger.advance(dt,False,(0,-640),(0,-104),shots.append);self.assertFalse(trigger.bolts)
    def test_new_press_replaces_beam_and_live_origin(self):
        trigger=laser.Trigger();shots=[];dt=laser.FIELD*laser.UPDATE_FIELDS
        trigger.advance(dt,True,(0,-640),(0,-104),shots.append)
        trigger.advance(dt,False,(10,-630),(22,-80),shots.append)
        self.assertEqual(shots[0].origin,(-158,-426));self.assertEqual(shots[0].target,(0,-104))
        trigger.advance(dt,True,(10,-630),(22,-80),shots.append)
        self.assertEqual([s.side for s in shots],[-1,1]);self.assertEqual(trigger.bolts,[shots[-1]])
        self.assertEqual((trigger.timer,trigger.active),(7,8))
    def test_new_press_not_blocked_by_repeat_timer(self):
        trigger=laser.Trigger();shots=[];dt=laser.FIELD*laser.UPDATE_FIELDS
        trigger.advance(dt,True,(0,-640),(0,-104),shots.append)
        trigger.advance(laser.FIELD,False,(0,-640),(0,-104),shots.append)
        trigger.advance(2*laser.FIELD,True,(0,-640),(1,-104),shots.append)
        self.assertEqual(len(shots),2);self.assertEqual(trigger.cooldown,laser.REFIRE_FIELDS)

if __name__=='__main__':unittest.main()
