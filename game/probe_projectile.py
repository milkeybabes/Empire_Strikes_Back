"""Native probe cannon: Slapstic 1 $9063–$9183, $91C5–$9230,
$93D8/$9502; probe eligibility Slapstic 2 $915F–$9174.
Exact allocation/cooldown table, gate arithmetic, zero-spread contraction,
AVG artwork, interception envelope and original shield-impact gate. Host
camera, timing, visibility and collision dispatch ordering remain partial.
"""
import json
from pathlib import Path
from game.fragment_motion import s16
from game.fireball import Fireball
from game.laser import Q,SX,SY
from game import vg

A=json.loads((Path(__file__).resolve().parent.parent/'assets'/'probe_projectile.json').read_text())
# $9128: cooldown, unsigned random threshold, highest slot (scan downwards).
TABLE=((32,192,0),(32,192,0),(32,176,1),(32,176,1),
       (16,160,2),(16,160,2),(8,144,3),(8,144,3),
       (4,128,4),(4,128,4),(4,96,5),(4,96,5),
       (4,64,5),(4,64,5),(4,32,5),(4,32,5))
SLOTS=6
PERIOD=.14 # nominal existing native flight command clock, not original CPU timing


def launch_gate(difficulty, random_byte, occupied):
    """$907D–$909F / $90D2. Cooldown is written even on a rejected shot.
    Return (cooldown, first vacant slot), or None for the slot.
    """
    delay,threshold,highest=TABLE[min(max(int(difficulty),0),15)]
    if (random_byte&255)<=threshold:return delay,None
    return delay,next((i for i in range(highest,-1,-1) if i not in occupied),None)


def spread(difficulty,gate,read):
    """$9168: no spread unless the low five PRNG bits are less than difficulty."""
    def signed(v):return (v+128)%256-128
    return (signed(read()),signed(read())) if (gate&31)<difficulty else (0,0)


def contract_word(value,target=0):
    """$9209/$B2D7: signed subtract then three arithmetic right shifts."""
    return s16(value+(s16(target-value)>>3))


def scale_word(depth):
    """$93D8 normalization loop. Caller supplies positive projected depth."""
    d=max(1,min(0x7fff,int(depth)));n=8
    while True:
        n-=1
        if not n:break
        d=(d<<1)&0xffff
        if d&0x8000:break
    return 0x7000|(n<<8)|((d>>8)&0x7f)


def avg_scale(w):return (255-(w&255))/256/(2**((w>>8)&7))


