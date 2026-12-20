"""Shared mutable probe appendage vertices, bank 2 $8E86-$8F99.
One call per active probe update. Original 8-byte vertex records contain
XYZ, a signed timer byte and a mode byte. All eight four-point models share
the same region; the first point of each is an immovable anchor.
"""
from game.fragment_motion import s16
from game.st_motion import s8

# $8F1F dispatch table, mode byte & $0E, in original axis-operation order.
DIRECTIONS=(((0,1),),((1,1),),((0,1),(1,1)),((1,1),(0,-1)),
            ((0,-1),),((1,-1),),((0,-1),(1,-1)),((1,-1),(0,1)))


def initialize(models):
    return tuple(tuple((*p,0,0) for p in m) for m in models)


def step(models,read):
    """read() returns current A,B and optional previous rolling pair.
    Return fresh immutable records; never alter the extracted model data.
    """
    out=[]
    for model in models:
        v=[list(p) for p in model]
        def reload(i,tmask,mmask):
            v[i][3]=(v[i][3]-1)&255
            if s8(v[i][3])<=0:
                a,b,*_=read();v[i][3]=a&tmask;v[i][4]=b&mmask
        reload(0,0x70,0x81)
        mode=s8(v[0][4]);first=1 if mode==0 else 2 if mode>0 else 3
        reload(first,0x3f,0x0e)
        # The dispatch pointer is saved once; toggling a point's own
        # mode at a limit must not alter the rest of this call's direction.
        axes=DIRECTIONS[(v[first][4]&14)>>1]
        for j in range(first,4):
            for axis,sign in axes:
                d=s16(v[j][axis]-v[j-1][axis]+sign)
                if d>32 and sign>0:d=32;v[j][4]^=8
                elif d< -32 and sign<0:d=-32;v[j][4]^=8
                v[j][axis]=s16(v[j-1][axis]+d)
        out.append(tuple(tuple(p) for p in v))
    return tuple(out)


def points(models):return tuple(tuple(p[:3] for p in m) for m in models)
