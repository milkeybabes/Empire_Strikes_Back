"""Native bonus arithmetic from the ESB 6809 ROM, latch 0.
Slapstic 1 $9573–$9659 (letter mask, 24-bit timer), $9663–$9934
(letter display), fixed bank $75AC (initial targets), $B61A (trick score).
The host clocks and palette flash phase are integration adapters, not cycle
accurate. Flight.award_letter handles the per-phase score and sound calls.
"""
from dataclasses import dataclass
from game.hud import Q

LETTER_AWARD=5000
COMPLETE_AWARD=20000
TIMER_START=0x01c000
TIMER_STEPS=(0x180,0x1c0,0x200,0x240)
TIMER_PERIOD=.14  # same nominal command cadence used by flight; original workload varies
DISPLAY_PERIOD=.04876
TRICK_INCREMENT=5000
TRICK_CAP=900000
TRICK_DISPLAY_UPDATES=20
TRICK_DISPLAY_PERIOD=.12 # nominal adapter retains 2.4 s window
# $9945–$99A4: (x,y) reordered from original big-endian (y,x) records.
VERTICES=(((-420,-70),(-420,-105),(-315,-105),(-315,105),(-385,105),(-245,105)),
          ((-35,-105),(-175,-105),(-175,0),(-175,105),(-35,105),(-105,0)),
          ((35,-105),(140,-105),(175,-70),(175,35),(105,105),(35,105)),
          ((245,-105),(315,-105),(385,-105),(245,105),(315,105),(385,105)))
# $99A5–$99C3: low bit set = invisible beam move; bits 2–4 = vertex offset.
OPS=((1,4,8,12,17,20),(1,4,8,12,16,9,20),(21,0,4,8,12,16,20),(1,8,5,16,13,20))

def starting_target(wave):
    index=max(0,int(wave)-1)
    return (6,8,10)[index] if index<3 else min(90,index+9)

def trick_value(previous):
    # B61A compares high two packed-decimal bytes with $9000 before adding.
    return min(TRICK_CAP,previous+TRICK_INCREMENT)

def glyph_edges(index):
    pts=VERTICES[index];last=None
    for op in OPS[index]:
        p=pts[(op&0x1c)//4]
        if last is not None and not op&1:yield (*last,*p)
        last=p

@dataclass
class Jedi:
    dip:int=0xea # captured factory-style DIP byte, sequential mode, timer enabled
    mask:int=0  # $4C80
    selected:int=0  # $4C7F
    stage:int=0  # $4C82
    scale:int=0  # $4C81
    fade:int=0  # $4C7C
    timer:int=0  # $4C50..52
    completed:int=0  # $4C7D, index saturates at 3 in timer routine
    timer_acc:float=0.
    display_acc:float=0.
    awards:int=0

    @property
    def letters(self):return self.mask.bit_count()
    @property
    def display_active(self):
        # latch 0 $AB26: skip WAVE only if mask & $0F and display state nonzero.
        return bool(self.mask&15 and self.stage)
    @property
    def protected(self):
        # Fixed ROM $ACC4 onward: >= $0060 high word always protected;
        # final countdown flickers, with bit 3 selecting vulnerable intervals.
        word=self.timer>>8
        return bool(word and (word>=0x60 or not word&8))
    def award(self,phase):
        if not 0<=phase<4:raise ValueError('invalid JEDI objective phase')
        # Normally a new objective is much later than the letter animation.
        # Finish the previous completed-set display if a diagnostic calls faster.
        if self.mask==15:self.mask=0
        if self.dip&0x20:
            self.mask=(self.mask<<1|1)&15
            self.selected=self.mask.bit_length()-1
        else:
            self.selected=phase;self.mask|=1<<phase
        self.awards+=1;self.stage=1;self.scale=0;self.fade=128
        points=LETTER_AWARD
        if self.mask==15:
            points+=COMPLETE_AWARD
            if not self.dip&0x10:
                self.timer=TIMER_START;self.completed=min(3,self.completed+1);self.timer_acc=0.
        return points
    def timer_tick(self):
        if self.timer:self.timer=max(0,self.timer-TIMER_STEPS[min(3,self.completed)])
    def display_tick(self):
        if self.stage==1:
            if self.scale<240:self.scale+=5
            else:
                if self.mask==15:self.mask=0;self.stage=2;self.scale=0;self.fade=0
                else:self.stage=2
        self.fade=self.fade-3 if self.fade>=8 else self.fade
    def advance(self,dt):
        self.timer_acc+=dt;self.display_acc+=dt
        while self.timer_acc+1e-10>=TIMER_PERIOD:
            self.timer_acc-=TIMER_PERIOD;self.timer_tick()
        while self.display_acc+1e-10>=DISPLAY_PERIOD:
            self.display_acc-=DISPLAY_PERIOD;self.display_tick()
    def segments(self,t=0.):
        # $97DA establishes native AVG anchor ($01A0,$0288) at SCAL $7200.
        # New glyph shrinks from $7200 to $72C8; earned glyphs use $7428.
        # Dynamic STAT $A015 palette source not yet decoded; use cycling colour.
        ox,oy=416*Q,648*Q
        flash=1+int(t/DISPLAY_PERIOD)%7 # one step per AVG submission, phase not synchronized
        if self.display_active:
            for i in range(4):
                fresh=self.stage==1 and i==self.selected
                if self.stage==1:
                    scale=(255-min(self.scale,200))/1024 if fresh else Q
                    col,z=(flash,112) if fresh else (1,7*self.fade//8)
                else:
                    scale=(255-40)/4096
                    col,z=(flash if self.mask&(1<<i) else 1),112
                for a,b,c,d in glyph_edges(i):
                    yield (ox+(a-416)*scale,oy+(b-648)*scale,ox+(c-416)*scale,oy+(d-648)*scale,col,z)
                if self.stage==1:
                    # $983C-$98D6: five z=3 rays between the common anchor
                    # and vertices 4,3,2,1,0, with invisible moves in between.
                    intensity=128 if fresh else self.fade
                    for k in (4,3,2,1,0):
                        a,b=VERTICES[i][k];p=(ox+(a-416)*scale,oy+(b-648)*scale)
                        ends=(*p,ox,oy) if k in (3,1) else (ox,oy,*p)
                        yield (*ends,col,3*intensity//8)
        if self.timer>>8:
            # $96D0: full JEDI word at SCAL $7300 and origin y=$01D0.
            # Original player-flag suppression and dynamic palette are not
            # decoded in the native adapter. Blink with the protection bit.
            if self.protected:
                scale=255/2048
                for i in range(4):
                    for a,b,c,d in glyph_edges(i):
                        yield a*scale,464*Q+b*scale,c*scale,464*Q+d*scale,flash,112
            # $970B/$9758: two horizontal duration lines, 448 native units,
            # growing from x=-224 at y=370 and y=550. Invisible remaining
            # portion is intentionally omitted from the visible list.
            n=min(448,self.timer>>8)
            for y in (370,550):
                yield -224*Q,y*Q,(-224+n)*Q,y*Q,flash,112
