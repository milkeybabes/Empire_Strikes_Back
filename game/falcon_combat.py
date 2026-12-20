"""Live space battle. Enemy slots, damage, HUD events and exit sequencing."""
from copy import copy
from game import audio, probe_projectile as pp
from game.falcon_effects import Debris, Shot, launch_gate
from game.falcon_patrol import Fighter, reinforcements
from game.escape_camera import PATROL_TICKS
from game.hoth_original import project86, divide, mac, view_cone


def fighter_hit(p,aim):
    """Bank 3 $875B..$87D1. Return hit and proximity-to-sight bits."""
    x,y=project86(p)
    dx,dy=abs(x-aim[0]),abs(y-aim[1])
    r=mac(((80,divide(512,p[0])),))+10
    return max(dx,dy)<=r and dx+dy<=r+(r>>1), dx+dy<=3*r


class Battle:
    def __init__(self,flight,entry):
        self.entry=entry
        self.remaining=flight.targets[2]
        self.quota_tick=1
        self.kills=self.intercepts=self.launched=0
        self.stage='battle'
        self.hide_shields=flight.jedi.protected
        self.hardness=flight.progress.hardness
        self.queue=reinforcements(flight.wave)
        self.lock=0
        self.shots={}
        self.shot_display=[]
        self.debris=Debris()
        self.kick=self.damage_timer=self.cancel=0
        self.warnings=set()
        self.flyby=None
        self.nearest=0
        self.destroyer=self.last_destroyer=None
        self.replaced=set()

    def proximity(self,f,index,ship):
        d=ship.distance
        if d is None:return
        if d>160:
            if self.flyby==index:self.flyby=None
        elif self.flyby is None:
            self.flyby=index
            self.nearest=d
            f.emit_commands((0x06,0x35))
        elif self.flyby==index:
            if self.nearest==65535:return
            if d<=self.nearest:self.nearest=d
            else:
                self.nearest=65535
                f.emit_sound(0x39)

    def launch(self,f,ship):
        e=self.entry
        ship.cooldown,slot=launch_gate(self.hardness,e.tick-1,e.read(),self.shots)
        if slot is None:return False
        self.shots[slot]=Shot(slot,ship.pos,pp.spread(self.hardness,e.read(),e.read))
        self.launched+=1
        f.emit_sound(audio.CANNON)
        return True

    def kill(self,f,index):
        e=self.entry
        ship=e.fighters[index]
        self.debris.split(ship,e.read)
        e.fighters[index]=None
        self.kills+=1
        f.emit_sound(0x3c)
        if self.flyby==index:
            self.flyby=None
            f.emit_sound(0x36)
        # $8A46..$8A69 and BCD entries $B706/$B709/$B70C.
        f.score+=100 if self.remaining else 1000
        if self.remaining:
            self.remaining-=1
            self.quota_tick=e.tick
            if self.remaining==0:
                f.award_letter(2)

    def impact(self,f,shot):
        shot.burst(True)
        if f.shields>0:
            # Bank 1 $94A3–EB. Only $4CD9 resets at $710D.
            command=0x27 if self.damage_timer else (0x25 if self.stage=='asteroids' else 0x1d)
            if command not in self.warnings:
                self.warnings.add(command)
                f.emit_commands((0x13,command))
        sign=self.kick or (1 if self.entry.read()<128 else -1)
        self.kick=32 if sign>0 else -32
        f.emit_sound(audio.SHIELD_HIT)
        # $ADBD and $AC7A only latch one loss during the 30-update fade.
        if not self.damage_timer and f.damage.damage(f.t):
            self.damage_timer=30
            f.impacts+=1
            f.emit_sound(audio.SHIELD_HIT)
            if not f.shields and not f.game_over:f.emit_commands((0x13,0x21))
            if f.game_over:f.emit_sound(0x13)

    def intercept(self,f,shot,automatic=False):
        shot.burst()
        f.score+=3
        f.fireball_hits+=1
        self.intercepts+=1
        if not automatic:f.emit_commands((audio.CANNON_STOP,audio.PROJECTILE_HIT))

    def collisions(self,f):
        # Work only on pre-movement projections from this display update.
        e=self.entry
        aim=(f.x,f.y+104)
        choice=None
        for i,pose in enumerate(e.poses):
            if pose is not None:
                hit,near=fighter_hit(pose[0],aim)
                if near:e.fighters[i].flags|=0x800
                if hit and self.target is not None:
                    choice=min(choice or (65535,), (pose[0][0],0,i))
        protected=f.jedi.timer>>8 or f.jedi.stage==1
        for slot,shot in sorted(tuple(self.shots.items())):
            if not shot.project(e.render_rows):
                del self.shots[slot]
                continue
            if shot.state!='flight':continue
            if protected:
                self.intercept(f,shot,True)
                continue
            x,y=shot.center
            hit=self.target is not None and pp.hit_envelope(x-aim[0],y-aim[1],shot.depth)
            if hit:
                choice=min(choice or (65535,), (shot.depth,1,slot))
            if pp.shield_gate(shot.depth,x,y,0):
                if hit and choice==(shot.depth,1,slot):
                    self.intercept(f,shot)
                    self.cancel=4
                    choice=None
                else:self.impact(f,shot)
            if f.game_over:return
        if choice:
            _,kind,index=choice
            if kind:self.intercept(f,self.shots[index])
            else:self.kill(f,index)
            self.cancel=4

    def scenery(self):
        self.last_destroyer=self.destroyer
        if self.stage=='departure':
            x,y=self.destroyer
            self.destroyer=(x-16,y)
            return
        self.destroyer=None
        p=self.entry.render_rows[0]
        if view_cone(p):
            x,y=project86(p)
            self.destroyer=x,y-104

    def process_shots(self,f):
        """$81D2/$84CC still visit the six shared slots in phase three."""
        e=self.entry
        self.collisions(f)
        self.shot_display=[copy(s) for _,s in sorted(self.shots.items()) if s.center is not None]
        if f.game_over:return
        for slot,shot in list(self.shots.items()):
            if not shot.advance(e.render_rows):del self.shots[slot]

    def update(self,f):
        e=self.entry
        e.prepare(f.t)
        if self.replaced:
            e.previous=tuple(None if i in self.replaced else pose for i,pose in enumerate(e.previous))
            self.replaced.clear()
        self.scenery()
        self.hide_shields=f.jedi.protected
        self.damage_timer=max(0,self.damage_timer-1)
        for i,ship in enumerate(e.fighters):
            if ship:self.proximity(f,i,ship)
        self.debris.advance(e.render_rows)
        self.process_shots(f)
        if f.game_over:return
        if self.stage=='battle':
            for ship in e.fighters:
                if ship:ship.advance(e.read(),lambda s:self.launch(f,s))
            # $7804 advances from the current slot. Wrap on the next tick.
            self.lock=next((i for i in range(self.lock,3) if e.fighters[i]),None)
            point=e.fighters[self.lock].pos if self.lock is not None else None
            if self.lock is None:self.lock=0
            e.view.follow(point,self.kick)
            if e.tick==60 and f.jedi.stage==0:f.jedi.stage=2
            for i,ship in enumerate(e.fighters):
                if ship is None:
                    e.fighters[i]=Fighter(*next(self.queue),cooldown=0)
                    self.replaced.add(i)
                    break
            if e.tick>=PATROL_TICKS:self.stage='retreat'
        elif self.stage=='retreat':
            for i,ship in enumerate(e.fighters):
                if ship and not ship.retreat():e.fighters[i]=None
            e.view.follow(None,self.kick,False)
            if not any(e.fighters) and e.view.base[0][0]>=0x3800 and self.destroyer:
                self.stage='departure'
        elif self.stage=='departure':
            e.view.follow(None,0,False)
            if self.destroyer[0]<=-520:
                self.stage='field_entry'
                self.target=None
                f.emit_sound(0x36)
        self.kick-=(self.kick>0)-(self.kick<0)
