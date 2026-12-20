"""Native flight instructions and developer credits, reconstructed from original AVG text."""
from bisect import bisect_right
from math import floor
from game.roster import text,Q
from game import hud
QUANTUM=.0040634
EPS=.001
# Phase begins on the first blank list after the scoring page.
DURATION=112.57673677237419-82.13305740732592
CREDITS_DURATION=126.85996097870913-112.57673677237419
REVEAL=(0.406348,0.796443,1.186538,1.576631,1.966728,2.356823,2.746919,3.202032,3.657141,4.177266,4.697393)
# A comma in the original text is a full-width glyph rotated below baseline;
# its outline is identical to the apostrophe with this positioning.
def line(s,x,y,c,z):
    for ch in s:
        if ch==',':
            # original comma starts 18 native units after preceding character
            yield from text("'",x-6,y-24,c,intensity=z)
        else:yield from text(ch,x,y,c,intensity=z)
        x+=24
LINES=(('FLIGHT INSTRUCTIONS',-224,216,4),
       ("1.  YOU BEGIN WITH ENOUGH 'FORCE'",-372,108,2),
       ('TO PROTECT YOU FOR   COLLISIONS.',-348,72,2),
       ("2.  'FORCE' STRENGTH IS LOST WHEN",-372,-36,2),
       ('YOU COLLIDE WITH ENEMY SHOTS,',-348,-72,2),
       ('WALKERS AND ASTEROIDS.',-348,-108,2),
       ('3.  AIM YOUR LASERS WITH CURSOR TO',-372,-216,2),
       ('EXPLODE PROBOTS, TRANSMISSIONS,',-348,-252,2),
       ('WALKERS, TIE FIGHTERS AND SHOTS.',-348,-288,2),
       ('4.  AVOID COLLISION WITH ASTEROIDS',-372,-396,2),
       ('BY FLYING AROUND THEM.',-348,-432,2))
CREDITS=(("ATARI'S GAME DESIGN TEAM",-284,200,2),('FOR',-32,148,2),
         ("'THE EMPIRE STRIKES BACK'",-296,100,2),('MIKE HALLY',-292,-40,7),('PRODUCT MANAGER',20,-40,1),
         ('GREG RIVERA',-316,-100,7),('PROGRAMMER',20,-100,1),('NORM AVELLAR',-340,-160,7),('PROGRAMMER',20,-160,1),
         ('ROB ROWE',-244,-220,7),('TECHNICIAN',20,-220,1),('SPECIAL THANKS TO:',-212,-300,2),
         ('BRAD FULLER, JED MARGOLIN, DAVE RALSTON',-464,-340,7),('DOUG SNYDER, AND EARL VICKERS',-344,-380,7))
def fade(t,start,period,step=1):
    n=0 if t<start-EPS else 1+floor((t-start+EPS)/period)
    return 7*max(0,128-step*n)//8

def segments(t):
    if not 0<=t<DURATION:return
    z=fade(t,103.79959325386446-82.13305740732592,18*QUANTUM)
    for s,x,y,c in LINES[:bisect_right(REVEAL,t+EPS)]:
        yield from line(s,x,y,c,z)
        if y==72:yield from text('4',96,72,2,intensity=z)

def credits(t):
    if t<.036632-EPS or t>=CREDITS_DURATION:return
    start=122.97119642844845-112.57673677237419
    correction=(QUANTUM if t>=start+27*16*QUANTUM-QUANTUM-EPS else 0)
    if t>=start+38*16*QUANTUM-3*QUANTUM-EPS:correction=3*QUANTUM
    z=fade(t+correction,start,16*QUANTUM,2)
    for s,x,y,c in CREDITS:yield from line(s,x,y,c,z)

def draw(dl,t,credit=False):
    for x,y,u,v,c,z in (credits(t) if credit else segments(t)):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)

# Workload-dependent HUD cadence. Exact colour-box phase is still independent.
def hud_tick(t,credit=False):
    # Measured message transitions, compact logical cadence after line reveal.
    if credit:
        boundaries=(.686802,1.727059,2.755105,3.795370,4.803105)
        period=256*QUANTUM
        k=bisect_right(boundaries,t+EPS)
        if t>=boundaries[-1]-EPS:
            # one shortened transition during credits fade
            k=5+int((t-boundaries[-1]+EPS+(3*QUANTUM if t>=13.112948-EPS else 0))/period)
        tick=int(max(0,t)/(16*QUANTUM))
    else:
        boundaries=(.211298,.991490,1.771681,2.551871,3.429584,4.437330,5.575107)
        k=bisect_right(boundaries,t+EPS)
        if t>=boundaries[-1]-EPS:k=7+int((t-boundaries[-1]+EPS)/(288*QUANTUM))
        tick=int(max(0,t)/(18*QUANTUM))
    return tick if ((tick+3)//16)%2==1-k%2 else tick+16

def draw_hud(dl,t,credit=False,board=None):
    for x,y,u,v,c,z in hud.segments(hud_tick(t,credit),board):
        dl.line(x*1024/250,y*1152/280,u*1024/250,v*1152/280,c,z/255)
