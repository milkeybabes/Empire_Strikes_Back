"""Falcon obstacle flight. Latch 0 $70BD, $779A, $78D0 and bank 2 $9561."""
from dataclasses import dataclass
import json
from pathlib import Path
from game.bolo import sin_word
from game.flight_camera import rotate
from game.hoth_original import (s16,transform50,transform60,compose40,divide,mac,
                                project86,aim_distance)
from game.falcon_patrol import relative
from game.hud import Q

ART=json.loads((Path(__file__).resolve().parents[1]/'assets'/'asteroid_field.json').read_text())
UNIT=((16384,0,0),(0,16384,0),(0,0,16384))


def add(a,b):
    return tuple(s16(x+y) for x,y in zip(a,b))


def velocity(rows,x_axis,y_axis):
    """$78D0. The latched yoke positions have eight fractional bits.
    PROM $86 truncates the two products separately, even at a diagonal.
    """
    dx,dy=x_axis>>7,y_axis>>7
    return (256,*(mac(((row[2],dy),))+mac(((row[1],dx),)) for row in rows[1:]))


def matrix(yaw,pitch,view):
    rows=rotate(UNIT,'yaw',sin_word(yaw),sin_word(yaw+64))
    rows=rotate(rows,'pitch',sin_word(pitch),sin_word(pitch+64))
    return compose40(rows,view)


def vertex(v,rows,center):
    d,h,z=transform50(v,rows,center)
    q=divide(512,d)
    x=max(-534,min(534,mac(((h,q),))))
    y=max(-532,min(728,mac(((z,q),))))
    # PROM $32/$36: the low byte of $5074 supplies three intensity bits.
    light=mac(((s16(center[0]+ART['bias'])-d,ART['shade']),))&224
    return x,y-104,light


def strokes(pose,previous=None,u=1.):
    center,rows=pose
    if previous and u<1:
        def blend(a,b):return tuple(round(i+(j-i)*u) for i,j in zip(a,b))
        center=blend(previous[0],center)
        rows=tuple(blend(a,b) for a,b in zip(previous[1],rows))
    points=[vertex(v,rows,center) for v in ART['vertices']]
    for a,b in ART['edges']:
        x,y,s=points[a]
        h,v,t=points[b]
        brightness=((s+t)&224)>>5
        if brightness:yield x*Q,y*Q,h*Q,v*Q,2,brightness*24


@dataclass
class Rock:
    slot:int
    pitch_rate:int
    pos:tuple=None
    velocity:tuple=(0,0,0)
    yaw:int=0
    pitch:int=0
    yaw_rate:int=0
    mode:int=0
    pose:tuple=None
    previous:tuple=None
    impact:tuple=None
    flash:int=0

    def spawn(self,field,view,read):
        # $9B04 calls $B5C5 twice. Older A becomes the new Z high byte.
        older=field.random_a
        a,b=field.random_pair(read)
        self.mode=6 if read()&128 else 5
        speed=a>>5
        self.yaw_rate=-speed if older&1 else speed
        angle=(min(8,12-speed)*older)>>8
        self.pitch=(-angle if older&128 else angle)&255
        c,d=field.random_pair(read)
        self.pos=transform60((28672,s16(c*256+d),s16(a*256+b)),view,field.origin)
        self.previous=self.pose=self.impact=None
        self.flash=0

    def move(self,origin):
        self.yaw=(self.yaw+self.yaw_rate)&255
        self.pitch=(self.pitch+self.pitch_rate)&255
        if self.flash:
            self.flash=max(0,self.flash-2)
            if not self.flash:self.pos=None
            return
        if self.mode in (5,6):
            # $986C/$98CC operate in relative space, then restore world space.
            shifts=(5,4,5) if self.mode==5 else (5,5,4)
            self.velocity=tuple(s16(o-v)>>n for o,v,n in zip(origin,self.pos,shifts))
            if max(abs(v) for v in self.velocity[1:])<=512:self.mode=4
        self.pos=add(self.pos,self.velocity)

    def visible(self,origin,rows):
        self.previous,self.pose=self.pose,None
        if self.pos is None or self.flash:return None
        p=relative(self.pos,origin,rows)
        if p[0]<=256 or max(abs(p[1]),abs(p[2]))>=p[0]:
            self.pos=None
            return None
        self.pose=p,matrix(self.yaw,self.pitch,rows)
        return p


