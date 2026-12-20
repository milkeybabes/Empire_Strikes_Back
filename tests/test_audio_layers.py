import unittest
from game import audio,audio_cues,hoth,laser
from game.math3d import Camera
from game.fireball import WalkerFireball
from tests.test_audio import Mixer

class LayerTests(unittest.TestCase):
    def test_all_media_and_channels(self):
        m=audio.CommandAudio(Mixer());self.assertEqual(len(m.sounds),76)
        m.play(0x2e);m.play(0x0e);m.play(0x4d)
        self.assertEqual(m.music_command,0x2e);self.assertEqual(m.speech_command,0x0e);self.assertIn(0x4d,m.active.values())
    def test_speech_queue_and_skip(self):
        m=audio.CommandAudio(Mixer());m.play(0x0e);m.play(0x05);m.play(0x07)
        self.assertEqual(list(m.pending),[5,7]);m.play(0x13);m.play(0x16)
        self.assertEqual(m.speech_command,0x0e);self.assertEqual(list(m.pending),[0x16])
        m.speech.busy=False;m.update();self.assertEqual(m.speech_command,0x16)
    def test_stop_is_mask_specific(self):
        m=audio.CommandAudio(Mixer());m.play(0x43);m.play(0x4d);m.play(0x44)
        self.assertEqual(set(m.active.values()),{0x4d})
        m.play(0x41);m.play(0x3e);self.assertNotIn(0x41,m.active.values());self.assertIn(0x4d,m.active.values())
    def test_music_replace(self):
        m=audio.CommandAudio(Mixer());m.play(0x2e);m.play(0x0e);m.play(0x2b)
        self.assertEqual(m.music_command,0x2b);self.assertEqual(m.speech_command,0x0e)
    def test_pause_reset_all_layers(self):
        m=audio.CommandAudio(Mixer());m.play(0x2e);m.play(0x0e);m.play(0x05);m.pause()
        m.speech.busy=False;m.update();self.assertEqual(list(m.pending),[5]);m.resume();m.update();self.assertEqual(m.speech_command,5)
        m.stop();self.assertFalse(m.pending);self.assertIsNone(m.speech_command);self.assertIsNone(m.music_command)
    def test_wave_variants(self):
        self.assertEqual(audio_cues.probe_intro(2),(0x2e,0x0f))
        self.assertEqual([audio_cues.probe_full(w)[1] for w in (1,2,3)],[0x16,8,0x10])
        self.assertEqual([audio_cues.probe_full(4,b)[1] for b in (0,64,128,192)],[0x16,8,0x10,0x11])
        self.assertEqual(audio_cues.walkers_intro(0x8000),(0x18,))
    def test_generator_cable_guard(self):
        self.assertEqual(audio_cues.generator_damage(3,1,False),(0x48,0x17));self.assertEqual(audio_cues.generator_damage(3,1,True),(0x48,))
        self.assertEqual(audio_cues.generator_damage(0,2,True),(0x33,0x15))
    def test_phase_once(self):
        e=[];f=hoth.Flight(sound=e.append);f.phase_audio();f.phase_audio();f.enter_walkers();f.phase_audio();f.phase_audio();f.enter_hideout();f.phase_audio()
        self.assertEqual(e,[0x2e,0x0e,0x2b,0x18,0x23,0x45])
    def test_low_shields_and_death(self):
        e=[];f=hoth.Flight(sound=e.append)
        for _ in range(5):f.take_hit()
        self.assertEqual(e,[0x3a,0x3a,0x3a,0x13,4,0x3a,0x3a,0x13])
        f.advance(1,0,0);f.advance(1,0,0);self.assertEqual(e[-1],0x1a);self.assertEqual(e.count(0x1a),1)
    def test_walker_cannon_and_intercept(self):
        e=[];f=hoth.Flight(sound=e.append);f.enter_walkers();f.advance(3.6,0,-104);self.assertIn(0x41,e)
        f.ground.camera=Camera();f.fireballs=[WalkerFireball(3000,0,0)];f.on_fire(laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY)))))
        self.assertEqual(e[-3:],[0x4d,0x3e,0x3b])
    def test_jedi_awards(self):
        e=[];f=hoth.Flight(sound=e.append)
        for phase in range(4):f.award_letter(phase)
        self.assertEqual(e,[7,7,0x14,7,0x2a])
