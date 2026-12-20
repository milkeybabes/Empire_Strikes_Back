"""Native walkers: original ST leg vertices and ROM body/head topology.
Original AT and ST local legs and movement kernels; host projection, spawn and hit rules remain partial.
No frame replay.
"""
import json, math
from pathlib import Path
from game import vg, targeting, bolo
from game.math3d import Camera, NEAR
ROOT=Path(__file__).resolve().parent.parent/'assets'
A=json.loads((ROOT/'walker_assets.json').read_text())
P=json.loads((ROOT/'walker_pose.json').read_text())['poses']
MODELS={int(k):v['points'] for k,v in A['models'].items()}
OPS={k:v['operations'] for k,v in A['draw'].items()}

def turn(p,a):
    x,y,z=p;c,s=math.cos(a),math.sin(a)
    return x*c-y*s,x*s+y*c,z

# Stage 02AT: original AT-ST local vertices, mode-6 travel and head yaw.
# Native variable cadence and camera mapping remain adapters.
from game import st_articulation, st_motion, st_view, at_articulation, at_motion
ST_TICK=.09752  # shared nominal walker update, median captured interval
ST_PERIOD=ST_TICK*st_articulation.PERIOD
ST_GROUND=-320.0
# Original planted foot model Z is -1024. Keep the native snow plane.
ST_BASE=ST_GROUND+1024

def st_leg_pose(i,age,slot=0):
    phase=int(max(0.,age)/ST_TICK+1e-9)%st_articulation.PERIOD
    return st_articulation.leg_vertices(slot,i,phase)

# AT-AT pose advances by the original 80-update cycle. This host time
# adapter is the median captured interval (8 video fields), not a CPU clock.
AT_TICK=ST_TICK
AT_PERIOD=AT_TICK*at_articulation.PERIOD
# Original bank 0 $88F1 moves only world X, 51 units per update.
AT_HEADING=math.pi
AT_GROUND=-320.0
AT_BASE=3770.0
AT_VERTICAL_SCALE=1.0
AT_VIEW_BOUNDS=(-512,512,-576,576)

def _center(points):
    return tuple(sum(p[k] for p in points)/len(points) for k in range(3))

def at_phase(age):
    return int(max(0.,age)/AT_TICK+1e-9)%at_articulation.PERIOD

def at_leg_pose(i,age,slot=0,body_drop=0):
    return at_articulation.leg_vertices(slot,i,at_phase(age),0x2000-round(2*body_drop))

def leg_pose(kind,i,age,slot=0,body_drop=0):
    return st_leg_pose(i,age,slot) if kind=='st' else at_leg_pose(i,age,slot,body_drop)

def st_head_vertices(phase):
    # $8A3F: second $1C rotation, signed phase shifted right once.
    from game.hoth_original import transform60
    rows=st_view.body_basis(st_motion.s8(phase)>>1)
    return [transform60(p,rows) for p in MODELS[17]]

def geometry(kind,age,body_drop=0,st_slot=0,st_phase=0,at_head=None):
    if kind=='st':
        for i in range(2):yield st_leg_pose(i,age,st_slot),OPS['stleg'],84/255
        head=st_head_vertices(st_phase)
        yield head,OPS['st'],84/255
        yield head,OPS['st_detail'],112/255
    else:
        # ROM projection destination $4E05 is slot 1, $4E6E is slot 22.
        body=[(0,0,0)]+MODELS[23]
        yield body,OPS['at'],84/255
        for i in range(4):
            leg=leg_pose(kind,i,age,st_slot,body_drop)
            yield leg,OPS['atleg'],84/255
        # $8B82 original Q14 yaw and pitch; original record head anchor words.
        head=[(0,0,0)]*22+at_motion.head_vertices(MODELS[24],at_head if at_head is not None else at_motion.initial_head(st_slot))
        yield head,OPS['athead'],84/255
        yield head,OPS['at_detail'],112/255

