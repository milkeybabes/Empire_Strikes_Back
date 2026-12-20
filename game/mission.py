"""First Hoth mission completion and walker HUD handoff.
Message strings/positions from original ESB 136031-203.1kl, and timing
from the supplied wave-one MAME capture. Message cadence remains capture-based.
Flight and Jedi own the live score and letter transitions.
"""
from game.hud import Q, text
from game.jedi import TRICK_DISPLAY_UPDATES, TRICK_DISPLAY_PERIOD
from game.instructions import line

# Observed display submission timestamps, not CPU event times.
FULL_TO_WALKERS = 43.10323544969235 - 36.00429298938199
FULL_WARNING_START = 41.12837764546152 - 36.00429298938199
FULL_WARNING_END = 42.688757275089586 - 36.00429298938199
BONUS_TARGET=6
JEDI_AWARD=5000

MESSAGES={
 'intro':('IMPERIAL PROBOTS SEARCHING FOR REBELS',-440,4),
 'shoot':('SHOOT PROBOTS AND THEIR TRANSMISSIONS',-440,7),
 'partial':('PARTIAL TRANSMISSION SENT TO EMPIRE',-416,4),
 'full':('EMPIRE LAUNCHING TROOPS TO HOTH',-368,4),
 'walkers':('IMPERIAL WALKERS ATTACKING POWER GENERATOR',-500,4),
 'eye':('SHOOT RED EYE OR USE TOW CABLE ON LEGS',-452,7),
 'eye_only':('SHOOT RED EYE WITH LASERS',-296,7),
 'generator_damage':('PARTIAL GENERATOR DAMAGE',-284,4),
 'evacuate':('REBELS EVACUATING HIDEOUT',-296,4),
 'award':('5,000 POINTS AND JEDI LETTER AWARDED',-428,7),
}
def message(kind,t=0):
    s,x,c=MESSAGES[kind]
    if kind=='award':
        # ROM selects a special colour mode ($16); actual cadence unverified.
        yield from line(s,x,336,1+int(t/.12)%7,112)
    else:yield from text(s,x,336,c)

def probe_message(t,remaining,meter=None,award_time=None):
    if award_time is not None and t-award_time<3.0:
        yield from message('award',t-award_time);return
    if meter and meter.full:
        age=t-meter.received[-1]
        if FULL_WARNING_START<=age<FULL_WARNING_END:
            yield from message('full');return
    if meter and meter.received and not meter.full and t>=5.56:
        if 1.28<=t-meter.received[-1]<3.9:
            yield from message('partial');return
    if t<3.3158:yield from message('intro');return
    if 5.5588<=t<9.1103:yield from message('shoot');return
    yield from text(str(remaining),-163,336,7)
    yield from text('SHOOT',-292,336,7)
    yield from text('PROBOTS FOR BONUS',-92,336,7)

# Original walker power-generator panel (AVG $298A..$29DE).
FRAME=((-400,238,-400,313),(-400,313,400,313),(400,313,400,238),(400,238,-400,238))
RAIL=((-170,268,-200,268),(-200,268,-200,283),(-200,283,-170,283),(-130,283,-70,283),(-30,283,30,283),(70,283,130,283),(170,283,200,283),(200,283,200,268),(200,268,170,268),(130,268,70,268),(30,268,-30,268),(-70,268,-130,268))
# Each of four generator modules from $29E6..$2A04. x relative to centre.
MODULE=((-10,252,10,252,96),(10,252,15,267,80),(15,267,15,297,80),(15,297,10,312,80),(10,312,-10,312,96),(-10,312,-15,297,80),(-15,297,-15,267,80),(-15,267,-10,252,80),(-10,252,-10,312,96),(10,312,10,252,96))
DOTS=((-7,0,-5,5),(-5,5,0,7),(0,7,5,5),(5,5,7,0),(7,0,5,-5),(5,-5,0,-7),(0,-7,-5,-5),(-5,-5,-7,0))
# Original scanner marker routines: $334C (white line), $336A (small
# yellow octagon), $3392 (large yellow/red octagon). The fourth state has
# no endpoint decoration. Wave-one sweep spans 18.86272 s in the capture.
SCAN_DURATION=18.86272
SCAN_STEPS=140
SCAN_STEP=5.75
SCAN_FIELD=SCAN_DURATION/(SCAN_STEPS*4)
LARGE_DOTS=((-14,0,-10,15),(-10,15,0,21),(0,21,10,15),(10,15,14,0),(14,0,10,-15),(10,-15,0,-21),(0,-21,-10,-15),(-10,-15,-14,0))

