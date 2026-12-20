"""AT-ST bank 1 $8747–$87C2 steering and $8897–$88C4 mode-6 travel.
The live caller supplies a host clock, camera mapping and record flags.
Other position dispatch modes remain pending. Stage 02AT supplies
head-derived flags through the provisional native camera adapter.
"""
from dataclasses import dataclass
from game.hoth_original import mac,s16
from game.bolo import sin_word

# $87C3, $87D3, $87E3 (flag 02, flag 04, neither respectively).
RATES=((5,4,4,3,3,2,2,1,1,2,2,3,3,4,5,5),
       (9,8,8,7,7,6,6,5,5,6,6,7,7,8,9,9),
       (16,14,14,12,12,10,10,8,8,10,10,12,12,14,16,16))
PHASE_SEEDS=(0x40,0,0x60) # $8633: initial U+12 bytes
DISTANCE=0xb4

def s8(v):return (v+128)%256-128

@dataclass(frozen=True)
class Steering:
    angle:int
    phase:int
    rate:int


def steer(state, flags, head_sign, random_b):
    """Original byte arithmetic; head_sign is U+$10, RNG is $4853.
    Preserve phase on signed overflow and toggle the rate sign bit only
    on the original random branch. The table lookup overwrites its magnitude.
    """
    a,p,r=state.angle&255,state.phase&255,state.rate&255
    if flags&0x10 and not flags&2 and not (r^head_sign)&128:r=(-r)&255
    if abs(s8(p))>0x40 and not (p^r)&128:
        delta=4 if p<128 else -4
        if flags&4:delta>>=2
        a=(a+delta)&255
    n=s8(p)+s8(r)
    if -128<=n<=127:p=n&255
    elif random_b&128:r^=128
    magnitude=RATES[0 if flags&2 else 1 if flags&4 else 2][p>>4]
    return Steering(a,p,(-magnitude if r&128 else magnitude)&255)


def displacement(angle):
    """$8897: PROM $86 multiplies 180 by cosine/sine, then ADD X/SUB Y."""
    return mac(((DISTANCE,sin_word(angle+64)),)), -mac(((DISTANCE,sin_word(angle)),))


def position6(x,y,angle,*,absolute=True,player=(0,0)):
    """$88DE makes record absolute before the mode-6 position update."""
    if not absolute:x,y=s16(x+player[0]),s16(y+player[1])
    dx,dy=displacement(angle)
    return s16(x+dx),s16(y+dy)
