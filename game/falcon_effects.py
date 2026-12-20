"""Falcon cannon slots (bank 1 $8F16, $9185, $922B) and TIE breakup."""
from dataclasses import dataclass
from game import probe_projectile as pp, fragment_motion as fm
from game.falcon_patrol import relative, DATA, segments
from game.flight_camera import rotate
from game.hoth_original import transform50, s16, project86, view_cone, compose40
from game.hud import Q


def launch_gate(hardness, counter, random_byte, occupied):
    # $8F32 tests the *previous* battle counter. Half difficulty when
    # neither bit in $30 is set. A failed attempt still sets the timer.
    index=hardness if counter&48 else hardness>>1
    delay,limit,top=DATA['fire'][min(16,index)]
    if random_byte<=limit:return delay,None
    return delay,next((n for n in range(top,-1,-1) if n not in occupied),None)


@dataclass
class Shot:
    slot:int
    pos:tuple
    jitter:tuple=(0,0)
    ticks:int=64
    state:str='flight'
    center:tuple=None
    depth:int=0
    last:tuple=None

    def burst(self,impact=False):
        self.state='impact' if impact else 'burst'
        self.ticks=15
        if impact:self.last=None

    def project(self,rows):
        if self.state=='impact':return True
        p=relative(self.pos,(0,0,0),rows)
        if not view_cone(p) or p[0]>32512:return False
        self.last=self.center
        self.depth=p[0]
        self.center=project86(p)
        return True

    def advance(self,rows):
        self.ticks-=1
        if self.ticks<=0:
            if self.state!='flight':return False
            self.state,self.ticks='expired',8
        if self.state in ('flight','expired'):
            # $91FB PROM $2A. The Falcon has zero player translation.
            target=transform50((0,6*self.jitter[0],6*self.jitter[1]),rows)
            self.pos=tuple(pp.contract_word(v,t) for v,t in zip(self.pos,target))
        return True

    def draw(self,field,u):
        if self.center is None:return
        x,y=self.center
        if self.last is not None:
            a,b=self.last
            x,y=a+(x-a)*u,b+(y-b)*u
        scale=pp.scale_word(self.depth)
        color,intensity=7,255
        if self.state=='impact':
            intensity=self.ticks*16
            scale=0x7000|intensity
        elif self.state!='flight':
            n=(scale>>8&7)+1
            scale=0x7000|(max(3,min(6,n))<<8)|((scale&255) if 3<=n<6 else 0)
            color,intensity=5,self.ticks*16|15
        yield from pp.segments(field,pp.avg_scale(scale),(x*Q,(y-104)*Q),
                               self.state!='flight',color,intensity)


def core_velocity(pos,read):
    # Latch 1 $E623 normalises the vector in register order, then fills
    # the three low bytes from the PRNG. X starts with low byte $80.
    x,y,z=pos
    x=fm.lowbyte(x,128)
    for _ in range(16):
        if not -16384<=x<16384 or not -16384<=y<16384:break
        if not -16384<=z<16384:
            # $E647 uses ASR twice on separate bytes.
            y=((y>>9)<<8)|((((y&255)^128)-128)>>1&255)
            break
        x,y,z=x*2,y*2,z*2
    return tuple(fm.lowbyte(s16(t-v)>>4,read()) for t,v in zip((x,y,z),pos))


@dataclass
class Piece:
    pos:tuple
    velocity:tuple
    model:int
    ticks:int
    pose:tuple=None
    previous:tuple=None


IDENTITY=((16384,0,0),(0,16384,0),(0,0,16384))


class Debris:
    def __init__(self):
        self.slots=[None]*8
        self.index=0
        self.rows=IDENTITY

    def add(self,piece):
        self.index=fm.next_slot(self.index)
        self.slots[self.index]=piece

    def split(self,ship,read):
        for model,sign in enumerate((-1,1)):
            offset=tuple((sign*r[1])>>6 for r in ship.rows)
            pos=tuple(s16(a+b) for a,b in zip(ship.pos,offset))
            speed=tuple(s16(a+b) for a,b in zip(ship.velocity,offset))
            self.add(Piece(pos,speed,model,24))
        self.add(Piece(ship.pos,core_velocity(ship.pos,read),2,16))

    def advance(self,view):
        if not any(self.slots):return
        matrix=compose40(self.rows,view)
        for i,p in enumerate(self.slots):
            if not p:continue
            p.ticks-=1
            x,y,z=relative(p.pos,(0,0,0),view)
            if p.ticks<=0 or x<=abs(y) or x<=(abs(z)>>1):
                self.slots[i]=None
                continue
            p.previous,p.pose=p.pose,((x,y,z),matrix)
            p.pos=tuple(a+b if -32768<=a+b<=32767 else a for a,b in zip(p.pos,p.velocity))
        if any(self.slots):
            self.rows=rotate(rotate(self.rows,'roll',5309,15500),'pitch',1424,16322)
        else:self.rows=IDENTITY

    def draw(self,u,field):
        for p in self.slots:
            if not p or not p.pose:continue
            stat=fm.PALETTE[p.ticks]
            for x,y,a,b in segments(p.pose,p.previous,u,DATA['pieces'][p.model]):
                yield x*Q,y*Q,a*Q,b*Q,stat>>8&7,7*(stat&255)//8
