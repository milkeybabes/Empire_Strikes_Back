"""Native Rebel Force Roster: original font, measured layout, editable score data.
The first captured attract visit displays ranks 1–10, without scrolling.
"""
import json
from pathlib import Path
from game import hud
from game.high_scores import FACTORY
DATA=json.loads((Path(__file__).resolve().parent.parent/'assets'/'esb_assets.json').read_text())
FONT=DATA['font']
Q=255/1024
ROW_SCALE=191/512
# Static previews and the live roster share the factory defaults.
SCORES=FACTORY[:10]
# First fully visible roster (submission 6) to the first logo submission 518.
DURATION=22.26156679891954-1.4645707671943027
# 10 hardware quanta per submission after initial startup; two per logical fade step.
FADE_START=14.295394841255545
FADE_PERIOD=0.08126984

def brightness(t):
    return 7*max(0,128-(0 if t<FADE_START-0.00003 else 1+int((t-FADE_START+0.00003)/FADE_PERIOD)) )//8
FOOTER=(('THE EMPIRE STRIKES BACK',-272,-420),('@ 1985 LUCASFILM LTD.AND ATARI GAMES,INC.',-464,-448),('ALL RIGHTS RESERVED.',-236,-484),('LUCASFILM TRADEMARKS USED UNDER LICENSE.',-440,-512))
# The copyright line uses exactly the original spacing, including the blank after copyright.

def text(s,x,y,c,scale=Q,score=False,intensity=112):
    for ch in s:
        if ch==',' and score:
            yield (x-4)*scale,(y-6)*scale,(x-2)*scale,(y+4)*scale,c,intensity
            x+=4
            continue
        for a,b,d,e in FONT[ch]['strokes']:
            yield (x+a)*scale,(y+b)*scale,(x+d)*scale,(y+e)*scale,c,intensity
        x+=24

def segments(scores=SCORES,first_rank=1,t=0):
    yield from text('REBEL FORCE ROSTER',-212,316,4)
    for j,(name,value) in enumerate(scores[:10]):
        y=140-40*j
        z=brightness(t)
        yield from text(name,-128,y,1,ROW_SCALE,intensity=z)
        yield from text(f'{first_rank+j:2d}.',-200,y,1,ROW_SCALE,intensity=z)
        # Fixed three digits before the comma and three after; suppress leading zeroes.
        yield from text(f'{value:>7,}',32,y,1,ROW_SCALE,True,intensity=z)
    # JEDI knight flag, original AVG routine at $326A–$3282, local origin (-168,-384).
    for x,y,u,v,c in ((0,0,0,16,1),(0,16,24,24,1),(24,24,24,8,1),(24,8,0,0,1),(3,5,21,11,3),(21,16,3,10,3),(9,16,15,18,3)):
        yield (x-168)*Q,(y-384)*Q,(u-168)*Q,(v-384)*Q,c,112
    yield from text('JEDI KNIGHT',-120,-384,1)
    for s,x,y in FOOTER:yield from text(s,x,y,2)

def draw(dl,t=0,scores=SCORES,first_rank=1,board=None):
    lines=live_segments(board,t) if board is not None else segments(scores,first_rank,t)
    for x,y,u,v,c,z in lines:
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)

# The roster uses a shorter workload than the logo/crawl. First centre-message
# transition occurs 1.129403 seconds after the first visible submission.
def hud_tick(t):
    import math
    return 13+math.floor((t-1.12940343915231+0.00003)/FADE_PERIOD)

def draw_hud(dl,t,board=None):
    for x,y,u,v,c,z in hud.segments(hud_tick(t),board):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)

# Second captured visit uses the same score data and fade, but begins with
# a different centre-message phase. The next loop is modeled on this visit.
def repeat_hud_tick(t):
    import math
    return 29+math.floor((t-1.056464+0.001)/FADE_PERIOD)

def draw_hud_repeat(dl,t,board=None):
    tick=repeat_hud_tick(t)
    for x,y,u,v,c,z in hud.segments(tick,board):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)


def flag(x,y,scale=Q):
    for a,b,d,e,c in ((0,0,0,16,1),(0,16,24,24,1),(24,24,24,8,1),(24,8,0,0,1),
                       (3,5,21,11,3),(21,16,3,10,3),(9,16,15,18,3)):
        yield (x+a)*scale,(y+b)*scale,(x+d)*scale,(y+e)*scale,c,112


def rows(board,t,entry=None):
    # Latch 1 $DF37, $E1E1 and $E1F5. Two ten-row layouts.
    first=board.first
    scale=Q if entry else ROW_SCALE
    for j,r in enumerate(board.rows[first:first+10]):
        y=-78-36*j if entry else 140-40*j
        i=first+j
        active=entry is not None and i==entry.index
        z=112 if entry else brightness(t)
        col=7 if active else 1
        for pos,ch in enumerate(r.name):
            blink=active and entry.slot==pos and int(t/.04876)%2
            if entry and ch==' ':ch='_'
            yield from text(ch,-128+24*pos,y,1 if blink else col,scale,intensity=z)
        if r.knight:yield from flag(-230,y,scale)
        yield from text(f'{i+1:2d}.',-200,y,col,scale,intensity=z)
        digits=f'{r.score:,}'.rjust(8+f'{r.score:,}'.count(','))
        yield from text(digits,-16,y,col,scale,True,intensity=z)


def live_segments(board,t):
    yield from text('REBEL FORCE ROSTER',-212,316,4)
    yield from rows(board,t)
    yield from flag(-168,-384)
    yield from text('JEDI KNIGHT',-120,-384,1)
    for s,x,y in FOOTER:yield from text(s,x,y,2)
