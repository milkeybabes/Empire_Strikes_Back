import unittest
from collections import Counter
from game import hoth, transmission as tx, probot, vg, laser
from game.math3d import Camera

class TransmissionTests(unittest.TestCase):
    def test_original_model_and_shades(self):
        self.assertEqual(len(probot.MODELS[8]),6)
        self.assertEqual([(i,j) for i,j,_ in probot.OPS['ring']],[(i,(i+1)%6) for i in range(6)])
        s=tx.Transmission(probot.Probot(5000,0));s.age=.6;d=vg.DisplayList();s.draw(d,Camera(),0)
        self.assertEqual(len(d.vecs),30)
        self.assertEqual([round(q[-1]*255) for q in d.vecs[:6]],[159,95,31,31,95,159])
    def test_indicator_exact_and_spacing(self):
        a=list(tx.indicator_segments(0,1,128));b=list(tx.indicator_segments(1,1,128))
        self.assertEqual(len(a),16);self.assertEqual(Counter(q[5] for q in a),{96:8,80:6,112:2})
        self.assertEqual(a[0],(-170*tx.Q,298*tx.Q,-160*tx.Q,305*tx.Q,1,96))
        self.assertEqual([q[0]+100*tx.Q for q in a],[q[0] for q in b])
    def test_meter_ramp_and_limit(self):
        m=tx.Meter();m.receive(1);self.assertEqual(list(m.state(1))[0][2],8)
        self.assertEqual(list(m.state(3)),[(0,1,128)])
        for t in range(4,10):m.receive(t)
        self.assertTrue(m.full);self.assertEqual(len(list(m.segments(12))),64)
        self.assertEqual(len(m.received),4)
    def test_hit_scores_once(self):
        f=hoth.Flight();s=tx.Transmission(probot.Probot(3000,0));s.age=.5;f.transmissions=[s]
        x,y=next(s.rings(f.ground.camera))[3]
        b=laser.Bolt(-1,(0,-640),(round(x/(hoth.Q*hoth.SX)),round(y/(hoth.Q*hoth.SY))))
        f.on_fire(b);f.on_fire(b)
        self.assertEqual((f.score,f.transmission_hits,f.probots),(5,1,6));self.assertEqual(s.state,"burst");self.assertIn(s,f.transmissions);self.assertFalse(f.meter.received)
    def test_escape_and_reset(self):
        f=hoth.Flight();f.probe_field.next_spawn=999
        s=tx.Transmission(probot.Probot(900,0));s.positions=((-900,0,4000),)*5;f.transmissions=[s]
        f.advance(.1,0,-104);self.assertEqual(len(f.meter.received),1);self.assertFalse(f.transmissions)
        f.advance(.1,0,-104);self.assertEqual(len(f.meter.received),1)
        self.assertFalse(hoth.Flight().meter.received)
    def test_natural_launch_and_independent_source(self):
        f=hoth.Flight();f.probe_field.next_spawn=999;p=probot.Probot(9000,0,1.8);f.probe_field.objects=[p];p.transmission_cooldown=0
        f.advance(.1,0,-104);self.assertTrue(p.transmitted);self.assertEqual(len(f.transmissions),1)
        f.probe_field.objects=[];f.advance(.2,0,-104);self.assertEqual(len(f.transmissions),1)
    def test_full_preview(self):
        f=hoth.Flight()
        for _ in range(60*25):f.advance(1/60,0,-104)
        self.assertTrue(f.meter.full);self.assertGreater(len(f.display().vecs),300)
if __name__=='__main__':unittest.main()
