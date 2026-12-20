"""Hoth to Falcon handoff, TIE combat, asteroid flight and wave tally."""
import json
from pathlib import Path

from game import falcon_patrol, audio, escape_camera, hud, hoth_yoke, laser, vg
from game.hud import Q
from game.falcon_combat import Battle
from game import mission, asteroid_field
from game.shields import palette, outer_bars
from game.laser import FIELD, SX, SY

COCKPIT=json.loads((Path(__file__).resolve().parents[1]/'assets'/'falcon_cockpit.json').read_text())
BLANK=3*FIELD  # MAME AVG 2309–2311, only registration dots
PERIOD=2*FIELD
# Initial frame phase from the reference handoff. The host has no common
# variable-workload counter across all the preceding menus and Hoth phases.
ENTRY_FRAME=0x02e4


def cockpit(y):
    for x,a,u,b,c,z in COCKPIT:
        yield x*Q,(a+y)*Q,u*Q,(b+y)*Q,c,z


def shield_segments(ship,count,static):
    """$ACC4..$AD9C. The last lost shield fades over 30 battle updates."""
    timer=ship.damage_timer
    if ship.hide_shields and not timer:return
    if not count and not timer:
        intensity=112 if ship.entry.frame&4 else 196
        for text,x,y in (('SHIELDS',-160,480),('GONE',-88,408)):
            for v in hud.text(text,x,y,4,2*Q):
                yield (*v[:5],intensity)
        return
    color=1+ship.field%7 if timer else palette(count)
    for n,v in enumerate(static[124:148]):
        slot=n%12//3
        if slot<count:yield (*v[:4],palette(count),112)
        elif slot==count and timer:yield (*v[:4],color,7*max(1,timer-1))
    if count>=5 or (count==4 and timer):
        for v in outer_bars():
            yield (*v,palette(count),112) if count>=5 else (*v,color,7*max(1,timer-1))
    for v in static[148:176]:yield (*v[:4],color,112)
    yield from hud.text(str(count),-8,456,color)


def objective(frame, count, age):
    # $A544 reads bit 7 BEFORE increment. $D70A and following message records.
    # $AB8B resets a seven-bit flash envelope when the quota changes.
    fade=max(0,127-8*(age+1))
    bright=7*(128+fade)//8
    colour=7 if fade&8 else 4
    digits=str(count)
    for s,x,y in (('TIES',260,432),(digits,336-24*len(digits),384)):
        for v in hud.text(s,x,y,colour):
            yield (*v[:5],bright)
    if frame&128:
        yield from hud.text('SHOOT ENEMY SHOTS TO SAVE YOUR SHIELDS',-452,336,4)
    elif not count:
        yield from mission.message("award",age*PERIOD)
    else:
        yield from hud.text(digits,-187-24*len(digits),336,7)
        yield from hud.text('SHOOT    TIE FIGHTERS FOR BONUS',-368,336,7)


def beams(side, y, target, field):
    # $95D3, $96BD, $96D5. The two muzzles on a side use opposite
    # halves of the eight-entry cyclic colour table.
    for offset,phase in ((200,4 if side<0 else 0),(150,0 if side<0 else 4)):
        for i,line in enumerate(laser.path((side*offset,y-432),target)):
            a=(field+phase-i)%8
            if a<len(laser.TRAIL):
                yield (*[v*Q for v in line],*laser.TRAIL[a])


def draw(dl, segments):
    for x,y,u,v,c,z in segments:
        if c and z:
            dl.line(x*SX,y*SY,u*SX,v*SY,c,z/255)


