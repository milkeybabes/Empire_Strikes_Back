"""Original AT-ST local leg vertices (not the host camera or locomotion).
Slapstic 0 $93B4: hardware-divider, two separately truncated Q14 products.
Slapstic 1 $8B5A–$8D43: per-slot paired phases and cumulative vertex deltas.
"""
import json
from pathlib import Path
from game.hoth_original import divide,mac,s16
DATA=json.loads((Path(__file__).resolve().parent.parent/'assets'/'st_articulation.json').read_text())
PERIOD=12


def interpolate(selector,phase):
    frames=DATA['keyframes'][str(selector)]
    t=(phase&255)%sum(f[2] for f in frames)
    for a,b,duration in frames:
        if t<duration:
            q=divide(t,duration)
            return tuple(s16(mac(((x,0x4000-q),))+mac(((y,q),))) for x,y in zip(a,b))
        t-=duration
    raise AssertionError('invalid keyframe sequence')


def leg_vertices(slot,leg,phase):
    """18 vertices in the original writer order, in original model units."""
    selector,x,y=DATA['slots'][slot][leg]
    points=[]
    for j,(z,deltas) in enumerate(zip((-50,-50,-724,-1024),DATA['deltas'])):
        p=tuple(s16(a+b) for a,b in zip((x,y,z),interpolate(selector+j,phase)))
        for delta in deltas:
            p=tuple(s16(a+b) for a,b in zip(p,delta));points.append(p)
    for delta in ((128,37,-50),(0,-37,0)):
        p=tuple(s16(a+b) for a,b in zip(p,delta));points.append(p)
    return points
