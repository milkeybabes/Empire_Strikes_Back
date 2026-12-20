"""Native starfield with capture-verified per-page camera direction.

Original hardware PRNG and star-word initializer; projection/depth and
replacement remain a visual model, not a translated ESB mathbox routine.
The update intervals are compact measurements of the original display workload.
No captured star positions are used at runtime.
"""
from bisect import bisect_right
from functools import lru_cache
from game import hud, roster, scoring, instructions
from game import hardware_rng as hw
N=50
NEAR=256
FAR=4095
STEP=64
# Visual speed calibration against the capture, not original ROM constants.
SPEED={"roster":56,"title":48,"scoring":64,"instructions":64,"credits":64}
FOCAL=512
Y_OFFSET=-104
Q=hud.QUANTUM
PHASES=(('roster',roster.DURATION),('title',scoring.TITLE_END_GAP),
        ('scoring',scoring.OBSERVED_DURATION),('instructions',instructions.DURATION),
        ('credits',instructions.CREDITS_DURATION))
CYCLE=sum(d for _,d in PHASES)
# (sideways, vertical, forward) displacement of stars in camera space.
DIRECTIONS={'roster':(0,0,1),'title':(0,-1,1),'scoring':(0,-1,0),
            'instructions':(1,0,0),'credits':(0,-1,0)}
# Number of logical updates at each measured interval (hardware quanta).
CADENCE={
 'roster':((20,256),),
 'title':((18,79),(20,16),(22,7),(11,1),(12,22),(13,1),(12,1),(14,16),
          (16,247),(14,18),(12,5),(14,1),(12,4),(13,1),(12,1),(13,1),(12,90),(18,1),(12,6)),
 'scoring':((12,33),(14,8),(16,391)),
 'instructions':((12,56),(14,16),(16,16),(18,351)),
 'credits':((16,220),),
}

def spawn(rng, clock):
    a,b,c=hw.sample_star(rng,clock)
    d=NEAR+1+(a*(FAR-NEAR)//65536)
    return d,(b/32768-1)*d,(c/32768-1)*d

def move(star,mode):
    d,h,v=star; sx,sy,sz=DIRECTIONS[mode]
    step=SPEED[mode]
    return d-sz*step,h+sx*step,v+sy*step

def project(star):
    d,h,v=star
    return round(FOCAL*h/d),round(FOCAL*v/d)+Y_OFFSET

@lru_cache(maxsize=None)
def schedule(mode):
    """Native update events, relative to a full loop or a single debug page."""
    phases=PHASES if mode=='attract' else tuple(p for p in PHASES if p[0]==mode)
    events=[]; offset=0.
    for name,duration in phases:
        t=0.
        for quanta,count in CADENCE[name]:
            for _ in range(count):
                t+=quanta*Q
                if t<duration:events.append((offset+t,name))
        # Keep the last measured cadence until the next screen boundary.
        while t+CADENCE[name][-1][0]*Q<duration:
            t+=CADENCE[name][-1][0]*Q;events.append((offset+t,name))
        offset+=duration
    return offset,tuple(events),tuple(t for t,_ in events)

class Field:
    def __init__(self):
        self.rng=hw.HardwareRNG();self.rng.write_reset(0x80,0)
        self.stars=[spawn(self.rng,16+i*hw.STAR_RECORD_CLOCKS) for i in range(N)]
        self.hidden=set(); self.index=0
    def update(self,t,mode):
        self.hidden=set();clock=max(self.rng.clock,hw.clock_at_ns(round(t*1e9))+16)
        for i,s in enumerate(self.stars):
            d,h,v=move(s,mode)
            if d<=NEAR or abs(h)>=d or abs(v)>=d:
                self.stars[i]=spawn(self.rng,clock);clock+=hw.STAR_RECORD_CLOCKS;self.hidden.add(i)
            else:self.stars[i]=(d,h,v)
        self.index+=1
    def visible(self):
        return tuple(project(s) for i,s in enumerate(self.stars) if i not in self.hidden)

_fields={}
@lru_cache(maxsize=256)
def points_at(t,mode='attract'):
    t=max(0.,t)
    duration,events,times=schedule(mode)
    cycles=int(t/duration); local=t-cycles*duration
    target=cycles*len(events)+bisect_right(times,local+1e-9)
    field=_fields.get(mode)
    if field is None or target<field.index:
        field=_fields[mode]=Field()
    while field.index<target:
        cycle,i=divmod(field.index,len(events)); moment,name=events[i]
        field.update(cycle*duration+moment,name)
    return field.visible()

# Compatibility for the original standalone title tick tests / tools.
@lru_cache(maxsize=128)
def points(tick):
    tick=max(0,tick)
    t=hud.TIMES[tick] if tick<len(hud.TIMES) else hud.TIMES[-1]+(tick-len(hud.TIMES)+1)*12*Q
    return points_at(t,'title')

def draw(dl,t,mode='attract'):
    for x,y in points_at(t,mode):
        dl.dot(x*hud.Q*1024/250,y*hud.Q*1152/280,7,112/255)
