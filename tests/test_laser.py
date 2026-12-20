import unittest
from game import hoth, laser, probot, vg
from game.math3d import Camera

class LaserTests(unittest.TestCase):
    def test_original_paths(self):
        for origin,target,deltas in [((-168,-457),(-45,-227),[(62,115),(31,58),(15,29),(8,14),(4,7),(3,7)]),((140,-457),(-227,-226),[(-184,116),(-92,58),(-46,29),(-23,14),(-11,7),(-6,4),(-5,3)])]:
            self.assertEqual([(u-x,v-y) for x,y,u,v in laser.path(origin,target)],deltas)
    def test_trail(self):
        b=laser.Bolt(-1,(0,-661),(-45,-227));b.age=3
        self.assertEqual([(c,z) for *_,c,z in b.segments()],[(1,112),(1,178),(1,223),(3,223)])
        self.assertEqual(b.origin,(-168,-457));b.age=100;self.assertTrue(b.done);self.assertFalse(list(b.segments()))
    def test_alternate_and_release(self):
        f=laser.Trigger();shots=[]
        for _ in range(24):f.advance(laser.FIELD,True,(0,-640),(0,-104),shots.append)
        self.assertEqual([s.side for s in shots],[-1,1,-1,1]);self.assertLessEqual(len(f.bolts),1)
        for _ in range(24):f.advance(laser.FIELD,False,(0,-640),(0,-104),shots.append)
        self.assertEqual(len(shots),4);self.assertFalse(f.bolts)
    def test_short_press(self):
        f=laser.Trigger();shots=[]
        f.advance(.01,True,(0,-640),(0,-104),shots.append)
        f.advance(.08,False,(0,-640),(0,-104),shots.append)
        self.assertEqual(len(shots),1)
    def test_hit_score_and_counter(self):
        f=hoth.Flight();f.ground.camera=Camera();p=probot.Probot(2000,0);f.probe_field.objects=[p]
        # Aim at centre of projected original body; screen units converted back.
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        f.on_fire(b);self.assertNotIn(p,f.probe_field.objects);self.assertEqual((f.score,f.probots,f.hits),(25,5,1))
        f.on_fire(b);self.assertEqual(f.score,25)
    def test_nearest_and_miss(self):
        f=probot.ProbeField();a,b=probot.Probot(2000,0),probot.Probot(3000,0);f.objects=[b,a]
        self.assertIsNone(f.hit(Camera(),300,200));self.assertIs(f.hit(Camera(),0,-104),a);self.assertEqual(f.objects,[b])
    def test_full_flight_trigger(self):
        f=hoth.Flight();f.probe_field.next_spawn=999
        for _ in range(60):f.advance(1/60,0,-104,True)
        self.assertGreater(f.trigger.fired,4);self.assertEqual(f.score,0)
        self.assertTrue(f.trigger.bolts);self.assertTrue(f.display().vecs)
if __name__=='__main__':unittest.main()
