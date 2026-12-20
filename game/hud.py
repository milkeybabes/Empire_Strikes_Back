"""Native attract HUD. Coordinates are recovered from AVG commands, not pixels.
Clock follows the observed title/crawl workload; flashing box phase is free-running.
"""
import bisect,json
from pathlib import Path
from game import vg
FONT=json.loads((Path(__file__).resolve().parent.parent/'assets'/'esb_assets.json').read_text())['font']
Q=255/1024
SMALL=191/1024
QUANTUM=.0040634
# Measured display update workload runs in hardware time quanta.
RUNS=((0,18),(79,20),(95,22),(102,11),(103,12),(125,13),(126,12),(127,14),(143,16),(390,14),(408,12),(413,14),(414,12),(418,13),(419,12),(420,13),(421,12))
TIMES=[0.]
for n in range(477):
    TIMES.append(TIMES[-1]+next(v for k,v in reversed(RUNS) if n>=k)*QUANTUM)

def tick_at(t):
    if t<TIMES[-1]: return max(0,bisect.bisect_right(TIMES,t)-1)
    return 477+int((t-TIMES[-1])/(12*QUANTUM))

def text(s,x,y,c,scale=Q):
    # x,y are native unscaled coordinates. Unlike the small glyph scale,
    # positioning commands use Q. The 4-unit comma comes from the capture.
    x*=Q;y*=Q
    for ch in s:
        if ch==',':
            yield x-4*scale,y-6*scale,x-2*scale,y+4*scale,c,112
            x+=4*scale
        else:
            for a,b,d,e in FONT[ch]['strokes']:
                yield x+a*scale,y+b*scale,x+d*scale,y+e*scale,c,112
            x+=24*scale

def score_segments(score):
    """Original score column: minimum two digits, fixed digit-cell anchor.

    AVG captures place the last digit at -61.3125 before the narrow comma
    advance, not at the right border. The original six-digit display fits
    its 120-unit frame. For larger native scores retain all digits, shrinking
    only this number enough to keep it inside the frame.
    """
    digits=f'{score:02d}'
    value=f'{score:,}' if score>=1000 else digits
    scale=SMALL
    x=-61.3125-(len(digits)-1)*24*scale
    # For scores beyond the original six-digit field, keep both margins.
    if len(digits)>6:
        span=(len(digits)-1)*24+4*value.count(',')+16
        right=-57.58203125
        left=-83.6953125
        scale=min(SMALL,(right-left)/span)
        x=right-span*scale
    yield from text(value,x/Q,432,2,scale)


def centre_messages(tick):
    if ((tick+3)//16)%2:
        yield from text('GAME OVER',-104,480,3)
    else:
        yield from text('INSERT COINS',-140,480,1)
    yield from text('1 COIN 1 PLAY',-152,432,6)


def segments(tick,board=None):
    # Corner registration dots, actual original vector routine $3290.
    for x,y in ((480,552),(480,-552),(-480,-552),(-480,552)):
        yield x*Q,y*Q,x*Q,y*Q,1,112
    yield from centre_messages(tick)
    if board is None:
        yield from text('25.   5,490',-408,480,4,SMALL)
        yield from text(' 1. 285,353',-408,528,4,SMALL)
    else:yield from standings(board)
    yield from score_segments(0)
    c=1+(6+2*tick)%7
    pts=((-344,424),(-224,424),(-224,460),(-344,460),(-344,424))
    for (x,y),(u,v) in zip(pts,pts[1:]):yield x*Q,y*Q,u*Q,v*Q,c,112
    yield from text('WAVE',364,504,4)
    yield from text('1',312,492,2,2*Q)
    yield from text('0',312,384,4)
    yield from text('PROBOTS',248,432,4)

def draw(dl,t,board=None):
    for x,y,u,v,c,z in segments(tick_at(t),board):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)


def standings(board,score=0,playing=False):
    """$A976 displays the next target and the best score above the player."""
    pos=board.position(score) if playing else 25
    scale=SMALL
    width=8 if max(score,board.rows[0].score)>=1000000 else 6
    x=-456 if width==8 else -408
    for index,y in ((pos-1,480),(0,528)):
        if index<0 or (y==480 and index==0) or pos==0:continue
        value=board.rows[index].score
        digits=f'{value:,}'.rjust(width-len(str(value))+len(f'{value:,}'))
        yield from text(f'{index+1:2d}. '+digits,x,y,4,scale)
    if pos<25:
        yield from text(f'{pos+1:2d}.',x,432,2,scale)


def game_over(age):
    # $A74A, SCAL $70C0 to $7000 in 32 steps, message 2 at $CEAA.
    tick=min(32,int((age+1e-9)/.04876))
    scale=(63+6*tick)/1024
    yield from text('GAME OVER',-104*scale/Q,0,4,scale)
