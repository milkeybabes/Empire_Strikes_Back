"""Native crawl, inferred from original AVG submissions. No frame replay."""
import json,bisect
from pathlib import Path
from game import vg
DATA=json.loads((Path(__file__).resolve().parent.parent/'assets'/'esb_assets.json').read_text())
FONT=vg.Font(DATA['font'])
OFFSETS=(0,15,31,47,63,79,95)
# Update duration in nominal hardware time quanta. The pause is 2064 quanta.
QUANTUM=0.0040634
# Boundaries derived from changes in observed AVG submission load.
TIMING=((0,18),(15,20),(31,22),(38,11),(39,12),(61,13),(62,12),(63,14),(79,16),(158,2064),(159,16),(198,14),(216,12),(221,14),(222,12),(226,13),(227,12),(228,13),(229,12))
LOGO_OFFSET=26.942705-22.26157

def states():
    q=[None]*7
    for n in range(159):
        yield tuple(n-d if n>=d else None for d in OFFSETS)
    q=list(158-d for d in OFFSETS)
    while any(x is not None for x in q):
        for j,x in enumerate(q):
            if x is not None:
                x+=4 if all(v is None for v in q[:j]) else 1
                q[j]=x if x<240 else None
        yield tuple(q)
STATES=tuple(states())
TIMES=[0.]
for n in range(len(STATES)-1):
    k=next(k for a,k in reversed(TIMING) if a<=n)
    TIMES.append(TIMES[-1]+k*QUANTUM)
DURATION=TIMES[-1]

def tick_at(t):
    return bisect.bisect_right(TIMES,t)-1 if 0<=t<DURATION else -1

def segments(n):
    if not 0<=n<len(STATES):return
    for j,q in enumerate(STATES[n]):
        if q is None:continue
        stat=(15-q)&255
        if not stat:continue
        s=(255-q)/512
        d=DATA['crawl'][j];x0=d['prefix_signed']*4*s;y0=-177.3046875+q*1.09375
        for k,ch in enumerate(d['text']):
            for x,y,u,v in DATA['font'][ch]['strokes']:
                yield (x0+(x+24*k)*s,y0+y*s,x0+(u+24*k)*s,y0+v*s,2,7*stat//8)

def draw(dl,t):
    for x,y,u,v,c,z in segments(tick_at(t)):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)
