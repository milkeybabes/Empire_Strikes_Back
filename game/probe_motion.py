"""ESB Slapstic bank 2: five probe records and incoming-state arithmetic.

$8634..866B seeds five records, $8684..86C6 starts an approach,
$8954..898C and $8A02..8A3D update state 2. Horizontal state kernels, selector and target constructors are separated
from the native visibility, timing, altitude and render adapters.
"""
from game.fragment_motion import s16
from game.hoth_original import transform60

SLOTS=5
RECORD_BASE=0x49D2
RECORD_SIZE=26
RECORD_END=0x4A54
# $866C: original per-slot angle, spin byte, opposite-angle seed, unused byte.
INITIAL=((0x33,0x03,0xAA,0),(0x10,0xFD,0x55,0),(0x27,0x03,0x56,0),
         (0x5A,0xFD,0xA9,0),(0x45,0x03,0xA3,0))
ENTRY_PERIOD=.07314  # nominal early phase adapter; not a CPU constant


def initial_record(slot):
    """Relevant initialized bytes at $8634; other bytes are not cleared here."""
    a,b,c,_=INITIAL[slot]
    return {0:0,1:0,3:8,4:4,9:2,10:0,11:a,12:b,13:0,14:0,19:c,20:8}


def boundary(a,b):
    """$8684: relative boundary coordinate from the new $4852/$4853 pair.
    ASLB doubles the low byte; its carry selects whether the high byte
    is masked with $3F or ORed with $C0. The original high-byte sign
    selects which coordinate lies on the $8000 boundary.
    """
    a&=255;b&=255
    high=(a|0xc0) if b&128 else (a&0x3f)
    other=s16((high<<8)|((b<<1)&255))
    return (other,-32768) if a&128 else (-32768,other)


def incoming(x,y,dx,dy):
    """State 2 ($8A02), after relative-coordinate normalization ($8E54).
    Mathbox $86 at $8954: truncate signed Q14 products toward -infinity.
    The final signed shift is the original four-ASR chain at $B2D5.
    Inputs are signed 16-bit words; output is signed 16-bit coordinates.
    Does not perform state-change tests or flag writes.
    """
    distance=(((x if x>=0 else ~x)+(y if y>=0 else ~y))&65535)>>2
    def axis(v,d):
        v=s16(v-((distance*d)>>14))
        return s16(v+(s16(-v)>>4))
    return axis(x,dx),axis(y,dy)


def pursuit(x,y,tx,ty,dx,dy):
    """$898D / $8C62: state 6/9 horizontal update, conditional on target.
    The state selector and target construction are defined below.
    """
    distance=(((x if x>=0 else ~x)+(y if y>=0 else ~y))&65535)>>2
    tx=s16(tx-((distance*dx)>>14));ty=s16(ty-((distance*dy)>>14))
    def axis(v,target):
        d=s16(target-v)>>4
        while not -1024<=d<=1024:d>>=1
        return s16(v+d)
    return axis(x,tx),axis(y,ty),tx,ty

# $8873 / $888B / $889F, Slapstic 2. State numbers below name the
# corresponding init routines, not invented probabilities.
UPDATE_ROUTINES=(0x89d2,0x89db,0x8a02,0x8a5f,0x89f0,0x8b4b,0x8c62,0x8d16,0x8da8,0x8c62,0x8e1d,0x8abe)
INIT_ROUTINES=(0x89d6,0x89fd,0x8a3e,0x89eb,0x8b07,0x8bd4,0x8cd6,0x8d86,0x8c14,0x8dd2)
EARLY_ROUTINES=(0x89eb,0x8d86,0x8c14,0x8dd2)
INIT_STATES=(1,2,3,4,5,6,7,8,9,10)


def magnitude(v):
    """6809 COMA/NEGB/SBCA $FF absolute word, interpreted unsigned."""
    return abs(s16(v))


def inside(x,y,limit):
    return magnitude(x)<limit and magnitude(y)<limit


def select_state(state, visible, phase_count, wave_index, quota, random_byte=0):
    """$88A7: choose initializer; RNG consumed by caller at original call sites.
    State 0 returns without action. For >=150, table index is floor(10*r/256).
    """
    if state==0:return 0
    if quota<0:return 11
    if state!=9 and not visible:return 9
    if phase_count<150:return (4,8,9,10)[wave_index&3]
    return INIT_STATES[(10*(random_byte&255))>>8]


def allocation_slot(active,quota):
    """$877C: scan from the beginning; allocate at most one empty record."""
    from game.enemy_scheduler import scan
    return scan(active,quota)


def random_gate(frame,byte):
    """$88F5: random transition only on every fourth frame and low bits zero."""
    return (frame&3)==0 and (byte&7)==0


def target9(a,b,c,d,height,matrix):
    """$8C14: original MUL chain followed by PROM command $60.
    Matrix is view-to-world rows (Q14), translation cancels in
    $8C54..$8C61 when the player origin is subtracted again.
    The caller supplies original Q14 view-to-world rows.
    """
    a,b,c,d=(v&255 for v in (a,b,c,d))
    # 6809 MUL leaves the high byte in A; the next MUL uses that A.
    depth=s16(((a*b)>>8)*32+512+height)
    side=((depth&65535)>>8)*c
    if d&128:side=-side
    return transform60((depth,side,0),matrix[:2],(0,0))


def target_reached(x,y,tx,ty):
    # $8CB0: BHI after subtract $0200 (inclusive boundary).
    return magnitude(s16(x-tx))<=512 and magnitude(s16(y-ty))<=512


def retreat(x,y,shift=3,limit=0x4000):
    """$8A5F and $8ABE: expand signed position, checking overflow."""
    if magnitude(x)>=limit or magnitude(y)>=limit:return None
    a,b=x+(x>>shift),y+(y>>shift)
    if not (-32768<=a<=32767 and -32768<=b<=32767):return None
    return a,b


