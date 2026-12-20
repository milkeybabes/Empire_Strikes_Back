"""Native ESB title model: fixed integer geometry and a small state machine."""
import json
from pathlib import Path
from game import vg
DATA=json.loads((Path(__file__).resolve().parent.parent/'assets'/'esb_logo.json').read_text())
PERIODS=DATA['timing']['periods'];CUTS=DATA['timing']['cuts']

def step_time(n):
    return sum(max(0,min(n,b)-a)*p for a,b,p in zip(CUTS,CUTS[1:],PERIODS)) + max(0,n-CUTS[-1])*PERIODS[-1]
DURATION=step_time(103)

def state(step):
    if not 0<=step<=102:return None
    shrink=max(0,step-30)
    return 32+3*shrink, 5*(step+1) if step<=30 else 155-2*shrink

def draw(dl,step):
    st=state(step)
    if st is None:return
    q,intensity=st;sc=(255-q)/1024;oy=DATA['origin_y'];b=(7*intensity//8)/255
    for x,y,u,v,c in DATA['strokes']:
        dl.line(x*sc*1024/250,(y*sc+oy)*1152/280,u*sc*1024/250,(v*sc+oy)*1152/280,c,b)

def step_at(t):
    if t<0 or t>=DURATION:return -1
    for n in range(102,-1,-1):
        if t>=step_time(n):return n
    return -1
