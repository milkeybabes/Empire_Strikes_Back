import unittest
from game import hoth, vg, probot, laser
from game.fireball import Fireball,segments,SHAPES
from game.shields import Shields,FADE
from game.math3d import Camera
class FireballTests(unittest.TestCase):
    def test_shapes(self):
        self.assertEqual(len(SHAPES),4)
        for i in range(4):
            z=list(segments(i));self.assertEqual(len(z),18);self.assertTrue(all(q[4:]==(4,223) for q in z))
        self.assertEqual(len(set(tuple(tuple(q) for q in s) for s in SHAPES)),4)
    def test_draw_and_movement(self):
        f=Fireball(4000,100,-10);d=vg.DisplayList();f.draw(d,Camera(),0);self.assertEqual(len(d.vecs),18)
        f.update();self.assertEqual(f.pos,(3500,87,-9));self.assertFalse(f.arrived())
    def test_intercept_once(self):
        f=hoth.Flight();f.fireballs=[Fireball(3000,0,0)]
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b);self.assertEqual((f.score,f.fireball_hits,f.shields),(3,1,4));self.assertFalse(f.fireballs)
    def test_impact_once(self):
        f=hoth.Flight();f.probe_field.next_spawn=999;f.fireballs=[Fireball(400,0)]
        f.advance(.1,0,-104);self.assertEqual(f.shields,3);self.assertFalse(f.fireballs)
        f.advance(.1,0,-104);self.assertEqual(f.shields,3)
    def test_shield_fade(self):
        s=Shields();s.damage(1);self.assertEqual(s.state(1,3)[1],203);self.assertEqual(s.state(1,2),(2,112))
        self.assertIsNone(s.state(1+FADE,3));self.assertEqual(s.state(1+FADE,2),(2,112));s.damage(5);self.assertEqual(s.state(5,1),(6,112))
        a=list(hoth.hud_segments(0,shields=4));b=list(hoth.hud_segments(0,shields=3));self.assertEqual(len(a)-len(b),5)
    def test_death(self):
        f=hoth.Flight()
        for _ in range(4):f.take_hit()
        self.assertEqual(f.shields,0);self.assertFalse(f.game_over);f.take_hit();self.assertTrue(f.game_over);f.take_hit();self.assertEqual(f.impacts,5)
        t=f.t;f.advance(1,0,0,True);self.assertEqual(f.t,t)
    def test_close_probe_damage(self):
        f=hoth.Flight();f.probe_field.next_spawn=999;f.probe_field.objects=[probot.Probot(900,0)]
        f.advance(.1,0,-104);self.assertEqual(f.shields,3);self.assertFalse(f.probe_field.objects)
    def test_test_mode_explicit(self):
        f=hoth.Flight();f.probe_field.next_spawn=999;f.probe_field.objects=[probot.Probot(6000,0)]
        f.advance(.1,0,-104);self.assertFalse(f.fireballs)
        f.test_fireballs=True;f.advance(.1,0,-104);self.assertEqual(len(f.fireballs),1)
if __name__=='__main__':unittest.main()
