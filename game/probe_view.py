"""Bank 2 $8FD3-$9079, $915F-$91A7: probe view and launch gates.
Raw arithmetic is separate from the remaining native camera adapter.
"""
from game.hoth_original import s16, q14_rows, transform60
from game.math3d import vsub


def relative_view(cam,point):
    # PROM $67 halves each signed relative word before the matrix MAC.
    # Host world axes already use camera-relative forward/right/up.
    relative=tuple(s16(round(v))>>1 for v in vsub(point,cam.pos))
    return transform60(relative,q14_rows((cam.fr.f,cam.fr.r,cam.fr.u)))


def flags(words,phase_count,wave_index):
    d,x,y=map(s16,words)
    if not (0x100<=d<0x3c00 and abs(x)<d and abs(y)<d):return 0
    factor=128 if phase_count>=300 else 192 if phase_count>=150 or 2<=wave_index<128 else 255
    a=(x>>8)&255
    if a&128:a^=255
    a=((a<<1)&255)*factor>>8
    return 0x10|(0x80 if a<(d>>8) else 0)


def cannon(words,record_flags=7):
    return bool(record_flags&2) and words[0]>0x400 and bool(flags(words,0,0)&0x10)


def transmission(words,phase_count,wave_index,record_flags=7):
    return bool(record_flags&4) and 0x400<words[0]<0x3000 and bool(flags(words,phase_count,wave_index)&0x80)