def target6(a,b,c,d,height):
    def axis(a,b):
        n=s16(((a*b)>>8)*32+512+height)
        return s16(-n if a&128 else n)
    return axis(a,b),axis(c,d)


def target5(x,y,a,b,c,d):
    distance=max(256,(((x>>8 if x>=0 else ~(x>>8))+(y>>8 if y>=0 else ~(y>>8)))&255)*2)
    return tuple(s16((s16(v)*distance)>>14) for v in ((a<<8)|b,(b<<8)|c))


def target10(x,y,a,b,c,d):
    v=-1024 if a&128 else 1024
    # $5000 stays +$0400, even when the selected axis step is negative.
    offset=8*(c&255)-1024
    return (s16(x+v),s16(y+offset)) if not b&128 else (s16(x+offset),s16(y+v))


def init_target(state,x,y,random_bytes,height,matrix):
    a,b,c,d=random_bytes
    if state==9:return target9(a,b,c,d,height,matrix)
    if state in (6,7):return target6(a,b,c,d,height)
    if state==5:return target5(x,y,a,b,c,d)
    if state==8:return (a*3+256 if not c&128 else -a*3-256,0)
    if state==10:return target10(x,y,a,b,c,d)
    return (0,0)


def state_step(state,x,y,tx,ty,dx,dy,visible,spin=1):
    """Horizontal update result (state, x, y, tx, ty, select_again, alive).
    State 4 is held world-relative, expressed here as a relative coordinate.
    Rendering visibility and exact original update clock are caller inputs.
    """
    choose=False;alive=True
    if state==0:pass
    elif state==1:
        x,y=incoming_correction(x,y,dx,dy);choose=not visible
    elif state==2:
        if inside(x,y,0x300):choose=True
        else:x,y=incoming(x,y,dx,dy)
    elif state==3:
        q=retreat(x,y)
        if q is None:choose=True
        else:x,y=q
    elif state==4:
        x,y=s16(x-dx),s16(y-dy);choose=not visible
    elif state==5:
        if visible:tx=s16(tx+(s16(-tx)>>5));ty=s16(ty+(s16(-ty)>>5))
        x,y=incoming_correction(x,y,dx,dy);x,y=s16(x+tx),s16(y+ty)
        if (x>16384 and tx>=0) or (x<-16384 and tx<0):tx=s16(-tx)
        if (y>16384 and ty>=0) or (y<-16384 and ty<0):ty=s16(-ty)
    elif state in (6,9):
        x,y,tx,ty=pursuit(x,y,tx,ty,dx,dy);choose=target_reached(x,y,tx,ty)
    elif state==7:
        tx,ty=incoming_correction_target(x,y,tx,ty,dx,dy)
        x=s16(x+max(-1024,min(1024,s16(tx-x)>>4)))
        y=s16(y+max(-1024,min(1024,s16(ty-y)>>4)))
        choose=target_reached(x,y,tx,ty)
    elif state==8:
        x,y=incoming_correction(x,y,dx,dy)
        a,b=x,y;x=s16(a-((b*tx)>>14));y=s16(b+((a*tx)>>14))
    elif state==10:
        angle=2048 if spin<0 else -2048
        a,b=s16(x-tx),s16(y-ty);x=s16(x-((b*angle)>>14));y=s16(y+((a*angle)>>14))
    elif state==11:
        q=retreat(x,y,limit=0x7800)
        if q is None:alive=False
        else:x,y=q
    else:raise ValueError(state)
    return state,x,y,tx,ty,choose,alive


def incoming_correction_target(x,y,tx,ty,dx,dy):
    distance=(((x if x>=0 else ~x)+(y if y>=0 else ~y))&65535)>>2
    return s16(tx-((distance*dx)>>14)),s16(ty-((distance*dy)>>14))


def incoming_correction(x,y,dx,dy):
    return incoming_correction_target(x,y,x,y,dx,dy)


def altitude_counter(counter, descending):
    """$8831–$884E: signed step, unsigned 48 limit, reverse at endpoints."""
    candidate=(counter+(-1 if descending else 1))&65535
    return (counter,not descending) if candidate>=48 else (candidate,descending)


def altitude_step(z,counter):
    """$8942: B331 multiplies by eight; B2D9 arithmetic shifts twice."""
    return s16(z+(s16(s16(counter*8+512)-z)>>2))


def angular_step(lower, spin, upper, rate, target, descending, random_a):
    """Bank 2 $87E2-$8830, including the near-target unstored DECB/INCB.

    The upper rate is only written in the far branch or by $884F/$8861.
    With initial upper/rate/target zero the upper stays fixed; the lower
    still rotates by its slot's signed spin. Direction changes also toggle
    the altitude oscillator sign before $8831 runs.
    """
    signed=lambda n:((n+128)&255)-128
    lower,spin,upper,rate,target=(v&255 for v in (lower,spin,upper,rate,target))
    if abs(signed(upper-target))<=32:
        if rate&128:
            if not ((rate+1)&128):
                rate=1;target=random_a&255;descending=not descending
        elif ((rate-1)&255)==0:
            rate=255;target=random_a&255;descending=not descending
    elif rate&128:
        rate=max(0xf3,(rate-1)&255)
    else:
        rate=min(0x11,(rate+1)&255)
    return ((lower+spin)&255,(upper+(signed(rate)>>2))&255,rate,target,descending)


def retreat_seed(x,y):
    """$8A3E/$8A9D: push both signed words 16 units away from zero."""
    return tuple(s16(v+(-16 if v<0 else 16)) for v in (x,y))
