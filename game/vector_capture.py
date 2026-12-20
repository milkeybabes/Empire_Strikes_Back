"""Optional F12 frame attribution; never alters simulation or vector geometry."""
from collections import deque
import json
from pathlib import Path
import time

_FIELDS=('kind','slot','state','object_type','age','depth','lateral','height','heading',
         'pos','center','velocity','raw_height','body_drop','hit','finished','burst_ticks','burst_screen','cannon_cooldown','jitter','alive','ticks','mode','positions','transmission_cooldown','lower_angle','lower_spin','upper_angle','upper_rate','upper_target','a','b','forward','right','up')


def describe(obj):
    out={'class':type(obj).__name__}
    for key in _FIELDS:
        val=getattr(obj,key,None)
        if isinstance(val,(int,float,bool,str,tuple,list)):out[key]=val
    if hasattr(obj,'walker'):out['walker']=describe(obj.walker)
    return out


class FrameTrace:
    def __init__(self):
        self.groups=[];self.end=0;self.payload=None
    def mark(self,label,display,obj=None):
        entry={'layer':label,'start':self.end,'end':len(display.vecs)}
        if obj is not None:entry['object']=describe(obj)
        self.groups.append(entry);self.end=entry['end']
    def finish(self,flight,render,display):
        assert self.end==len(display.vecs)
        self.payload={'format':1,'phase':flight.phase,'wave':flight.wave,'sim_time':flight.t,
                      'phase_time':flight.t-flight.phase_start,'score':flight.score,
                      'shields':flight.shields,'render_fraction':render.u,
                      'camera':{'pos':render.cam.pos,'f':render.cam.fr.f,'r':render.cam.fr.r,'u':render.cam.fr.u},
                      'base_difficulty':flight.progress.base,'difficulty_step':flight.progress.step,
                      'entry_hardness':flight.progress.hardness,'targets':list(flight.targets),
                      'transmission_difficulty':flight.transmission_difficulty,
                      'jedi_mask':flight.jedi.mask,'jedi_timer':flight.jedi.timer,
                      'previous_wave':flight.last_wave,'st_kills':flight.st_kills,
                      'walker_difficulty':flight.walker_difficulty,'probe_difficulty':flight.probe_difficulty,
                      'groups':self.groups,'vectors':display.vecs}
        if flight.phase=='falcon':
            ship=flight.falcon
            entry=ship.entry
            self.payload['falcon']={'stage':ship.stage,'remaining':ship.remaining,
                'kills':ship.kills,'intercepts':ship.intercepts,'launches':ship.launched,
                'tracked_slot':ship.lock if ship.stage=='battle' else None,
                'roll':ship.kick,'damage_ticks':ship.damage_timer,
                'fighters':[list(p[0]) if p else None for p in entry.poses]}
            self.payload['camera']={'rows_q14':entry.render_rows,'entry_update':entry.tick,
                                    'star_interpolation':render.u}
            if ship.asteroids:
                a=ship.asteroids
                self.payload['asteroids']={'update':a.tick,'render_origin':a.render_origin,'origin':a.origin,'velocity':a.delta,
                    'capacity':a.capacity,'launch_interval':a.interval,'contacts':a.impacts,'launches':a.launches,'post_update':ship.post_tick,
                    'visible_centres':[r.pose[0] if r.pose else None for r in a.slots]}
        elif flight.phase=='escape':
            self.payload['camera']=None
    def presented(self,rect,size,audio_events=(),now=None):
        if self.payload is None:return None
        stamp=time.perf_counter() if now is None else now
        return {**self.payload,'viewport':rect,'window_size':size,
                'audio_commands':[{'seconds_before_frame':round(stamp-t,6),'command':c,'hex':f'{c:02X}'}
                                  for t,c in audio_events if 0<=stamp-t<=10.]}


class AudioTrace:
    """Records issued commands, not the waveform or whether a voice survived arbitration."""
    def __init__(self,sound):
        self.sound=sound;self.events=deque(maxlen=512)
    def play(self,command):
        self.events.append((time.perf_counter(),command));return self.sound.play(command)
    def __getattr__(self,name):return getattr(self.sound,name)


def save_trace(png,payload):
    path=Path(png).with_suffix('.vectors.json')
    # The screenshot basename was already reserved exclusively. Never
    # overwrite an independently existing diagnostic file either.
    with path.open('x',encoding='utf-8') as f:json.dump(payload,f,separators=(',',':'))
    return path
