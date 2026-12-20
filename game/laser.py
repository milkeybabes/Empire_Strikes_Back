"""Native ESB snowspeeder laser geometry, recovered from the AVG capture.
The path uses the original WSLAZR/LAZVW signed rounding and residual test;
confirmed against the ESB generated vectors. Bank 3 $9561–$95D2 uses
one latched trigger target and an eight-update beam timer. Host update
cadence and held-button repeat remain adapters.
"""
from game import vg

FIELD = .02438
REFIRE_FIELDS = 6  # retained host held-button convenience, not ROM timing
UPDATE_FIELDS = 3  # early capture: nominal three AVG submissions per update
BEAM_UPDATES = 8  # original $9587 LDB #8
Q = 255/1024
SX = 1024/250
SY = 1152/280
TRAIL = ((vg.TURQ,223),(vg.BLUE,223),(vg.BLUE,178),(vg.BLUE,112),(vg.BLUE,56))

def half(v):
    # LAZVW rounds away from zero: ADDD #1 only for nonnegative operands.
    return (v + (v >= 0)) // 2

def path(origin, target):
    x,y = map(int,origin); tx,ty = map(int,target)
    dx,dy=tx-x,ty-y; lines=[]
    while True:
        u,v=half(dx),half(dy)
        lines.append((x,y,x+u,y+v));x+=u;y+=v;dx-=u;dy-=v
        if abs(dx)<=8 and abs(dy)<=8:break
    lines.append((x,y,x+dx,y+dy))
    return lines

class Bolt:
    def __init__(self, side, cockpit, target):
        cx,cy=map(round,cockpit)
        self.side=side
        self.origin=(cx+side*168,cy+204)
        self.target=tuple(map(int,target))
        self.lines=path(self.origin,self.target)
        self.age=0
    @property
    def done(self):return self.age>=len(self.lines)+len(TRAIL)-1
    def segments(self):
        for i,(x,y,u,v) in enumerate(self.lines):
            a=self.age-i
            if 0<=a<len(TRAIL):
                c,z=TRAIL[a];yield x,y,u,v,c,z
    def draw(self,dl):
        for x,y,u,v,c,z in self.segments():
            dl.line(x*Q*SX,y*Q*SY,u*Q*SX,v*Q*SY,c,z/255)

class Trigger:
    def __init__(self):
        self.bolts=[];self.side=-1;self.cooldown=0;self.acc=0.;self.pending=False;self.held=False;self.fired=0
        self.update_phase=0;self.timer=0;self.active=0;self.field=0
    def clear(self):
        self.bolts.clear();self.timer=self.active=0;self.pending=False
    def advance(self,dt,fire,cockpit,target,on_fire):
        # $4832 holds an input event until consumed; an edge is not rejected
        # merely because a previous beam is still visible. A single active
        # target replaces the previous one (no free-slot gate).
        if fire and not self.held:self.pending=True
        self.held=fire;self.acc+=dt
        while self.acc+1e-12>=FIELD:
            self.acc-=FIELD;self.field+=1;self.cooldown=max(0,self.cooldown-1)
            self.update_phase=(self.update_phase+1)%UPDATE_FIELDS
            if self.bolts:
                b=self.bolts[0];b.age+=1
                # $95D3 computes the origin from the current cockpit words,
                # while $95A3/$95A5 preserve the accepted target.
                cx,cy=map(round,cockpit);b.origin=(cx+b.side*168,cy+204)
                b.lines=path(b.origin,b.target)
            if self.update_phase:continue
            self.active=0
            if self.pending or (fire and not self.cooldown):
                b=Bolt(self.side,cockpit,target);self.bolts=[b];self.side=-self.side
                self.timer=BEAM_UPDATES;self.cooldown=REFIRE_FIELDS;self.pending=False;self.fired+=1
                on_fire(b)
            if self.timer:
                # Store the old $48A7 in $48AC, then decrement $48A7.
                self.active=self.timer;self.timer-=1
            else:self.bolts.clear()
    def draw(self,dl):
        if self.bolts and self.active:
            # Original palette table is cyclic; a complete saved beam path
            # is submitted, with invisible strokes omitted by the host.
            # Absolute palette phase still follows the host display clock.
            b=self.bolts[0]
            for i,(x,y,u,v) in enumerate(b.lines):
                a=(self.field-i)%8
                if a<len(TRAIL):
                    c,z=TRAIL[a];dl.line(x*Q*SX,y*Q*SY,u*Q*SX,v*Q*SY,c,z/255)
