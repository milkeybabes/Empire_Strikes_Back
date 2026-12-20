"""Original Hoth allocation scans and walker entry-coordinate kernels.
Slapstic 2 $877C, 1 $86E1/$8E99, 0 $8705/$9163.
The native caller supplies eligible ticks and a continuous world origin.
"""
from game.fragment_motion import s16


def scan(active, quota, *, walker=False):
    """Both entry and loop gates are BLE (signed less than or equal)."""
    if quota <= 0:
        return None
    for i, used in enumerate(active):
        if not used:
            return i
        quota -= 1
        if quota <= 0:
            break
    return None


# Original initial tables: ST bank 1 $8633, AT bank 0 $8656.
ST_SEEDS=((0,0),(0x4000,0x4000),(-0x8000,-0x8000))
AT_SEEDS=((0x5000,0),(0x4000,-0x2000),(0x7000,0x1000))


def st_entry(x,y,a,b,visible=False):
    """$8EA5–$8EF1; returns signed coordinate words.
    If visibility bit $10 is CLEAR, reset to the relative origin and
    clear the absolute flag. Otherwise retain the incoming coordinates.
    """
    if not visible:x=y=0
    other=s16((((a|0xc0) if b&128 else (a&0x3f))<<8)|((b<<1)&255))
    return (s16(x+0x8000),other) if a&128 else (other,s16(y+0x8000))


def at_entry(x,y,a,b,old_a,old_b,extra,player_x,visible=False):
    """$916F–$91BD; returns absolute signed coordinate words.
    extra is the conditional third hardware random read.
    """
    if not visible or not a&128:
        if not visible:x=player_x
        x=s16(x+0x8000)
        hi=(((b&0xc0)+((y>>8)&255))&0xf0)
        return x,s16((hi<<8)+4*extra)
    return s16((old_a<<8)|old_b),s16(y+0x8000)


def ticks(acc, dt, period):
    """Host cadence adapter, not an original CPU timing constant."""
    acc += max(0., dt)
    n = int((acc + 1e-10) / period)
    return n, max(0., acc - n * period)
