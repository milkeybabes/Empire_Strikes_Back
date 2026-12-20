import unittest
from game import explosion, fragments, probot, walkers, vg, hoth
from game.math3d import Camera

class FragmentTests(unittest.TestCase):
    def test_rom_model_slots(self):
        expected={20:('A95A','C752',8,11),21:('A98A','C840',6,9),22:('A9AE','C752',8,11),28:('AAF2','D005',8,12),29:('AB22','D005',8,12),30:('AB52','D005',8,12)}
        for i,(address,writer,n,edges) in expected.items():
            model=fragments.MODELS[str(i)]
            self.assertEqual((model['address'],model['writer'],len(model['points']),sum(o[2]!='move' for o in model['operations'])),(address,writer,n,edges))
            self.assertTrue(all(0<=k<n for op in model['operations'] for k in op[:2]))
    def test_breakup_draws_beyond_burst(self):
        for kind in ('st','at','probe'):
            obj=probot.Probot(6500,0) if kind=='probe' else walkers.Walker(kind,6500,0,0)
            e=explosion.DestructionBurst(obj);e.age=e.delay+.2
            d=vg.DisplayList();e.draw(d,Camera())
            self.assertGreater(len(d.vecs),52)
            e.age=e.life;self.assertFalse(e.alive)
    def test_walker_kill_creates_effect(self):
        f=hoth.Flight();f.enter_walkers();f.walker_field.allocate('st');w=f.walker_field.objects[0]
        f.walker_killed(w)
        self.assertEqual(len(f.bursts),1);self.assertEqual(f.score,50)
    def test_preview_rear_probe_crosses_camera(self):
        p=probot.Probot(-1800,300,rear=True)
        p.update(.8,0)
        self.assertGreater(p.depth,850);self.assertTrue(p.entered_front)
        d=vg.DisplayList();p.draw(d,Camera());self.assertTrue(d.vecs)
