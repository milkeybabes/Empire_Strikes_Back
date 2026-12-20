"""ESB bolo state from Slapstic bank 0 ($9590–$9928).
Original timer, rotation, velocity input, vertical recurrence, contact gates
and model-31 artwork. Host camera/world mapping and command cadence remain
adapters (not a complete mathbox translation).
"""
import json, math
from pathlib import Path
from game import vg
from game.math3d import vadd, vmul
from game.fragment_motion import s16
from game import hoth_original as rom
from game.mathbox_view import MathboxView

UPDATE_PERIOD=.12 # first captured miss, workload dependent
HIT_UPDATE_PERIOD=.065 # captured caught-state updates, workload dependent
NORMAL_TICKS=40
HIT_TICKS=10
INITIAL_HEIGHT=0x2000
COLLAPSE_STEP=0x400
# Original quarter-wave sine words at latch-0 $B4FE, $B4E2 lookup.
SINE=(0,402,804,1205,1606,2006,2404,2801,3196,3590,3981,4370,4756,5139,5520,5897,
      6270,6639,7005,7366,7723,8076,8423,8765,9102,9434,9760,10080,10394,10702,11003,11297,
      11585,11866,12140,12406,12665,12916,13160,13395,13623,13842,14053,14255,14449,14635,14811,14978,
      15137,15286,15426,15557,15679,15791,15893,15986,16069,16143,16207,16261,16305,16340,16364,16379,16384)

def sin_word(angle):
    a=angle&255;k=a&63
    if a&64:k=64-k
    return -SINE[k] if a&128 else SINE[k]


def yaw_axes(forward,right,angle):
    # PROM $1C operates on X/Y columns, not Y/Z (PROM $00).
    rows=rom.q14_rows(tuple(zip(forward,right,(0,0,0))))
    rotated=rom.rotate_xy_q14(rows,sin_word(angle),sin_word(angle+64))
    return tuple(v[0]/16384 for v in rotated),tuple(v[1]/16384 for v in rotated)

ART=json.loads((Path(__file__).resolve().parents[1]/'assets'/'bolo_model.json').read_text())

