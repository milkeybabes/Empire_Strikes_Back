"""Falcon pursuit, latch 0 $7676/$7804, and the live starfield."""
from game.falcon_patrol import INITIAL, relative, formation, turn
from game import hardware_rng as hw
from game.flight_camera import rotate, fine_rotate
from game.hoth_original import s16, transform60, project86

AXES = ('pitch','yaw','roll')
PATROL_TICKS = 440


def aim(p):
    """$7861. Stop shifting when the next component would overflow."""
    x,y,z=p
    front=x>=256
    if not front:
        y |= 1
    for _ in range(16):
        if front:
            if not -16384<=x<16384:break
            x *= 2
        if not -16384<=y<16384:break
        y *= 2
        if not -16384<=z<16384:break
        z *= 2
    return z>>8, ~(y>>8)


class View:
    def __init__(self):
        self.base=INITIAL
        self.rows=INITIAL
        self.residue=[0,0,0]

    def effective(self):
        rows=self.base
        for axis,n in zip(AXES,self.residue):
            rows=fine_rotate(rows,axis,n)
        return rows

    def follow(self,point,kick=0,rolling=True,roll_step=8):
        if kick:
            self.base=turn(self.base,'roll',1 if kick>0 else -1)
            self.rows=self.effective()
        # $7676 adds eight roll tics. $779A uses the same axes and subtracts twelve.
        if point is None:
            # $7823. Signed high bytes, with byte wrap facing backwards.
            x,y,z=(v>>8 for v in self.base[0])
            if x<0:y,z=((127-v+128)%256-128 for v in (y,z))
            pitch,yaw=z,~y
        else:
            pitch,yaw=aim(relative(point,(0,0,0),self.rows))
        # Only pitch and yaw pass through the signed $7B8B conversion.
        deltas=[v//2 if v>=0 else -((~v)//2) for v in (pitch,yaw)]
        if rolling:deltas.append(roll_step)
        for i,delta in enumerate(deltas):
            n=max(-127,min(127,self.residue[i]+delta))
            sign=-1 if n<0 else 1
            if abs(n)>=14:
                ticks,s,c=(78,0x590,0x3fc2) if abs(n)>=78 else (14,0x100,0x3ffe)
                self.base=rotate(self.base,AXES[i],sign*s,c)
                n-=sign*ticks
            self.residue[i]=n
        self.rows=self.effective()


def project(p):
    """$7B41. Keep the strict quantised PROM square comparisons."""
    x,y,z=p
    if 256<x<=4095 and (y*y>>14)<(x*x>>14) and (z*z>>14)<(x*x>>14):
        a,b=project86(p)
        return a,b-104


def replacement(a,b,previous,local):
    """$7D0F changes only the product high byte when flipping sign."""
    def transverse(byte, old):
        v=(a&31)*byte
        return v if old<0 else ((-(v>>8))<<8)|(v&255)
    return ((a&31)*256+b,transverse(b,local[1]),transverse(previous,local[2]))


class Entrance:
    def __init__(self, wave, rng, clock, frame):
        self.view=View()
        self.render_rows=INITIAL
        self.wave=wave
        self.fighters=formation(wave)
        self.poses=self.previous=(None,)*3
        self.tick=0
        self.rng=rng
        self.epoch=0
        self.frame=frame
        # First render still uses the previous mission's $4888. Align the
        # inherited offset to the same reference phase as ENTRY_FRAME.
        self.origin=0x3380
        self.last_random=0
        self.stars=[tuple(map(s16,w)) for w in hw.initial_words(rng,clock)]
        self.visible={}
        self.old={}

    def prepare(self, elapsed, star_origin=None):
        # Draw before moving the tracked fighter and rotating the camera.
        self.old,self.visible=self.visible,{}
        rows=self.render_rows=self.view.rows
        origin=star_origin or (self.origin,0,0)
        if star_origin is None:self.origin=s16(self.frame<<7)  # $78C7 writes after draw
        clock=max(self.rng.clock+16,self.epoch+hw.clock_at_ns(round(elapsed*1e9)))
        for i,p in enumerate(self.stars):
            local=relative(p,origin,rows)
            pos=project(local)
            if pos is not None:
                self.visible[i]=pos
                continue
            # Latch 1 $6511. The host approximates time between calls.
            b=self.rng.read(clock)
            a=self.rng.read(clock+10)
            clock+=hw.STAR_RECORD_CLOCKS
            fresh=replacement(a,b,self.last_random,local)
            self.last_random=a
            self.stars[i]=transform60(fresh,rows,origin)
        self.previous=self.poses
        self.poses=tuple(ship.pose(rows) if ship else None for ship in self.fighters)
        self.tick+=1
        self.frame+=1

    def read(self):
        # Nominal host spacing, as for the starfield. No captured RNG stream.
        return self.rng.read(self.rng.clock+16)

    def points(self, fraction):
        for i,(x,y) in self.visible.items():
            a,b=self.old.get(i,(x,y))
            yield a+(x-a)*fraction,b+(y-b)*fraction
