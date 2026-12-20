"""Native Hoth flight/geometry preview. No captured frames used at runtime.
Cockpit and reticle offsets from original AVG subroutines; yoke from SW.
Ground projection, cockpit displacement and phase messaging remain preview models.
Flight motion now uses the decoded ESB bank, turn and translation kernels.
"""
import json, math
from pathlib import Path
from game import vg, hud, hardware_rng as hw, hoth_yoke as yoke
from game.math3d import Camera
from game.flight_motion import FlightMotion, horizontal_delta
from game import flight_timing, waves
from game.flight_render import Snapshot, RenderState
from game.probot import ProbeField
from game.laser import Trigger, FIELD
from game.explosion import DestructionBurst, EnergyBurst
from game.transmission import Transmission, Meter
from game import transmission as tx
from game.fireball import Fireball, WalkerFireball
from game import probe_projectile as pp, walker_projectile as wp
from game.probe_projectile import ProbeProjectile
from game.shields import Shields, palette, outer_bars
from game import mission, generator, hideout, jedi, audio, audio_cues, probe_view, falcon
from game.walkers import WalkerField, Walker, AT_VERTICAL_SCALE
from game.bolo import Bolo, initial_stock
A=json.loads((Path(__file__).resolve().parent.parent/'assets'/'hoth_assets.json').read_text())
Q=hud.Q
SX=1024/250; SY=1152/280
DT=.04876

def translate(model,x,y):
    for a,b,c,d,col,z in model:
        yield (a+x)*Q,(b+y)*Q,(c+x)*Q,(d+y)*Q,col,z

def cursor_segments(x,y):return translate(A['cursor'],x,y)
def cockpit_segments(x,y):return translate(A['cockpit'],x,y)

def hud_segments(t,wave=1,score=0,shields=4,probots=6,meter=None,damage=None,phase="probes",phase_start=0,award_time=None,walkers=6,cables=4,trick_bonus=0,trick_age=None,generator_state=None,walker_award_time=None,jedi_display=False,space=None,board=None,defeated=False):
    # Static original frame, including the two high-score records, status
    # labels, shield bars and empty transmission panel. Variable values drawn
    # separately using original font. The score frame is colour-cycled.
    for index,q in enumerate(A['hud_static']):
        if phase=="escape" and index>=4:return
        if board is not None and 4<=index<65:
            if index==4:yield from hud.standings(board,score,True)
            continue
        q=tuple(q)
        if jedi_display and 69<=index<84:continue # latch 0 $AB26 skips WAVE label
        if phase in ("walkers","hideout","falcon") and (92<=index<124 or index>=176):continue
        if space and 124<=index<176:continue
        if 124<=index<148:
            slot=((index-124)%12)//3
            state=damage.state(t,slot) if damage is not None else ((palette(shields),112) if slot<shields else None)
            if state is not None:yield (*q[:4],*state)
            continue
        if 148<=index<176:
            yield (*q[:4],damage.color(t) if damage is not None else palette(shields),q[5]);continue
        if tuple(q) in _SCORE_FRAME:
            yield (*q[:4],1+int(t/DT)%7,q[5])
        elif meter is not None and q in _TRANSMISSION_FRAME:
            yield (*q[:4],meter.frame_color(t),q[5])
        else:yield q
    if phase!='escape' and not space:
        fifth=damage.state(t,4) if damage is not None else ((palette(shields),112) if shields>=5 else None)
        if fifth:
            for v in outer_bars():yield (*v,*fifth)
    if meter is not None and phase=="probes":yield from meter.segments(t)
    yield from hud.score_segments(score)
    if not jedi_display:
        if wave==1:yield from A['wave1']
        else:yield from hud.text(str(waves.display_number(wave)),312,492,2,2*Q)
    if space:
        yield from falcon.shield_segments(space,shields,A['hud_static'])
    else:
        yield from hud.text(str(shields),-8,456,damage.color(t) if damage is not None else palette(shields))
    if phase=="falcon" or defeated:return
    if phase in ("walkers","hideout"):
        yield from mission.walker_hud(t-phase_start,walkers,cables,trick_bonus,trick_age,generator_state,phase!="walkers",None if walker_award_time is None else t-walker_award_time)
    else:
        if probots==6:yield from A['probots6']
        else:yield from hud.text(str(probots),312,384,4)
        yield from mission.probe_message(t,probots,meter,award_time)

_SCORE_FRAME={tuple(q) for q in A['score_frame']}
_TRANSMISSION_FRAME={tuple(q) for q in A['hud_static'] if q[4:]==[1,112] and all(abs(abs(q[k])-99.609375)<1e-8 for k in (0,2)) and all(q[k] in (40.5908203125,77.9443359375) for k in (1,3))}

