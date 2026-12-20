"""ROM-derived ESB breakup models and native flight-frame adapter.
The allocation, launch, gravity, bounce and drag are original 6809 arithmetic
(game.fragment_motion). Host timing, the world-axis/height mapping and the
3D projection are adapters; original mathbox clipping remains outstanding.
"""
import json, math
from pathlib import Path
from game import walkers, probot, fragment_motion as motion, hardware_rng as hw

MODELS=json.loads((Path(__file__).resolve().parent.parent/'assets'/'fragment_assets.json').read_text())['models']
PERIOD=.14  # nominal host command clock, original varies with workload
LIFE=motion.LIFETIME*PERIOD

def model(typ):
    i=motion.MODEL[typ]
    if i==6:return probot.MODELS[6],probot.OPS['upper']
    m=MODELS[str(i)];return m['points'],m['operations']

def create(obj,height,axis,rng=None,clock=0):
    """Create immutable trajectories in ROM world axes, relative to player.
    Original CPU addresses use a wrapped 16-bit position; the native scene
    uses a continuous flight-relative frame. Initial RNG phase is nominal.
    """
    if rng is None:
        rng=hw.HardwareRNG();rng.write_reset(128,0)
    clock=max(clock,rng.clock)
    def read():
        nonlocal clock
        clock+=80 # host-side spacing, not verified CPU bus phase
        return rng.read(clock)
    x,y,_=walkers.turn((obj.depth,obj.lateral,0),-axis)
    base=(motion.s16(round(x)),motion.s16(round(y)),max(0,min(32767,round(height+320))))
    records=tuple(motion.trajectory(r) for r in motion.launch(getattr(obj,'kind','probe'),(0,0,0),base,read))
    return base,records,clock

def draw(dl,cam,records,base,origin,axis,age,kind,flash):
    if age<0 or age>=LIFE:return
    if kind=='at':cam=cam.with_projection(walkers.AT_VERTICAL_SCALE,walkers.AT_VIEW_BOUNDS)
    t=age/PERIOD;i=min(motion.LIFETIME-1,int(t));f=t-i
    for _,path in records:
        r,n=path[i],path[i+1]
        # Render-only interpolation of signed wrapped X/Y displacements.
        x=motion.s16(r.x-base[0])+motion.s16(n.x-r.x)*f
        y=motion.s16(r.y-base[1])+motion.s16(n.y-r.y)*f
        z=r.z-base[2]+(n.z-r.z)*f
        points,ops=model(r.kind)
        c,intensity=r.stat(flash)
        pp=[]
        for px,py,pz in points:
            a,b,h=walkers.turn((px+x,py+y,pz+z),axis)
            pp.append(cam.to_cam((origin[0]+a,origin[1]+b,origin[2]+h)))
        for a,b,mode in ops:
            if mode!='move':cam.line_cam(dl,pp[a],pp[b],c,7*intensity/8/255)
