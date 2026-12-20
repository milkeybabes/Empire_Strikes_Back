"""ESB original probe-droid vertex data and drawing topology, native 3D.
Initial entry coordinates and state-2 movement use ROM-derived arithmetic.
Horizontal state dispatch and pursuit use decoded ROM kernels; timing,
visibility, vertical motion and exact model projection remain partial.
Body angles and shared mutable appendage geometry use original kernels.
"""
import json, math
from pathlib import Path
from game import vg, probe_motion as pm, probe_appendages as pa
A=json.loads((Path(__file__).resolve().parent.parent/'assets'/'probot_assets.json').read_text())
MODELS={int(k):v['points'] for k,v in A['models'].items()}
OPS={k:v['operations'] for k,v in A['draw'].items()}
# Lower generator addresses projection slots 1..18 and 20..25. The two
# tables are independently transformed; the origin and last lower vertex
# occupy the other slots. The upper generator addresses slots 0..17.

def model_rotation(angle):
    # B4C2 -> PROM $1C, original table and rounded Q14 matrix.
    from game.hoth_original import rotate_xy_q14
    from game.bolo import sin_word
    return rotate_xy_q14(((16384,0,0),(0,16384,0),(0,0,16384)),sin_word(angle),sin_word(angle+64))


def geometry(age=0.,near=False,transmission_ready=False,*,lower_angle=0,upper_angle=0,alt_counter=0,appendages=None):
    from game.hoth_original import transform50
    lower_basis=model_rotation(lower_angle);upper_basis=model_rotation(upper_angle)
    # $909A: model 4 rotates by +$0B; $90CC model 5 uses the
    # original unrotated camera and the +$0D altitude-counter word.
    # All local points remain in the existing host model/world scale.
    lower=[(0,0,0)]+[transform50(p,lower_basis) for p in MODELS[4]]+[(x,y,z+alt_counter) for x,y,z in MODELS[5]]
    upper=[transform50(p,upper_basis) for p in MODELS[6]]
    yield lower,OPS['lower'],vg.GREEN
    yield upper,OPS['upper'],vg.WHITE if transmission_ready else vg.GREEN
    yield upper,OPS['detail'],vg.RED
    # Original shared vertex deformation; the $9125 draw selection and
    # exact projection remain pending. Retain the existing four/eight LOD.
    ids=range(9,17) if near else (9,10,11,12)
    for i in ids:
        yield (list(map(tuple,MODELS[i])) if appendages is None else appendages[i-9]),OPS['appendage'],vg.GREEN

