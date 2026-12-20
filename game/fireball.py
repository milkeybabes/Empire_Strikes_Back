"""Original ESB fireball vector art, with a provisional native flight adapter.
The four 18-stroke outlines are extracted from the original AVG ROM.
Movement uses the earlier Star Wars MOVAM signed /8 recurrence; its use in
ESB Hoth, firing schedule, hit test and absolute animation phase are unverified.
"""
import json
from pathlib import Path
from game import vg
from game.math3d import FOCAL, NEAR
from game.laser import SX,SY,FIELD
A=json.loads((Path(__file__).resolve().parent.parent/'assets'/'fireball_assets.json').read_text())
ADDRESSES=tuple(A['addresses']);SHAPES=A['shapes']
IMPACT_DEPTH=360

def segments(pattern,scale=1.,center=(0.,0.)):
    x,y=center
    for a,b,c,d in SHAPES[pattern%4]:
        yield x+a*scale,y+b*scale,x+c*scale,y+d*scale,4,223

class Fireball:
    def __init__(self,depth,lateral,height=-10):
        self.pos=tuple(map(round,(depth,lateral,height)));self.age=0;self.alive=True
    @property
    def depth(self):return self.pos[0]
    def update(self):
        self.age+=1
        self.pos=tuple(v+((-v)>>3) for v in self.pos)
    def screen(self,cam):return cam.world_to_screen(self.pos)
    def scale(self,cam):return FOCAL/max(NEAR,cam.to_cam(self.pos)[0])/SX
    def draw(self,dl,cam,field):
        p=self.screen(cam)
        if not self.alive or p is None:return
        for x,y,u,v,col,z in segments((-field)%4,self.scale(cam),(p[0]/SX,p[1]/SY)):
            dl.line(x*SX,y*SY,u*SX,v*SY,col,z/255)
    def hit(self,cam,x,y):
        p=self.screen(cam)
        if not self.alive or p is None or not (-512<=x<=512 and -576<=y<=415):return False
        r=max(8,90*self.scale(cam)*SX)
        return abs(x-p[0])<=r+9 and abs(y-p[1])<=r*SY/SX+9
    def arrived(self):return self.depth<=IMPACT_DEPTH or self.age>=64


# Capture-calibrated walker approach. First visible shot grew from AVG
# scale .0146484 to .2558594 over 3.44176 seconds (log rate .831/s).
# This is a fitted continuous native update, not the original CPU algorithm.
WALKER_GROWTH=.8310554104117903
WALKER_IMPACT_DEPTH=460.0

class WalkerFireball(Fireball):
    def __init__(self,depth,lateral,height,vertical_scale=None):
        super().__init__(depth,lateral,height)
        self.pos=tuple(map(float,(depth,lateral,height)))
        self.elapsed=0.
        self.vertical_scale=vertical_scale
    def screen(self,cam):
        if self.vertical_scale is not None:cam=cam.with_projection(self.vertical_scale)
        return super().screen(cam)
    def update(self,dt):
        from math import exp
        self.age+=1;self.elapsed+=dt
        factor=exp(-WALKER_GROWTH*dt)
        self.pos=tuple(v*factor for v in self.pos)
    def arrived(self):
        return self.depth<=WALKER_IMPACT_DEPTH
    def threatens(self,cam):
        # Preview: an on-screen projectile reaching the near impact plane
        # costs a shield; an off-screen one escapes. No exact ESB hit box yet.
        p=self.screen(cam)
        return p is not None and -512<=p[0]<=512 and -576<=p[1]<=288
