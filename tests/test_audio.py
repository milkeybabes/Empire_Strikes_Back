import unittest
from unittest.mock import Mock
from game import audio,hoth,laser,probot,walkers
from game.math3d import Camera

class Channel:
    def __init__(self):self.busy=False;self.paused=False;self.sound=None
    def play(self,s):self.busy=True;self.sound=s;self.paused=False
    def stop(self):self.busy=False;self.paused=False
    def get_busy(self):return self.busy
    def pause(self):self.paused=True
    def unpause(self):self.paused=False

class Mixer:
    def __init__(self):self.channels=[Channel() for _ in range(8)]
    def get_num_channels(self):return len(self.channels)
    def set_num_channels(self,n):
        while len(self.channels)<n:self.channels.append(Channel())
    def Channel(self,i):return self.channels[i]
    def Sound(self,p):
        from pathlib import Path
        assert Path(p).is_file()
        assert Path(p).read_bytes()[:4]==b'OggS'
        return p

class AudioTests(unittest.TestCase):
    def test_actual_trigger_only(self):
        events=[];f=hoth.Flight(sound=events.append);f.probe_field.next_spawn=999
        for _ in range(60):f.advance(1/60,0,-104,True)
        self.assertGreater(f.trigger.fired,0);self.assertEqual(events,[0x2E,0x0E]+[audio.HOTH_LASER]*f.trigger.fired)
        f.advance(.5,0,-104,False);self.assertEqual(len(events),f.trigger.fired+2)
    def test_probe_destroyed(self):
        events=[];f=hoth.Flight(sound=events.append);f.ground.camera=Camera();f.probe_field.objects=[probot.Probot(2000,0)]
        f.on_fire(laser.Bolt(-1,(0,-640),(0,round(-104/(hoth.Q*hoth.SY)))))
        self.assertEqual(events,[audio.HOTH_LASER,0x05,audio.PROBE_DESTROYED]);self.assertEqual(f.score,25)
    def test_shield_and_jedi(self):
        events=[];f=hoth.Flight(sound=events.append);f.take_hit();self.assertEqual(events,[audio.SHIELD_HIT]);self.assertEqual(f.shields,3)
        f.jedi.timer=0x1c000;f.take_hit();self.assertEqual(events,[audio.SHIELD_HIT]);self.assertEqual(f.shields,3)
    def test_walker_types(self):
        for kind,cmd in [('st',audio.AT_ST_DESTROYED),('at',audio.AT_AT_DESTROYED)]:
            events=[];f=hoth.Flight(sound=events.append);f.enter_walkers();f.walker_killed(walkers.Walker(kind,15000,0,0));self.assertEqual(events,[cmd])
    def test_cable_launch_gate(self):
        events=[];f=hoth.Flight(sound=events.append);self.assertFalse(f.launch_cable());f.enter_walkers();f.walker_field.objects=[]
        self.assertTrue(f.launch_cable());self.assertFalse(f.launch_cable());self.assertEqual(events,[audio.CABLE_LAUNCH])
    def test_cable_contact(self):
        events=[];f=hoth.Flight(sound=events.append);f.enter_walkers();w=walkers.Walker('at',10000,0,0)
        f.walker_field.cable_hit=Mock(return_value=w);self.assertTrue(f.launch_cable());self.assertEqual(events,[audio.CABLE_LAUNCH,audio.CABLE_CONTACT])
    def test_mixer_masks(self):
        m=audio.CommandAudio(Mixer());m.play(audio.HOTH_LASER);m.play(audio.PROBE_DESTROYED)
        self.assertEqual(set(m.active.values()),{audio.HOTH_LASER,audio.PROBE_DESTROYED})
        m.play(audio.HOTH_LASER);self.assertEqual(len(m.active),2)
        m.play(audio.AT_AT_DESTROYED);self.assertEqual(set(m.active.values()),{audio.HOTH_LASER,audio.AT_AT_DESTROYED})
    def test_cable_replaces_launch(self):
        m=audio.CommandAudio(Mixer());m.play(audio.CABLE_LAUNCH);m.play(audio.CABLE_CONTACT);self.assertEqual(list(m.active.values()),[audio.CABLE_CONTACT])
    def test_pause_and_reset(self):
        m=audio.CommandAudio(Mixer());m.play(audio.HOTH_LASER);m.pause();self.assertTrue(m.channels[0].paused)
        m.play(audio.SHIELD_HIT);self.assertEqual(len(m.active),1);m.resume();self.assertFalse(m.channels[0].paused)
        m.stop();self.assertFalse(m.active);self.assertFalse(any(c.busy for c in m.channels))
    def test_expired_slot(self):
        m=audio.CommandAudio(Mixer());m.play(audio.HOTH_LASER);m.channels[0].busy=False;m.play(audio.SHIELD_HIT);self.assertEqual(list(m.active.values()),[audio.SHIELD_HIT])
