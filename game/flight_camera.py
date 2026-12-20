"""Original Hoth camera rotation, latch 0 $7C07/$7C65/$7C7E.
The table is decoded signed sine and cosine correction words, not ROM code.
The live relative-world adapter retains continuous transport and altitude origin.
"""
from game.hoth_original import s16
from game.bolo import sin_word

# $7CE3+3*i, indices 1..78; index 0 is never read.
FINE = ((0, 0), (18, 0), (37, 0), (55, 0), (73, 0), (91, 0), (110, 0), (128, 0), (146, -1), (165, -1), (183, -1), (201, -1), (219, -1), (238, -2), (256, -2), (274, -2), (292, -3), (311, -3), (329, -3), (347, -4), (366, -4), (384, -4), (402, -5), (420, -5), (439, -6), (457, -6), (475, -7), (493, -7), (512, -8), (530, -9), (548, -9), (567, -10), (585, -10), (603, -11), (621, -12), (640, -12), (658, -13), (676, -14), (694, -15), (713, -16), (731, -16), (749, -17), (767, -18), (786, -19), (804, -20), (822, -21), (840, -22), (859, -23), (877, -23), (895, -24), (913, -25), (932, -27), (950, -28), (968, -29), (986, -30), (1005, -31), (1023, -32), (1041, -33), (1059, -34), (1078, -35), (1096, -37), (1114, -38), (1132, -39), (1151, -40), (1169, -42), (1187, -43), (1205, -44), (1224, -46), (1242, -47), (1260, -49), (1278, -50), (1296, -51), (1315, -53), (1333, -54), (1351, -56), (1369, -57), (1388, -59), (1406, -60), (1424, -62))

def rotate(rows,axis,s,c):
    """PROM $00 (YZ), $0E (XZ), $1C (XY), one rounded MAC per word."""
    i,j={'roll':(1,2),'pitch':(0,2),'yaw':(0,1)}[axis]
    if axis=='pitch':s=-s
    out=[]
    for row in rows:
        a=list(row);x,y=a[i],a[j]
        a[i]=s16((x*c-y*s+8192)>>14);a[j]=s16((x*s+y*c+8192)>>14)
        out.append(tuple(a))
    return tuple(out)

def fine_rotate(rows,axis,n):
    if not n:return rows
    s,c=FINE[abs(n)]
    return rotate(rows,axis,-s if n<0 else s,16384+c)

def bank_rotate(rows,bank):
    """$7C7E splits signed bank into coarse 3/256-turn steps and residual."""
    n=abs(bank)&0xfff;coarse=3*(n>>6);coarse=-coarse if bank<0 else coarse
    rows=rotate(rows,'roll',sin_word(coarse),sin_word(coarse+64))
    return fine_rotate(rows,'roll',-(n&63) if bank<0 else n&63)

def camera_rows(matrix,bank,pitch_residue=0,yaw_residue=0,roll_residue=0):
    """$77 copy, $7C07 residual rotations, $7C7E bank. Original world axes."""
    a,b,c,d=matrix;rows=((a,b,0),(c,d,0),(0,0,16384))
    for axis,n in (('pitch',pitch_residue),('yaw',yaw_residue),('roll',roll_residue)):
        if abs(n)>=len(FINE):raise ValueError('residual outside audited fine table')
        rows=fine_rotate(rows,axis,n)
    return bank_rotate(rows,bank)

def host_bank_frame(bank):
    """Host relative frame: remove world yaw (already transported by MotionStep)."""
    from game.math3d import Frame
    rows=bank_rotate(((16384,0,0),(0,16384,0),(0,0,16384)),round(bank))
    return Frame(*(tuple(v/16384 for v in col) for col in zip(*rows)))
