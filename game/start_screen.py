"""Native start menu and Executor intro, recovered static AVG geometry and integer animation.
No capture playback; the only asset file contains fixed model/panel geometry.
"""
import json, math
from pathlib import Path
from game import vg, roster, starfield, hud
ASSETS=json.loads((Path(__file__).resolve().parent.parent/'assets'/'start_assets.json').read_text())
SX=1024/250; SY=1152/280
SUBMISSION=.0243800
INTRO_DURATION=205*SUBMISSION
MENU_PERIOD=64*SUBMISSION
# $6842–55 stores (y,x) in unscaled AVG units. $6875 subtracts
# the cockpit offset that from_pixel has already removed for this screen.
CENTRES=((-400,100),(0,-300),(400,100),(-325,-300),(325,-300))
OPTIONS=tuple((i+1,x*hud.Q,y*hud.Q,b) for i,((x,y),b) in
              enumerate(zip(CENTRES,(0,100000,250000))))

def target(x,y):
    x,y=round(x/hud.Q),round(y/hud.Q)
    for i,(cx,cy) in enumerate(CENTRES):
        dx,dy=abs(x-cx),abs(y-cy)
        if dx<52 and dy<72 and dx+dy<80:
            return i+1 if i<3 else 'instructions'
    return None

def menu_segments(t,x=0,y=0):
    n=max(0,int((t+1e-7)/SUBMISSION))
    yield from ASSETS['planets']
    phase=(n+3)//2; brightness=112-7*(phase%16)
    for a,b,c,d,col,z in ASSETS['books'][(phase//16)%2]:
        yield a,b,c,d,col,brightness if col==2 else z
    for a,b,c,d,col,z in ASSETS['cursor']:
        yield a+x,b+y,c+x,d+y,6 if target(x,y) else 3,z
    for a,b,c,d,col,z in ASSETS['labels']:
        if 64<=min(b,d) and max(b,d)<=71:col=1+(n+3)%7
        yield a,b,c,d,col,z
    number=max(0,7-(n+1)//64)
    yield from roster.text(f'{number:02d}',-16,200,4)

def intro_segments(t):
    n=max(0,int((t+1e-7)/SUBMISSION))
    yield from ASSETS['corners']
    if n>=202:return
    step=min(99,(n+1)//2); dx=-2.490234375*step
    f=128-3*max(0,min(39,(n-119)//2))
    for a,b,c,d,col,z in ASSETS['message']:
        yield a,b,c,d,col,7*f//8
    for a,b,c,d,col,z in ASSETS['ship']:
        yield a+dx,b,c+dx,d,col,(z//16)*f//8

def draw(dl,segments):
    for x,y,u,v,c,z in segments:dl.line(x*SX,y*SY,u*SX,v*SY,c,z/255)

def menu(t,x=0,y=0):
    dl=vg.DisplayList();draw(dl,menu_segments(t,x,y));return dl

def intro(t,stars=True):
    dl=vg.DisplayList()
    # Existing visually approved sideways starfield is reused here; not yet audited for flyby.
    if stars and SUBMISSION<=t<202*SUBMISSION:starfield.draw(dl,t,'instructions')
    draw(dl,intro_segments(t));return dl

def credit_segments(credits,t):
    # Original credited attract: prompt at y=384, credit count at y=432.
    # Captured one/two-credit layouts keep the number at x=-104 and the
    # word CREDIT at x=-60. Keep the existing preview flash cadence.
    digits=str(credits)
    yield from hud.text(digits,-104-24*(len(digits)-1),432,7)
    yield from hud.text('CREDIT'+('S' if credits!=1 else ''),-60,432,7)
    yield from hud.text('PULL TRIGGER TO START',-248,384,3 if int(t*2)%2==0 else 6)


def credits_overlay(dl,credits,t,board=None):
    # Attract builders append the HUD last. Replace only its two known
    # centre-message sequences, never filter the score or title by rectangle.
    for tick in (0,13):
        original=vg.DisplayList()
        for x,y,u,v,c,z in hud.centre_messages(tick):
            original.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)
        needle=original.vecs
        offset=len(dl.vecs)-len(list(hud.segments(tick,board)))+4  # four corner dots
        if offset>=0 and dl.vecs[offset:offset+len(needle)]==needle:
            del dl.vecs[offset:offset+len(needle)]
            break
    draw(dl,credit_segments(credits,t))

class Session:
    def __init__(self,board=None):
        from game.high_scores import Board
        self.board=board if board is not None else Board()
        self.entry=self.offer=None
        self.credits=0;self.mode='attract';self.start=0.;self.wave=1;self.bonus=0
        self._audio=[]
    def coin(self):
        # $62DF..62FF: in attract, $4815 > 0 with zero $4CD0
        # calls $C50D once. Extra credits do not repeat the phrase.
        if self.mode=='attract' and self.credits==0:self._audio.append(0x0A)
        self.credits+=1
    def drain_audio(self):
        commands=tuple(self._audio);self._audio.clear();return commands
    def trigger(self,now,x=0,y=0):
        if self.mode=='attract' and self.credits:
            self.credits-=1;self.mode='select';self.start=now
            self._audio.append(0x0D) # $677B..6785: one-shot selection init
        elif self.mode=='select':
            choice=target(x,y)
            if choice=='instructions':self.mode='instructions';self.start=now
            elif choice:self.choose(now,choice)
        elif self.mode=='instructions':self.mode='select';self.start=now
    def choose(self,now,wave):
        self.wave=wave;self.bonus=next(b for w,x,y,b in OPTIONS if w==wave);self.mode='intro';self.start=now
    def update(self,now):
        if self.mode=='select' and now-self.start>=8*MENU_PERIOD:self.choose(now,1)
        elif self.mode=='intro' and now-self.start>=INTRO_DURATION:self.mode='done';self.start=now