class Falcon(Battle):
    def __init__(self, flight):
        rng=flight.ground.rng
        super().__init__(flight,escape_camera.Entrance(flight.wave,rng,rng.clock+16,ENTRY_FRAME))
        self.timer=self.cooldown=0
        self.pending=self.held=False
        self.side=-1 if flight.trigger.fired&1 else 1
        self.target=None
        self.field=0
        self.asteroids=None
        self.post_tick=0
        self.show_start_bonus=flight.last_wave is None
        self.start_amount=flight.start_bonus
        self.entry.epoch=flight.ground.epoch

    def enter_field(self,f):
        # $70BD..$713E keeps the active view and star records.
        self.stage='asteroids'
        self.entry.fighters=[None]*3
        self.entry.poses=self.entry.previous=(None,)*3
        # The asteroid setup at $9561 initializes rock slots, not cannon slots.
        self.warnings.discard(0x25)
        self.destroyer=self.last_destroyer=None
        self.asteroids=asteroid_field.Field(f.wave,self.entry.read,f.progress.base)
        if f.jedi.stage!=1:f.jedi.stage=0
        if f.jedi.timer>>8<128:f.emit_sound(0x29)
        f.emit_commands((0x1c,) if f.wave==1 else (0x26,) if f.wave%2==0 else (0x22,0x1f))

    def finish_flight(self,f):
        # $71CB..$7273. Draw with the pre-increment value of $4CAB.
        self.damage_timer=max(0,self.damage_timer-1)
        self.pending=False
        self.target=None
        if self.stage=='jump_entry':
            self.stage='jump'
            self.post_tick=0
            self.entry.prepare(f.t,(self.entry.origin,*self.asteroids.origin[1:]))
            f.award_letter(3)
            f.emit_sound(0x4a)
        if self.stage=='tally_entry':
            self.stage='tally'
            self.post_tick=0
            f.emit_sound(0x0c)
            f.score+=2500
        self.hide_shields=f.jedi.protected
        self.post_tick+=1
        if self.stage=='jump':
            if self.post_tick==50:f.emit_sound(0x0a)
            if self.post_tick==70:self.stage='tally_entry'
        elif self.post_tick==64:
            f.score+=f.start_bonus
            f.start_bonus=0
        elif self.post_tick==128:self.stage='complete'


    def step(self, f, fire):
        if self.entry.tick:self.field+=2
        if self.stage=='field_entry':self.enter_field(f)
        if self.stage in ('jump_entry','jump','tally_entry','tally'):
            self.finish_flight(f)
            return
        if self.cancel:
            self.cancel-=1
            self.timer=0
        self.cooldown=max(0,self.cooldown-2)
        if self.pending or (fire and not self.cooldown):
            self.pending=False
            self.cancel=0
            self.timer=laser.BEAM_UPDATES
            self.cooldown=laser.REFIRE_FIELDS
            self.side=-self.side
            f.emit_sound(audio.SPACE_LASER)
        if self.timer:
            self.target=(f.x,f.y)
            self.timer-=1
        else:
            self.target=None
        if self.stage=='asteroids':self.asteroids.advance(self,f)
        else:self.update(f)


def practice(f):
    """Fresh G shortcut. Normal entry inherits the actual departure attitude."""
    begin(f)
    f.phase=f.audio_phase='falcon'
    ship=f.falcon=Falcon(f)
    ship.entry.view.rows=ship.entry.view.base=asteroid_field.UNIT
    ship.stage='field_entry'
    ship.step(f,False)


def begin(f):
    f.phase='escape'
    f.phase_start=f.t
    f.render_previous=None
    f.trigger.clear()
    f.bolo=None
    f.fireballs.clear()
    f.bursts.clear()
    f.transmissions.clear()
    f.probe_field.objects.clear()
    f.walker_field.objects.clear()
    f.walker_field.hit_effects.clear()
    f.cx=f.cy=0
    f.falcon=None


def advance(f,fire,requested=None):
    """Consume only time left after the last mountain display."""
    from game.flight_render import Snapshot
    if f.phase=='escape':
        if f.acc+1e-10<BLANK:
            return
        f.acc=max(0.,f.acc-BLANK)
        f.t+=BLANK
        f.x,f.y=f.yoke.advance(BLANK)
        if f.jedi.stage!=1:
            f.jedi.stage=0
        f.phase='falcon'
        f.phase_start=f.t
        f.falcon=Falcon(f)
        f.phase_audio()
        f.cy=hoth_yoke.cockpit_shift(f.x,f.y)[1]
        f.falcon.step(f,False)
    ship=f.falcon
    if fire and not ship.held:
        ship.pending=True
    ship.held=fire
    while f.acc+1e-10>=PERIOD:
        if ship.stage=='complete':
            # The last submitted tally remains visible for its entire update.
            remaining=f.acc-PERIOD
            f.t+=PERIOD
            f.x,f.y=f.yoke.advance(PERIOD)
            f.next_wave()
            if remaining>1e-10:f.advance(remaining,*(requested or (f.x,f.y)),fire,f.cable_held)
            return
        f.render_previous=Snapshot.capture(f)
        f.acc=max(0.,f.acc-PERIOD)
        f.t+=PERIOD
        f.jedi.display_tick()
        if ship.stage in ('battle','retreat','field_entry','asteroids'):f.jedi.timer_tick()
        if 0<(f.jedi.timer>>8)<0x60 and not f.jedi_warning:
            f.emit_sound(0x50)
            f.jedi_warning=True
        f.x,f.y=f.yoke.advance(PERIOD)
        f.cy=hoth_yoke.cockpit_shift(f.x,f.y)[1]
        ship.step(f,fire)
        if f.game_over:
            f.acc=0
            f.render_previous=None
            break