class Walker:
    def __init__(self,kind,depth,lateral,heading,age=0.):
        self.kind=kind;self.depth=depth;self.lateral=lateral;self.heading=heading;self.age=age
        self.trick_entry=False;self.trick_awarded=False;self.slot=None;self.wrap_serial=0
        self.cannon_side=False;self.update_ticks=0
        self.cannon_cooldown=8 # original bank 0/1 record U+3 initialization
        self.body_drop=0.;self.proximity_flash=False;self.flash_field=0
        self.st_steering=None;self.st_clock=0.;self.st_counter=None;self.st_view=None
        self.at_head=None;self.at_clock=None;self.at_counter=None;self.at_view=at_motion.View()
    def update(self,dt,x,step=None,*,world_yaw=0.,random_pair=None,cam=None,origin=(0,0),difficulty=2):
        if self.kind=='st':
            # Source state 6 travel is in absolute arcade XY. The current
            # host world uses the negative of those axes; camera yaw is still
            # continuous. Seed angle from the existing deployment adapter.
            old_yaw=world_yaw-(step.turn if step is not None else 0.)
            if self.st_steering is None:
                angle=round((math.pi-self.heading-old_yaw)*256/math.tau)&255
                slot=self.slot if self.slot in (0,1,2) else 0
                self.st_steering=st_motion.Steering(angle,st_motion.PHASE_SEEDS[slot],0)
                self.st_counter=int(self.age/ST_TICK+1e-9)&255
                self.st_clock=max(0.,self.age-int(self.age/ST_TICK+1e-9)*ST_TICK)
            self.age+=dt
            if step is not None:
                self.depth,self.lateral=step.point(self.depth,self.lateral)
                self.heading-=step.turn
            else:
                self.depth-=dt*2200;self.lateral-=dt*x/448*900
            from game.enemy_scheduler import ticks
            n,self.st_clock=ticks(self.st_clock,dt,ST_TICK)
            self.update_ticks=n
            for _ in range(n):
                # $B5C5 consumes two PRNG reads. The previous draw-derived
                # flags feed the next steering update; host cadence is provisional.
                b=random_pair()[1] if random_pair is not None else 0
                self.st_steering=st_motion.steer(self.st_steering,self.st_view.flags if self.st_view else 0,self.st_view.head_sign if self.st_view else 0,b)
                dx,dy=st_motion.displacement(self.st_steering.angle)
                dx,dy,_=turn((-dx,-dy,0),-world_yaw)
                self.depth+=dx;self.lateral+=dy
                target=math.pi-self.st_steering.angle*math.tau/256-world_yaw
                self.heading+=math.atan2(math.sin(target-self.heading),math.cos(target-self.heading))
                self.st_counter=(self.st_counter+1)&255
                if cam is not None:self.update_st_view(cam,world_yaw,origin)
            if cam is not None and not n:self.update_st_view(cam,world_yaw,origin)
            return
        if self.at_head is None:
            self.at_head=at_motion.initial_head(self.slot if self.slot in (0,1,2) else 0)
        if self.at_clock is None:
            self.at_counter=at_phase(self.age)
            self.at_clock=max(0.,self.age-int(self.age/AT_TICK+1e-9)*AT_TICK)
        self.age+=dt
        if step is not None:
            self.depth,self.lateral=step.point(self.depth,self.lateral)
            self.heading-=step.turn
        else:
            self.depth-=dt*2200;self.lateral-=dt*x/448*900
        from game.enemy_scheduler import ticks
        n,self.at_clock=ticks(self.at_clock,dt,AT_TICK)
        self.update_ticks=n
        for _ in range(n):
            # Original fixed world-X travel, not travel along the head yaw.
            dx,dy=at_motion.position(0,0)
            dx,dy,_=turn((-dx,-dy,0),-world_yaw)
            self.at_counter=(self.at_counter+1)%at_articulation.PERIOD
            self.depth+=dx;self.lateral+=dy
            a,b,*_=random_pair() if random_pair is not None else (0,0)
            v=self.at_view
            self.at_head=at_motion.steer(self.at_head,v.flags,v.pitch_sign,v.yaw_sign,a,b)
            if cam is not None:self.update_at_view(cam,world_yaw,origin,difficulty)
        if cam is not None and not n:self.update_at_view(cam,world_yaw,origin,difficulty)
    def at_pose(self):
        return self.at_counter if self.at_counter is not None else at_phase(self.age)
    def at_state(self):
        return self.at_head if self.at_head is not None else at_motion.initial_head(self.slot if self.slot in (0,1,2) else 0)
    def update_at_view(self,cam,yaw,origin,difficulty=2):
        from game.hoth_original import q14_rows,s16
        def axis(p):
            x,y,z=turn(p,yaw);return -x,-y,z
        rows=q14_rows(tuple(zip(*(axis(v) for v in (cam.fr.f,cam.fr.r,cam.fr.u)))))
        dx,dy,_=axis((self.depth,self.lateral,0));px,py,_=axis(cam.pos)
        player=(s16(round(origin[0]+px)),s16(round(origin[1]+py)),s16(round(cam.pos[2]+512)))
        point=(s16(round(origin[0]+dx)),s16(round(origin[1]+dy)),0x2000)
        self.at_view=at_motion.evaluate(point,player,rows,self.at_state(),self.at_view,side=self.cannon_side,difficulty=difficulty)
    def update_st_view(self,cam,yaw,origin):
        # Adapter from the continuous host world into absolute arcade RAM
        # axes. Original record height is $0800; the host renderer still
        # uses ST_BASE, so this is not a complete model projection.
        from game.hoth_original import q14_rows,s16
        def axis(p):
            x,y,z=turn(p,yaw);return -x,-y,z
        rows=q14_rows(tuple(zip(*(axis(v) for v in (cam.fr.f,cam.fr.r,cam.fr.u)))))
        dx,dy,_=axis((self.depth,self.lateral,0))
        px,py,_=axis(cam.pos)
        player=(s16(round(origin[0]+px)),s16(round(origin[1]+py)),s16(round(cam.pos[2]+512)))
        point=(s16(round(origin[0]+dx)),s16(round(origin[1]+dy)),0x800)
        old=self.st_view
        self.st_view=st_view.evaluate(point,player,rows,self.st_steering.angle,self.st_steering.phase,old.flags if old else 0,old.head_sign if old else 0)
    def fire_origin(self,side=None):
        # Original cannon local points ($8A77 bank 1 / $8AA5 bank 0).
        # Use the same local model transforms as the current walker renderer;
        # the host world's body height and camera remain adapters.
        from game.hoth_original import transform60
        if self.kind=='st':
            phase=self.st_steering.phase if self.st_steering else 0
            p=transform60((220,0,-105),st_view.body_basis(st_motion.s8(phase)>>1));base=ST_BASE
        else:
            p=at_motion.head_vertices([at_motion.muzzle_point(self.cannon_side if side is None else side)],self.at_state())[0];base=AT_BASE-self.body_drop
        x,y,z=turn(p,self.heading)
        return self.depth+x,self.lateral+y,base+z
    def view_camera(self,cam):
        return cam.with_projection(AT_VERTICAL_SCALE,AT_VIEW_BOUNDS) if self.kind=='at' else cam
    def passed_camera(self,cam):
        """Cull only after all actual visible model vertices pass the near plane.
        Preserve the rear trick gate as well; a centre-depth cutoff is not a
        visibility test.
        """
        if self.depth>0:return False
        for pts,ops,_ in geometry(self.kind,self.at_pose()*AT_TICK if self.kind=='at' else self.age,self.body_drop,self.slot if self.slot in (0,1,2) else 0,at_head=self.at_state() if self.kind=='at' else None):
            for i in {k for a,b,m in ops if m!='move' for k in (a,b)}:
                x,y,z=turn(pts[i],self.heading)
                if cam.to_cam((self.depth+x,self.lateral+y,(AT_BASE-self.body_drop if self.kind=='at' else ST_BASE)+z))[0]>=NEAR:return False
        return True
    def eye_polygon(self,cam):
        if self.kind!='at':return ()
        cam=self.view_camera(cam)
        # Four original head-detail vertices (ROM $CE19 draw routine).
        # Reject the rear view: the panel lies on the head's forward face.
        cx,cy,_=cam.pos
        local=turn((cx-self.depth,cy-self.lateral,0),-self.heading)
        basis=at_motion.head_basis(self.at_state())
        head_relative=(local[0]-at_motion.HEAD_OFFSET[0],local[1]-at_motion.HEAD_OFFSET[1],cam.pos[2]-AT_BASE-at_motion.HEAD_OFFSET[2])
        if sum(v*row[0] for v,row in zip(head_relative,basis))<=0:return ()
        pts=next(pts for pts,ops,_ in geometry('at',self.age,at_head=self.at_state()) if ops is OPS['at_detail'])
        out=[]
        for i in (41,39,38,40):
            x,y,z=turn(pts[i],self.heading)
            q=cam.world_to_screen((self.depth+x,self.lateral+y,AT_BASE+z))
            if q is None:return ()
            out.append(q)
        return out
    def draw(self,dl,cam,color=vg.GREEN,*,hit_flash=False,field=None):
        if self.proximity_flash and not hit_flash:color=1+(self.flash_field if field is None else field)%7;hit_flash=True
        cam=self.view_camera(cam)
        base=AT_BASE-self.body_drop if self.kind=='at' else ST_BASE
        pose_age=(self.at_pose()*AT_TICK if self.kind=='at' else self.st_counter*ST_TICK if self.st_counter is not None else self.age)
        for points,ops,b in geometry(self.kind,pose_age,self.body_drop,self.slot if self.slot in (0,1,2) else 0,self.st_steering.phase if self.st_steering else 0, self.at_state() if self.kind=='at' else None):
            pp=[turn(p,self.heading) for p in points]
            cp=[cam.to_cam((self.depth+x,self.lateral+y,base+z)) for x,y,z in pp]
            # The original eye is a separate four-edge detail, normally red;
            # the capture also shows cycling colours. Exact colour-state
            # selection is pending; keep the target clearly red in this pass.
            col,bright=(vg.RED,96/255) if ops is OPS['at_detail'] and not hit_flash else (color,b)
            for i,j,mode in ops:
                if mode!='move':cam.line_cam(dl,cp[i],cp[j],col,bright)

