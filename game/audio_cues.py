"""Main CPU sound call sequences, mapped to existing native mission events.
Wave is one-based in Python, zero-based ($4C49) in the arcade.
No invented recurring dialogue or timed music loops.
"""

def probe_intro(wave):
    return (0x2E,0x0F if (wave-1)&1 else 0x0E) # $6BF0..6BFF

def probe_full(wave,random_byte=0):
    # $6CF3..6D1F: skip queue; first three waves fixed, later hardware RNG.
    ix=wave-1
    return (0x13,(0x16,0x08,0x10)[ix] if ix<3 else (0x16,0x08,0x10,0x11)[(random_byte>>6)&3])

def walkers_intro(timer):
    return ((0x2B,) if (timer>>8)<0x80 else ())+(0x18,) # $6E34..6E3D

def hideout_intro():return (0x23,0x45) # $6F0E..6F11

def generator_damage(remaining,wave,cable_used):
    # Bank 1 $9C24 jumps past the $46 cue to $9A05; $4CD6 is incremented on cable launch.
    out=[0x48 if remaining else 0x33]
    if remaining==3 and not cable_used:out.append(0x17)
    if remaining==0:out.append(0x15 if (wave-1)&1 else 0x12)
    return tuple(out)

def falcon_intro(timer):
    # $6FB1–$6FBF, command $24 followed by $2C unless protected long enough.
    return (0x24,0x2C) if timer>>8 < 0x80 else (0x24,)
