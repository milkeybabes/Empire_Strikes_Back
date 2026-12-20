"""Progression through the real jump/tally handlers, with no external assets."""
import unittest
from unittest.mock import patch
from game import asteroid_field, falcon, hoth, jedi, waves, walkers, vector_capture
from game import falcon_patrol as patrol
from game.flight_timing import PROBE_ACTIVE

P=falcon.PERIOD


def tally(f):
    falcon.practice(f)
    f.falcon.stage='jump_entry'
    f.advance(198*P,0,-104)


class WaveTests(unittest.TestCase):
    def test_routes_have_different_bases(self):
        for first,expected in [(1,[2,5,9,14,16]),(2,[4,7,11,13]),(3,[6,9,11])]:
            p=waves.Progress(first,2)
            for level in expected:
                self.assertEqual(p.hardness,level)
                p=p.following()

    def test_all_dip_bases_and_late_wrap(self):
        for base in range(4):
            f=hoth.Flight(2,jedi_dip=0xe2 | base<<2)
            self.assertEqual((f.shields,f.progress.hardness),(4,base+2))
        self.assertEqual([waves.fold(v) for v in (31,32,63,64,255,256)],[31,16,31,16,31,0])
        self.assertEqual(waves.Progress(256,8,3).following(),waves.Progress(256,8,3))
        self.assertEqual([waves.display_number(n) for n in (99,100,255,256)],[99,99,99,0])
        self.assertEqual(waves.next_targets([89,90,91,8]),[90,90,90,9])
        self.assertEqual(patrol.order(129),patrol.order(1))
        self.assertEqual(asteroid_field.Field(249,lambda:0,8).interval,12)

    def test_mixed_objectives_and_empty_shields(self):
        events=[]
        f=hoth.Flight(score=80,sound=events.append)
        f.damage.count=0
        f.first_probe_sound=True
        f.award_letter(0)
        f.award_letter(2)
        rng=f.ground.rng
        tally(f)
        old_clock=rng.clock
        self.assertEqual((f.wave,f.falcon.stage,f.score),(1,'complete',12580))
        f.advance(P/2,0,-104)
        self.assertEqual(f.wave,1)
        f.advance(P/2,0,-104)
        self.assertEqual((f.wave,f.last_wave,f.score,f.shields),(2,(1,12580),12580,0))
        self.assertFalse(f.game_over)
        self.assertEqual((f.phase,f.probots,f.walkers_remaining),('probes',8,7))
        self.assertEqual(f.targets,[8,7,8,7])
        self.assertEqual((f.jedi.mask,f.jedi.stage),(7,0))
        self.assertTrue(f.first_probe_sound)
        self.assertIs(f.ground.rng,rng)
        self.assertGreater(rng.clock,old_clock)
        self.assertIsNone(f.falcon)
        self.assertIsNone(f.render_previous)
        self.assertFalse(f.transmissions or f.fireballs or f.bursts or f.meter.received)
        self.assertEqual(events[-2:],[0x2e,0x0f])
        f.advance(4,0,-104)
        self.assertEqual(f.jedi.stage,2)
        self.assertEqual(events.count(0x0f),1)
        f.take_hit()
        self.assertTrue(f.game_over)
        f.advance(20,0,-104)
        self.assertEqual(f.wave,2)

    def test_four_letters_and_timer_survive_tally(self):
        f=hoth.Flight()
        f.jedi.mask=7
        tally(f)
        f.advance(P,0,-104)
        self.assertEqual((f.jedi.mask,f.jedi.timer,f.jedi.completed),(0,jedi.TIMER_START,1))
        self.assertEqual(f.score,22500)
        self.assertEqual(f.targets,[7]*4)
        f.advance(40*hoth.DT,0,-104)
        self.assertEqual(f.jedi.timer,jedi.TIMER_START)
        f.advance(.4,0,-104)
        self.assertLess(f.jedi.timer,jedi.TIMER_START)
        f.take_hit()
        self.assertEqual(f.shields,4)

    def test_tally_text_and_starting_bonus_only_once(self):
        f=hoth.Flight(2,start_bonus=100000)
        for i in (1,2):
            tally(f)
            self.assertEqual((f.start_bonus,f.score),(0,100000+2500*i))
            with patch.object(hoth.hud,'text',wraps=hoth.hud.text) as render:
                f.display(True)
            texts=[c.args[0] for c in render.call_args_list]
            self.assertEqual(any('AWARDED FOR' in s for s in texts),i==1)
            self.assertFalse(any('F FOR ESCAPE' in s for s in texts))
            f.advance(P,0,-104)
        self.assertEqual(f.wave,4)

    def test_overrun_and_second_pass_through_space(self):
        f=hoth.Flight()
        tally(f)
        f.advance(4.5*P,340,0)
        self.assertEqual(f.phase,'probes')
        self.assertAlmostEqual(f.t+f.acc,3.5*P)
        self.assertEqual((f.probe_difficulty,f.transmission_difficulty),(5,5))
        f.enter_walkers()
        self.assertEqual(f.walker_difficulty,5)
        falcon.practice(f)
        self.assertEqual((f.falcon.hardness,f.falcon.asteroids.interval),(5,8))
        tally(f)
        f.advance(P,0,-104)
        self.assertEqual(f.progress,waves.Progress(3,5,2))
        falcon.practice(f)
        self.assertEqual((f.falcon.hardness,f.falcon.asteroids.interval),(9,7))
        trace=vector_capture.FrameTrace()
        f.display(True,trace)
        self.assertEqual(trace.payload['entry_hardness'],9)
        self.assertEqual(trace.payload['asteroids']['launch_interval'],7)

    def test_independent_probe_and_signal_gates(self):
        f=hoth.Flight()
        f.probe_field.next_spawn=float('inf')
        f.advance(40*hoth.DT+112*PROBE_ACTIVE+.02,0,-104)
        self.assertEqual((f.probe_fire_ticks,f.probe_difficulty,f.transmission_difficulty),(112,2,3))
        f.advance(16*PROBE_ACTIVE,0,-104)
        self.assertEqual((f.probe_fire_ticks,f.probe_difficulty,f.transmission_difficulty),(128,3,4))
        f=hoth.Flight()
        f.probots=0
        f.probe_field.next_spawn=float('inf')
        f.advance(40*hoth.DT+16*PROBE_ACTIVE+.03,0,-104)
        self.assertEqual((f.probe_difficulty,f.transmission_difficulty),(2,3))

    def test_st_stock_carried_and_consumed_once(self):
        f=hoth.Flight()
        f.enter_walkers()
        with patch.object(f,'add_destruction'):
            for _ in range(5):f.walker_killed(walkers.Walker('st',15000,0,0))
            f.walker_killed(walkers.Walker('at',15000,0,0))
        self.assertEqual(f.st_kills,5)
        tally(f)
        f.advance(P,0,-104)
        f.enter_walkers()
        self.assertEqual((f.cables,f.st_kills),(5,0))
        f.enter_walkers()
        self.assertEqual(f.cables,4)

    def test_miss_prompt_once_and_only_with_stock(self):
        for stock in (1,4):
            events=[]
            f=hoth.Flight(sound=events.append)
            f.enter_walkers()
            f.cables=stock
            f.walker_field.next_spawn=float('inf')
            for _ in range(2):
                f.launch_cable()
                f.advance(5,0,-104)
            self.assertEqual(events.count(9),int(stock>1))