# Captured successful bolo hit, records 2210–2221. Green legs remain
# visible through +0.118 s, then the original palette advances 3,4,5,6,7,1,2.
# The display samples do not establish exact CPU timing or a complete fall.
AT_HIT_DELAY=.137
AT_FLASH_STEP=.034
AT_FLASH_COLORS=(vg.TURQ,vg.RED,vg.PURPLE,vg.YELLOW,vg.WHITE,vg.BLUE,vg.GREEN)
AT_HIT_VISIBLE=AT_HIT_DELAY+len(AT_FLASH_COLORS)*AT_FLASH_STEP

def at_hit_color(age):
    if age<AT_HIT_DELAY:return vg.GREEN
    i=int((age-AT_HIT_DELAY)/AT_FLASH_STEP)
    return AT_FLASH_COLORS[i] if 0<=i<len(AT_FLASH_COLORS) else None

class WalkerHit:
    """Cable-caught AT-AT: mode 2 ($90D7), fixed world position/pose counter.
    Body height descends by $400 per original update ($88F9). The last
    zero-height state remains until the following decrement invokes death.
    """
    def __init__(self,walker):
        self.walker=walker;self.age=0.;self.acc=0.;self.raw_height=bolo.INITIAL_HEIGHT
        self.finished=False;self.flash=False;self.flash_field=0
    def update(self,dt,x,step=None):
        self.age+=dt;self.acc+=dt
        w=self.walker
        # World X/Y and walk phase stay frozen; transport only the camera.
        if step is not None:w.depth,w.lateral=step.point(w.depth,w.lateral);w.heading-=step.turn
        else:w.depth-=2200*dt;w.lateral-=x/448*900*dt
        while self.acc+1e-10>=bolo.HIT_UPDATE_PERIOD and not self.finished:
            self.acc-=bolo.HIT_UPDATE_PERIOD
            self.raw_height,self.finished=bolo.collapse_tick(self.raw_height)
            w.body_drop=(bolo.INITIAL_HEIGHT-self.raw_height)/2
    @property
    def alive(self):return not self.finished
    def draw(self,dl,cam,field=None):
        if self.alive:self.walker.draw(dl,cam,1+(self.flash_field if field is None else field)%7 if self.flash else vg.GREEN,hit_flash=self.flash,field=field)

