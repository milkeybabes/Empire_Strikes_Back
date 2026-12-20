"""Slapstic bank 0 $8828–$88B7, $88F1, $8B82: AT-AT travel and head.
Clock, camera and deployment adapters are separate from these byte kernels.
"""
from dataclasses import dataclass
from game.hoth_original import s16, rotate_xy_q14, transform60, at_walk_tick
from game.bolo import sin_word
from game.st_motion import s8
from game.st_view import IDENTITY

PITCH_RATES=(1,1,1,2,2,2,3,3,3,3,2,2,2,1,1,1)
YAW_RATES=(3,3,3,2,2,2,1,1,1,1,2,2,2,3,3,3)
YAW_SEEDS=(0xc0,0xdf,0xd8)
PITCH_SEEDS=(0x40,0,0x60)
HEAD_OFFSET=(0x6d6,0,0x2a3)
DISTANCE=0x33

@dataclass(frozen=True)
class Head:
    yaw:int
    yaw_rate:int
    pitch:int
    pitch_rate:int


def steer(state,flags,pitch_sign,yaw_sign,random_a,random_b):
    y,yr,p,pr=(v&255 for v in (state.yaw,state.yaw_rate,state.pitch,state.pitch_rate))
    # $8837: on facing but not aimed, negate the signed rate when
    # pitch sign differs / yaw sign agrees, respectively.
    if flags&4 and not flags&2:
        if (pr^pitch_sign)&128:pr=(-pr)&255
        if not (yr^yaw_sign)&128:yr=(-yr)&255
    # $8855: positive pitch input is replaced with $C0; only negative
    # result may be stored. The random sign can reverse the next rate.
    n=((p if p&128 else 0xc0)+pr)&255
    if n&128:p=n
    elif random_a&128:pr^=128
    mag=PITCH_RATES[(p&127)>>3]
    pr=(-mag if pr&128 else mag)&255
    # $8888: preserve yaw on signed overflow; choose rate by high nibble.
    n=s8(y)+s8(yr)
    if -128<=n<=127:y=n&255
    elif random_b&128:yr^=128
    mag=YAW_RATES[y>>4]
    yr=(-mag if yr&128 else mag)&255
    return Head(y,yr,p,pr)


def head_basis(state):
    # $8B82: signed yaw >>2 -> $1C, signed pitch >>2 -> $0E.
    a=s8(state.yaw)>>2;b=s8(state.pitch)>>2
    rows=rotate_xy_q14(IDENTITY,sin_word(a),sin_word(a+64))
    s,c=sin_word(b),sin_word(b+64)
    return tuple((s16((x*c+z*s+8192)>>14),y,s16((-x*s+z*c+8192)>>14)) for x,y,z in rows)


def muzzle_point(side):
    # $8AB2: bit 7 clear -> +$1C2; set -> -$1C2.
    return (1500,-450 if side else 450,-675)

def head_vertices(points,state):
    rows=head_basis(state)
    return [transform60(p,rows,HEAD_OFFSET) for p in points]


def position(x,y):
    return at_walk_tick(x),s16(y)


def initial_head(slot):
    return Head(YAW_SEEDS[slot],0,PITCH_SEEDS[slot],0)


@dataclass(frozen=True)
class View:
    flags:int=0
    pitch_sign:int=0
    yaw_sign:int=0
    aim:tuple|None=None
    launch_delta:tuple|None=None


def evaluate(point,player,camera,state,previous=View(),side=0,difficulty=2):
    """Bank 0 $898C/$8A20/$8AA5: head-view gates, sign inputs to $8828.
    World/player mapping and draw-to-update synchronization are caller adapters.
    """
    from game.hoth_original import compose40,transform50
    from game.st_view import camera67,cone
    anchor=camera67(point,player,camera)
    flags=previous.flags&128 if previous.flags&16 else 0
    if cone(anchor,16,0x4000):flags|=0x50
    head=transform50(HEAD_OFFSET,compose40(IDENTITY,camera),anchor)
    if not cone(head,16,0x4000):return View(flags,previous.pitch_sign,previous.yaw_sign)
    flags|=16
    basis=head_basis(state);matrix=compose40(basis,camera)
    if matrix[0][0]>=0:return View(flags,previous.pitch_sign,previous.yaw_sign)
    muzzle=transform50(muzzle_point(side),matrix,head)
    world=transform60(tuple(s16(2*v) for v in muzzle),camera,player)
    delta=tuple(s16(v-t) for v,t in zip(world,player))
    aim=camera67(player,world,basis)
    d,x,z=aim
    if d<=0:return View(flags,previous.pitch_sign,previous.yaw_sign,aim,delta)
    flags|=4
    if difficulty>=9 or (abs(x)<d and abs(z)<d):flags|=2
    return View(flags,(z>>8)&255,(x>>8)&255,aim,delta)