def initial_stock(value=0):
    return min(9,4+min(25,max(0,value))//5)

def launch_input(x,y):
    # $95C6: ASLB/ROLA followed by ADDD of the same sight word.
    return (0x600,s16(3*x),s16(3*y))

def next_height(height):
    # $9688: approach $1300 with signed ASRA/RORB twice.
    return s16(height+(s16(0x1300-height)>>2))

def collapse_tick(height):
    # $88F9: SUBD #$400; BGE continues, negative clamps and dispatches $9006.
    n=s16(height-COLLAPSE_STEP)
    return (max(0,n),n<0)

def caught_height(height):
    # $8814, LSRD then ADDD #$300.
    return ((height&65535)>>1)+0x300

def leg_offsets(height):
    # $8D82, $8DBA: signed ASRDs on negated body height.
    return (((-height>>1)+0x300)>>1,(-height+0x300)>>1,-height>>1)

def axis_contact(delta,velocity):
    # $904E–$90A4: negation, subtract |velocity|, reject signed overflow,
    # then strict signed comparison to $02AA. Signed words wrap at 16 bits.
    d=s16(abs(s16(delta))); v=s16(abs(s16(velocity)))
    n=d-v
    return -32768<=n<=32767 and n<0x2aa

def contact(delta,velocity):
    return all(axis_contact(d,v) for d,v in zip(delta,velocity))

class Bolo:
    def __init__(self,cam,target,hit=False):
        self.target=tuple(target);self.hit=hit;self.ticks=HIT_TICKS if hit else NORMAL_TICKS
        self.a=self.b=0;self.acc=0.;self.age=0
        # $95D3 begins at player world position, not 1536 units in front.
        # Screen -> raw yoke words; camera basis is the existing native adapter.
        from game.laser import Q,SX,SY
        ax=round(target[0]/(Q*SX));ay=round(target[1]/(Q*SY)-vg.VGOFFY)
        self.velocity=rom.transform_host(launch_input(ax,ay),tuple(zip(cam.fr.f,cam.fr.r,cam.fr.u)))
        self.direction=self.velocity;self.forward=cam.fr.f;self.right=cam.fr.r;self.up=cam.fr.u
        self.center=tuple(cam.pos);self.raw_height=round(cam.pos[2]+0x200)
        self.launch_height=self.raw_height;self.launch_z=cam.pos[2]
        self.caught_walker=None
    @property
    def active(self):return self.ticks>0
    def catch(self,walker,point):
        self.hit=True;self.ticks=HIT_TICKS;self.acc=0.;self.caught_walker=walker
        self.center=(*point[:2],self.center[2])
    def sync_caught(self,height,base):
        self.raw_height=caught_height(height)
        # Host AT body origin uses half-size ROM model units.
        self.center=(*self.center[:2],base-INITIAL_HEIGHT/2+self.raw_height/2)
    def advance(self,dt,steer=0,step=None):
        if not self.active:return
        if step is None:self.center=vadd(self.center,(-2200*dt,-steer/448*900*dt,0.))
        else:
            self.center=step.point3(self.center)
            self.velocity=step.vector3(self.velocity);self.direction=self.velocity
            self.forward=step.vector3(self.forward);self.right=step.vector3(self.right);self.up=step.vector3(self.up)
        self.acc+=dt
        period=HIT_UPDATE_PERIOD if self.hit else UPDATE_PERIOD
        while self.acc+1e-10>=period and self.active:
            self.acc-=period;self.ticks-=1;self.age+=1
            self.a=(self.a+(-45 if self.hit else -33))&255
            self.b=(self.b+(69 if self.hit else 33))&255
            if not self.hit:
                self.raw_height=next_height(self.raw_height)
                self.center=(self.center[0]+self.velocity[0],self.center[1]+self.velocity[1],self.launch_z+(self.raw_height-self.launch_height))
    def endpoints(self,cam):
        # $972B/$97EA copy the saved launch matrix ($50E0), rotate X/Y
        # via PROM $1C, then transform the signed lateral offset. The
        # following $00 rotation of Y/Z uses the separate zero angles
        # (+4/+6); these are not the animated +5/+7 yaw angles.
        for ang,r in ((self.a,-853 if self.hit else -682),(self.b,512 if self.hit else 682)):
            forward,right=yaw_axes(self.forward,self.right,ang)
            endpoint=rom.transform_host((0,r,0),tuple(zip(forward,right,self.up)),self.center)
            yield endpoint,forward,right,self.up
    @staticmethod
    def visible(cam,p):
        d,h,v=cam.to_cam(p)
        return d>1 and abs(h)<d and abs(v)<d
    def camera_endpoints(self,view):
        # $972B/$97EA: rotate the saved launch basis, multiply by the
        # current view matrix ($40), then use $50 on the endpoint offset.
        # Do not round to world coordinates and transform a second time.
        center=view.to_cam(self.center)
        saved=rom.q14_rows(tuple(zip(self.forward,self.right,self.up)))
        camera=tuple(zip(*view.rows))
        for ang,r in ((self.a,-853 if self.hit else -682),(self.b,512 if self.hit else 682)):
            rotated=rom.rotate_xy_q14(saved,sin_word(ang),sin_word(ang+64))
            matrix=rom.compose40(rotated,camera)
            endpoint=rom.transform50((0,r,0),matrix,center)
            yield endpoint,matrix

    def draw(self,dl,cam,field=0):
        if not self.active:return
        view=MathboxView(cam)
        center=view.to_cam(self.center)
        links=[]
        for endpoint,matrix in self.camera_endpoints(view):
            if not rom.view_cone(endpoint):continue
            view.model31(dl,endpoint,matrix,ART['points'],ART['edges'],field)
            links.append(endpoint)
        for endpoint in links:
            view.link_anchors(dl,center,endpoint,vg.WHITE,112/255)
