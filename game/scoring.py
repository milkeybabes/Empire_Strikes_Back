"""Native Rebel Scoring page; integer positions and reveal groups recovered from AVG.
Full hold and fade verified against the 160-second capture.
"""
from bisect import bisect_right
from game.roster import text,Q
QUANTUM=.0040634
# Original scoring phase first command (submission 1555); visible one submission later.
TITLE_END_GAP=54.60697685179724-22.26156679891954
# (label, value, label x, value x, y relative to heading, reveal group)
ROWS=(('*PROBOT','25',-440,376,-100,1),('FIREBALL','3',-416,400,-152,1),
      ('TRANSMISSION','5',-416,400,-200,2),('*AT-ST','50',-440,376,-252,2),
      ('*AT-AT','75',-440,376,-300,3),('FLYING BONUS','PROGRESSIVE 5,000',-416,28,-348,3),
      ('STAR SHOT','7',-416,400,-400,4),('*TIE FIGHTER','100',-440,352,-448,4),
      ('WAVE COMPLETED','2,500',-416,304,-500,4),('JEDI LETTER','5,000',-416,304,-548,5),
      ('JEDI BONUS','20,000',-416,280,-600,5))
# Workload varies as more rows are drawn; intervals in measured hardware quanta.
SCROLL_CLOCKS=[6]
for n in range(112):
    SCROLL_CLOCKS.append(SCROLL_CLOCKS[-1]+(12 if n<32 else 14 if n<40 else 16))
REVEAL_CLOCKS=(6,102,198,294,390,502,630)
EPS=.00008
# Full scoring duration through the first blank instruction list.
OBSERVED_DURATION=82.13305740732592-54.60697685179724
FADE_START=74.33114880944947-54.60697685179724

def intensity(t):
    n=0 if t<FADE_START-.001 else 1+int((t-FADE_START+.001)/(16*QUANTUM))
    return 7*max(0,128-n)//8

def state(t):
    ticks=(t+EPS)/QUANTUM
    return -616+8*max(0,bisect_right(SCROLL_CLOCKS,ticks)-1),bisect_right(REVEAL_CLOCKS,ticks)-1

def segments(t):
    y,g=state(t)
    if g<0:return
    z=intensity(t)
    yield from text('REBEL SCORING',-152,y,4,intensity=z)
    for label,value,x,vx,dy,group in ROWS:
        if g>=group:
            yield from text(label,x,y+dy,4,intensity=z)
            yield from text(value,vx,y+dy,6,intensity=z)
    if g>=6:yield from text('* 10 X SCORING AFTER EARNING JEDI LETTER',-476,y-648,4,intensity=z)

def draw(dl,t):
    for x,y,u,v,c,z in segments(t):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)

def hud_tick(t):
    # During the scoring hold the HUD continues updating every 16 quanta.
    ticks=(t+EPS)/QUANTUM
    n=bisect_right(SCROLL_CLOCKS,ticks)-1
    if ticks>=SCROLL_CLOCKS[-1]:n=112+int((ticks-SCROLL_CLOCKS[-1])/16)
    return 8+n

def draw_hud(dl,t,board=None):
    from game import hud
    for x,y,u,v,c,z in hud.segments(hud_tick(t),board):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)
