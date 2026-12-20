"""Native Hoth flight adapter, based on ESB latch-0 routines $76D5/$7763/$7963.
Integer bank and yaw kernels retain original signed-byte complement arithmetic.
The original variable workload clock and general automatic tracking are not
emulated. A phase-specific nominal logic period drives smooth relative-world translation.
"""
from dataclasses import dataclass
import math

PERIOD = .14  # nominal between observed early .195 s and later .073–.122 s
TURN_SMOOTH = .10  # host motion adapter, not an Atari constant
# The 6809 carries unspent angular movement in a signed residue.
# Each small command consumes 14 units; the large command consumes 78.
# Convert that residue into a fractional angle for continuous transport.
TURN_UNIT = math.atan2(0x100, 0x3ffe) / 14
ONE = 0x4000
FLOOR = 0x200
CEILING = 0xc00

def mag(n): return ~n if n < 0 else n

def signed8(n): return (n+128)%256-128

def bank_update(bank, x, hit=0):
    """$76D5: 5* signed high byte (ones complement for negative magnitude),
    32* remaining hit count, and a signed slew limit of 16 or 50."""
    target = hit*32 + (5*mag(x) if x >= 0 else -5*mag(x))
    limit = 50 if hit else 16
    return bank + max(-limit,min(limit,target-bank))

def turn_update(residue, x):
    """$7763 and $7BB1: two MULs, high byte, signed residue and two steps."""
    a = (mag(x)*2)&255
    product = ((a*a)>>8)*70
    if x >= 0: product = -product
    r = signed8(residue + (product>>8))
    sign = -1 if r < 0 else 1
    if abs(r) >= 78: return r-sign*78, sign*0x590, 0x3fc2
    if abs(r) >= 14: return r-sign*14, sign*0x100, 0x3ffe
    return r,0,ONE

def rotate_matrix(m, s, c):
    """Q14 rotation, shared Star Wars mathbox rounding convention."""
    a,b,d,e=m
    return tuple(((v+0x2000)>>14) for v in (a*c-b*s,a*s+b*c,d*c-e*s,d*s+e*c))

def horizontal_delta(m,x):
    """$7963-$79C5: forward /32, signed high-byte side product /64.
    Atari original matrix convention: initial diagonal is -$4000."""
    a,b,d,e=m
    def component(f,r):
        p=2*abs(r>>8)*2*mag(x)
        if x<0:p=-p
        if r<0:p=-p
        return (f>>5)+(p>>6)
    return component(a,b),component(d,e)

def vertical_delta(dx,dy,y):
    """$79E5-$7A28: sum of absolute horizontal step magnitudes /16,
    multiply by signed pot magnitude, then arithmetic /16."""
    p=((abs(dx)+abs(dy))>>4)*mag(y)
    return (p if y>=0 else -p)>>4

@dataclass(frozen=True)
class MotionStep:
    dx: float
    dy: float
    turn: float=0.
    def vector(self,x,y):
        c,s=math.cos(self.turn),math.sin(self.turn)
        return x*c+y*s,-x*s+y*c
    def point(self,x,y):
        return self.vector(x-self.dx,y-self.dy)
    def point3(self,p):
        return (*self.point(*p[:2]),p[2])
    def vector3(self,p):
        return (*self.vector(*p[:2]),p[2])

class FlightMotion:
    def __init__(self):
        self.bank=0;self.residue=0;self.matrix=(-ONE,0,0,-ONE)
        self.yaw=0.;self.height=float(FLOOR);self.clock=0.;self.hit=0
        self.period=PERIOD;self.command_delta=(-512,0);self.command_climb=0
        self.forward=512/PERIOD;self.side=0.;self.climb=0.
        # The ROM counters are authoritative; the transport adapter consumes
        # their targets continuously instead of teleporting at the logic tick.
        self.world_yaw=0.;self.target_yaw=0.;self.command_yaw=0.;self.command_end=0.;self.world_bank=0.
        self.turn_rate=0.;self.bank_rate=0.
    def impact(self):
        if not self.hit:self.hit=32 if self.bank<=0 else -32
    def advance(self,dt,x,y,period=None):
        """x/y are signed high bytes of the filtered 8.8 yoke positions.
        Translate and rotate continuously over each native command interval."""
        x=max(-112,min(112,int(x)));y=max(-104,min(120,int(y)))
        remaining=max(0.,dt);total_x=total_y=total_turn=0.
        while remaining>1e-12:
            # Start the native command at the beginning of its interval,
            # rather than applying a whole rotation at the end of a host frame.
            if self.clock<1e-12:
                self.period=PERIOD if period is None else period
                if self.hit:self.hit-=1 if self.hit>0 else -1
                self.bank=bank_update(self.bank,x,self.hit)
                self.residue,s,c=turn_update(self.residue,x)
                if s:
                    old=self.yaw;self.matrix=rotate_matrix(self.matrix,s,c)
                    self.yaw=math.atan2(self.matrix[1],-self.matrix[0])
                    self.target_yaw+=math.atan2(math.sin(self.yaw-old),math.cos(self.yaw-old))
                # The old adapter ramped each discrete ROM rotation separately,
                # giving a ~14–34 deg/s pulse train at constant full input.
                # Include the unspent signed residue, so the ramp follows
                # the requested angular displacement, not the quantization.
                # At neutral, settle back to the actual integer ROM heading.
                self.command_end=self.target_yaw-self.residue*TURN_UNIT if mag(x) else self.target_yaw
                self.turn_rate=(self.command_end-self.command_yaw)/self.period
                self.bank_rate=(self.bank-self.world_bank)/self.period
                self.command_delta=horizontal_delta(self.matrix,x)
                self.command_climb=vertical_delta(*self.command_delta,y)
            h=min(remaining,self.period-self.clock)
            dx,dy=self.command_delta
            c,s=math.cos(self.yaw),math.sin(self.yaw)
            self.forward=(-dx*c-dy*s)/self.period
            self.side=(dx*s-dy*c)/self.period
            self.climb=self.command_climb/self.period
            # Integrate body-frame velocity along the short turn arc.
            # Smooth the velocity discontinuities of the quantized small/large
            # ROM turn commands. Analytic first-order tracking of the ramp
            # conserves the total angle after settling (no per-frame damping).
            da=self.turn_rate*h+(self.command_yaw-self.world_yaw-self.turn_rate*TURN_SMOOTH)*(-math.expm1(-h/TURN_SMOOTH))
            self.command_yaw+=self.turn_rate*h
            mid=total_turn+da/2
            scale=h*(math.sin(da/2)/(da/2) if abs(da)>1e-10 else 1.)
            c,s=math.cos(mid),math.sin(mid)
            total_x+=(self.forward*c-self.side*s)*scale
            total_y+=(self.forward*s+self.side*c)*scale
            total_turn+=da;self.world_yaw+=da;self.world_bank+=self.bank_rate*h
            self.height=max(FLOOR,min(CEILING,self.height+self.climb*h))
            remaining-=h;self.clock+=h
            if self.clock>=self.period-1e-12:
                self.clock=0.;self.command_yaw=self.command_end;self.world_bank=float(self.bank)
        return MotionStep(total_x,total_y,total_turn)
    def camera(self,cam):
        from game.flight_camera import host_bank_frame
        cam.fr=host_bank_frame(self.world_bank)
        # Keep the approved ground/model origin; altitude is relative to
        # the original minimum $0200 rather than shifting the model meshes.
        cam.pos=(0.,0.,self.height-FLOOR)