class Ground:
    """Sparse white snow surface, native perspective. Visual calibration only."""
    def __init__(self,rng=None):
        self.rng=rng if rng is not None else hw.HardwareRNG()
        if rng is None:self.rng.write_reset(128,0)
        self.epoch=self.rng.clock
        self.clock=self.epoch+16
        self.camera=Camera();self.points=[];self.previous_points=[]
        for i in range(50):self.points.append(self.spawn(True))
    def spawn(self,initial=False):
        a,b,c=hw.sample_star(self.rng,self.clock);self.clock+=hw.STAR_RECORD_CLOCKS
        # Spread depth over the original sparse ground band, not a sky starfield.
        d=1000+a/65535*17000 if initial else 4000+a/65535*16000
        return d,(b/32768-1)*d*.84,-240-c/65535*160
    def update(self,dt,x,y,t,motion=None,step=None):
        # Advance the original PRNG clock even between replenishment reads.
        self.clock=max(self.clock,self.rng.clock,self.epoch+hw.clock_at_ns(round(t*1e9)))
        if motion is not None:motion.camera(self.camera)
        else:
            self.camera.fr=type(self.camera.fr)()
            self.camera.fr.roll(-x/448*.18)
            self.camera.fr.pitch((y+104)/480*.035+max(0.,1-t/1.8)*.055)
        pts=[];previous=[]
        for d,h,v in self.points:
            old=(d,h,v)
            if step is None:d-=dt*2200;h-=x/448*dt*900
            else:d,h=step.point(d,h)
            q=self.camera.world_to_screen((d,h,v))
            if d<450 or q is None or abs(q[0])>570 or q[1]<-600:
                pts.append(self.spawn());previous.append(None)
            else:pts.append((d,h,v));previous.append(old)
        self.points=pts;self.previous_points=previous
    def draw(self,dl,points=None,cam=None):
        for p in self.points if points is None else points:
            q=(self.camera if cam is None else cam).world_to_screen(p)
            if q and abs(q[0])<=512 and -576<=q[1]<=576:
                dl.dot(round(q[0]),round(q[1]),7,112/255)

