"""Original static mountain art, native scale animation and label.
41-stroke ROM model at latch 0 $BE1C; AVG $280A..$28D8.
The capture shows 40 successive scale states, $72F0 down to $7206.
"""
import json
from pathlib import Path
from game.hud import Q,FONT
MODEL=json.loads((Path(__file__).resolve().parent.parent/'assets'/'esb_pictures.json').read_text())[-1]['strokes']
PERIOD=.04876
STATES=40
DURATION=STATES*PERIOD

def segments_state(n):
    if not 0<=n<STATES:return
    sc=(255-(240-6*n))/1024
    for a,b,c,d,z,stat in MODEL:
        yield a*sc,b*sc-120*Q,c*sc,d*sc-120*Q,(stat>>8)&7,z*(stat&255)//8
    # The original label scales with the mountain but is centred about
    # its own origin rather than the mountain's baseline.
    x=-152
    for ch in 'REBEL HIDEOUT':
        for a,b,c,d in FONT[ch]['strokes']:
            yield (x+a)*sc,(100+b)*sc,(x+c)*sc,(100+d)*sc,4,112
        x+=24

def segments(t):
    yield from segments_state(max(0,int(t/PERIOD+1e-9)))
