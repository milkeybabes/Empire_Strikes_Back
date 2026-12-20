"""Integer primitives recovered from the ESB ROMs, not a CPU emulator.
Mathbox $40/$50/$60/$86, rotation and divider kernels. Stage 02AQ
adds the original model-vertex projection to the tow-cable path.
"""
from game.fragment_motion import s16


def mac(terms, base=0):
    return s16(base+(sum(int(a)*int(b) for a,b in terms)>>14))


def transform60(point, rows, origin=(0,0,0)):
    """Math PROM $180–$198: matrix row products plus translation."""
    return tuple(mac(zip(map(s16,point),row),o)
                 for row,o in zip(rows,origin))


def transform50(point, rows, origin=(0,0,0)):
    """Math PROM $140–$158: transpose products plus translation."""
    return transform60(point,tuple(zip(*rows)),origin)


def divide(dividend,divisor):
    """15-cycle unsigned restoring divider, including hardware overflow.
    Registers are 16 bits; the compare is the carry out of the subtract.
    """
    a=dividend&65535;d=divisor&65535;q=0
    for _ in range(15):
        q<<=1
        if a>=d:
            q|=1;a=(a-d)<<1
        else:a<<=1
        a&=65535
    return q


def aim_distance(px,py,ax,ay):
    """Slapstic 0 $8EA2..$8EE0; approximate radial distance minus 10."""
    a=abs(s16(px-ax));b=abs(s16(py-ay))
    half=((a+b)&65535)>>1
    return max(0,max(a,b,(half+(half>>3))&65535)-10)

# Bank 0 $8656 / $86E7: three 25-byte AT-AT records. Separate AT-ST
# records reside in $4A54..$4A86, with 17-byte strides (bank 1).
AT_BASE=0x4a87
AT_END=0x4ad2
AT_SIZE=25
AT_INITIAL=((0x5000,0,0x2000,0xc0,0x40,0,1),
            (0x4000,-0x2000,0x2000,0xdf,0,1,1),
            (0x7000,0x1000,0x2000,0xd8,0x60,2,1))
AT_REENTRY=((-0x4000,0,0x2000,0xc0,0x40,0,1),
            (-0x4000,0,0x2000,0xdf,0,1,1),
            (-0x4000,0,0x2000,0xd8,0x60,2,9))


def at_walk_tick(x):
    """Bank 0 $88F1: original state-1 longitudinal motion increment."""
    return s16(x+0x33)


def at_pose_counter(value):
    """Bank 0 $8912: byte counter increment (record offset $15)."""
    return (value+1)&255

# Slapstic 0 $96DC..$971D, $977B..$97CB, $9839..$988A.
# Divider dividend is $0200, then PROM command $86 ($218..$21E)
# multiplies each signed transverse coordinate by the quotient.
PROJECTION_DIVIDEND = 0x200


def view_cone(point):
    """Original signed depth and strict unsigned transverse magnitude gates."""
    d,h,v=map(s16,point)
    return d>1 and abs(h)<d and abs(v)<d


def project86(point):
    """Raw signed AVG coordinates, before view offset or display scaling.

    The caller owns visibility; the hardware divider is not a floating-point
    divide or saturating reciprocal. Its overflow behavior is retained.
    """
    d,h,v=map(s16,point)
    if d<=0:raise ValueError('nonpositive projection depth')
    q=divide(PROJECTION_DIVIDEND,d)
    return mac(((h,q),)),mac(((v,q),))


def q14_rows(rows):
    """Host basis adapter: quantize a continuous basis into signed Q14 words."""
    return tuple(tuple(s16(round(v*0x4000)) for v in row) for row in rows)


def transform_host(point,rows,origin=(0,0,0)):
    """Apply original $60 products at the boundary of the host world.

    Quantizing host interpolation and translating the result into host units
    is not a claim that the native world/basis is already the arcade RAM.
    """
    return transform60(tuple(map(round,point)),q14_rows(rows),tuple(map(round,origin)))


def rotate_xy_q14(rows,s,c):
    """PROM $1C, with original $5068/$506A rounding words 64 and 128.

    The first two columns rotate; the third column is untouched. Rounding
    is applied once per complete sum, not independently to each product.
    """
    return tuple((s16((a*c-b*s+8192)>>14),s16((a*s+b*c+8192)>>14),z)
                 for a,b,z in rows)


def compose40(model_rows, camera_world_rows):
    """PROM $40 ($100..$13f): columns of saved model times camera.

    Both input matrices describe bases in world axes, as in $5048 and
    $5028. Output is the transposed camera-space model matrix at $5006.
    """
    return tuple(tuple(mac(zip(a,b)) for b in zip(*camera_world_rows))
                 for a in zip(*model_rows))


def model_vertex(point, matrix, origin):
    """Latch 1 $D92D..$D9EC: transform, unsigned divider, MAC, clamp.

    Model 31's writer ($D123) ignores the per-vertex flags. Unlike anchor
    projection this routine does not reject a nonpositive signed depth;
    the original unsigned hardware divisor receives the raw word.
    Return raw X/Y words before AVG viewport offset.
    """
    depth,h,v=transform50(point,matrix,origin)
    q=divide(PROJECTION_DIVIDEND,depth)
    x,y=mac(((h,q),)),mac(((v,q),))
    return max(-0x216,min(0x216,x)),max(-0x214,min(0x2d8,y))
