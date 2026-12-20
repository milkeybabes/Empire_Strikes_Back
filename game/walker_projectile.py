"""Walker cannon bank 1 $8F8B/$8FF7, $90E4 and $91C5.
Table, cooldown, shared slots, contraction and aim-bit gate are ROM-derived.
Host world/camera mapping, command cadence and impact remain adapters.
"""
import json
from pathlib import Path
from game import vg, probe_projectile as pp
from game.fireball import segments
from game.laser import SX,SY

# $90E4: cooldown, unsigned random threshold, highest slot.
TABLE=((15,128,0),(15,128,0),(15,128,1),(15,64,2),
       (7,128,3),(7,32,4),(7,32,4),(7,32,5),(7,32,5),
       (3,128,5),(3,128,5),(3,96,5),(3,96,5),(3,64,5),
       (3,64,5),(3,48,5),(3,48,5))
TYPES={'at':2,'st':3}
INITIAL_COOLDOWN=8
PERIOD=pp.PERIOD
BURST=json.loads((Path(__file__).resolve().parents[1]/'assets'/'walker_projectile_burst.json').read_text())


def allocate(difficulty, occupied, read, *, alternate=False, cooldown=0):
    """$8FA5/$9011, common $90D2 scan. Alternate $4CB9 path bypasses
    cooldown assignment and threshold read; not selected by normal Hoth.
    A denied ordinary shot still reloads the cooldown.
    """
    if alternate:highest=5
    else:
        cooldown,threshold,highest=TABLE[min(int(difficulty)&255,16)]
        if (read()&255)<=threshold:return cooldown,None
    return cooldown,next((i for i in range(highest,-1,-1) if i not in occupied),None)


def initial_difficulty(wave_index, base=2):
    """Fixed ROM $6E01–$6E11: byte arithmetic and high-index wrap."""
    from game.waves import fold
    return fold(2*int(wave_index)+int(base))


def decrement(cooldown):
    # Bank 0 $87FA / bank 1 $872D, before active record processing.
    return max(0,cooldown-1)


def eligible(cam,walker,pos=None):
    # Original draw-pass bit 02 ($8B47 ST / $8B65 AT). Normal active native
    # records represent bit 20 set. Native world/view cadence is still partial.
    view=walker.st_view if walker.kind=='st' else walker.at_view
    return view is not None and bool(view.flags&2)


class WalkerProjectile(pp.ProbeProjectile):
    """Type 2/3, activity $41; same $91C5 movement as type 4.
    Keeps the slot during interception/impact (15 updates). Uses walker AVG
    roots, not the multicolour probe drawing. Original projectile envelope; host projection/impact still partial.
    """
    def __init__(self,pos,slot,kind,jitter=(0,0),vertical_scale=None):
        super().__init__(pos,slot,jitter);self.kind=kind;self.object_type=TYPES[kind]
        self.vertical_scale=vertical_scale
    def expire(self):
        # $91A6: a normal timer reaching zero becomes an eight-tick burst.
        self.state="burst";self.burst_ticks=8
    def view(self,cam):return cam.with_projection(self.vertical_scale) if self.vertical_scale is not None else cam
    def screen(self,cam):return self.view(cam).world_to_screen(self.pos)
    def hit(self,cam,x,y):
        return pp.projectile_hit(self,self.view(cam),x,y)
    def draw(self,dl,cam,field):
        if not self.alive:return
        p=self.burst_screen if self.state=='impact' else self.screen(cam)
        if p is None:return
        sc=self.scale(cam);color=4;inten=255;k=(-field)%4
        if self.state=='flight':
            lines=segments(k,sc,(p[0]/SX,p[1]/SY))
        else:
            if self.state=='impact':
                inten=self.burst_ticks*16;sc=pp.avg_scale(0x7000|inten);color=7
            else:
                w=pp.scale_word(cam.to_cam(self.pos)[0]);n=((w>>8)&7)+1
                w=(0x7000|(n<<8)|(w&255)) if 3<=n<6 else (0x7000|(max(3,min(6,n))<<8))
                sc=pp.avg_scale(w);color=5;inten=((self.burst_ticks*8)&255)^7
            # Keep the AVG origin immutable across the lazy stroke iterator.
            # The consuming loop assigns x/y; using those names here caused
            # every stroke to shift the next, accumulating screen-wide drift.
            cx,cy=p[0]/SX,p[1]/SY
            lines=((cx+a*sc,cy+b*sc,cx+c*sc,cy+d*sc,color,z*inten//8) for a,b,c,d,z in BURST['shapes'][field%4][k])
        for x,y,u,v,col,z in lines:
            line=vg.clip_line(x*SX,y*SY,u*SX,v*SY,*cam.bounds)
            if line:dl.line(*line,col,z/255)
