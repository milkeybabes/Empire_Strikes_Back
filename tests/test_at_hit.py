import unittest
from game import walkers,vg,bolo,hoth,audio
from game.math3d import Camera
from game.flight_motion import MotionStep

class AtHitTests(unittest.TestCase):
    def test_original_height_sequence(self):
        w=walkers.Walker('at',10000,0,walkers.AT_HEADING,age=.75);e=walkers.WalkerHit(w)
        for i in range(1,9):
            e.update(bolo.HIT_UPDATE_PERIOD,0,MotionStep(0,0))
            self.assertEqual((e.raw_height,w.body_drop,e.alive),(8192-i*1024,i*512,True))
            self.assertEqual((w.depth,w.lateral,w.age),(10000,0,.75))
        e.update(bolo.HIT_UPDATE_PERIOD,0,MotionStep(0,0));self.assertFalse(e.alive)
    def test_effect_geometry_and_colour(self):
        w=walkers.Walker('at',10000,0,walkers.AT_HEADING);cam=Camera();e=walkers.WalkerHit(w)
        a=vg.DisplayList();w.draw(a,cam);b=vg.DisplayList();e.flash=True;e.flash_field=2;e.draw(b,cam)
        self.assertTrue(a.vecs);self.assertEqual([v[:4] for v in a.vecs],[v[:4] for v in b.vecs])
        self.assertTrue(all(v[4]==vg.PALETTE[3] for v in b.vecs))
        e.update(bolo.HIT_UPDATE_PERIOD,0,MotionStep(0,0));c=vg.DisplayList();e.draw(c,cam)
        self.assertNotEqual([v[:4] for v in b.vecs],[v[:4] for v in c.vecs])
    def test_hit_effect_removed_and_reset(self):
        f=walkers.WalkerField();f.start();f.objects=[];f.next_spawn=float('inf')
        w=walkers.Walker('at',10000,0,walkers.AT_HEADING);w.slot=0;f.hit_effects.append(walkers.WalkerHit(w))
        d=vg.DisplayList();f.draw(d,Camera());self.assertTrue(d.vecs)
        f.update(.4,0,1);self.assertTrue(f.hit_effects);self.assertFalse(f.completed_collapses)
        f.update(.19,0,1);self.assertFalse(f.hit_effects);self.assertEqual(f.completed_collapses,[w]);self.assertIn(('at',0),f.vacated)
        f.hit_effects.append(walkers.WalkerHit(w));f.start();self.assertFalse(f.hit_effects)
    def test_successful_cable_excludes_hit_from_live_objects(self):
        f=walkers.WalkerField();cam=Camera();w=walkers.Walker('at',10000,0,walkers.AT_HEADING);f.objects=[w]
        q=next(f.knees(w,cam));b=bolo.Bolo(cam,cam.world_to_screen(q));b.center=q
        self.assertIs(f.cable_hit(cam,b),w);self.assertEqual(f.destroyed,1);self.assertFalse(f.objects)
        self.assertIs(f.hit_effects[0].walker,w);self.assertIsNone(f.cable_hit(cam,b));self.assertEqual(f.destroyed,1)
    def test_leg_height_terms(self):
        a=bolo.leg_offsets(8192);b=bolo.leg_offsets(7168)
        self.assertEqual(tuple(y-x for x,y in zip(a,b)),(256,512,512))
        normal=list(walkers.geometry('at',.5));down=list(walkers.geometry('at',.5,512))
        for (p,_,_),(q,_,_) in zip(normal[1:5],down[1:5]):
            self.assertEqual([b[2]-a[2]-512 for a,b in zip(p,q)],[-512]*3+[-256]*3+[0]*6)
    def test_slot_reserved_until_collapse(self):
        f=walkers.WalkerField();f.start();w=walkers.Walker('at',10000,0,0);w.slot=0
        f.hit_effects=[walkers.WalkerHit(w)];f.allocate('at');self.assertEqual(f.objects[0].slot,1)
    def test_delayed_destruction_audio(self):
        events=[];f=hoth.Flight(sound=events.append);f.practice_walkers();f.walker_field.objects=[];f.walker_field.next_spawn=float('inf')
        w=walkers.Walker('at',12000,0,walkers.AT_HEADING);f.walker_field.hit_effects=[walkers.WalkerHit(w)]
        f.walker_killed(w,cable=True);self.assertFalse(f.bursts);self.assertNotIn(audio.AT_AT_DESTROYED,events)
        f.advance(.4,0,-104);self.assertNotIn(audio.AT_AT_DESTROYED,events);self.assertFalse(f.bursts)
        f.advance(.3,0,-104);self.assertEqual(events.count(audio.AT_AT_DESTROYED),1);self.assertTrue(f.bursts)
        f.advance(.1,0,-104);self.assertEqual(events.count(audio.AT_AT_DESTROYED),1)
    def test_proximity_cue_is_event_not_draw(self):
        f=walkers.WalkerField();cam=Camera();w=walkers.Walker('at',1500,0,walkers.AT_HEADING)
        e=walkers.WalkerHit(w);f.hit_effects=[e]
        self.assertEqual(f.proximity(cam,4),1);self.assertTrue(e.flash)
        self.assertEqual(e.flash_field,4)
        w.depth=15000;self.assertEqual(f.proximity(cam,5),0);self.assertFalse(e.flash)
        d=vg.DisplayList();f.draw(d,cam);self.assertFalse(e.flash)