class Flight:
    def __init__(self,wave=1,score=0,jedi_dip=0xea,sound=None,start_bonus=0):
        self.board=None
        self.knight=False
        self.start_bonus=start_bonus
        self.sound=sound
        self.progress=waves.Progress(wave,(jedi_dip >> 2) & 3)
        self.score=score
        self.damage=Shields(2+(jedi_dip & 3))
        self.jedi=jedi.Jedi(jedi_dip)
        self.jedi_warning=False
        self.first_probe_sound=False  # $4CDE is reset at $67F5 only
        self.targets=[jedi.starting_target(wave)]*4
        self.st_kills=0
        self.yoke=yoke.Yoke()
        self.x=0
        self.y=-104
        self.last_wave=None
        self._start_wave()

    @property
    def wave(self):
        return self.progress.wave

    def next_wave(self):
        """$7274 -> $6B55 -> $6B8F. Keep this flight and its audio owner."""
        if self.game_over or self.falcon is None or self.falcon.stage!='complete':
            return
        self.last_wave=(self.wave & 255,self.score)  # $4BF3..$4BF7
        self.progress=self.progress.following()
        self.targets=waves.next_targets(self.targets)
        self.start_bonus=0
        self.damage.lost.clear()
        if self.jedi.stage!=1:self.jedi.stage=0
        rng=self.ground.rng
        rng.advance_to(max(rng.clock,self.ground.epoch+hw.clock_at_ns(round(self.t*1e9))))
        self._start_wave(rng)
        self.phase_audio()

    def _start_wave(self,rng=None):
        self.falcon=None
        self.audio_phase=None
        self.full_audio=False
        self.dead_audio_age=0.
        self.dead_audio_played=False
        self.probots,self.walkers_remaining=self.targets[:2]
        self.motion=FlightMotion()
        self.ground=Ground(rng)
        self.probe_field=ProbeField()
        self.t=self.acc=0.
        self.render_previous=None
        self.world_origin=(128.,0.)
        self.cx=self.cy=self.elapsed=0.
        self.trigger=Trigger()
        self.laser_aim=(0,-104)  # $48A3/$48A5, retained between trigger windows
        self.hits=self.fragment_slot=self.impacts=0
        self.bursts=[]
        self.transmissions=[]
        self.meter=Meter()
        self.transmission_hits=0
        self.transmission_clock=0.
        self.fireballs=[]
        self.fireball_hits=0
        self.test_fireballs=False
        self.next_enemy_fire=0.
        self.projectile_repeat_warning=False
        self.probe_fire_clock=0.
        self.probe_fire_ticks=self.probe_shots_launched=0
        self.probe_difficulty=self.transmission_difficulty=self.progress.hardness
        self.phase="probes"
        self.phase_start=0.
        self.award_time=None
        self.walker_field=WalkerField()
        self.walker_shots_launched=0
        self.walker_fire_clock=0.
        self.walker_difficulty=self.progress.hardness
        self.next_walker_fire=float('inf')
        self.last_walker_shooter=None
        self.generator=generator.Generator()
        self.practice=False
        self.walker_award_time=None
        self.cable_stock=self.cables=self.cable_hits=0
        self.cable_prompt=self.cable_held=False
        self.bolo=None
        self.trick_count=self.trick_bonus=0
        self.trick_time=None

    @property
    def shields(self):return self.damage.count
    @property
    def game_over(self):return self.damage.dead
    @property
    def jedi_letters(self):return self.jedi.letters
    def award_letter(self,phase):
        # Quota kills increment their target and pay $5000. The survival
        # path at $71CB goes straight to the common letter routine.
        points=self.jedi.award(phase)
        if phase==3:points-=jedi.LETTER_AWARD
        else:self.targets[phase]+=1
        self.score+=points
        self.emit_sound(0x14 if self.jedi.letters==3 else 0x07)
        if self.jedi.mask==15:
            self.knight=True
            self.emit_sound(0x2A);self.jedi_warning=False
    def emit_sound(self,command):
        if self.sound is not None:self.sound(command)
    def emit_commands(self,commands):
        for command in commands:self.emit_sound(command)
    def audio_random_byte(self):
        # Read at current host hardware-clock position, without modifying state.
        return hw.output(self.ground.rng.state)
    def phase_audio(self):
        if self.audio_phase==self.phase:return
        self.audio_phase=self.phase
        if self.phase=="probes":self.emit_commands(audio_cues.probe_intro(self.wave))
        elif self.phase=="walkers":self.emit_commands(audio_cues.walkers_intro(self.jedi.timer))
        elif self.phase=="hideout":self.emit_commands(audio_cues.hideout_intro())
        elif self.phase=="falcon":self.emit_commands(audio_cues.falcon_intro(self.jedi.timer))
    def take_hit(self):
        if self.jedi.protected:return
        if self.damage.damage(self.t):
            self.impacts+=1;self.motion.impact();self.emit_sound(audio.SHIELD_HIT)
            if self.shields==1 and not self.game_over:self.emit_commands((0x13,0x04))
            if self.game_over:self.emit_sound(0x13)
    def enter_walkers(self):
        self.render_previous=None
        if self.jedi.stage!=1:self.jedi.stage=0
        self.phase="walkers";self.phase_start=self.t;self.projectile_repeat_warning=False
        self.probe_field.objects.clear();self.transmissions.clear();self.fireballs.clear();self.bursts.clear();self.fragment_slot=0;self.trigger.clear()
        self.walker_field.start(self.world_origin,self.motion.world_yaw,self.ground.rng)
        self.walker_field.random_pair=self.probe_field.random_pair
        self.generator=generator.Generator();self.practice=False;self.walker_award_time=None;self.walkers_remaining=self.targets[1]
        # Bank 1 $8E78 counts ST kills. Bank 0 $956B consumes the prior total.
        self.cables=self.cable_stock=initial_stock(self.st_kills)
        self.st_kills=0
        self.cable_prompt=False
        self.bolo=None;self.cable_hits=0;self.trick_count=0;self.trick_bonus=0;self.trick_time=None
        self.walker_shots_launched=0;self.walker_fire_clock=0.;self.walker_difficulty=self.progress.hardness;self.next_walker_fire=self.t;self.last_walker_shooter=None
    def practice_walkers(self,offset=0):
        """Diagnostic single walker, centred or offset for steering practice."""
        self.enter_walkers()
        self.practice=True
        self.walker_field.objects=[Walker('at',22000,offset,math.pi)]
        self.walker_field.next_spawn=float('inf')
        self.next_walker_fire=float('inf')
    def practice_jedi(self):
        self.practice_walkers()
        self.jedi.mask=7;self.jedi.stage=2;self.jedi.selected=2
        self.walker_field.objects[0].depth=12000
        self.walkers_remaining=1
    def enter_hideout(self):
        self.phase="hideout";self.phase_start=self.t;self.render_previous=None
        self.walker_field.objects.clear();self.walker_field.hit_effects.clear()
        self.fireballs.clear();self.bursts.clear();self.transmissions.clear();self.bolo=None
        self.trigger.clear()

    def advance(self,dt,x,y,fire=False,cable=False):
        if self.game_over:
            self.dead_audio_age+=max(0.,dt)
            if not self.dead_audio_played and self.dead_audio_age>=8*DT:
                self.dead_audio_played=True;self.emit_sound(0x1B if self.phase=="falcon" else 0x1A)
            return
        self.phase_audio()
        cable_tap=cable and not self.cable_held;self.cable_held=cable
        dt=max(0.,dt);self.elapsed+=dt;self.yoke.request(x,y)
        self.acc+=dt
        if self.phase in ("escape","falcon"):
            falcon.advance(self,fire,(x,y))
            return
        while self.acc>=DT or (self.phase=="hideout" and self.acc+1e-10>=DT):
            self.render_previous=Snapshot.capture(self)
            self.acc=max(0.,self.acc-DT);self.t+=DT;self.phase_audio()
            if self.phase=="hideout" or (self.phase=="probes" and self.t<=40*DT+1e-10):
                # $6C17 calls $8157 (flags only), not $8403 (decrement).
                self.jedi.display_tick()
            else:self.jedi.advance(DT)
            if 0<(self.jedi.timer>>8)<0x60 and not self.jedi_warning:
                self.emit_sound(0x50);self.jedi_warning=True
            self.x,self.y=self.yoke.advance(DT)
            step=self.motion.advance(DT,self.yoke.x.position>>8,self.yoke.y.position>>8,flight_timing.period(self.phase,self.t-self.phase_start,self.meter.full,self.practice))
            # Original signed world words, integrated with the approved host
            # transport. Preserve sub-unit fractions for smooth movement.
            yaw=self.motion.world_yaw-step.turn
            c,s=math.cos(yaw),math.sin(yaw)
            dxw=step.dx*c-step.dy*s;dyw=step.dx*s+step.dy*c
            self.world_origin=tuple((a-b+32768)%65536-32768 for a,b in zip(self.world_origin,(dxw,dyw)))
            # Lagged cockpit displacement, based on prior SW yoke implementation.
            dx,dy=yoke.cockpit_shift(self.x,self.y)
            self.cx+=(dx-self.cx)*.35;self.cy+=(dy-self.cy)*.35
            self.ground.update(DT,self.x,self.y,self.t,self.motion,step)
            if self.phase=="walkers":
                if not self.jedi.stage and self.t-self.phase_start>=60*flight_timing.WALKER_ACTIVE:
                    self.jedi.stage=2
                if self.generator.position==400:self.walker_field.quota={"st":-1,"at":-1}
                self.walker_field.update(DT,self.x,self.t-self.phase_start,self.ground.camera,step=step,world_yaw=self.motion.world_yaw,origin=self.world_origin,difficulty=self.walker_difficulty)
                if self.walker_field.aim_tick and self.walker_field.body_counter!=128:
                    if self.trigger.active:self.laser_aim=(self.x,self.y)
                    ax,ay=self.laser_aim
                    self.walker_field.candidates(self.ground.camera,ax*Q*SX,ay*Q*SY,observe=self.emit_sound)
                self.ground.clock=max(self.ground.clock,self.ground.rng.clock)
                while self.trick_count<self.walker_field.trick_passes:
                    self.trick_count+=1;self.trick_bonus=jedi.trick_value(self.trick_bonus)
                    self.score+=self.trick_bonus;self.trick_time=self.t;self.emit_sound(audio.TRICK_AWARD)
                    self.generator.reward(self.walkers_remaining>0)
                self.advance_bursts(DT,step)
                self.update_walker_fire(step)
                # $9006 is reached only when the caught walker's height
                # decrement underflows; score was awarded at contact.
                for w in self.walker_field.completed_collapses:
                    self.emit_sound(audio.AT_AT_DESTROYED);self.add_destruction(w)
                    if self.bolo is not None and self.bolo.caught_walker is w:self.bolo=None
                for _ in range(self.walker_field.proximity(self.ground.camera,int(self.elapsed/FIELD))):
                    self.emit_sound(audio.WALKER_PROXIMITY)
                if self.bolo is not None:
                    self.bolo.advance(DT,self.x,step=step)
                    if self.bolo.hit:
                        from game.walkers import AT_BASE
                        e=next((e for e in self.walker_field.hit_effects if e.walker is self.bolo.caught_walker),None)
                        if e is not None and e.raw_height!=0x2000:self.bolo.sync_caught(e.raw_height,AT_BASE)
                    else:self.check_cable_contact()
                    if self.bolo is not None and not self.bolo.active:
                        # $962D..$964A: first uncaught expiry with stock left.
                        if not self.bolo.hit and self.cables and not self.cable_prompt and self.generator.position<400:
                            self.emit_sound(0x09)
                            self.cable_prompt=True
                        self.bolo=None
                remaining=self.generator.remaining
                self.generator.advance(DT)
                if self.generator.remaining<remaining:
                    self.emit_commands(audio_cues.generator_damage(self.generator.remaining,self.wave,self.cables<self.cable_stock))
                if self.game_over:break
                if self.generator.complete and not self.practice and not self.walker_field.hit_effects:self.enter_hideout()
                continue
            if self.phase=="hideout":
                if self.t-self.phase_start+1e-10>=hideout.DURATION:
                    falcon.begin(self)
                    falcon.advance(self,fire,(x,y))
                    return
                continue
            if self.meter.full and self.t-self.meter.received[-1]>=mission.FULL_TO_WALKERS:
                self.enter_walkers()
                continue
            if self.meter.full:self.probe_field.next_spawn=float('inf');self.probe_field.quota=-1
            prior=list(self.probe_field.objects)
            self.probe_field.update(DT,self.x,self.t,self.ground.rng,self.ground.clock,step=step,height=self.motion.height,wave=self.wave,motion=self.motion)
            # The original normal probe close-region routine $891C selects
            # retreat, not damage. Do not invent a shield loss when a slot
            # retires. Keep the old explicit diagnostic-object compatibility.
            for p in prior:
                if p.entry is None and p.depth<=850 and p not in self.probe_field.objects and abs(p.lateral)<45:
                    self.take_hit()
            self.update_probe_fire(step)
            if self.game_over:break
            # Independent transmissions continue after their source droid is hit.
            for signal in self.transmissions:
                signal.update(DT,self.x,step=step,read=self.projectile_random)
                if signal.escaped(self.ground.camera):
                    signal.alive=False;self.meter.receive(self.t);self.emit_sound(audio.TRANSMISSION_RECEIVE)
                    if self.meter.full and not self.full_audio:
                        self.full_audio=True
                        # Later-wave choice uses the current hardware RNG byte without advancing its clock.
                        self.emit_commands(audio_cues.probe_full(self.wave,self.audio_random_byte()))
            self.transmissions=[s for s in self.transmissions if s.alive]
            self.transmission_clock+=DT
            while self.transmission_clock+1e-10>=tx.LAUNCH_PERIOD:
                self.transmission_clock-=tx.LAUNCH_PERIOD
                for probe in self.probe_field.objects:
                    if probe.entry is None:probe.transmission_cooldown=max(0,probe.transmission_cooldown-1)
                    if self.meter.full or probe.transmission_cooldown or not tx.eligible(self.ground.camera,probe,self.probe_field.frame,self.wave):continue
                    occupied={s.slot for s in self.transmissions if s.alive}
                    slot=next((j for j in range(tx.SLOTS) if j not in occupied),None)
                    if slot is None:continue
                    mode=tx.launch_mode(self.projectile_random())
                    probe.transmitted=True;probe.transmission_cooldown=tx.launch_cooldown(self.transmission_difficulty,self.projectile_random())
                    self.transmissions.append(Transmission(probe,slot,mode,self.motion.world_yaw))
                    self.emit_sound(audio.TRANSMISSION_LAUNCH)
            self.advance_bursts(DT,step)
        if not self.game_over:
            if cable_tap and self.phase=="walkers":self.launch_cable()
            self.trigger.advance(dt,fire,(self.cx,-640+self.cy),(self.x,self.y),self.on_fire)
    def add_destruction(self,obj):
        from game.fragment_motion import next_slot
        burst=DestructionBurst(obj,int(self.elapsed/FIELD),self.motion.world_yaw,self.ground.rng,self.ground.clock)
        self.ground.clock=max(self.ground.clock,burst.rng_clock)
        allocated=[]
        for _,path in burst.fragments:
            self.fragment_slot=next_slot(self.fragment_slot)
            # Original circular allocation overwrites the selected slot, even
            # when its previous record is still alive.
            for old in self.bursts:
                if isinstance(old,DestructionBurst):
                    old.fragments=tuple((i,p) for i,p in old.fragments if i!=self.fragment_slot)
            allocated.append((self.fragment_slot,path))
        burst.fragments=tuple(allocated)
        self.bursts.append(burst)
    def advance_bursts(self,dt,step):
        for burst in self.bursts:burst.advance(dt,self.x,step=step)
        self.bursts=[burst for burst in self.bursts if burst.alive]
    def launch_cable(self):
        if self.game_over or self.phase!="walkers" or self.cables<=0 or self.bolo is not None:return False
        target=(self.x*Q*SX,self.y*Q*SY)
        self.cables-=1;self.bolo=Bolo(self.ground.camera,target)
        self.emit_sound(audio.CABLE_LAUNCH)
        self.check_cable_contact()
        return True
    def check_cable_contact(self):
        if self.bolo is None or self.bolo.hit:return
        w=self.walker_field.cable_hit(self.ground.camera,self.bolo)
        if w is not None:
            self.cable_hits+=1;self.emit_sound(audio.CABLE_CONTACT);self.walker_killed(w,cable=True)
    def walker_killed(self,w,cable=False):
        if w.kind=="st":self.st_kills=min(50,self.st_kills+1)
        if not cable:self.emit_sound(audio.AT_AT_DESTROYED if w.kind=='at' else audio.AT_ST_DESTROYED)
        self.score+=(75 if w.kind=='at' else 50)*(10 if self.walkers_remaining==0 else 1)
        if not cable:self.add_destruction(w)
        self.generator.reward(self.walkers_remaining>0)
        if self.walkers_remaining>0:
            self.walkers_remaining-=1
            if self.walkers_remaining==0:
                self.walker_award_time=self.t;self.award_letter(1)
    def projectile_impact(self):
        # Bank 1 $94CE–$94EB: Hoth repeat-hit speech ($13,$19),
        # once per mission, with positive remaining shields. The native
        # hit-motion counter approximates the original $488A hit-active flag.
        if not self.jedi.protected and self.shields>0 and self.motion.hit and not self.projectile_repeat_warning:
            self.projectile_repeat_warning=True;self.emit_commands((audio.SPEECH_SKIP,0x19))
        self.take_hit()
    def update_probe_fire(self,step=None):
        cam=self.ground.camera
        # Retain compatibility for explicitly injected legacy test fireballs.
        for shot in self.fireballs:
            if isinstance(shot,ProbeProjectile):
                shot.update_native(DT,cam,step)
                if shot.impact_candidate(cam,horizontal_delta(self.motion.matrix,self.yoke.x.position>>8)[0]):
                    shot.explode(cam,impact=True);self.projectile_impact()
            else:
                shot.update()
                if step is not None:shot.pos=(*map(round,step.vector(shot.pos[0],shot.pos[1]-step.dy)),shot.pos[2])
                if shot.arrived():shot.alive=False;self.take_hit()
        self.fireballs=[s for s in self.fireballs if s.alive]
        if self.game_over:return
        # $6C8B..$6CEA. The active-phase counter starts after 40 intro
        # updates. Transmission reloads and projectile gates use different RAM.
        if self.t>40*DT+1e-10 and not self.meter.full:
            self.probe_fire_clock+=DT
        while self.probe_fire_clock>=flight_timing.PROBE_ACTIVE-1e-10:
            self.probe_fire_clock-=flight_timing.PROBE_ACTIVE
            self.probe_fire_ticks+=1
            if self.probe_fire_ticks==20 and not self.jedi.stage:self.jedi.stage=2
            self.probe_difficulty,self.transmission_difficulty=waves.probe_indices(
                self.probe_fire_ticks,self.probots,self.probe_difficulty,self.transmission_difficulty)
        # $915F is a draw-pass gate, whereas $8F9A decrements at the
        # probe update. The native host draw check runs once per DT.
        for p in sorted(self.probe_field.objects,key=lambda p:p.slot if p.slot is not None else 99):
            if p.slot is None:continue
            pos=(p.depth,p.lateral,p.height)
            if p.cannon_cooldown or not probe_view.cannon(probe_view.relative_view(cam,pos)):continue
            self.launch_probe_projectile(p)
        if self.test_fireballs and self.t>=self.next_enemy_fire:
            # B remains an optional forced-shot diagnostic, using the correct
            # artwork and the same pool. Normal game never depends on this.
            targets=[p for p in self.probe_field.objects if 2000<p.depth<10000 and not getattr(p,'fired',False)]
            occupied={s.slot for s in self.fireballs if isinstance(s,ProbeProjectile)}
            slot=next((i for i in range(5,-1,-1) if i not in occupied),None)
            if targets and slot is not None:
                p=min(targets,key=lambda p:p.depth);p.fired=True
                self.next_enemy_fire=self.t+1.6;self.add_probe_projectile(p,slot,(0,0))
    def projectile_random(self):
        self.ground.clock=max(self.ground.clock,self.ground.rng.clock)+18
        return self.ground.rng.read(self.ground.clock)
    def add_probe_projectile(self,p,slot,jitter):
        self.fireballs.append(ProbeProjectile((p.depth,p.lateral,p.height),slot,jitter))
        self.probe_shots_launched+=1;self.emit_sound(audio.CANNON)
    def launch_probe_projectile(self,p):
        occupied={s.slot for s in self.fireballs if isinstance(s,ProbeProjectile)}
        p.cannon_cooldown,slot=pp.launch_gate(self.probe_difficulty,self.projectile_random(),occupied)
        if slot is None:return False
        jitter=pp.spread(self.probe_difficulty,self.projectile_random(),self.projectile_random)
        self.add_probe_projectile(p,slot,jitter);return True
    def launch_walker_projectile(self,w):
        occupied={s.slot for s in self.fireballs if isinstance(s,wp.WalkerProjectile) and s.alive}
        w.cannon_cooldown,slot=wp.allocate(self.walker_difficulty,occupied,self.projectile_random)
        if slot is None:return False
        jitter=pp.spread(self.walker_difficulty,self.projectile_random(),self.projectile_random)
        shot=wp.WalkerProjectile(w.fire_origin(),slot,w.kind,jitter,AT_VERTICAL_SCALE if w.kind=='at' else None)
        shot.muzzle_side=w.cannon_side
        self.fireballs.append(shot)
        if w.kind=='at':w.cannon_side=not w.cannon_side
        self.last_walker_shooter=w;self.walker_shots_launched+=1;self.emit_sound(audio.WALKER_CANNON)
        return True
    def update_walker_fire(self,step=None):
        cam=self.ground.camera
        for shot in self.fireballs:
            if isinstance(shot,wp.WalkerProjectile):
                shot.update_native(DT,cam,step)
                if shot.impact_candidate(cam,horizontal_delta(self.motion.matrix,self.yoke.x.position>>8)[0]):
                    shot.explode(cam,impact=True);self.projectile_impact()
            else:
                # Compatibility for explicitly injected old diagnostic objects.
                shot.update(DT)
                if step is not None:shot.pos=(*step.vector(shot.pos[0],shot.pos[1]-step.dy),shot.pos[2])
                if shot.arrived():
                    shot.alive=False
                    if shot.threatens(cam):self.projectile_impact()
        self.fireballs=[shot for shot in self.fireballs if shot.alive]
        if self.game_over or self.t<self.next_walker_fire:return
        # Cooldown belongs to the walker record update, not a separate
        # nominal .14s clock. The native draw gate still follows the current
        # adapter view and is evaluated once per host step with an update.
        for w in sorted(self.walker_field.objects,key=lambda w:(w.kind!='st',w.slot if w.slot is not None else 99)):
            n=w.update_ticks;w.update_ticks=0
            if not n:continue
            for _ in range(n):w.cannon_cooldown=wp.decrement(w.cannon_cooldown)
            if w.cannon_cooldown==0 and wp.eligible(cam,w):
                self.launch_walker_projectile(w)
    def on_fire(self,bolt):
        if self.game_over or self.phase in ("escape","falcon"):return
        if self.phase=="hideout":
            self.emit_sound(audio.HOTH_LASER)
            return
        self.emit_sound(audio.HOTH_LASER)
        from game import targeting as target
        cam=self.ground.camera
        self.laser_aim=bolt.target
        x,y=bolt.target; x*=Q*SX;y*=Q*SY
        # Each ROM class has a separate closest-depth latch. Do not mutate
        # any object until the final bank-3 arbitration has selected one.
        projectile=None
        for shot in sorted(self.fireballs,key=lambda s:getattr(s,'slot',0)):
            d=target.projected_depth(cam,shot.pos)
            if d is not None and shot.hit(cam,x,y):
                projectile=target.latch(projectile,target.Candidate(d,shot))
        if self.phase=="walkers":
            primary,secondary=self.walker_field.candidates(cam,x,y)
        else:
            primary=self.probe_field.candidate(cam,x,y);secondary=None
            for signal in sorted(self.transmissions,key=lambda s:s.slot):
                d=target.projected_depth(cam,signal.native(signal.positions[0]))
                if d is not None and signal.hit(cam,x,y):
                    secondary=target.latch(secondary,target.Candidate(d,signal))
        chosen=target.resolve(primary,secondary,projectile)
        if chosen is None or not chosen.kill:return
        if chosen is projectile:
            shot=chosen.obj
            if isinstance(shot,ProbeProjectile):shot.explode(cam)
            else:
                self.fireballs.remove(shot)
                self.bursts.append(EnergyBurst(shot.pos,int(self.elapsed/FIELD)))
            self.score+=3;self.fireball_hits+=1;self.emit_commands((audio.CANNON_STOP,audio.PROJECTILE_HIT));return
        if self.phase=="walkers":
            w=chosen.obj;self.walker_field.remove_hit(w);self.walker_killed(w);return
        if chosen is secondary:
            signal=chosen.obj;signal.intercept()
            self.score+=5;self.transmission_hits+=1
            if not any(s.state=="flight" for s in self.transmissions):self.emit_sound(audio.TRANSMISSION_STOP)
            self.emit_sound(audio.PROJECTILE_HIT);return
        p=chosen.obj;self.probe_field.objects.remove(p)
        if not self.first_probe_sound:
            self.first_probe_sound=True;self.emit_sound(0x05)
        self.score+=250 if self.award_time is not None else 25
        self.probots=max(0,self.probots-1);self.hits+=1
        self.emit_sound(audio.PROBE_DESTROYED)
        if self.probots==0 and self.award_time is None:
            self.award_letter(0);self.award_time=self.t
        self.add_destruction(p)
    def display(self,smooth=False,trace=None):
        d=vg.DisplayList()
        r=RenderState(self,self.render_previous if smooth and not self.game_over else None,self.acc/DT)
        # Optional diagnostics annotate the *same* submitted vectors, not a
        # second render or a later simulation snapshot.
        def mark(label,obj=None):
            if trace is not None:trace.mark(label,d,obj)
        if self.phase in ("escape","falcon"):
            common=hud_segments(self.t,self.wave,self.score,self.shields,damage=self.damage,
                                phase=self.phase,jedi_display=self.jedi.display_active,space=self.falcon,board=self.board)
            falcon.display(self,d,r,mark,common,cursor_segments(*r.cursor))
            if trace is not None:trace.finish(self,r,d)
            return d
        self.ground.draw(d,r.points,r.cam)
        mark('snowfield')
        if self.phase=="walkers":
            drawables=[r.obj(w) for w in self.walker_field.objects]+[r.effect(e) for e in self.walker_field.hit_effects]
            for w in sorted(drawables,key=lambda w:w.walker.depth if hasattr(w,'walker') else w.depth,reverse=True):
                w.draw(d,r.cam,field=int(self.elapsed/FIELD));mark('walker_hit' if hasattr(w,'walker') else 'walker',w)
        elif self.phase=="probes":
            for p in sorted((r.obj(p) for p in self.probe_field.objects),key=lambda p:p.depth,reverse=True):
                p.draw(d,r.cam,allow_transmission=not self.meter.full);mark('probe',p)
        for signal in self.transmissions:
            obj=r.obj(signal);obj.draw(d,r.cam,int(self.elapsed/FIELD));mark('transmission',obj)
        for shot in self.fireballs:
            obj=r.obj(shot);obj.draw(d,r.cam,int(self.elapsed/FIELD));mark('enemy_projectile',obj)
        for burst in self.bursts:
            obj=r.obj(burst);obj.draw(d,r.cam,int(self.elapsed/FIELD));mark('destruction',obj)
        if self.phase=="hideout":
            age=min(self.t-self.phase_start,(hideout.STATES-1)*hideout.PERIOD)
            for a,b,c,e,col,z in hideout.segments(age):d.line(a*SX,b*SY,c*SX,e*SY,col,z/255)
            mark('hideout')
        for a,b,c,e,col,z in hud_segments(self.t,self.wave,self.score,self.shields,self.probots,self.meter,self.damage,self.phase,self.phase_start,self.award_time,self.walkers_remaining,self.cables,self.trick_bonus,None if self.trick_time is None else self.t-self.trick_time,self.generator,self.walker_award_time,self.jedi.display_active,board=self.board,defeated=self.game_over):
            d.line(a*SX,b*SY,c*SX,e*SY,col,z/255)
        mark('hud')
        if self.game_over:
            for a,b,c,e,col,z in hud.game_over(self.dead_audio_age):d.line(a*SX,b*SY,c*SX,e*SY,col,z/255)
            mark('game_over')
            if trace is not None:trace.finish(self,r,d)
            return d
        for a,b,c,e,col,z in self.jedi.segments(self.t):
            if col and z:d.line(a*SX,b*SY,c*SX,e*SY,col,z/255)
        mark('jedi')
        cx,cy=r.cockpit if smooth else (round(self.cx),round(self.cy))
        for a,b,c,e,col,z in (*cursor_segments(*r.cursor),*cockpit_segments(cx,-640+cy)):
            d.line(a*SX,b*SY,c*SX,e*SY,col,z/255)
        mark('reticle_and_cockpit')
        self.trigger.draw(d);mark('player_lasers')
        if self.bolo is not None:
            obj=r.obj(self.bolo);obj.draw(d,r.cam,int(self.elapsed/FIELD));mark('tow_cable',obj)
        if trace is not None:trace.finish(self,r,d)
        return d

def preview(t=0):
    f=Flight();f.advance(max(0,t),0,-104);return f.display()
