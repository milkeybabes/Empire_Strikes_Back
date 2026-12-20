"""ESB bank 0 $8FA6-$9002: four-point target test and depth latch.
Screen projection supplied by the caller; native eye geometry remains the host
projection adapter, not a translation of the original mathbox projection.
"""
from game.fragment_motion import s16


def eye_bounds(points):
    """Original ordered slots 38,39,40,41; NOT a polygon or generic min/max.
    $4EC3 is slot 39 of the five-byte projected vertex table at $4E00.
    """
    a,b,c,d=(tuple(map(s16,p)) for p in points)
    return min(c[0],a[0]),max(d[0],b[0]),min(a[1],b[1]),max(c[1],d[1])


def eye_accept(points,x,y,depth,best=0xffff):
    """Unsigned depth comparison (BHI rejects; equal depth may replace).
    Signed screen bounds are inclusive, with no artificial margin.
    """
    if (depth&0xffff)>(best&0xffff):return False
    lo,hi,bottom,top=eye_bounds(points)
    return lo<=x<=hi and bottom<=y<=top


def host_eye_accept(poly,x,y):
    """Native eye projection ordered (41,39,38,40) -> ROM slots 38..41.
    Integer screen values use current renderer units, not original divider.
    """
    if len(poly)!=4:return False
    d,b,a,c=poly
    return eye_accept([tuple(map(round,p)) for p in (a,b,c,d)],round(x),round(y),0)

# Stage 02AX: bank 2 $9233/$9272/$92B0, bank 1 $8D44/$8D83,
# bank 0 $8EA2/$8F64, bank 3 $9C74 and $97CB/$9838.
# Raw hit-test words are AVG units, not the presentation viewport units.
from dataclasses import dataclass
from game.hoth_original import divide, mac, aim_distance
from game.laser import Q, SX, SY


def raw_screen(point):
    return round(point[0]/(Q*SX)),round(point[1]/(Q*SY))


def projected_depth(cam,point):
    # Same half-depth host mapping as the existing projectile test.
    d=round(cam.to_cam(point)[0]/2)
    return d if 0<d<=0x7f00 else None


def radius(depth, size, bias=0, floor=1):
    """Original biased divisor, PROM $86 multiply; no fitted hit margin."""
    return mac(((size,divide(512,max(floor,depth-bias))),))


def radial_accept(center, aim, r):
    # BGE rejects equal radius in both probe and ST radial paths.
    return aim_distance(*center,*aim)<r


def probe_accept(center,aim,depth,upper=False):
    return radial_accept(center,aim,radius(depth,30 if upper else 45,20,20))


def st_body_accept(centers,aim,depth):
    r=radius(depth,110,110,110)
    return any(radial_accept(c,aim,r) for c in centers)


def st_face_accept(points,aim):
    # Bank 1 $8DD6, original slots 12,13,14,15.
    a,b,c,d=points;x,y=aim
    return min(a[0],c[0])<=x<=max(b[0],d[0]) and min(c[1],d[1])<=y<=max(a[1],b[1])


def at_body_accept(centers,aim,depth):
    # $8EE1/$8EFC: body slots 21..24, same $02EE multiplier.
    r=radius(depth,750,750,750)
    return any(radial_accept(c,aim,r) for c in centers)


def at_head_accept(center,aim,depth):
    return radial_accept(center,aim,radius(depth,625,500,500))


def signal_accept(center,aim,depth,vertical_velocity):
    # Bank 3 $9C74: independent axes, subtract 10, strict greater rejects.
    x,y=center;u,v=aim
    return (abs(s16(x-u))-10<=radius(depth,60) and
            abs(s16(y-v))-10<=radius(depth,abs(s16(vertical_velocity))>>1))


@dataclass(frozen=True)
class Candidate:
    depth:int
    obj:object
    kill:bool=True


def latch(old,new,inclusive=False):
    if new is None:return old
    if old is None or new.depth<old.depth or (inclusive and new.depth==old.depth):return new
    return old


def resolve(primary,secondary,projectile):
    """Bank 3 $97CB/$9838 Hoth branches.
    Projectile must be strictly closer than both body/signal classes.
    Ties between primary and secondary go to secondary. A zero-pointer
    body latch is a blocking hit, not permission to search farther away.
    """
    a=primary.depth if primary else 0xff00
    b=secondary.depth if secondary else 0xff00
    if projectile and projectile.depth<min(a,b):return projectile
    return primary if a<b else secondary
