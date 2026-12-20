"""ESB bank 3 $98ED–$9D28: three independent five-ring signal records.
The ring history, rising acceleration, velocity modes, cooldown table and
reception cone are original arithmetic. Host clock, view gates, RNG call
ordering, collision and projection remain adapters.
"""
import math
from game import vg
from game.fragment_motion import s16
from game.probot import MODELS, OPS
from game.laser import FIELD
from game.hud import Q

# Decoded intensities of five successive rings, front to rear.
RING_BRIGHTNESS=(159,100,70,50,20)
EDGE_WEIGHTS=(5,3,1,1,3,5)
RING_SCALE=tuple((255-32*i)/255 for i in range(5)) # $9C6A, SCAL $7200..$7280
PERIOD=.112 # median observed signal update interval (.111773 s); variable workload not emulated
LAUNCH_PERIOD=.07314 # existing host probe-state cadence
SLOTS=3
COOLDOWN=(63,47,31,24,20,16,12,8,2)


def launch_cooldown(difficulty,byte):
    # bank 2 $91A8–$91C2, table $91C3.
    n=COOLDOWN[min(8,max(0,int(difficulty)))]
    return n+4+((n*(byte&255))>>8)


def launch_mode(byte):
    # bank 3 $9906: square previous PRNG byte, then MUL by 3.
    return 1+((3*((byte&255)**2>>8))>>8)


def eligible(cam,probe,phase_count,wave):
    # $9175: strict original projected bounds and the quantized
    # visibility flag $80. Keep the native camera adapter explicit.
    from game import probe_view
    words=probe_view.relative_view(cam,(probe.depth,probe.lateral,probe.height))
    return probe_view.transmission(words,phase_count,wave-1)


def shift_history(positions):
    # $99E3–$99F9: copy each XYZ triple backwards, preserving the head.
    return (positions[0],*positions[:4])


def advance_head(head,velocity):
    # $9A26: signed 16-bit X/Y/Z additions.
    return tuple(s16(p+v) for p,v in zip(head,velocity))


def accelerate(vz):
    # $99D5/$9A57/$9AA9: do not store a value >= $0400.
    return vz+16 if vz+16<1024 else vz


def clamp_drift(pos,v):
    # $9AE0: stop horizontal drift at the outer or inner signed boundary.
    if (pos>=0x4000 and v>=0) or (0<=pos<0x800 and v<0):return 0
    if (pos<=-0x4000 and v<0) or (-0x800<pos<0 and v>=0):return 0
    return v


def drift(mode,head,velocity,random_words):
    vx,vy,vz=velocity
    if mode==1:return vx,vy
    scale=max(16,vz)>>(3 if mode==2 else 1)
    a,b=(s16((scale*s16(v))>>14) for v in random_words)
    if mode==2:a,b=s16(vx+a),s16(vy+b)
    return clamp_drift(head[0],a),clamp_drift(head[1],b)

# Indicator $293E..$2980, local x relative to first slot centre (-150).
# Last column is the original three-bit AVG intensity multiplier.
INDICATOR=((-20,298,-10,305,6),(-10,305,10,305,6),(10,305,20,298,6),
 (20,298,20,178,6),(20,178,10,171,6),(10,171,-10,171,6),
 (-10,171,-20,178,6),(-20,178,-20,298,6),(-20,283,-25,268,5),
 (-25,268,-25,208,5),(-25,208,-20,193,5),(-10,171,-10,305,7),
 (10,305,10,171,7),(20,193,25,208,5),(25,208,25,268,5),(25,268,20,283,5))

def indicator_segments(slot,color,raw_intensity):
    if not 0<=slot<4:raise ValueError('transmission slot')
    x=-150+100*slot
    for a,b,c,d,z in INDICATOR:
        yield (a+x)*Q,b*Q,(c+x)*Q,d*Q,color,z*raw_intensity//8

class Meter:
    def __init__(self):self.received=[]
    def receive(self,t):
        if len(self.received)<4:self.received.append(t)
    @property
    def full(self):return len(self.received)==4
    def state(self,t):
        # Capture shows a stepped intensity ramp, with colour cycling before
        # a slot settles to blue. Nominal field clock; original update code pending.
        full=self.full and t-self.received[-1]>=1.65
        color=1+int(t/FIELD)%7
        for i,start in enumerate(self.received):
            age=max(0,t-start); level=min(128,8*(1+int(age/.085)))
            yield i,(color if full or level<128 else 1),level
    def segments(self,t):
        for i,col,raw in self.state(t):yield from indicator_segments(i,col,raw)
    def frame_color(self,t):return 1+int(t/FIELD)%7 if self.full and t-self.received[-1]>=1.65 else 1

