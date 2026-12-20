import unittest
from game import audio,run,start_screen as boot
from tests.test_audio import Mixer

class StartAudioTests(unittest.TestCase):
    def setUp(self):
        self.session=boot.Session();self.sound=audio.CommandAudio(Mixer());self.context=None
    def sync(self,page=12):
        s=self.session
        context=(None,page,s.mode if page==12 else None,s if page==12 else None)
        run.sync_audio_context(self.sound,self.context,context,s);self.context=context
    def test_first_credit_only(self):
        s=self.session;s.coin();self.sync();self.assertEqual(self.sound.speech_command,10)
        self.sound.speech.busy=False;self.sound.update()
        for _ in range(4):s.coin();self.sync()
        self.assertEqual(s.credits,5);self.assertIsNone(self.sound.speech_command);self.assertFalse(self.sound.pending)
    def test_paid_selection_once(self):
        s=self.session;self.sync();s.trigger(0);self.sync();self.assertIsNone(self.sound.speech_command)
        s.coin();self.sync();self.sound.speech.busy=False;self.sound.update()
        s.trigger(1);self.sync();self.assertEqual(self.sound.speech_command,13)
        self.sound.speech.busy=False;self.sound.update()
        for _ in range(5):s.update(2);self.sync()
        self.assertIsNone(self.sound.speech_command);self.assertFalse(self.sound.pending)
    def test_rapid_coin_start_preserves_fifo(self):
        s=self.session;s.coin();s.trigger(0);self.sync()
        self.assertEqual(self.sound.speech_command,10);self.assertEqual(list(self.sound.pending),[13])
        s.choose(1,1);self.sync();self.assertEqual(self.sound.speech_command,10)
        self.assertEqual(list(self.sound.pending),[13]);self.assertEqual(self.sound.music_command,0x2f)
        self.assertIn(0x47,self.sound.active.values());self.sound.speech.busy=False;self.sound.update()
        self.assertEqual(self.sound.speech_command,13)
    def test_coin_then_start_separate_frames(self):
        s=self.session;s.coin();self.sync();s.trigger(1);self.sync()
        self.assertEqual(self.sound.speech_command,10);self.assertEqual(list(self.sound.pending),[13])
    def test_instruction_detour_does_not_replay(self):
        s=self.session;s.coin();s.trigger(1);self.sync();s.trigger(2,-80,-70);self.sync();self.assertEqual(s.mode,'instructions')
        s.trigger(3);self.sync();self.assertEqual(s.mode,'select');self.assertEqual(list(self.sound.pending),[13]);self.assertEqual(self.sound.speech_command,10)
    def test_reset_rearms_coin_and_clears_speech(self):
        self.session.coin();self.sync();self.session.trigger(1);self.sync()
        self.session=boot.Session();self.sync();self.assertIsNone(self.sound.speech_command);self.assertFalse(self.sound.pending)
        self.session.coin();self.sync();self.assertEqual(self.sound.speech_command,10)
    def test_preview_exit_clears_and_discards_pending(self):
        self.session.coin();self.sync(16);self.assertIsNone(self.sound.speech_command)
        self.sync();self.assertIsNone(self.sound.speech_command)
    def test_extra_credit_during_selection_no_coin_speech(self):
        s=self.session;s.coin();s.trigger(1);s.coin();self.sync()
        self.assertEqual(self.sound.speech_command,10);self.assertEqual(list(self.sound.pending),[13])
