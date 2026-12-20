"""Recorded ESB audio commands, original POKEY SFX masks and speech FIFO.
Music uses a separate host channel: shared hardware voice arbitration and
recorded per-voice mixing are not reproduced. No pygame import headlessly.
"""
from collections import deque
from pathlib import Path

HOTH_LASER=0x4D
SPACE_LASER=0x3F
SHIELD_HIT=0x3A
PROBE_DESTROYED=0x4E
AT_ST_DESTROYED=0x3C
AT_AT_DESTROYED=0x51
CABLE_LAUNCH=0x4B
CABLE_CONTACT=0x4F
SPEECH_SKIP=0x13
SPEECH_NULL=0x0B
CANNON=0x3D
WALKER_CANNON=0x41
WALKER_PROXIMITY=0x32
TRANSMISSION_LAUNCH=0x43
TRANSMISSION_RECEIVE=0x46
TRANSMISSION_STOP=0x44
CANNON_STOP=0x3E
PROJECTILE_HIT=0x3B
GENERATOR_DAMAGE=0x46
TRICK_AWARD=0x4C
# First descriptor byte at audio CPU $FF4C dispatch -> LDY #descriptor.
# Stop $3E actually selects $02 (not the full $06 cannon mask).
MASKS={0x01:0xFF,0x32:0x25,0x33:0x5D,0x34:0x80,0x35:0x30,
       0x36:0x30,0x37:0x10,0x38:0xE2,0x39:0x30,0x3A:0x05,
       0x3B:0x01,0x3C:0x08,0x3D:0x06,0x3E:0x02,0x3F:0xC0,
       0x40:0x80,0x41:0x12,0x42:0x80,0x43:0xC0,0x44:0xC0,
       0x45:0xC0,0x46:0x12,0x47:0x1C,0x48:0x08,0x49:0x48,
       0x4A:0x30,0x4B:0x01,0x4C:0xC0,0x4D:0x20,0x4E:0x18,
       0x4F:0x01,0x50:0x01,0x51:0x18}
STOPS={0x36,0x3E,0x44}
SPEECH=set(range(3,0x29))-{SPEECH_NULL,SPEECH_SKIP}
MUSIC={2,*range(0x29,0x32)}
ASSETS=Path(__file__).resolve().parent.parent/'assets'/'audio'

class SilentAudio:
    def play(self,command):pass
    def update(self):pass
    def stop(self):pass
    def pause(self):pass
    def resume(self):pass

class CommandAudio:
    def __init__(self,mixer,folder=ASSETS):
        self.mixer=mixer;self.sounds={};self.active={};self.paused=False
        mixer.set_num_channels(max(10,mixer.get_num_channels()))
        self.channels=[mixer.Channel(i) for i in range(8)]
        self.speech=mixer.Channel(8);self.music=mixer.Channel(9)
        self.pending=deque();self.speech_command=None;self.music_command=None
        for command in sorted((set(MASKS)-STOPS)|SPEECH|MUSIC):
            self.sounds[command]=mixer.Sound(str(folder/f'{command:02X}_CMD_{command:02X}.ogg'))
    def update(self):
        if self.paused:return
        for i in list(self.active):
            if not self.channels[i].get_busy():del self.active[i]
        if not self.speech.get_busy():
            self.speech_command=None
            while self.pending:
                command=self.pending.popleft()
                if command==SPEECH_NULL:continue
                self.speech.play(self.sounds[command]);self.speech_command=command;break
        if not self.music.get_busy():self.music_command=None
    def play(self,command):
        if self.paused:return
        if command==SPEECH_SKIP:
            # DA7F: queue read index = write index, active LPC speech continues.
            self.pending.clear();return
        if command in SPEECH or command==SPEECH_NULL:
            # DA5D increments the write index modulo 16 without a full check.
            # DA70 regards equal read/write indices as empty. On the 16th
            # unconsumed phrase, the ring therefore appears empty.
            self.pending.append(command)
            if len(self.pending)==16:self.pending.clear()
            self.update();return
        if command in MUSIC:
            self.music.play(self.sounds[command]);self.music_command=command;return
        if command not in MASKS:return
        self.update();mask=MASKS[command]
        for i,old in list(self.active.items()):
            if MASKS[old]&mask:
                self.channels[i].stop();del self.active[i]
        if command in STOPS:return
        i=next((i for i in range(len(self.channels)) if i not in self.active),None)
        if i is None:return
        self.channels[i].play(self.sounds[command]);self.active[i]=command
    def end_play(self):
        # Leave the current phrase alone. $13 discards only queued speech.
        for ch in (*self.channels,self.music):ch.stop()
        self.active.clear()
        self.music_command=None
        self.pending.clear()

    def stop(self):
        for ch in (*self.channels,self.speech,self.music):ch.stop()
        self.active.clear();self.pending.clear();self.speech_command=None;self.music_command=None;self.paused=False
    def pause(self):
        self.paused=True
        for ch in (*self.channels,self.speech,self.music):ch.pause()
    def resume(self):
        for ch in (*self.channels,self.speech,self.music):ch.unpause()
        self.paused=False


def create(pygame,muted=False):
    if muted:return SilentAudio()
    try:
        if not pygame.mixer.get_init():pygame.mixer.init(frequency=48000,size=-16,channels=1,buffer=512)
        return CommandAudio(pygame.mixer)
    except (pygame.error,OSError) as exc:
        print(f'[audio] disabled: {exc}',flush=True)
        return SilentAudio()
