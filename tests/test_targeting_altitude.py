import unittest, math
from game import probe_motion as p, targeting as t, probot, hoth, walkers
from game.math3d import Camera
from game.transmission import Transmission
from game.explosion import DestructionBurst

class OriginalTargetingAltitude(unittest.TestCase):
    def test_altitude_counter_and_reversal(self):
        c,down=0,False;counts=[]
        for _ in range(96):
            c,down=p.altitude_counter(c,down);counts.append(c)
        self.assertEqual(counts[:48],list(range(1,48))+[47])
        self.assertEqual(counts[48:],list(range(46,-1,-1))+[0])
        self.assertFalse(down)
    def test_altitude_signed_arithmetic(self):
        self.assertEqual(p.altitude_step(512,1),514)
        self.assertEqual(p.altitude_step(672,24),680)
        self.assertEqual(p.altitude_step(880,0),788)
        self.assertEqual(p.altitude_step(515,0),514)
    def test_native_height_and_effect_origins(self):
        f=hoth.Flight();seen=[]
        for _ in range(240):
            f.advance(1/60,0,-104)
            seen.extend(o.height for o in f.probe_field.objects)
        self.assertGreater(max(seen),40)
        a=probot.Probot(8000,0);a.height=115
        self.assertEqual(Transmission(a).launch_height,115)
        self.assertEqual(DestructionBurst(a).height,115)
    def test_eye_slot_order(self):
        # Deliberately skewed points: not generic min/max over all four.
        pts=((-10,2),(10,3),(-8,15),(12,14))
        self.assertEqual(t.eye_bounds(pts),(-10,12,2,15))
        self.assertTrue(t.eye_accept(pts,-10,2,100,100))
        self.assertFalse(t.eye_accept(pts,-11,2,100,100))
        self.assertFalse(t.eye_accept(pts,0,5,101,100))
        self.assertFalse(t.eye_accept(pts,0,5,65535,100))
    def test_eye_live_no_extra_margin(self):
        w=walkers.Walker('at',15000,0,math.pi);poly=w.eye_polygon(Camera());x=max(q[0] for q in poly)+4;y=sum(q[1] for q in poly)/4
        self.assertTrue(walkers.polygon_hit(poly,x,y))
        self.assertFalse(t.host_eye_accept(poly,x,y))
        self.assertTrue(t.host_eye_accept(poly,sum(q[0] for q in poly)/4,y))
    def test_overlapping_eye_nearer_first(self):
        cam=Camera();a=walkers.Walker('at',15000,0,math.pi);b=walkers.Walker('at',15000,0,math.pi)
        field=walkers.WalkerField();field.objects=[a,b]
        poly=a.eye_polygon(cam);x,y=(sum(v[i] for v in poly)/4 for i in range(2))
        self.assertIs(field.hit(cam,x,y),b)

if __name__=='__main__':unittest.main()