class Transmission:
    """Relative-world XYZ history, independent of the launching probe.

    Bank 3 $9924 stores X/Y relative to the player and $9B9A adds the
    current player origin back for projection. Do not subtract forward
    flight again: that made signals race past the camera before rising.
    """
    def __init__(self,probe,slot=0,mode=1,yaw=0.):
        self.slot=slot;self.mode=mode;self.age=0.;self.alive=True
        self.state='flight';self.ticks=255;self.clock=0.;self.yaw=yaw
        c,s=math.cos(yaw),math.sin(yaw)
        x=s16(round(-probe.depth*c+probe.lateral*s))
        y=s16(round(-probe.depth*s-probe.lateral*c))
        self.launch_height=probe.height
        self.positions=((x,y,s16(round(probe.height+512))),)*5
        self.velocity=(0,0,16);self.random_a=0
    def native(self,p):
        x,y,z=p;c,s=math.cos(self.yaw),math.sin(self.yaw)
        return (-x*c-y*s,x*s-y*c,z-512.)
    @property
    def pos(self):return self.native(self.positions[0])
    @property
    def depth(self):return self.pos[0]
    @property
    def lateral(self):return self.pos[1]
    @property
    def height(self):return self.pos[2]
    def update(self,dt,x,step=None,read=None):
        if not self.alive:return
        self.age+=dt;self.clock+=dt
        if step is not None:self.yaw+=step.turn
        while self.clock+1e-10>=PERIOD and self.alive:
            self.clock-=PERIOD;self.ticks-=1
            if not self.ticks:self.alive=False;break
            self.positions=shift_history(self.positions)
            if self.state!='flight':continue
            head=advance_head(self.positions[0],self.velocity)
            self.positions=(head,*self.positions[1:])
            vx,vy,vz=self.velocity;vz=accelerate(vz)
            if self.mode!=1 and read is not None:
                b=read()&255;a=read()&255
                vx,vy=drift(self.mode,head,(vx,vy,vz),((a<<8)|b,(b<<8)|self.random_a))
                self.random_a=a
            self.velocity=(vx,vy,vz)
    def rings(self,cam):
        for i,(bright,p) in enumerate(zip(RING_BRIGHTNESS,self.positions)):
            x,y,z=self.native(p);cp=cam.to_cam((x,y,z))
            # $9BBD rejects nonpositive depth and coordinates outside cone.
            if cp[0]<=1 or abs(cp[1])>=cp[0] or abs(cp[2])>=cp[0]:continue
            scale=RING_SCALE[i]
            pts=[cam.to_cam((x+a*scale,y+b*scale,z+c*scale)) for a,b,c in MODELS[8]]
            center=cam.proj(cp)
            if center is not None:yield i,bright,pts,center
    def escaped(self,cam):
        if self.state!='flight':return False
        # $99E3: only after the tail has cleared the vertical cone. The
        # view bit is approximated by the native camera's ring visibility.
        if self.positions[0][2]<0:return True # unsigned raw height crossed $8000
        x,y,z=self.positions[-1]
        return z>cam.pos[2]+512+max(abs(x),abs(y)) and not any(self.rings(cam))
    def intercept(self):
        # $9CF1–$9D28: stop head, retain slot, fifteen-update purple fade.
        self.state='burst';self.ticks=15;self.clock=0.
    def draw(self,dl,cam,field):
        for i,bright,pts,center in self.rings(cam):
            if self.state=='burst':
                raw=max(0,(self.ticks*16|15)-16*(i+1));color=vg.PURPLE
                for (a,b,_),weight in zip(OPS['ring'],EDGE_WEIGHTS):
                    cam.line_cam(dl,pts[a],pts[b],color,(raw*weight//8)/255)
            else:
                color=1+field%7 if i==0 else vg.WHITE if i==1 else vg.YELLOW
                for (a,b,_),weight in zip(OPS['ring'],EDGE_WEIGHTS):
                    cam.line_cam(dl,pts[a],pts[b],color,(bright*weight//5)/255)
    def hit(self,cam,x,y):
        from game import targeting as t
        if not self.alive or self.state!='flight' or not (-512<=x<=512 and -576<=y<=415):return False
        for i,bright,pts,center in self.rings(cam):
            if i!=0:continue
            depth=t.projected_depth(cam,self.native(self.positions[0]))
            return depth is not None and t.signal_accept(t.raw_screen(center),t.raw_screen((x,y)),depth,self.velocity[2])
        return False
