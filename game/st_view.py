"""Bank 1 $891F–$8B59: AT-ST view and independent head yaw.
Raw arithmetic uses the ROM coordinate conventions. Host adapter in walkers.py
is provisional; the original variable drawing/update cadence is not reproduced.
"""
from dataclasses import dataclass
from game import hoth_original as h
from game.bolo import sin_word
from game.st_motion import s8

IDENTITY=((16384,0,0),(0,16384,0),(0,0,16384))

def rotate(rows,angle):
    return h.rotate_xy_q14(rows,sin_word(angle),sin_word(angle+64))

def body_basis(angle):return rotate(IDENTITY,angle)

def head_basis(angle,phase):return rotate(body_basis(angle),s8(phase)>>1)

def camera67(point,translation,rows):
    # PROM $67: two MAC stages with retained accumulator, then transpose
    # multiply. $5020=$4000,
    # $5026=$E000. The second product halves world offsets.
    relative=tuple(h.mac(((h.s16(v-t),8192),)) for v,t in zip(point,translation))
    return h.transform50(relative,rows)

def cone(p,lo,hi):
    d,x,y=p
    return lo<d<hi and abs(x)<d and abs(y)<d

@dataclass(frozen=True)
class View:
    flags:int
    head_sign:int
    anchor:tuple
    head:tuple|None=None
    aim:tuple|None=None
    launch_delta:tuple|None=None


def evaluate(point,player,camera,angle,phase,previous_flags=0,previous_sign=0):
    # $8907 drawing loop resets flags, except the proximity palette latch while visible.
    flags=previous_flags&0x80 if previous_flags&0x10 else 0
    anchor=camera67(point,player,camera)
    if not cone(anchor,16,0x4000):return View(flags,previous_sign,anchor)
    flags|=0x10
    if anchor[0]<0x380 and player[2]<0xa76:flags|=0x80
    if not cone(anchor,0x100,0x3c00):return View(flags,previous_sign,anchor)
    basis=head_basis(angle,phase);matrix=h.compose40(basis,camera)
    if matrix[0][0]>=0:return View(flags,previous_sign,anchor)
    # $8A83 uses midpoint of model 17's forward underside (220,0,-105).
    head=h.transform50((220,0,-105),matrix,anchor)
    world=h.transform60(tuple(h.s16(2*v) for v in head),camera,player)
    delta=tuple(h.s16(v-t) for v,t in zip(world,player))
    aim=camera67(player,world,basis)
    sign=(aim[1]>>8)&255
    d,x,y=aim
    if d>0:
        flags|=4
        if abs(x)<d and abs(y)<d:
            q=h.divide(512,d)
            if h.mac(((abs(x),q),))<256 and h.mac(((abs(y),q),))<512:flags|=2
    return View(flags,sign,anchor,head,aim,delta)
