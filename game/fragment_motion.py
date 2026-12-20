"""ESB latch-1 $E683–$E7FE initialization, $E848–$E8CA update.
Native arithmetic only, no CPU emulator. World adapter is in fragments.py.
"""
from dataclasses import dataclass, replace

SLOTS=8
RECORD_SIZE=14
LIFETIME=32
GRAVITY=200
# Latch 1 E9B2: STAT words indexed by remaining life 0..23.
PALETTE=(0x6710,0x6230,0x6720,0x6240,0x6730,0x6250,0x6740,0x6260,
         0x6750,0x6270,0x6760,0x6280,0x6770,0x6290,0x6780,0x62a0,
         0x6780,0x62a0,0x6790,0x62a0,0x67a0,0x62a0,0x67c0,0x62a0)
# Type, X/Y/Z initial displacement, Y velocity bias, Z velocity high byte.
# Type-to-model dispatch E564/E96C: 0,2 -> 6; 3..5 -> 20..22; 6..8 -> 28..30.
LAUNCH={
 'probe':((0,0,0,256,0xc100,0),(2,0,0,0,0x3f00,0)),
 'st':((4,512,0,0,0,3),(3,0,-512,0,0xc100,3),(5,0,512,0,0x3f00,3)),
 'at':((7,512,0,0,0,2),(6,0,-512,0,0xc100,2),(8,0,512,0,0x3f00,2)),
}
MODEL={0:6,2:6,3:20,4:21,5:22,6:28,7:29,8:30}

def s16(n):return ((int(n)+32768)&65535)-32768

def lowbyte(word,byte):return s16((word&0xff00)|(byte&255))

@dataclass(frozen=True)
class Record:
    x:int;y:int;z:int;vx:int;vy:int;vz:int;kind:int;life:int=LIFETIME

    def tick(self):
        if not self.life:return self
        x=s16(self.x+self.vx);y=s16(self.y+self.vy)
        vx=s16(self.vx+(s16(-self.vx)>>5));vy=s16(self.vy+(s16(-self.vy)>>5))
        z=self.z;vz=self.vz
        n=z+vz
        # BVS skips the height store and bounce, but still subtracts gravity.
        if -32768<=n<=32767:
            z=n
            if z<0:
                # COMA / NEGB / SBCA #FF / LSRA / RORB: unsigned half of negation.
                z=((-z)&65535)>>1
                neg=s16(-vz)
                if neg>0:vz=neg>>1
        return Record(x,y,z,vx,vy,s16(vz-GRAVITY),self.kind,self.life-1)

    def stat(self,flash):
        word=(0x60ff|(flash<<8)) if self.life>=24 else PALETTE[self.life]
        return (word>>8)&7,word&255

def launch(kind,player,origin,read_byte):
    """Three hardware random reads per piece, replacing the low bytes.
    player/origin are original signed 16-bit world coordinates; read_byte is
    supplied by caller with the relevant hardware clock.
    """
    x,y,z=origin;px,py=player[:2]
    for typ,dx,dy,dz,bias,high in LAUNCH[kind]:
        vx=lowbyte(s16(px+0x7f00-x)>>5,read_byte())
        vy=lowbyte(s16(py+bias-y)>>5,read_byte())
        vz=s16(((high<<8)|read_byte())<<2)
        yield Record(s16(x+dx),s16(y+dy),s16(z+dz),vx,vy,vz,typ)


def trajectory(record):
    out=[record]
    while out[-1].life:out.append(out[-1].tick())
    return tuple(out)


def next_slot(index):
    """$E7FF increments before allocating, wrapping slot 7 -> 0."""
    return (index+1)%SLOTS
