import unittest
from game import hoth, mission, laser, probot
from game.math3d import Camera

class MissionTests(unittest.TestCase):
    def test_full_to_walkers(self):
        f=hoth.Flight(1,123);f.probe_field.next_spawn=float('inf');f.damage.count=3
        f.meter.received=[0.,0.,0.,0.]
        f.advance(mission.FULL_TO_WALKERS-.10,0,-104)
        self.assertEqual(f.phase,'probes')
        f.advance(.2,0,-104)
        self.assertEqual(f.phase,'walkers')
        self.assertLess(f.phase_start-mission.FULL_TO_WALKERS,hoth.DT)
        self.assertEqual((f.score,f.shields,f.wave),(123,3,1))
        self.assertFalse(f.probe_field.objects);self.assertFalse(f.transmissions)
        self.assertTrue(f.display().vecs)
        t=f.phase_start;f.advance(3,0,-104,True)
        self.assertEqual(f.phase_start,t);self.assertTrue(f.walker_field.objects);self.assertGreater(f.trigger.fired,0)
    def test_partial_does_not_transition(self):
        f=hoth.Flight();f.probe_field.next_spawn=float('inf');f.meter.received=[0.,0.,0.]
        f.advance(30,0,-104);self.assertEqual(f.phase,'probes')
    def test_award_once_and_multiplier(self):
        f=hoth.Flight();f.ground.camera=Camera()
        b=laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY))))
        for _ in range(6):
            f.probe_field.objects=[probot.Probot(2000,0)];f.on_fire(b)
        self.assertEqual((f.score,f.probots,f.jedi_letters),(5150,0,1))
        self.assertEqual(f.phase,'probes');self.assertFalse(f.meter.full)
        f.probe_field.objects=[probot.Probot(2000,0)];f.on_fire(b)
        self.assertEqual((f.score,f.jedi_letters),(5400,1))
        self.assertTrue(list(mission.probe_message(f.t,0,f.meter,f.award_time)))
    def test_walker_panel(self):
        a=list(mission.walker_panel());self.assertEqual(len(a),73)
        self.assertEqual(a[0],(-400*mission.Q,238*mission.Q,-400*mission.Q,313*mission.Q,1,112))
    def test_original_messages(self):
        self.assertEqual([len(list(mission.message(k))) for k in ('intro','shoot','partial','full','walkers')],[138,133,117,96,147])
    def test_warning_window(self):
        f=hoth.Flight();f.meter.received=[0.]*4
        self.assertEqual(list(mission.probe_message(6,3,f.meter)),list(mission.message('full')))
        self.assertNotEqual(list(mission.probe_message(7,3,f.meter)),list(mission.message('full')))
    def test_reset(self):
        f=hoth.Flight();self.assertEqual((f.phase,f.jedi_letters,f.award_time),('probes',0,None))