class Probot:
    def __init__(self,depth,lateral,age=0.,rear=False):
        self.depth=depth;self.lateral=lateral;self.age=age;self.transmitted=False
        self.rear=rear;self.velocity=(6500.,0.) if rear else (-250.,0.)
        self.entered_front=not rear
        self.slot=None;self.entry=None;self.entry_clock=0.;self.entry_from=None;self.entry_to=None
        self.rom_z=512;self.alt_counter=0;self.alt_descending=False;self.height=-10.;self.height_from=-10.;self.height_to=-10.
        self.cannon_cooldown=8 # original record offset +3 initialized to $08
        self.transmission_cooldown=8 # original offset +$14
        self.lower_angle=0;self.lower_spin=3;self.upper_angle=0;self.upper_rate=0;self.upper_target=0
        self.appendages=None
        self.rom_state=2;self.target=(0,0);self.active=True;self.was_behind=False;self.rom_ticks=0
    def update(self,dt,x,step=None):
        if step is not None:
            self.age+=dt
            vx,vy=self.velocity
            self.depth,self.lateral=step.point(self.depth+vx*dt,self.lateral+vy*dt)
            if self.rear:self.velocity=step.vector(vx,vy)
            if self.depth>850:self.entered_front=True
            return
        self.age+=dt
        if self.rear:
            self.depth+=dt*(self.velocity[0]-2200);self.lateral+=dt*(self.velocity[1]-x/448*900)
            if self.depth>850:self.entered_front=True
            return
        old=self.depth;self.depth-=dt*2450
        self.lateral*=max(0.,self.depth)/old
        self.lateral-=x/448*dt*900
    def begin_entry(self,slot,xy,yaw):
        self.slot=slot;self.lower_angle,self.lower_spin=pm.INITIAL[slot][:2];self.entry=xy;self.entry_from=xy;self.entry_to=xy
        self.entry_clock=0.;self.entry_pose(xy,yaw)
        self.was_behind=self.depth<=0;self.entered_front=self.depth>850
    def entry_pose(self,xy,yaw):
        c,s=math.cos(yaw),math.sin(yaw);a,b=xy
        self.depth=-a*c-b*s;self.lateral=a*s-b*c
    def advance_entry(self,dt,yaw,dx,dy,read,height=512,quota=5,wave_index=0,phase_count=0,appendage_tick=None,matrix=None,frame=None,absolute_scale=pm.ENTRY_PERIOD/.14):
        self.age+=dt
        remaining=dt
        c,s=math.cos(yaw),math.sin(yaw)
        # Approximate original inverse view matrix using the smooth host yaw.
        if matrix is None:matrix=((-round(c*16384),round(s*16384),0),(-round(s*16384),-round(c*16384),0),(0,0,16384))
        def visible(x,y):
            from game.hoth_original import transform50
            from game.probe_view import flags
            q=transform50((pm.s16(x)>>1,pm.s16(y)>>1,pm.s16(self.rom_z-height)>>1),matrix)
            return bool(flags(q,phase_count,wave_index)&0x10)
        def choose():
            if self.rom_state==0:return
            # $88A7 consumes an extra random byte for the later random table.
            vis=visible(*self.entry)
            r=read()[3] if quota>=0 and (self.rom_state==9 or vis) and phase_count>=150 else 0
            self.rom_state=pm.select_state(self.rom_state,vis,phase_count,wave_index,quota,r)
            raw=read()
            if self.rom_state in (5,6,7,8,9,10):
                self.target=pm.init_target(self.rom_state,*self.entry,raw,height,matrix)
            elif self.rom_state in (3,11):
                self.entry=pm.retreat_seed(*self.entry)
        while remaining>1e-10 and self.active:
            if self.entry_clock<1e-10:
                self.entry_from=self.entry
                self.rom_ticks+=1
                self.lower_angle,self.upper_angle,self.upper_rate,self.upper_target,self.alt_descending=pm.angular_step(
                    self.lower_angle,self.lower_spin,self.upper_angle,self.upper_rate,self.upper_target,self.alt_descending,read()[0])
                self.alt_counter,self.alt_descending=pm.altitude_counter(self.alt_counter,self.alt_descending)
                # $88F5 random gate; global frame count supplied by field.
                if pm.random_gate(phase_count if frame is None else frame,read()[0]):choose()
                a,b=self.entry;tx,ty=self.target
                sx,sy=(round(dx*absolute_scale),round(dy*absolute_scale)) if self.rom_state==4 else (dx,dy)
                spin=self.upper_angle
                state,a,b,tx,ty,again,self.active=pm.state_step(self.rom_state,a,b,tx,ty,sx,sy,visible(a,b),-1 if spin&128 else 1)
                self.rom_state=state;self.entry=(a,b);self.target=(tx,ty)
                if again and self.active:choose()
                if self.rom_state!=0:
                    self.rom_z=pm.altitude_step(self.rom_z,self.alt_counter)
                self.height_from=self.height;self.height_to=-10.+self.rom_z-512
                # $891C close region; state 4 uses absolute world coordinates in ROM.
                if self.active and self.rom_state not in (0,4) and pm.inside(*self.entry,512):
                    self.rom_state=3
                    self.entry=pm.retreat_seed(*self.entry)
                if appendage_tick is not None:appendage_tick()
                # $8F9A-$8FB6: both active record timers decrement on each probe update.
                self.cannon_cooldown=max(0,self.cannon_cooldown-1)
                self.transmission_cooldown=max(0,self.transmission_cooldown-1)
                self.entry_to=self.entry;self.entry=self.entry_from
            use=min(remaining,pm.ENTRY_PERIOD-self.entry_clock)
            self.entry_clock+=use;remaining-=use
            if self.entry_clock>=pm.ENTRY_PERIOD-1e-10:
                self.entry=self.entry_to;self.entry_clock=0.
        u=self.entry_clock/pm.ENTRY_PERIOD
        xy=tuple(a+pm.s16(b-a)*u for a,b in zip(self.entry_from,self.entry_to)) if self.entry_clock else self.entry
        self.entry_pose(xy,yaw)
        self.height=self.height_from+(self.height_to-self.height_from)*u if self.entry_clock else self.height_to
        self.was_behind|=self.depth<=0
        self.rear=self.was_behind
        if self.depth>850:self.entered_front=True
        # Transmission objects remain on their existing world adapter. Do not
        # derive their velocity from the pursuit's camera-relative displacement.
        self.velocity=(-250.,0.)
    def model_geometry(self,near=False,transmission_ready=False):
        return geometry(self.age,near,transmission_ready,lower_angle=self.lower_angle,upper_angle=self.upper_angle,alt_counter=self.alt_counter,appendages=self.appendages)
    def draw(self,dl,cam,allow_transmission=True):
        # Model's X axis is forward, Y lateral, Z vertical, as in SW.
        # Body height and advance are visual calibration only.
        for points,ops,col in self.model_geometry(self.depth<3800,allow_transmission and self.transmission_cooldown<4):
            cp=[cam.to_cam((self.depth+x,self.lateral+y,self.height+z)) for x,y,z in points]
            for i,j,mode in ops:
                if mode=='move':continue
                # AVG drawing routine uses vertex-dependent intensity.
                # Until its original calculation is identified, use a
                # bounded depth-facing preview intensity, not a fixed outline.
                if mode=='full':bright=84/255
                else:
                    facing=(points[i][0]+points[j][0])/120
                    bright=max(24,min(144,84+60*facing))/255
                    if col==vg.RED:bright*=.65
                cam.line_cam(dl,cp[i],cp[j],col,bright)