def palette_phase(field):
    # Root changes with petal 1, not petal 0. The seven-colour cycle
    # advances independently; absolute reset phase is a host adapter.
    return ((field+3)//4)%4,field%4,1+field%7


def segments(field,scale=1.,center=(0.,0.),burst=False,burst_color=7,intensity=255):
    # Original display counter updates the outer shape every four submissions,
    # the six-stroke petal every submission and the colour through 1..7.
    # Absolute field phase is a host mapping, not CPU interrupt parity.
    x,y=center;root,pet,color=palette_phase(field)
    for a,b,c,d,k,z in A['burst' if burst else 'flight'][root][pet]:
        yield x+a*scale,y+b*scale,x+c*scale,y+d*scale,(burst_color if burst else (color if k==1 else k)),(7*intensity//8 if burst else z)


def hit_radius(depth):
    # Bank 1 $92F6: numerator 128 times the current divider quotient,
    # followed by ADDD #10. Positive eligible projected depth supplied.
    from game.hoth_original import divide,mac
    return mac(((128,divide(512,depth)),))+10


def hit_envelope(dx,dy,depth):
    # $9309-$9335: each axis <= radius, combined L1 <= radius + radius/2.
    r=hit_radius(depth);dx,dy=abs(s16(dx)),abs(s16(dy))
    return dx<=r and dy<=r and dx+dy<=r+(r>>1)


def projectile_hit(shot,cam,x,y):
    if shot.state!='flight' or not shot.alive:return False
    # Retain native aperture and projection adapter until shared camera work.
    if not (-512<=x<=512 and -576<=y<=415):return False
    p=cam.world_to_screen(shot.pos)
    d=round(cam.to_cam(shot.pos)[0]/2)
    if p is None or not 1<d<=0x7f00:return False
    return hit_envelope(round((x-p[0])/(Q*SX)),round((y-p[1])/(Q*SY)),d)


def shield_gate(depth,x,y,forward_word):
    """$934A-$9388: signed doubled depth, forward word floor $0200,
    $0110 depth margin, horizontal [-$1C0,$1C0), vertical [-$1A0,$1E0).
    X/Y are original pre-$FF98-offset AVG words, not display pixels.
    """
    depth=s16(depth);x=s16(x);y=s16(y);forward_word=s16(forward_word)
    if not 1<depth<=0x7f00:return False
    d=s16(depth*2)
    if d<0:return False
    delta=s16(d-max(0x200,forward_word))
    return delta<=0x110 and -0x1c0<=x<0x1c0 and -0x1a0<=y<0x1e0


def impact_from_view(words,forward_word):
    from game.hoth_original import project86,view_cone
    d,x,y=map(s16,words)
    if d>0x7f00 or not view_cone((d,x,y)):return False
    sx,sy=project86((d,x,y))
    return shield_gate(d,sx,sy,forward_word)


class ProbeProjectile(Fireball):
    """A normal type-4 probe shot. Retains its slot through the hit burst.
    Unlike the old B diagnostic, the object uses the 52-stroke probe drawing.
    """
    def __init__(self,pos,slot=0,jitter=(0,0)):
        super().__init__(*pos);self.slot=slot;self.jitter=jitter
        self.pos=tuple(map(float,pos));self.clock=0.;self.burst_ticks=0;self.burst_screen=None
        self.state='flight'
    def scale(self,cam):return avg_scale(scale_word(cam.to_cam(self.pos)[0]))
    def expire(self):
        # $91A6 is shared by type 2, 3 and 4: normal expiry changes
        # to an eight-update burst, preserving the allocated slot.
        self.state='burst';self.burst_ticks=8
    def update_native(self,dt,cam,step):
        self.clock+=dt
        if self.state=='flight' and step is not None:
            # Preserve relative-world direction under host yaw/lateral motion.
            self.pos=(*step.vector(self.pos[0],self.pos[1]-step.dy),self.pos[2])
        while self.clock>=PERIOD-1e-10 and self.alive:
            self.clock-=PERIOD;self.age+=1
            if self.state!='flight':
                self.burst_ticks-=1
                if self.burst_ticks<=0:self.alive=False
                continue
            if self.age>=0x70:
                self.expire();continue
            # Source $91C5–$9229 aims toward mathbox-transformed player
            # origin + signed random offsets. Use current native camera basis
            # for that transform; the original full matrix is not reproduced.
            target=cam.fr.to_world((0,6*self.jitter[0],6*self.jitter[1]))
            target=(target[0]+cam.pos[0],target[1]+cam.pos[1],target[2]+cam.pos[2])
            # Original ROM horizontal axes have opposite signs to our host.
            self.pos=tuple(float(sign*contract_word(round(sign*v),round(sign*t))) for v,t,sign in zip(self.pos,target,(-1,-1,1)))
    def arrived(self):return self.alive and self.state=='flight' and self.depth<=360
    def impact_candidate(self,cam,forward_word=-512):
        """Bank 1 $9266-$92AA and $9344-$9388. Camera mapping is a host adapter."""
        if not self.alive or self.state!='flight':return False
        from game.probe_view import relative_view
        words=relative_view(cam,self.pos)
        return impact_from_view(words,forward_word)
    def threatens(self,cam):
        return self.impact_candidate(cam)
    def hit(self,cam,x,y):
        return projectile_hit(self,cam,x,y)
    def explode(self,cam,impact=False):
        self.state='impact' if impact else 'burst';self.burst_ticks=15;self.clock=0.
        if impact:self.burst_screen=self.screen(cam)
    def draw(self,dl,cam,field):
        if not self.alive:return
        p=self.burst_screen if self.state=='impact' else self.screen(cam)
        if p is None:return
        burst=self.state!='flight'
        sc=self.scale(cam);color=7;intensity=255
        if self.state=='impact':
            # $9451: screen-fixed, growing white flash, decrementing timer.
            intensity=self.burst_ticks*16;sc=avg_scale(0x7000|intensity)
        elif self.state=='burst':
            # $9413: one binary scale smaller, clamp exponent to 3..6;
            # purple intensity ramps down with the original 15-tick timer.
            w=scale_word(cam.to_cam(self.pos)[0]);n=((w>>8)&7)+1
            w=(0x7000|(n<<8)|(w&255)) if 3<=n<6 else (0x7000|(max(3,min(6,n))<<8))
            sc=avg_scale(w);color=5;intensity=self.burst_ticks*16|15
        for x,y,u,v,col,z in segments(field,sc,(p[0]/SX,p[1]/SY),burst,color,intensity):
            line=vg.clip_line(x*SX,y*SY,u*SX,v*SY,*cam.bounds)
            if line:dl.line(*line,col,z/255)
