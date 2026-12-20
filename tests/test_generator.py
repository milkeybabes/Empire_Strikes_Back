import unittest
from game import generator, mission, hideout, hoth

class GeneratorTests(unittest.TestCase):
    def test_original_thresholds_and_steps(self):
        g=generator.Generator();crossings=[];old=g.remaining
        for _ in range(140):
            x=g.position;counter=g.counter;g.tick()
            self.assertEqual(g.position,min(400,x+(6 if counter&3 else 5)))
            if old!=g.remaining:
                crossings.append(g.position);self.assertEqual(g.fade,127);old=g.remaining
        self.assertEqual(crossings,[-147,-44,54,152]);self.assertEqual(g.position,400)
    def test_fade_and_hold_independent(self):
        g=generator.Generator();g.advance(44*generator.PERIOD)
        self.assertEqual((g.remaining,g.fade),(3,127));p=g.position;g.reward()
        self.assertEqual(g.hold,30);g.advance(16*generator.PERIOD)
        self.assertEqual((g.position,g.hold,g.fade,g.active),(p,14,0,False))
        g.advance(14*generator.PERIOD);self.assertEqual(g.position,p)
        g.advance(generator.PERIOD);self.assertGreater(g.position,p)
    def test_reward_saturation_and_floor(self):
        g=generator.Generator();g.reward(False);self.assertEqual(g.hold,0)
        for _ in range(40):g.reward()
        self.assertEqual((g.hold,g.reward_delay),(255,15))
    def test_damage_model_fade(self):
        for remaining in range(4):
            for fade in range(7,128,8):
                a=list(mission.generator_damage_segments(remaining,fade))
                self.assertEqual(len(a),13);self.assertTrue(all(v[4:]==(1,7*2*fade//8) for v in a))
        self.assertFalse(list(mission.generator_damage_segments(0,0)))
    def test_hideout_scale(self):
        a=list(hideout.segments_state(0));b=list(hideout.segments_state(39))
        self.assertEqual(len(a),89);self.assertEqual(len(b),89)
        self.assertAlmostEqual(b[0][0]/a[0][0],249/15)
        self.assertFalse(list(hideout.segments_state(40)))
    def test_handoff_preserves_player_state(self):
        f=hoth.Flight(2,12345);f.enter_walkers();f.damage.count=3
        f.next_walker_fire=float('inf');f.walker_field.next_spawn=float('inf');f.walker_field.objects.clear()
        f.advance(140*generator.PERIOD-.1,0,-104)
        self.assertEqual(f.phase,'walkers');self.assertEqual(f.generator.remaining,0)
        f.advance(2.5,0,-104);self.assertEqual(f.phase,'hideout');self.assertTrue(f.display(smooth=True).vecs)
        f.advance(3.,0,-104);self.assertEqual(f.phase,'falcon')
        self.assertEqual((f.wave,f.score,f.shields),(2,12345,3));self.assertFalse(f.walker_field.objects)
        state=f.t;f.advance(10,200,-104,True,True);self.assertGreater(f.t,state);self.assertIsNone(f.bolo)
    def test_practice_does_not_exit(self):
        f=hoth.Flight();f.practice_walkers();f.advance(35,0,-104)
        self.assertEqual(f.phase,'walkers')