class ProbeField:
    """Independent deterministic flight preview, with provisional player hits."""
    def __init__(self):
        self.objects=[];self.next_spawn=2.;self.count=0;self.yaw=0.;self.frame=0;self.frame_clock=0.;self.allocation_clock=0.;self.quota=5;self.random_pair=(0,0)
        self.slot_angles={}
        self.appendage_records=pa.initialize([MODELS[i] for i in range(9,17)])
    def update(self,dt,x,t,rng,clock,step=None,height=512,wave=1,motion=None):
        # The native world uses the opposite sign convention to the ROM.
        # Convert the smooth motion back to nominal original command deltas.
        if step is not None:
            c,s=math.cos(self.yaw),math.sin(self.yaw)
            dx=round(-(step.dx*c-step.dy*s)*.14/dt) if dt else 0
            dy=round(-(step.dx*s+step.dy*c)*.14/dt) if dt else 0
            self.yaw+=step.turn
        else:dx,dy=-512,round(-x/448*448)
        matrix=None
        if motion is not None:
            from game.flight_camera import camera_rows
            matrix=camera_rows(motion.matrix,motion.bank,0,motion.residue)
            dx,dy=motion.command_delta
        if self.count:self.frame_clock+=dt
        while self.frame_clock>=pm.ENTRY_PERIOD:
            self.frame_clock-=pm.ENTRY_PERIOD;self.frame+=1
        clk=max(clock,rng.clock)
        def read():
            nonlocal clk
            old=self.random_pair
            # Original $B5C5 copies $4852/53 to $4854/55, then reads B,
            # followed by A. Preserve that rolling byte pair, not four
            # independently generated random reads.
            clk+=18;b=rng.read(clk)
            clk+=18;a=rng.read(clk)
            self.random_pair=(a,b)
            return a,b,*old
        def appendage_tick():
            self.appendage_records=pa.step(self.appendage_records,read)
        from game.enemy_scheduler import ticks
        # next_spawn is an initial phase eligibility gate (also used by diagnostics),
        # never a per-enemy delay. Preserve the existing nominal update cadence.
        n,self.allocation_clock=ticks(self.allocation_clock,dt,pm.ENTRY_PERIOD)
        if t<self.next_spawn:n=0
        for _ in range(n):
            occupied={p.slot for p in self.objects if p.slot is not None}
            slot=pm.allocation_slot([i in occupied for i in range(pm.SLOTS)],self.quota)
            if slot is not None:
                hi,lo,_,_=read()
                p=Probot(0,0);p.begin_entry(slot,pm.boundary(hi,lo),self.yaw)
                if slot in self.slot_angles:
                    p.lower_angle,p.upper_angle,p.upper_rate,p.upper_target=self.slot_angles[slot]
                self.objects.append(p);self.count+=1
        # $877C allocates before $87C1 visits active records in slot order.
        for p in sorted(self.objects,key=lambda p:p.slot if p.slot is not None else 99):
            if p.entry is not None:
                p.advance_entry(dt,self.yaw,dx,dy,read,round(height),self.quota,wave-1,self.frame,appendage_tick,matrix=matrix,absolute_scale=pm.ENTRY_PERIOD/(motion.period if motion is not None else .14))
                self.slot_angles[p.slot]=(p.lower_angle,p.upper_angle,p.upper_rate,p.upper_target)
            else:p.update(dt,x,step=step)
        self.objects=[p for p in self.objects if (p.active if p.entry is not None else (p.depth>850 if not p.rear else p.age<12. and math.hypot(p.depth,p.lateral)<48000 and (not p.entered_front or p.depth>60)))]
        mesh=pa.points(self.appendage_records)
        for p in self.objects:
            if p.entry is not None:p.appendages=mesh
    def candidate(self,cam,x,y):
        from game import targeting as t
        if not (-512<=x<=512 and -576<=y<=288):return None
        best=None;aim=t.raw_screen((x,y))
        for p in sorted(self.objects,key=lambda p:p.slot if p.slot is not None else 99):
            d=t.projected_depth(cam,(p.depth,p.lateral,p.height))
            if d is None:continue
            for pts,ops,_ in p.model_geometry():
                if ops is not OPS['lower'] and ops is not OPS['upper']:continue
                a,b,c=pts[19];q=cam.world_to_screen((p.depth+a,p.lateral+b,p.height+c))
                if q is not None and t.probe_accept(t.raw_screen(q),aim,d,ops is OPS['upper']):
                    best=t.latch(best,t.Candidate(d,p))
        return best
    def hit(self,cam,x,y):
        c=self.candidate(cam,x,y)
        if c is None:return None
        self.objects.remove(c.obj);return c.obj
    def draw(self,dl,cam):
        for p in sorted(self.objects,key=lambda p:p.depth,reverse=True):p.draw(dl,cam)