class WalkerField:
    def __init__(self):
        self.objects=[];self.hit_effects=[];self.started=False;self.destroyed=0;self.next_spawn=0.;self.spawn_count=0;self.trick_passes=0;self.trick_latch=None
        self.body_counter=0;self.aim_tick=False
        self.allocation_clock=0.;self.motion_clock=0.;self.births={'st':[0]*3,'at':[0]*3};self.quota={'st':3,'at':3}
        self.origin=(128.,0.);self.yaw=0.;self.rng=None;self.rng_clock=0;self.random_pair=(0,0);self.vacated={};self.completed_collapses=[]
    def start(self,origin=(128.,0.),yaw=0.,rng=None):
        self.__init__();self.started=True;self.origin=origin;self.yaw=yaw;self.rng=rng
    def random_byte(self):
        if self.rng is None:
            from game.hardware_rng import HardwareRNG
            self.rng=HardwareRNG();self.rng.write_reset(128,0)
        self.rng_clock=max(self.rng_clock,self.rng.clock)+18
        return self.rng.read(self.rng_clock)
    def random_bytes(self):
        old=self.random_pair;b=self.random_byte();a=self.random_byte();self.random_pair=(a,b)
        return a,b,*old
    @staticmethod
    def wrap(v):return (v+32768)%65536-32768
    def world_relative(self,w):
        a,b,_=turn((w.depth,w.lateral,0),self.yaw)
        return -a,-b
    def world_position(self,w):
        a,b=self.world_relative(w)
        return tuple(int(round(self.wrap(v+o))) for v,o in zip((a,b),self.origin))
    def record_vacancy(self,w):
        if w.slot is not None:
            view=w.st_view if w.kind=='st' else w.at_view
            self.vacated[w.kind,w.slot]=(self.world_position(w),bool(view and view.flags&0x10))
    def allocate(self,kind):
        from game.enemy_scheduler import scan,st_entry,at_entry,ST_SEEDS,AT_SEEDS
        occupied={w.slot for w in self.objects if w.kind==kind and w.slot is not None}
        occupied.update(e.walker.slot for e in self.hit_effects if e.walker.kind==kind and e.walker.slot is not None)
        for w in self.objects:
            if w.kind==kind and w.slot is None:
                free=next((i for i in range(3) if i not in occupied),None)
                if free is not None:occupied.add(free)
        slot=scan([i in occupied for i in range(3)],self.quota[kind],walker=True)
        if slot is None:return
        # The first allocation calls the same entry initializer as a
        # replacement. Its inactive record has visibility bit $10 clear.
        # Preserve the coordinate system when the prior visibility bit is
        # set; otherwise the original initializer resets the origin.
        saved=self.vacated.pop((kind,slot),None)
        prior,visible=saved if saved is not None else (None,False)
        a,b,oa,ob=self.random_bytes()
        if kind=='st':
            rx,ry=st_entry(*(prior if prior is not None else ST_SEEDS[slot]),a,b,visible)
            if visible:rx,ry=(self.wrap(v-o) for v,o in zip((rx,ry),self.origin))
        else:
            extra=self.random_byte() if not visible or not a&128 else 0
            wx,wy=at_entry(*(prior if prior is not None else AT_SEEDS[slot]),a,b,oa,ob,extra,int(round(self.origin[0])),visible)
            rx,ry=(self.wrap(v-o) for v,o in zip((wx,wy),self.origin))
        d,l,_=turn((-rx,-ry,0),-self.yaw)
        # The initial ST angle byte is zero in all three ROM slots. Re-entry
        # record persistence and the original variable CPU clock remain open.
        h=math.pi-self.yaw
        w=Walker(kind,d,l,h);w.slot=slot
        if kind=='st':
            w.st_steering=st_motion.Steering(0,st_motion.PHASE_SEEDS[slot],0)
            w.st_clock=self.motion_clock;w.st_counter=0
        else:
            w.at_head=at_motion.initial_head(slot)
            w.at_clock=self.motion_clock;w.at_counter=0
        self.objects.append(w)
        self.births[kind][slot]+=1;self.spawn_count+=1
    def update(self,dt,x,t,cam=None,step=None,world_yaw=0.,origin=None,difficulty=2):
        cam=Camera() if cam is None else cam
        # ROM $876F–$87EC checks world-space X/Y before moving the objects.
        # Undo the camera's smooth yaw to use the original fixed world axes.
        yaw=world_yaw-(step.turn if step is not None else 0.)
        def relative(w):return turn((w.depth,w.lateral,0),yaw)[:2]
        self.trick_latch,awarded=trick_proximity(
            self.trick_latch,[(w,*relative(w)) for w in self.objects if w.kind=='at'])
        if awarded:self.trick_passes+=1
        self.yaw=world_yaw
        if origin is not None:self.origin=origin
        from game.enemy_scheduler import ticks
        self.aim_tick,self.motion_clock=ticks(self.motion_clock,dt,ST_TICK)
        for w in self.objects:
            w.update(dt,x,step=step,world_yaw=world_yaw,random_pair=self.random_bytes,cam=cam,origin=self.origin,difficulty=difficulty)
            if w.slot is not None and self.quota[w.kind]>0:
                a,b=self.world_relative(w);u,v=self.wrap(a),self.wrap(b)
                if abs(a-u)>1. or abs(b-v)>1.:
                    w.depth,w.lateral,_=turn((-u,-v,0),-self.yaw)
                    w.wrap_serial+=1
        self.completed_collapses=[]
        for effect in self.hit_effects:
            effect.update(dt,x,step=step)
            if not effect.alive:
                self.record_vacancy(effect.walker);self.completed_collapses.append(effect.walker)
        self.hit_effects=[e for e in self.hit_effects if e.alive]
        self.objects=[w for w in self.objects if (w.slot is not None and self.quota[w.kind]>0) or (math.hypot(w.depth,w.lateral)<42000 and (not w.passed_camera(cam) if w.kind=='at' else w.depth>850))]
        from game.enemy_scheduler import ticks
        from game.probe_motion import ENTRY_PERIOD
        n,self.allocation_clock=ticks(self.allocation_clock,dt,ENTRY_PERIOD)
        if not self.started or t<self.next_spawn:n=0
        for _ in range(n):
            self.allocate('st');self.allocate('at')
    def draw(self,dl,cam):
        drawables=self.objects+[e for e in self.hit_effects]
        for w in sorted(drawables,key=lambda w:w.walker.depth if isinstance(w,WalkerHit) else w.depth,reverse=True):w.draw(dl,cam)
    def body_check(self,hit):
        """$8F3C–63. An ineligible or farther slot must skip this call."""
        if self.body_counter&128:return False
        self.body_counter=self.body_counter+1 if hit else 0
        if self.body_counter!=20:return False
        self.body_counter=128
        return True

    def candidates(self,cam,x,y,*,observe=None):
        """Original AT and ST separate hit latches, including opaque head/body.
        Source target points use the current host model projection adapter.
        """
        if observe is None and not (-512<=x<=512 and -576<=y<=388):return None,None
        at=st=None;aim=targeting.raw_screen((x,y))
        for w in sorted(self.objects,key=lambda w:w.slot if w.slot is not None else 99):
            view=w.view_camera(cam);base=AT_BASE-w.body_drop if w.kind=='at' else ST_BASE
            d=targeting.projected_depth(view,(w.depth,w.lateral,base))
            if d is None:continue
            def project(p):
                a,b,c=turn(p,w.heading)
                q=view.world_to_screen((w.depth+a,w.lateral+b,base+c))
                return targeting.raw_screen(q) if q is not None else None
            if w.kind=='at':
                centers=[q for i in (20,21,22,23) if (q:=project(MODELS[23][i])) is not None]
                body=targeting.at_body_accept(centers,aim,d)
                if observe is not None and (at is None or d<at.depth):
                    # $89B8 bounds and strict depth gate at $8EE1.
                    z,u,v=view.to_cam((w.depth,w.lateral,base))
                    if 16<d<16384 and max(abs(u),abs(v))<z and self.body_check(body):
                        observe(0x03)
                if body:
                    at=targeting.latch(at,targeting.Candidate(d,w,False))
                p=at_motion.head_vertices([MODELS[24][20]],w.at_state())[0]
                q=project(p)
                if q is not None and targeting.at_head_accept(q,aim,d):
                    at=targeting.latch(at,targeting.Candidate(d,w,False))
                if targeting.host_eye_accept(w.eye_polygon(cam),x,y):
                    at=targeting.latch(at,targeting.Candidate(d,w),inclusive=True)
            else:
                pts=st_head_vertices(w.st_steering.phase if w.st_steering else 0)
                centers=[q for i in (16,17) if (q:=project(pts[i])) is not None]
                if targeting.st_body_accept(centers,aim,d):
                    st=targeting.latch(st,targeting.Candidate(d,w,False))
                # $8A77 calls the four-point face test only when facing.
                phase=st_motion.s8(w.st_steering.phase)>>1 if w.st_steering else 0
                heading=w.heading+phase*math.tau/256
                dx,dy=cam.pos[0]-w.depth,cam.pos[1]-w.lateral
                face=[project(pts[i]) for i in (12,13,14,15)]
                if dx*math.cos(heading)+dy*math.sin(heading)>0 and all(q is not None for q in face):
                    if targeting.st_face_accept(face,aim):
                        st=targeting.latch(st,targeting.Candidate(d,w),inclusive=True)
        return at,st
    def remove_hit(self,w):
        self.record_vacancy(w);self.objects.remove(w);self.destroyed+=1
    def hit(self,cam,x,y):
        c=targeting.resolve(*self.candidates(cam,x,y),None)
        if c is None or not c.kill:return None
        self.remove_hit(c.obj);return c.obj

    @staticmethod
    def knees(w,cam):
        # $904E is invoked on the local knee center before triangle offsets.
        # Use the original $5078/$507A/$507C local words; world/camera adapter
        # and final contact scheduling remain provisional.
        view=w.view_camera(cam)
        for i in range(4):
            p=turn(at_articulation.knee_point(w.slot if w.slot in (0,1,2) else 0,i,w.at_pose(),0x2000-round(2*w.body_drop)),w.heading)
            q=(w.depth+p[0],w.lateral+p[1],AT_BASE+p[2]-w.body_drop)
            c=view.to_cam(q)
            if c[0]>NEAR and abs(c[1])<c[0] and abs(c[2])<c[0]:yield q

    def cable_hit(self,cam,shot):
        """Original two-axis swept contact gate; no screen-reticle kill.
        Bolo has its own traveling position. Use fixed world axes for the
        gate, not banked screen coordinates; native knee/velocity transforms
        still approximate the original matrix processor.
        """
        if not shot.active or shot.hit:return None
        v=turn(shot.velocity,self.yaw)[:2]
        for w in sorted(self.objects,key=lambda w:(w.slot is None,w.slot or 0)):
            if w.kind!='at':continue
            for q in self.knees(w,cam):
                delta=turn((q[0]-shot.center[0],q[1]-shot.center[1],0),self.yaw)[:2]
                if bolo.contact(tuple(map(round,delta)),tuple(map(round,v))):
                    shot.catch(w,q);w.proximity_flash=False;self.objects.remove(w);self.destroyed+=1
                    self.hit_effects.append(WalkerHit(w));return w
        return None

    def proximity(self,cam,field):
        """$891A/$8D18 -> $913C: close AT-AT palette and $32 cue.
        Host depth conversion (half-scale) and render cadence remain adapters.
        Return one cue per eligible object; do not emit from drawing code.
        """
        cues=0
        for w in self.objects:
            if w.kind=='at':
                close=any(0<cam.to_cam(q)[0]/2<0x280 for q in self.knees(w,cam))
                w.proximity_flash=close
            else:
                # Bank 1 $8990–$89AC: projected depth and player-height gates,
                # set record bit 7 and issue $32. Screen visibility is adapted.
                d,h,v=cam.to_cam(w.fire_origin());visible=d>0 and abs(h)<d and abs(v)<d
                close=visible and d/2<0x380 and cam.pos[2]+0x200<0xa76
                w.proximity_flash=close or (w.proximity_flash and visible)
            w.flash_field=field
            if close:cues+=1
        for e in self.hit_effects:
            w=e.walker;dx,dy=self.world_relative(w)
            e.flash=within(dx,dy,TRICK_OUTER) or any(0<cam.to_cam(q)[0]/2<0x280 for q in self.knees(w,cam))
            e.flash_field=field
            if e.flash:cues+=1
        return cues