def laser_contact(p,aim):
    x,y=project86(p)
    return aim_distance(x,y,aim[0],aim[1]+104)<mac(((1000,divide(512,p[0])),))


class Field:
    def __init__(self,wave,read,difficulty=2):
        self.render_origin=self.origin=(0,0,0)
        self.delta=(256,0,0)
        self.tick=0
        self.finish=260 if wave<=2 else 360
        self.capacity=ART['capacity'][min(wave-1,25)]
        self.interval=ART['delay'][min((wave-1+difficulty)&255,44)]
        self.wait=0
        self.slots=[]
        self.sparks=[]
        self.flashes=[]
        self.impacts=self.launches=0
        for i,rate in enumerate(ART['initialSpin']):
            a,b=self.random_pair(read)
            self.slots.append(Rock(i,(rate+128)%256-128,yaw=a,pitch=b))

    def random_pair(self,read):
        lo=read()
        self.random_a=read()
        return self.random_a,lo

    def draw_phase(self,ship,f):
        e=ship.entry
        self.sparks=[]
        self.flashes=[]
        nearest=65535
        for rock in self.slots:
            p=rock.visible(self.origin,e.render_rows)
            if p is not None:
                if p[0]<=abs(rock.velocity[0])+768:
                    x,y=project86(p)
                    rock.impact=(x,y-104)
                    rock.flash=15
                    self.impacts+=1
                    ship.kick=0
                    f.emit_commands((0x3a,0x49))
                    if not ship.damage_timer and f.damage.damage(f.t):
                        ship.damage_timer=30
                        f.impacts+=1
                        f.emit_sound(0x3a)
                        if not f.shields and not f.game_over:f.emit_commands((0x13,0x21))
                        if f.game_over:f.emit_sound(0x13)
                if ship.target and p[0]<nearest and laser_contact(p,ship.target):
                    nearest=p[0]
            if rock.flash:self.flashes.append((*rock.impact,rock.flash))
        if nearest<65535:
            # Bank 2 $9C09 clears the target pointer. Bank 3 $98CD selects sparks.
            self.spark_scale=(255-min(208,(nearest>>8)*4))/512
            for sx,sy in ((1,1),(-1,1),(-1,-1),(1,-1)):
                for _ in range(2):
                    x,y,a,b=ART['sparks'][e.read()&15]
                    self.sparks.append((sx*x,sy*y,sx*a,sy*b))

    def advance(self,ship,f):
        e=ship.entry
        rows=e.view.rows
        self.render_origin=self.origin
        # $6511 and $B5C5 share the current and previous random pairs.
        e.last_random=self.random_a
        e.prepare(f.t,(e.origin,self.origin[1],self.origin[2]))
        self.random_a=e.last_random
        ship.damage_timer=max(0,ship.damage_timer-1)
        ship.hide_shields=f.jedi.protected
        if ship.shots or ship.shot_display:
            ship.process_shots(f)
            if f.game_over:return
        self.draw_phase(ship,f)
        if f.game_over:return
        self.wait=max(0,self.wait-1)
        if self.tick<self.finish and not self.wait:
            for rock in self.slots[:self.capacity]:
                if rock.pos is None:
                    rock.spawn(self,rows,e.read)
                    self.launches+=1
                    self.wait=self.interval
                    break
        for rock in self.slots:
            if rock.pos is not None:rock.move(self.origin)
        e.view.follow(None,ship.kick,roll_step=-12)
        ship.kick-=(ship.kick>0)-(ship.kick<0)
        self.delta=velocity(e.view.rows,f.yoke.x.position,f.yoke.y.position)
        self.origin=add(self.origin,self.delta)
        e.origin=s16(e.origin+256)
        self.tick+=1
        if self.tick==60 and not f.jedi.stage:f.jedi.stage=2
        if self.tick==self.finish:f.emit_sound(0x20)
        if self.tick>self.finish+40:ship.stage='jump_entry'

    def effects(self,field):
        for x,y,timer in self.flashes:
            scale=(255-16*timer)/256
            for a,b,c,d,_,_ in ART['bursts'][field&3]:
                yield x*Q+a*scale,y*Q+b*scale,x*Q+c*scale,y*Q+d*scale,7,14*timer

    def reflections(self,target):
        if not self.sparks or not target:return
        x,y=target
        for i,j,k,l in self.sparks:
            s=self.spark_scale
            yield x*Q+i*s,y*Q+j*s,x*Q+k*s,y*Q+l*s,3,112
