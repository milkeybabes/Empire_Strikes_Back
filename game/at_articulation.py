"""Original bank-0 AT-AT local leg vertex writer ($8C5C-$8EA1).
The caller supplies the pose counter and raw height. No fitted IK or gait.
Projection visibility and the draw-side counter reset are separate concerns.
"""
import json
from pathlib import Path
from game.hoth_original import divide,mac,s16
from game.bolo import leg_offsets
DATA=json.loads((Path(__file__).resolve().parent.parent/'assets'/'at_articulation.json').read_text())
PERIOD=80

def interpolate(selector,phase):
    # $93B4: two separately truncated PROM $86 products. The table loops
    # are 80 updates; the live caller uses a normalized phase until the
    # original visibility-dependent scratch counter reset is integrated.
    t=(phase&255)%PERIOD
    for a,b,duration in DATA['keyframes'][str(selector)]:
        if t<duration:
            q=divide(t,duration)
            return tuple(s16(mac(((x,0x4000-q),))+mac(((y,q),))) for x,y in zip(a,b))
        t-=duration
    raise AssertionError('invalid keyframe sequence')

def joint_centers(slot,leg,phase,height=0x2000):
    selector,x,y=DATA['slots'][slot][leg]
    knee,ankle,foot=leg_offsets(height)
    offsets=[interpolate(selector+j,phase) for j in range(3)]
    return tuple(tuple(s16(a+b) for a,b in zip((x,y,z),d)) for z,d in zip((0x117 if leg<2 else 0,knee,ankle,foot),(*offsets,offsets[2])))

def knee_point(slot,leg,phase,height=0x2000):
    # $904E is called before the three vertex offsets, not at the centroid
    # of the rendered triangle.
    return joint_centers(slot,leg,phase,height)[1]

def leg_vertices(slot,leg,phase,height=0x2000):
    hip,knee,ankle,foot=joint_centers(slot,leg,phase,height)
    # $8DFD front hip, $8E3D standard triangular section, $8E6B foot.
    # Each delta is cumulative within its own joint. The foot starts from
    # the last ankle vertex's XY; $8DBA replaces only its Z word.
    standard=((-256,0,0),(512,128,0),(0,-256,0))
    front=((-256,0,-96),(512,128,192),(0,-256,0))
    points=[]
    for p,deltas in ((hip,front if leg<2 else standard),(knee,standard),(ankle,standard)):
        for delta in deltas:
            p=tuple(s16(a+b) for a,b in zip(p,delta));points.append(p)
    p=(*points[-1][:2],foot[2])
    for delta in ((-768,128,0),(1024,256,0),(0,-512,0)):
        p=tuple(s16(a+b) for a,b in zip(p,delta));points.append(p)
    return points