def display(f,d,r,mark,common,cursor):
    if f.phase=='escape':
        draw(d,common)
        mark('registration')
        return
    ship=f.falcon
    field=ship.field+int(f.acc/FIELD)
    if ship.asteroids and ship.stage not in ('asteroids','jump_entry'):
        post_display(f,d,mark,common)
        return
    if ship.asteroids and ship.asteroids.tick>ship.asteroids.finish:
        n=ship.asteroids.tick-1-ship.asteroids.finish
        large_destroyer(d,530-7*n)
        mark('star_destroyer')
    if ship.destroyer:
        x,y=ship.destroyer
        if ship.last_destroyer:
            a,b=ship.last_destroyer
            x,y=a+(x-a)*r.u,b+(y-b)*r.u
        draw(d,(((x+i)*Q,(y+j)*Q,(x+k)*Q,(y+l)*Q,c,z)
                for i,j,k,l,c,z in falcon_patrol.DATA['destroyer']))
        mark('star_destroyer')
    for x,y in ship.entry.points(r.u):
        d.dot(x*Q*SX,y*Q*SY,vg.PURPLE if f.jedi.protected else vg.WHITE,112/255)
    mark('space_stars')
    if ship.asteroids:
        for rock in ship.asteroids.slots:
            if rock.pose:
                draw(d,asteroid_field.strokes(rock.pose,rock.previous,r.u))
                mark('asteroid',rock)
        draw(d,ship.asteroids.effects(field))
        mark('asteroid_impact')
    else:
        draw(d,ship.debris.draw(r.u,field))
        mark('tie_debris')
        for pose,prev in zip(ship.entry.poses,ship.entry.previous):
            for x,y,a,b in falcon_patrol.segments(pose,prev,r.u):
                d.line(x*Q*SX,y*Q*SY,a*Q*SX,b*Q*SY,vg.GREEN,112/255)
        mark('tie_formation')
    for shot in ship.shot_display:
        draw(d,shot.draw(field,r.u))
        mark('tie_shot',shot)
    draw(d,common)
    if f.game_over:
        mark('falcon_hud')
        draw(d,hud.game_over(f.dead_audio_age))
        mark('game_over')
        return
    if ship.stage in ('battle','retreat'):
        draw(d,objective(ship.entry.frame-1,ship.remaining,ship.entry.tick-ship.quota_tick))
    if ship.asteroids:
        if (ship.entry.frame-1)&128:
            draw(d,hud.text('AVOID COLLISIONS WITH ASTEROIDS',-368,336,4))
        else:
            draw(d,hud.text('SURVIVE TO EARN NEXT JEDI LETTER',-380,336,7))
    mark('falcon_hud')
    draw(d,f.jedi.segments(f.t))
    mark('jedi')
    cy=round(r.cockpit[1])
    draw(d,cursor)
    draw(d,cockpit(cy))
    mark('falcon_cockpit')
    if ship.target is not None:
        draw(d,beams(ship.side,cy,ship.target,field))
        if ship.asteroids:draw(d,ship.asteroids.reflections(ship.target))
    mark('falcon_lasers')



def artwork(lines,x=0,y=0,scale=1):
    for i,j,k,l,c,z in lines:
        yield (x+i*scale)*Q,(y+j*scale)*Q,(x+k*scale)*Q,(y+l*scale)*Q,c,z


def large_destroyer(d,x):
    draw(d,artwork(falcon_patrol.DATA['destroyer'],x,200,4))


def post_display(f,d,mark,common):
    ship=f.falcon
    n=ship.post_tick-1
    draw(d,common)
    draw(d,f.jedi.segments(f.t))
    mark('falcon_hud')
    colour=1+int(n*PERIOD/.12)%7
    if ship.stage in ('jump','tally_entry'):
        for x,y in ship.entry.points(1):
            d.dot(x*Q*SX,y*Q*SY,vg.PURPLE if f.jedi.protected else vg.WHITE,112/255)
        mark('space_stars')
        draw(d,mission.message('award',n*PERIOD))
        large_destroyer(d,250-7*n)
        mark('star_destroyer')
        scale=(255-min(248,n*4))/255
        draw(d,artwork(asteroid_field.ART['ship'],600-600*scale,200-800*scale,scale))
        mark('falcon_exit')
    else:
        draw(d,artwork(asteroid_field.ART['summary']))
        mark('wave_art')
        if n<64:
            draw(d,hud.text('WAVE COMPLETED: 2,500 POINTS',-332,-412,colour))
        elif ship.show_start_bonus and f.wave<=3:
            msg,x=(('NO BONUS AWARDED FOR EASY WAVE',-356),
                   ('100,000 BONUS AWARDED FOR MODERATE WAVE',-464),
                   ('250,000 BONUS AWARDED FOR HARD WAVE',-416))[f.wave-1]
            draw(d,hud.text(msg,x,-448,colour))
        elif ship.show_start_bonus and ship.start_amount:
            draw(d,hud.text('BONUS AWARDED FOR CONTINUED PLAY',-260,-460,colour))
            draw(d,hud.text(f'{ship.start_amount:,}'.rjust(10),-476,-460,4))
        mark('wave_result')
