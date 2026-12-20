"""Original paired shield bar geometry and capture-calibrated damage fade."""
from game.laser import FIELD
FADE=3.5

def palette(count):return 2 if count>=3 else 6 if count==2 else 4

class Shields:
    def __init__(self,count=4):self.count=count;self.lost=[];self.dead=False
    def damage(self,t):
        if self.dead:return False
        if not self.count:self.dead=True;return True
        self.count-=1;self.lost.append((self.count,t));return True
    def active(self,t):return [(n,s) for n,s in self.lost if 0<=t-s<FADE]
    def state(self,t,slot):
        for n,s in self.active(t):
            if n==slot:
                a=t-s;z=max(7,203-7*int(a*29/FADE));return (1+int(a/FIELD)%7,z)
        return (palette(self.count),112) if slot<self.count else None
    def color(self,t):
        a=self.active(t)
        return 1+int((t-a[-1][1])/FIELD)%7 if a else palette(self.count)


def outer_bars():
    """Fifth shield pair, vector calls $BE21 and $BE4E from $ADA9/$ADB3."""
    from game.hud import Q
    for side in (-1,1):
        pts=((195,528),(210,528),(210,386),(195,396))
        for (x,y),(a,b) in zip(pts,pts[1:]):
            yield side*x*Q,y*Q,side*a*Q,b*Q
