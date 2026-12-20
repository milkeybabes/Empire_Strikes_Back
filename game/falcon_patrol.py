"""TIE flights. Bank 3 $8674, $882E, $8A6A, $8CD0 and $8D85."""
import json
from pathlib import Path
from game.flight_camera import rotate
from game.hoth_original import compose40, model_vertex, s16, transform50

DATA=json.loads((Path(__file__).resolve().parents[1]/'assets'/'falcon_patrol.json').read_text())
INITIAL=((-16384,0,0),(0,-16384,0),(0,0,16384))
TURNS=(('roll',-1),('roll',1),('pitch',1),('pitch',-1),('yaw',-1),('yaw',1))
MOTION=((2,-1,6),(2,-1,5),(2,1,6),(2,1,5),(0,1,6),(0,1,5))


def relative(point, origin, rows):
    return transform50(tuple(s16(v-o)>>1 for v,o in zip(point,origin)),rows)


def turn(rows,axis,direction):
    return rotate(rows,axis,1279*direction,16334)


def steer(rows,twist,local):
    """$8BE5. Explicit controls override the automatic turn on each axis."""
    if not twist&128:return rows
    _,y,z=local
    roll=twist&3 in (1,2)
    same=(y^z)>=0
    if twist&48 in (0,48):
        rows=turn(rows,'yaw',-1 if y>=0 else 1)
        if not roll and z>>8 not in (-1,0):
            rows=turn(rows,'roll',-1 if same else 1)
            roll=True
    if twist&12 in (0,12):
        rows=turn(rows,'pitch',1 if z>=0 else -1)
        if not roll and y>>8 not in (-1,0):
            rows=turn(rows,'roll',1 if same else -1)
    return rows


class Fighter:
    def __init__(self,pc,pos,cooldown=8):
        self.cooldown=cooldown
        self.velocity=(0,0,0)
        self.distance=None
        self.pc=pc
        self.pos=tuple(pos)
        self.rows=INITIAL
        self.remaining=self.flags=self.until=0
        self.ret=None
        self.decode()

    def decode(self):
        ops=DATA['commands']
        for _ in range(len(ops)):
            op,*args=ops[self.pc]
            self.pc+=1
            if op=='until':
                self.until=args[0]
            elif self.until&self.flags:
                continue
            elif op=='jump':
                self.pc=args[0]
            elif op=='call':
                self.ret,self.pc=self.pc,args[0]
            elif op=='return':
                self.pc=self.ret
            elif op=='if':
                if args[0] and not args[0]&self.flags:
                    while ops[self.pc][0]!='if':self.pc+=1
            elif op=='move':
                self.remaining,self.twist,self.motion=args
                return
        raise ValueError('TIE command sequence did not reach a movement')

    def advance(self,random_bits,fire=None):
        visible=self.flags&0x1000
        if self.flags&self.until:
            while DATA['commands'][self.pc][0]!='until':self.pc+=1
            self.decode()
        else:
            self.remaining-=1
            if self.remaining<0:self.decode()
        rows=self.rows
        for bit,(axis,sign) in enumerate(TURNS):
            if self.twist&(1<<bit):rows=turn(rows,axis,sign)
        pos=[]
        for old,row in zip(self.pos,rows):
            new=old+sum((sign*row[axis])>>shift for bit,(axis,sign,shift) in enumerate(MOTION)
                        if self.motion&(1<<bit))
            if not -32768<=new<=32767:new=old
            pos.append(max(-32000,min(31999,new)))
        self.velocity=tuple(a-b for a,b in zip(pos,self.pos))
        self.pos=tuple(pos)
        player=(4096 if self.twist&64 else 0,0,0)
        local=relative(player,self.pos,rows)
        x,y,z=local
        self.flags=random_bits&0x30
        if 0<=x<16384:
            self.flags|=8
            if (y*y>>14)+(z*z>>14)<=32:self.flags|=4
        if not self.cooldown and visible and not self.twist&64 and x>2048 and fire:
            if fire(self):self.flags|=64
        self.cooldown=max(0,self.cooldown-1)
        self.rows=steer(rows,self.twist,local)

    def retreat(self):
        """$8A93. Return False once past the far plane inside both margins."""
        x,y,z=self.pos
        if y>>8>=9:y-=512
        elif y>>8<=-9:y+=512
        if z>>8>=9:z-=768
        elif z>>8<=-9:z+=768
        gone=x+1024>32767 and abs(y>>8)<=8 and abs(z>>8)<=8
        self.pos=(x+1024 if x+1024<=32767 else x,y,z)
        return not gone

    def pose(self,view):
        """Set distance and visible flags before the firing check."""
        p=relative(self.pos,(0,0,0),view)
        xx,yy,zz=(v*v>>14 for v in p)
        self.distance=None
        if all(-16384<=v<16384 for v in p):
            self.distance=xx+yy+zz
            if xx+yy+zz<=2304:self.flags|=0x2000
            if xx+yy+zz<=256:self.flags|=0x400
        if 16<p[0]<=32512 and max(yy,zz)<xx:
            self.flags|=0x1000
            return p,compose40(self.rows,view)


def order(wave):
    index=max(0,wave-1) & 127  # $8D88 LSLB drops the top bit before ABX
    return DATA['sequences'][index if index<6 else 4+(index&1)]


def formation(wave):
    return [Fighter(*slot) for slot in DATA['groups'][order(wave)[0]]]


def reinforcements(wave):
    sequence=order(wave)
    n=1
    while True:
        yield from DATA['groups'][sequence[n]]
        n=min(n+1,len(sequence)-1)


def segments(pose,previous=None,u=1.,model=DATA):
    if pose is None:return
    center,matrix=pose
    if previous is not None and u<1:
        def mix(a,b):return tuple(round(x+(y-x)*u) for x,y in zip(a,b))
        center=mix(previous[0],center)
        matrix=tuple(mix(a,b) for a,b in zip(previous[1],matrix))
    pts=[model_vertex(p,matrix,center) for p in model['points']]
    for i,j in model['edges']:
        x,y=pts[i]
        a,b=pts[j]
        yield x,y-104,a,b-104