def polygon_hit(poly,x,y,tolerance=5.):
    """Hit the projected eye, not the surrounding head/body. Preview tolerance."""
    if len(poly)!=4:return False
    crosses=[];nearest=float('inf')
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        dx,dy=c-a,d-b;den=dx*dx+dy*dy
        crosses.append(dx*(y-b)-dy*(x-a))
        u=max(0.,min(1.,((x-a)*dx+(y-b)*dy)/den)) if den else 0.
        nearest=min(nearest,math.hypot(x-a-u*dx,y-b-u*dy))
    area=abs(sum(a*d-b*c for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1])))
    return (area>1e-6 and (all(v>=0 for v in crosses) or all(v<=0 for v in crosses))) or nearest<=tolerance

# Slapstic bank 0 $876F–$87EC. The original holds one object pointer in
# $4C3F, not a once-per-object flag. The signed subtract/COM convention
# is preserved, including the one-unit negative boundary asymmetry.
TRICK_INNER=(2000,1000)
TRICK_OUTER=(3000,1500)

def rom_magnitude(n):
    n=(int(round(n))+32768)%65536-32768
    return ~n if n<0 else n

def within(x,y,limits):
    return rom_magnitude(x)<limits[0] and rom_magnitude(y)<limits[1]

def trick_proximity(latch,objects):
    if latch is not None:
        for obj,x,y in objects:
            if obj is latch and within(x,y,TRICK_OUTER):return latch,False
        latch=None
    for obj,x,y in objects:
        if within(x,y,TRICK_INNER):return obj,True
    return None,False