def scanner_state(t):
    """Native timed sweep. Original display workload varies; average cadence
    and position step are calibrated, not a decoded generator state machine.
    """
    field=int(max(0,t)/SCAN_FIELD+1e-9)
    step=min(SCAN_STEPS,field//4)
    x=400 if step==SCAN_STEPS else min(400,-400+int(step*SCAN_STEP))
    return x,field%4,1+(6+field)%7

def scanner_segments(scan,shape=2,color=2,alarm=False):
    for y in (238,313):
        if shape==0:
            yield ((scan-7)*Q,y*Q,(scan+7)*Q,y*Q,7,223)
        elif shape in (2,3):
            for a,b,c,d in DOTS if shape==2 else LARGE_DOTS:
                yield ((scan+a)*Q,(y+b)*Q,(scan+c)*Q,(y+d)*Q,4 if alarm else 6,168 if alarm else 223)
        if y==238:yield (scan*Q,238*Q,scan*Q,313*Q,color,168 if alarm else 112)

# Original 13 visible vectors: ROM latch 0 $C026, AVG $2A0E..$2A52.
# Coordinates are local to the module centre and panel baseline, and the
# original uses SCAL $71xx, STAT $61(2*fade). All strokes use z=7.
DAMAGE_MODEL=((0,7,10,22),(10,22,15,15),(15,15,10,7),(10,7,5,15),
              (0,15,-5,22),(-5,22,5,37),(5,45,0,52),(0,52,-10,37),
              (-10,37,-5,30),(0,37,-5,45),(-10,45,0,60),
              (-5,67,-15,52),(-5,52,-10,60))

def generator_damage_segments(remaining,fade):
    if not (0<=remaining<4 and 0<fade<=127):return
    x=150-100*remaining;scale=(255-fade)/512
    for a,b,c,d in DAMAGE_MODEL:
        yield x*Q+a*scale,238*Q+b*scale,x*Q+c*scale,238*Q+d*scale,1,7*(2*fade)//8

def walker_panel(scan=-400,shape=2,color=2,alarm=False,remaining=4,fade=0):
    for v in FRAME:yield (*[p*Q for p in v],1,112)
    for v in RAIL:yield (*[p*Q for p in v],7,64)
    for x in (150,50,-50,-150)[:remaining]:
        for a,b,c,d,z in MODULE:yield ((a+x)*Q,b*Q,(c+x)*Q,d*Q,1,z)
    yield from generator_damage_segments(remaining,fade)
    yield from scanner_segments(scan,shape,color,alarm)

def walker_hud(t,walkers=6,cables=4,trick_bonus=0,trick_age=None,generator=None,hideout=False,award_age=None):
    # Target counter is initialized from the original difficulty table.
    z=max(112,216-7*int(max(0,t)/.18))
    for v in text('WALKERS',248,432,4):yield (*v[:5],z)
    for v in text(str(walkers),312,384,4):yield (*v[:5],z)
    if hideout:return
    scan,shape,color=scanner_state(t)
    if generator is None:
        yield from walker_panel(scan,3 if scan==400 else shape,4 if scan==400 else color,scan==400)
    else:
        alarm=generator.hold>0
        yield from walker_panel(generator.position,3 if alarm else shape,4 if alarm else color,alarm,generator.remaining,generator.fade)
    if trick_bonus and trick_age is not None and 0<=trick_age<TRICK_DISPLAY_UPDATES*TRICK_DISPLAY_PERIOD:
        # First captured award starts at -368,200; right-align later awards
        # to the same numeric end. Original message at $D6DB (latch 0).
        value=f'{trick_bonus:,}';width=sum(4 if c==',' else 24 for c in value)
        yield from text(value,-268-width,200,6)
        yield from text('BONUS POINTS FOR TRICK FLYING',-260,200,6)
    else:yield from text(f'{cables} TOW CABLES',-140,200,7)
    # Original text/position; repeating message schedule is a preview.
    if award_age is not None and 0<=award_age<3.0:
        yield from message('award',award_age)
    elif generator is None:
        yield from message('walkers' if t<3.5 or int(t/3.5)%2==0 else 'eye' if cables else 'eye_only')
    elif generator.message==0x3e:
        yield from text(str(walkers),-163,336,7)
        yield from text('SHOOT',-308,336,7)
        yield from text('WALKERS FOR BONUS',-92,336,7)
    else:
        kind={0x3a:'walkers',0x3b:'eye' if cables else 'eye_only',0x3c:'eye_only',0x3d:'generator_damage',0x3f:'evacuate',0x40:'evacuate'}.get(generator.message,'walkers')
        yield from message(kind)
