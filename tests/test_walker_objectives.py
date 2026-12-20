import math,unittest
from game import hoth,laser,mission,hud,walkers,vg
from game.math3d import Camera

class WalkerObjectiveTests(unittest.TestCase):
    def test_eye_hit_and_score(self):
        f=hoth.Flight();f.enter_walkers();f.ground.camera=Camera()
        w=walkers.Walker('at',15000,0,math.pi);f.walker_field.objects=[w]
        p=w.eye_polygon(f.ground.camera);self.assertEqual(len(p),4)
        x=sum(v[0] for v in p)/4;y=sum(v[1] for v in p)/4
        d=vg.DisplayList();w.draw(d,f.ground.camera)
        self.assertEqual(sum(v[4]==vg.PALETTE[vg.RED] for v in d.vecs),4)
        b=laser.Bolt(-1,(0,-640),(round(x/(hoth.Q*hoth.SX)),round(y/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b)
        self.assertEqual((f.score,f.cables,f.walker_field.destroyed,len(f.walker_field.hit_effects)),(75,4,1,0))
        self.assertEqual(len(f.bursts),1)
    def test_eye_miss_and_rear_view(self):
        field=walkers.WalkerField();w=walkers.Walker('at',15000,0,math.pi);field.objects=[w]
        self.assertIsNone(field.hit(Camera(),0,-100))
        w.heading=0
        self.assertFalse(w.eye_polygon(Camera()))
        self.assertIsNone(field.hit(Camera(),0,200))
    def test_original_proximity_and_miss(self):
        for offset,expected in [(0,1),(700,1),(1500,0)]:
            field=walkers.WalkerField();field.next_spawn=float('inf')
            field.objects=[walkers.Walker('at',2000,offset,math.pi)]
            for i in range(50):field.update(.05,0,i*.05)
            self.assertEqual(field.trick_passes,expected)
    def test_trick_progression_and_no_repeat(self):
        f=hoth.Flight();f.enter_walkers();f.walker_field.next_spawn=float('inf');f.next_walker_fire=float('inf')
        for n in (1,2,3):
            f.walker_field.objects=[walkers.Walker('at',2000,0,math.pi)]
            f.advance(2.5,0,-104)
            self.assertEqual(f.trick_count,n)
            self.assertEqual(f.trick_bonus,5000*n)
            self.assertEqual(f.score,5000*n*(n+1)//2)
        f.advance(2.5,0,-104);self.assertEqual(f.trick_count,3)
    def test_bonus_hud_and_reset(self):
        v=set(mission.walker_hud(0,trick_bonus=5000,trick_age=0))
        self.assertTrue(set(hud.text('5,000',-368,200,6))<=v)
        self.assertTrue(set(hud.text('BONUS POINTS FOR TRICK FLYING',-260,200,6))<=v)
        f=hoth.Flight();f.trick_count=3;f.trick_bonus=15000;f.enter_walkers()
        self.assertEqual((f.trick_count,f.trick_bonus,f.trick_time),(0,0,None))
    def test_laser_instruction(self):
        self.assertTrue(set(mission.message('eye'))<=set(mission.walker_hud(4)))
        self.assertTrue(set(mission.message('eye_only'))<=set(mission.walker_hud(4,cables=0)))

    def test_practice_pass(self):
        f=hoth.Flight();f.practice_walkers();f.advance(7,0,-104)
        self.assertEqual((f.trick_count,f.score),(1,5000))
        self.assertFalse(f.fireballs)
