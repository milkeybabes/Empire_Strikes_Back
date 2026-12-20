"""Render-only interpolation of native 3D simulation states.

The 20.5 Hz object logic remains authoritative. At host render time interpolate
between adjacent completed simulation ticks in their respective camera-relative
frames, then project and clip the real model vertices. Do not blend screen
images or interpolate clipped vector lists. No mutation of simulation state.
"""
from copy import copy
from dataclasses import dataclass
import math
from game.math3d import Frame
from game.flight_motion import FLOOR


def mix(a,b,u):
    return a+(b-a)*u


def vector(a,b,u):
    return tuple(mix(x,y,u) for x,y in zip(a,b))


def clone_at(obj, old, u):
    if old is None or u>=1. or getattr(obj,"wrap_serial",0)!=getattr(old,"wrap_serial",0):return obj
    out=copy(obj)
    # The ages of projectiles/bolos are integer field counters: preserve them.
    for key in ('depth','lateral','heading','age','height'):
        if key in vars(obj) and isinstance(getattr(obj,key), (float,int)):
            if key=='age' and isinstance(getattr(obj,key),int):continue
            setattr(out,key,mix(getattr(old,key),getattr(obj,key),u))
    for key in ('pos','center','direction','forward','right','up'):
        if key in vars(obj):setattr(out,key,vector(getattr(old,key),getattr(obj,key),u))
    return out


@dataclass
class Snapshot:
    phase: str
    bank: float
    heading: float
    height: float
    cursor: tuple
    cockpit: tuple
    objects: dict

    @classmethod
    def capture(cls,f):
        objects={o:copy(o) for o in (*f.walker_field.objects,*f.probe_field.objects,
                                    *f.transmissions,*f.fireballs,*f.bursts)}
        for e in f.walker_field.hit_effects:
            objects[e]=copy(e);objects[e.walker]=copy(e.walker)
        if f.bolo is not None:objects[f.bolo]=copy(f.bolo)
        return cls(f.phase,f.motion.world_bank,f.motion.world_yaw,f.motion.height,(f.x,f.y),(f.cx,f.cy),objects)


class RenderState:
    def __init__(self,f,previous,u):
        self.f=f
        self.old=previous if previous is not None and previous.phase==f.phase else None
        self.u=max(0.,min(1.,u)) if self.old else 1.
        self.cam=f.ground.camera
        self.cursor=(f.x,f.y);self.cockpit=(f.cx,f.cy)
        self.points=f.ground.points
        if self.old is None:return
        from game.flight_camera import host_bank_frame
        self.cam=copy(self.cam);self.cam.fr=host_bank_frame(mix(self.old.bank,f.motion.world_bank,self.u))
        self.cam.pos=(0.,0.,mix(self.old.height,f.motion.height,self.u)-FLOOR)
        self.cursor=vector(self.old.cursor,self.cursor,self.u)
        self.cockpit=vector(self.old.cockpit,self.cockpit,self.u)
        # A replenished snow dot has no previous position; never streak it
        # across the screen from the old dot's unrelated location.
        self.points=[vector(a,b,self.u) if a is not None else b
                     for a,b in zip(f.ground.previous_points,self.points)]

    def obj(self,o):
        if self.old is None:return o
        return clone_at(o,self.old.objects.get(o),self.u)

    def effect(self,e):
        if self.old is None:return e
        out=copy(self.obj(e));out.walker=self.obj(e.walker);return out
