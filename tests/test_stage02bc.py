import unittest
from game import flight_timing as ft, probe_projectile as pp, audio
from game.flight_motion import FlightMotion, horizontal_delta, vertical_delta
from tests.test_audio import Mixer

class TimingTests(unittest.TestCase):
    def test_period_selection(self):
        self.assertEqual(ft.period('probes',0),ft.PROBE_INTRO)
        self.assertEqual(ft.period('probes',3),ft.PROBE_ACTIVE)
        self.assertEqual(ft.period('probes',5,True),ft.PROBE_FULL)
        self.assertEqual(ft.period('walkers',5),ft.WALKER_ACTIVE)
        self.assertEqual(ft.period('hideout',5),ft.HIDEOUT)
    def test_command_latch_and_period_boundary(self):
        m=FlightMotion();m.advance(.03,25,30,.1);d=m.command_delta;v=m.command_climb
        m.advance(.06,-100,-100,.05)
        self.assertEqual((m.command_delta,m.command_climb,m.period),(d,v,.1))
        m.advance(.02,-100,-100,.05)
        self.assertEqual(m.period,.05)
        self.assertEqual(m.command_delta,horizontal_delta(m.matrix,-100))
        self.assertEqual(m.command_climb,vertical_delta(*m.command_delta,-100))
    def test_probe_relative_palette(self):
        self.assertEqual([pp.palette_phase(i) for i in range(5)],[(0,0,1),(1,1,2),(1,2,3),(1,3,4),(1,0,5)])
        for i in range(112):self.assertEqual(pp.palette_phase(i),pp.palette_phase(i+112))
    def test_speech_ring_wrap(self):
        m=audio.CommandAudio(Mixer());m.play(0x0e)
        for _ in range(15):m.play(0x05)
        self.assertEqual(len(m.pending),15)
        m.play(0x07);self.assertFalse(m.pending);self.assertEqual(m.speech_command,0x0e)
        m.play(0x16);m.speech.busy=False;m.update();self.assertEqual(m.speech_command,0x16)
