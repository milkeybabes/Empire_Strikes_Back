"""Native ESB burst artwork from original AVG ROM.
Four primary and four secondary shapes, recovered from ROM entry points.
Capture-derived pattern cadence and colour cycle; expanding world-space
motion and lifetime are explicitly provisional (original CPU update pending).
"""
import json, math
from pathlib import Path
from game.math3d import FOCAL, NEAR
from game.laser import SX,SY,FIELD

A=json.loads((Path(__file__).resolve().parent.parent/'assets'/'explosion_assets.json').read_text())
OUTER=tuple(int(s,16) for s in A['outer_addresses']);INNER=tuple(int(s,16) for s in A['inner_addresses']);PATTERNS=A['patterns']
# Four display submissions per main pattern observed in Mame2; geometry
# and palette run at separate rates. Absolute timing is workload dependent.
PATTERN_FIELDS=4
# Captured visible spans varied from .585 to 2.666 seconds; no fixed life
# has been established. This preview uses an expanding, distance-scaled burst.
LIFE=1.15

def avg_scale(word):
    return (255-(word&255))/256/2**((word>>8)&7)

def segments(outer,inner,colour,scale=1.,center=(0.,0.)):
    x,y=center
    for a,b,c,d,small in PATTERNS[outer%4][inner%4]:
        yield x+a*scale,y+b*scale,x+c*scale,y+d*scale,colour if small else 4,223

def animation_state(field):
    # Relative phase verified in this capture; no absolute power-on alignment.
    return ((field-1)//PATTERN_FIELDS+1)%4,field%4,1+field%7

class ProbeBurst:
    def __init__(self,probe,phase=0):
        self.depth=probe.depth;self.lateral=probe.lateral;self.age=0.
        self.phase=int(phase)
    @property
    def alive(self):return self.age<LIFE and self.depth>NEAR
    def advance(self,dt,x,step=None):
        self.age+=dt
        if step is not None:
            self.depth,self.lateral=step.point(self.depth,self.lateral);return
        old=self.depth
        self.depth-=dt*2450
        self.lateral*=max(0.,self.depth)/max(old,1.)
        self.lateral-=x/448*dt*900
    def draw(self,dl,cam,field=None):
        if not self.alive:return
        c=cam.to_cam((self.depth,self.lateral,-10))
        p=cam.proj(c)
        if p is None:return
        # Match the initial model scale, then expand. This is calibrated, not
        # the recovered original scale/termination algorithm. Convert native
        # AVG template to existing Hoth viewport coordinates.
        scale=FOCAL/max(c[0],NEAR)/SX*(.7+1.6*self.age/LIFE)
        fields=int((self.age+1e-10)/FIELD)
        outer,inner,colour=animation_state(self.phase+fields if field is None else field)
        for x,y,u,v,col,z in segments(outer,inner,colour,scale,(p[0]/SX,p[1]/SY)):
            dl.line(x*SX,y*SY,u*SX,v*SY,col,z/255)

class DestructionBurst(ProbeBurst):
    """Original AVG burst plus native 3D breakup at the killed object's pose."""
    def __init__(self,obj,phase=0,world_yaw=0.,rng=None,clock=0):
        from game import fragments,walkers
        super().__init__(obj,phase)
        self.kind=getattr(obj,'kind','probe')
        self.heading=math.pi-world_yaw # original fixed-world fragment axes
        self.delay=0. # cable collapse schedules the explosion at actual death
        self.height=walkers.AT_BASE-getattr(obj,'body_drop',0.) if self.kind=='at' else walkers.ST_BASE if self.kind=='st' else getattr(obj,'height',-10.)
        self.velocity=(0.,0.) # pieces no longer inherit the destroyed object's flight
        self.burst_height=self.height
        if self.kind in ('st','at'):
            x,y,z=obj.fire_origin();self.burst_height=z
        self.life=max(LIFE,fragments.LIFE)+self.delay
        self.fragment_base,paths,self.rng_clock=fragments.create(obj,self.height,self.heading,rng,clock)
        self.fragments=tuple(enumerate(paths))
    @property
    def alive(self):return self.age<(self.life if self.fragments else LIFE+self.delay)
    def advance(self,dt,x,step=None):
        self.age+=dt
        vx,vy=self.velocity
        if step is not None:
            self.depth,self.lateral=step.point(self.depth+vx*dt,self.lateral+vy*dt)
            self.heading-=step.turn;self.velocity=step.vector(vx,vy)
        else:
            self.depth+=(vx-2450)*dt;self.lateral+=(vy-x/448*900)*dt
    def draw(self,dl,cam,field=None):
        from game import fragments,walkers
        age=self.age-self.delay
        if age<0 or age>=max(LIFE,fragments.LIFE):return
        view=cam.with_projection(walkers.AT_VERTICAL_SCALE,walkers.AT_VIEW_BOUNDS) if self.kind=='at' else cam
        c=view.to_cam((self.depth,self.lateral,self.burst_height));p=view.proj(c)
        if p is not None and age<LIFE:
            size={'probe':1.,'st':2.,'at':6.}[self.kind]
            scale=FOCAL/max(c[0],NEAR)/SX*(.7+1.6*age/LIFE)*size
            outer,inner,colour=animation_state(self.phase+int(age/FIELD) if field is None else field)
            for x,y,u,v,col,z in segments(outer,inner,colour,scale,(p[0]/SX,p[1]/SY)):
                # Clip close-up bursts rather than leaving enormous offscreen lines.
                from game.vg import clip_line
                seg=clip_line(x*SX,y*SY,u*SX,v*SY,*view.bounds)
                if seg:dl.line(*seg,col,z/255)
        flash=1+(self.phase+int(age/FIELD) if field is None else field)%7
        fragments.draw(dl,cam,self.fragments,self.fragment_base,(self.depth,self.lateral,self.height),self.heading,age,self.kind,flash)

class EnergyBurst(ProbeBurst):
    """Small original AVG burst at an intercepted projectile or signal."""
    def __init__(self,pos,phase=0):
        self.depth,self.lateral,self.height=pos;self.age=0.;self.phase=phase
    @property
    def alive(self):return self.age<.4
    def draw(self,dl,cam,field=None):
        c=cam.to_cam((self.depth,self.lateral,self.height));p=cam.proj(c)
        if p is None or not self.alive:return
        scale=FOCAL/max(c[0],NEAR)/SX*(.45+.8*self.age/.4)
        o,i,col=animation_state(self.phase+int(self.age/FIELD) if field is None else field)
        from game.vg import clip_line
        for a,b,d,e,k,z in segments(o,i,col,scale,(p[0]/SX,p[1]/SY)):
            s=clip_line(a*SX,b*SY,d*SX,e*SY,*cam.bounds)
            if s:dl.line(*s,k,z/255*(1-self.age/.4))
